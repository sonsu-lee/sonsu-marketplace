"""Check that extension entrypoints load without installed dependencies."""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

from check_plugins import check_extensions  # noqa: E402


@unittest.skipUnless(shutil.which("bun"), "bun not found on PATH")
class ExtensionLoadingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, relative: str, text: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def package(self, entry: str) -> None:
        self.write("plugins/demo/package.json",
                   json.dumps({"omp": {"extensions": ["./src/index.ts"]}}))
        self.write("plugins/demo/src/index.ts", entry)

    def test_entrypoint_loads_without_node_modules(self):
        self.package("export default function demo() {}\n")
        result = check_extensions(self.root, ["demo"])
        self.assertTrue(result.ok, result.detail)

    def test_missing_runtime_dependency_fails(self):
        self.package("import 'missing-package';\nexport default function demo() {}\n")
        result = check_extensions(self.root, ["demo"])
        self.assertFalse(result.ok)
        self.assertIn("demo", result.detail)


if __name__ == "__main__":
    unittest.main()
