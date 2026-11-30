import json
import subprocess
import tempfile
import unittest
from pathlib import Path


RUNNER = Path(__file__).resolve().parents[1] / "hooks/evidence.py"


class EvidenceGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="workflow evidence ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "commit.gpgsign", "false")
        (self.root / "data.txt").write_text("initial\n", encoding="utf-8")
        (self.root / ".gitignore").write_text("failure-flag\n", encoding="utf-8")
        self.write_declaration(["python3", "-c", "import pathlib,sys; sys.exit(int(pathlib.Path('failure-flag').exists()))"])
        self.git("add", ".")
        self.git("-c", "user.name=Scenario", "-c", "user.email=scenario@example.invalid", "commit", "-qm", "baseline")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, text=True, capture_output=True, check=True)

    def write_declaration(self, argv):
        (self.root / ".workflow-checks.json").write_text(json.dumps({"checks": [
            {"id": "check", "argv": argv, "actions": ["commit", "push"]}
        ]}), encoding="utf-8")

    def runner(self, *args, event=None):
        return subprocess.run(["python3", str(RUNNER), *args], cwd=self.root, text=True,
                              input=json.dumps(event) if event is not None else None, capture_output=True)

    def gate(self, command):
        result = self.runner("gate", event={"cwd": str(self.root), "tool_name": "Bash", "tool_input": {"command": command}})
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_chained_actions_cannot_skip_declared_push_check(self):
        path = self.root / ".workflow-checks.json"
        declaration = json.loads(path.read_text(encoding="utf-8"))
        declaration["checks"][0]["actions"] = ["push"]
        path.write_text(json.dumps(declaration), encoding="utf-8")
        self.git("add", ".")
        self.git("-c", "user.name=Scenario", "-c", "user.email=scenario@example.invalid",
                 "commit", "--amend", "--no-edit", "-q")
        for command in ("git commit -m change && git push", "git merge HEAD && git push",
                        "git merge HEAD\ngit push", "CI=1 git push", "env git push",
                        "if true; then git push; fi", "{ git push; }", "timeout 60 git push"):
            with self.subTest(command=command):
                self.assertEqual(self.gate(command)["state"], "blocked")

    def test_quoted_commit_message_is_not_an_additional_publication(self):
        path = self.root / ".workflow-checks.json"
        declaration = json.loads(path.read_text(encoding="utf-8"))
        declaration["checks"][0]["actions"].append("publish")
        path.write_text(json.dumps(declaration), encoding="utf-8")
        self.git("add", ".")
        self.assertEqual(self.runner("run", "check").returncode, 0)
        self.assertEqual(self.gate('git commit -m "update helm values"')["state"], "pass")

    def test_expanded_commit_arguments_cannot_claim_a_checked_tree(self):
        self.assertEqual(self.runner("run", "check").returncode, 0)
        for command in ("git commit -m b*", "git commit -m $MSG",
                        "git commit -m {fix,-a}", 'git commit -m "$(true)"'):
            with self.subTest(command=command):
                self.assertEqual(self.gate(command)["state"], "blocked")

    def test_hash_in_shell_word_does_not_hide_chained_push(self):
        self.assertEqual(self.runner("run", "check").returncode, 0)
        self.assertEqual(self.gate("git commit -m wip#1")["state"], "pass")
        self.assertEqual(self.gate("git commit -m wip#1 && git push")["state"], "blocked")
        self.assertEqual(self.gate("echo a#b; git push")["state"], "blocked")
        for command in ("git commit -m $'Don\\'t #42' && git push",
                        "git commit -m $'Don\\'t' && git push && echo It\\'s",
                        "echo $(true)#y; git push",
                        "git commit -m 修正　#12 && git push",
                        'git commit -m "$(printf "%s" "fix #1")" && git push',
                        'git commit -m "${v%% #*}" && git push'):
            with self.subTest(command=command):
                self.assertEqual(self.gate(command)["state"], "blocked")

    def drop_declaration(self):
        self.git("rm", "-q", ".workflow-checks.json")
        self.git("-c", "user.name=Scenario", "-c", "user.email=scenario@example.invalid",
                 "commit", "-qm", "drop declaration")

    def test_unenforced_repository_does_not_parse_shell(self):
        self.drop_declaration()
        commands = (
            "cat > /tmp/message.txt <<'EOF'\ndocs: Oxlint's rules\nEOF\ngit commit -F /tmp/message.txt",
            "for branch in a b; do git push -u origin $branch 2>&1 | "
            "rg -v '^remote: *$' | tail -2; done",
            "bash <<'EOF'\ngit push\nEOF",
            "cat <<'EOF' | sh\ngit push\nEOF",
        )
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(self.gate(command)["state"], "unverified")

    def test_enforced_repository_still_binds_only_direct_commands(self):
        self.assertEqual(self.runner("run", "check").returncode, 0)
        self.assertEqual(self.gate("bash <<'EOF'\ngit push\nEOF")["state"], "blocked")
        self.assertEqual(self.gate("git commit -m $'a'")["state"], "blocked")

    def test_chained_directory_with_declaration_stays_enforced(self):
        self.drop_declaration()
        sub = self.root / "sub"
        sub.mkdir()
        self.git("init", "-q", "sub")
        (sub / ".workflow-checks.json").write_text(json.dumps({"checks": [
            {"id": "check", "argv": ["python3", "-c", "import sys; sys.exit(0)"], "actions": ["push"]}
        ]}), encoding="utf-8")
        self.assertEqual(self.gate("cd sub && git push")["state"], "blocked")

    def test_git_directory_option_keeps_declaration_enforced(self):
        self.drop_declaration()
        sub = self.root / "sub"
        sub.mkdir()
        self.git("init", "-q", "sub")
        (sub / ".workflow-checks.json").write_text(json.dumps({"checks": [
            {"id": "check", "argv": ["python3", "-c", "import sys; sys.exit(0)"], "actions": ["push"]}
        ]}), encoding="utf-8")
        self.assertEqual(self.gate("git -C sub push")["state"], "blocked")

    def test_escaped_directory_cannot_hide_a_declaration(self):
        self.drop_declaration()
        spaced = self.root / "sub dir"
        spaced.mkdir()
        self.git("init", "-q", "sub dir")
        (spaced / ".workflow-checks.json").write_text(json.dumps({"checks": [
            {"id": "check", "argv": ["python3", "-c", "import sys; sys.exit(0)"], "actions": ["push"]}
        ]}), encoding="utf-8")
        self.assertEqual(self.gate("cd sub\\ dir && git push")["state"], "blocked")

    def test_quoted_tool_name_does_not_skip_enforcement(self):
        self.assertEqual(self.gate('gi"t" push')["state"], "blocked")
        self.assertEqual(self.gate("g\\it push")["state"], "blocked")

    def test_quoted_directory_command_takes_the_strict_path(self):
        self.drop_declaration()
        sub = self.root / "sub"
        sub.mkdir()
        self.git("init", "-q", "sub")
        (sub / ".workflow-checks.json").write_text(json.dumps({"checks": [
            {"id": "check", "argv": ["python3", "-c", "import sys; sys.exit(0)"], "actions": ["push"]}
        ]}), encoding="utf-8")
        for command in ('"cd" sub && git push', "c'd' sub && git push",
                        "\\cd sub && git push", 'git "-C" sub push',
                        '# note\n"cd" sub && git push'):
            with self.subTest(command=command):
                self.assertEqual(self.gate(command)["state"], "blocked")

    def test_quoted_cd_in_a_message_does_not_force_strict(self):
        self.drop_declaration()
        message = ("cat > /tmp/message.txt <<'EOF'\n"
                   "fix: don't treat \"cd\" as a directory change\n"
                   "EOF\n"
                   "git commit -F /tmp/message.txt")
        self.assertEqual(self.gate(message)["state"], "unverified")

    def test_quoted_directory_operand_takes_the_strict_path(self):
        self.drop_declaration()
        plain = self.root / "app"
        plain.mkdir()
        self.git("init", "-q", "app")
        spaced = self.root / "app v2"
        spaced.mkdir()
        self.git("init", "-q", "app v2")
        (spaced / ".workflow-checks.json").write_text(json.dumps({"checks": [
            {"id": "check", "argv": ["python3", "-c", "import sys; sys.exit(0)"], "actions": ["push"]}
        ]}), encoding="utf-8")
        self.assertEqual(self.gate('git -C "app v2" push')["state"], "blocked")

    def test_stacked_directory_options_take_the_strict_path(self):
        self.drop_declaration()
        plain = self.root / "b"
        plain.mkdir()
        self.git("init", "-q", "b")
        nested = self.root / "a" / "b"
        nested.mkdir(parents=True)
        self.git("init", "-q", "a/b")
        (nested / ".workflow-checks.json").write_text(json.dumps({"checks": [
            {"id": "check", "argv": ["python3", "-c", "import sys; sys.exit(0)"], "actions": ["push"]}
        ]}), encoding="utf-8")
        self.assertEqual(self.gate("git -C a -C b push")["state"], "blocked")
        self.assertEqual(self.gate("cd a && git -C b push")["state"], "blocked")

    def test_quoted_equals_option_takes_the_strict_path(self):
        self.drop_declaration()
        sub = self.root / "sub"
        sub.mkdir()
        self.git("init", "-q", "sub")
        (sub / ".workflow-checks.json").write_text(json.dumps({"checks": [
            {"id": "check", "argv": ["python3", "-c", "import sys; sys.exit(0)"], "actions": ["commit", "push"]}
        ]}), encoding="utf-8")
        for command in ('git "--work-tree=sub" commit -m x',
                        'git "--git-dir=sub/.git" "--work-tree=sub" commit -m x',
                        "git '--git-dir=sub/.git' '--work-tree=sub' commit -m x"):
            with self.subTest(command=command):
                self.assertEqual(self.gate(command)["state"], "blocked")

    def test_chained_directory_change_takes_the_strict_path(self):
        self.drop_declaration()
        (self.root / "a" / "b").mkdir(parents=True)
        (self.root / "b").mkdir()
        self.assertEqual(self.gate("cd a && cd b && git commit -m $'x'")["state"], "blocked")

    def test_staged_declaration_removal_is_still_blocked(self):
        self.git("rm", "-q", ".workflow-checks.json")
        self.assertEqual(self.gate("git commit -m drop")["state"], "blocked")

    def test_shell_comments_do_not_change_command_boundaries(self):
        self.assertEqual(self.runner("run", "check").returncode, 0)
        self.assertEqual(self.gate("git commit -m msg # don't amend")["state"], "pass")
        self.assertEqual(self.gate("git commit -m msg # note\ngit push")["state"], "blocked")

    def test_receipt_matches_staged_tree_and_becomes_stale_after_change(self):
        self.assertEqual(self.gate("git commit -m change")["state"], "blocked")
        (self.root / "data.txt").write_text("changed\n", encoding="utf-8")
        self.assertEqual(self.runner("run", "check").returncode, 0)
        self.git("add", ".")
        self.assertEqual(self.gate("git commit -m change")["state"], "pass")
        (self.root / "data.txt").write_text("changed again\n", encoding="utf-8")
        self.git("add", ".")
        self.assertEqual(self.gate("git commit -m change")["state"], "blocked")

    def test_snapshot_reads_changed_content_even_when_index_marks_it_unchanged(self):
        self.git("update-index", "--assume-unchanged", "data.txt")
        (self.root / "data.txt").write_text("changed\n", encoding="utf-8")
        self.assertEqual(self.runner("run", "check").returncode, 0)
        self.git("update-index", "--no-assume-unchanged", "data.txt")
        self.git("add", "data.txt")
        self.assertEqual(self.gate("git commit -m change")["state"], "pass")

    def test_snapshot_reads_present_skip_worktree_changes(self):
        self.git("update-index", "--skip-worktree", "data.txt")
        (self.root / "data.txt").write_text("changed\n", encoding="utf-8")
        self.assertEqual(self.runner("run", "check").returncode, 0)
        self.assertEqual(self.gate("git commit -m change")["state"], "blocked")
        self.git("update-index", "--no-skip-worktree", "data.txt")
        self.git("add", "data.txt")
        self.assertEqual(self.gate("git commit -m change")["state"], "pass")

    def test_failed_rerun_invalidates_previous_receipt(self):
        self.assertEqual(self.runner("run", "check").returncode, 0)
        self.assertEqual(self.gate("git commit --allow-empty -m change")["state"], "pass")
        (self.root / "failure-flag").write_text("fail\n", encoding="utf-8")
        self.assertNotEqual(self.runner("run", "check").returncode, 0)
        self.assertEqual(self.gate("git commit --allow-empty -m change")["state"], "blocked")

    def test_removed_declaration_cannot_disable_a_committed_gate(self):
        self.assertEqual(self.gate("git commit -a -m change")["state"], "blocked")
        (self.root / ".workflow-checks.json").unlink()
        self.assertEqual(self.gate("git commit -m change")["state"], "blocked")

    def test_unbindable_git_c_command_uses_target_repository_declaration(self):
        with tempfile.TemporaryDirectory() as directory:
            event = {"cwd": directory, "tool_name": "Bash",
                     "tool_input": {"command": f'git -C "{self.root}" commit -a -m change'}}
            result = self.runner("gate", event=event)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["state"], "blocked")

    def test_relative_git_c_is_resolved_once_for_checked_tree(self):
        self.assertEqual(self.runner("run", "check").returncode, 0)
        event = {"cwd": str(self.root.parent), "tool_name": "Bash",
                 "tool_input": {"command": f'git -C "{self.root.name}" commit -m change'}}
        result = self.runner("gate", event=event)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["state"], "pass")
        event["tool_input"]["command"] = f'true && git -C "{self.root.name}" commit -m change'
        result = self.runner("gate", event=event)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["state"], "blocked")

    def test_explicit_git_directory_uses_target_repository_declaration(self):
        with tempfile.TemporaryDirectory() as directory:
            commands = (
                f'git --git-dir "{self.root}/.git" --work-tree "{self.root}" commit -a -m change',
                f'git --git-dir="{self.root}/.git" --work-tree="{self.root}" commit -a -m change',
                f'cd "{self.root}" && git commit -a -m change',
                f'cd "{self.root}"; git commit -a -m change',
                f'CI=1 git -C "{self.root}" push',
                f'true && git -C "{self.root}" push',
                f'echo x; git -C "{self.root}" push',
                f'git --no-pager -C "{self.root}" push',
                f'cd "{self.root}"\ngit push',
                f'cd "{self.root}" &&\ngit push',
                f'# note\ncd "{self.root}" && git push',
                f'cd "{self.root}"\n\ngit push',
                f'cd "{self.root}"\n# note\ngit push',
            )
            for command in commands:
                event = {"cwd": directory, "tool_name": "Bash", "tool_input": {"command": command}}
                with self.subTest(command=command):
                    result = self.runner("gate", event=event)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout)["state"], "blocked")

    def test_unresolvable_cd_does_not_bypass_a_declared_gate(self):
        (self.root / "loop").symlink_to("loop")
        result = self.gate("cd loop; git commit -m change")
        self.assertEqual(result["state"], "blocked")

    def test_unparseable_command_is_blocked_instead_of_unverified(self):
        result = self.gate('git commit -m "unterminated')
        self.assertEqual(result["state"], "blocked")

    def test_commit_cannot_remove_a_declared_push_requirement(self):
        path = self.root / ".workflow-checks.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["checks"][0]["actions"] = ["commit"]
        path.write_text(json.dumps(data), encoding="utf-8")
        self.git("add", ".")
        self.assertEqual(self.runner("run", "check").returncode, 0)
        result = self.gate("git commit -m change")
        self.assertEqual(result["state"], "blocked")
        self.assertIn("removed or changed", result["reason"])

    def test_staged_declaration_removal_cannot_be_hidden_by_worktree(self):
        path = self.root / ".workflow-checks.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["checks"][0]["actions"] = ["push"]
        path.write_text(json.dumps(data), encoding="utf-8")
        self.git("add", ".")
        self.git("-c", "user.name=Scenario", "-c", "user.email=scenario@example.invalid",
                 "commit", "--amend", "--no-edit", "-q")
        original = path.read_text(encoding="utf-8")
        path.unlink()
        self.git("add", ".workflow-checks.json")
        path.write_text(original, encoding="utf-8")
        result = self.gate("git commit -m weaken")
        self.assertEqual(result["state"], "blocked")
        self.assertIn("removed or changed", result["reason"])

    def test_remote_issue_and_pr_writes_respect_publish_declarations(self):
        path = self.root / ".workflow-checks.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["checks"][0]["actions"] = ["publish"]
        path.write_text(json.dumps(data), encoding="utf-8")
        cases = [
            ("write", {"path": "pr://123"}),
            ("write", {"path": "issue://123"}),
            ("write", {"path": "PR://123"}),
            ("write", {"path": "[pr://123#ab12]"}),
            ("edit", {"paths": ["inside.txt", "pr://123"]}),
            ("edit", {"path": "inside.txt", "edits": [{"rename": "pr://123"}]}),
            ("edit", {"input": '*** Begin Patch\n*** Move to: pr://123\n*** End Patch\n'}),
            ("edit", {"input": '*** Begin Patch\n*** Move to: "pr://123"\n*** End Patch\n'}),
            ("edit", {"input": '[inside.txt#ABCD]\nMV "pr://123"\n'}),
        ]
        for name, data in cases:
            event = {"cwd": str(self.root), "tool_name": name, "tool_input": data}
            with self.subTest(name=name, data=data):
                result = self.runner("gate", event=event)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["state"], "blocked")

    def test_publish_uses_its_cwd_not_an_earlier_git_target(self):
        path = self.root / ".workflow-checks.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["checks"][0]["actions"].append("publish")
        path.write_text(json.dumps(data), encoding="utf-8")
        with tempfile.TemporaryDirectory() as other:
            subprocess.run(["git", "init", "-q", other], check=True)
            result = self.gate(f'git -C "{other}" push && gh pr create --fill')
            self.assertEqual(result["state"], "blocked")

    def test_undeclared_repository_does_not_enforce_a_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run(["git", "init", "-q", directory], check=True)
            for command in ("git commit -m change", "git commit -m fix # don't amend"):
                event = {"cwd": directory, "tool_name": "Bash", "tool_input": {"command": command}}
                with self.subTest(command=command):
                    result = self.runner("gate", event=event)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout)["state"], "unverified")

    def test_client_hook_denies_stale_then_requests_approval_for_current_tree(self):
        command = f'git -C "{self.root}" commit -m change'
        event = {"cwd": str(self.root), "tool_name": "Bash", "tool_input": {"command": command}}
        hook = RUNNER.parent / "pre_tool_use.py"
        def decision():
            result = subprocess.run(["python3", str(hook), "--client", "claude"], cwd=self.root,
                                    input=json.dumps(event), text=True, capture_output=True, check=True)
            return json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(decision()["permissionDecision"], "deny")
        self.assertEqual(self.runner("run", "check").returncode, 0)
        confirmed = decision()
        self.assertEqual(confirmed["permissionDecision"], "ask")
        self.assertIn("Verified tree", confirmed["permissionDecisionReason"])
        (self.root / "data.txt").write_text("changed\n", encoding="utf-8")
        self.git("add", ".")
        self.assertEqual(decision()["permissionDecision"], "deny")

    def test_push_with_nondefault_ref_behavior_cannot_use_head_receipt(self):
        self.assertEqual(self.runner("run", "check").returncode, 0)
        self.assertEqual(self.gate("git push")["state"], "pass")
        self.git("config", "push.default", "matching")
        self.assertEqual(self.gate("git push")["state"], "blocked")


if __name__ == "__main__":
    unittest.main()
