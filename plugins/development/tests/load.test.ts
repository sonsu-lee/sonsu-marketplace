import { cp, mkdtemp, rm } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'bun:test';

// 依存パッケージを入れていない環境でも拡張の入口が読み込めることを確かめる。
test('the extension entrypoint loads without optional dependencies', async () => {
  const root = await mkdtemp(join(tmpdir(), 'development-load-'));
  try {
    await cp(join(import.meta.dir, '../src'), join(root, 'src'), { recursive: true });
    await cp(join(import.meta.dir, '../hooks'), join(root, 'hooks'), { recursive: true });
    const entry = join(root, 'src', 'index.ts');
    const run = spawnSync(process.execPath, ['--no-install', '-e', `await import(${JSON.stringify(entry)})`], {
      cwd: root,
      encoding: 'utf8',
      timeout: 60_000,
    });
    if (run.error) throw run.error;
    if (run.status !== 0) throw new Error(`entrypoint failed: ${run.status}\n${run.stderr || run.stdout}`);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

// ルーターのファイルが無い更新でも、セッション開始を失敗させない。
test('a missing router leaves the session prompt unchanged', async () => {
  const root = await mkdtemp(join(tmpdir(), 'development-load-'));
  try {
    await cp(join(import.meta.dir, '../src'), join(root, 'src'), { recursive: true });
    await cp(join(import.meta.dir, '../hooks'), join(root, 'hooks'), { recursive: true });
    const entry = join(root, 'src', 'index.ts');
    const script = `
      const handlers = {};
      const mod = await import(${JSON.stringify(entry)});
      mod.default({ on: (name, handler) => { handlers[name] = handler; } });
      const result = await handlers.before_agent_start(
        { systemPrompt: ['host policy'] },
        { agent: { kind: 'main' } },
      );
      console.log(JSON.stringify(result ?? null));
    `;
    const run = spawnSync(process.execPath, ['--no-install', '-e', script], {
      cwd: root,
      encoding: 'utf8',
      timeout: 60_000,
    });
    if (run.error) throw run.error;
    if (run.status !== 0) throw new Error(`session start failed: ${run.status}\n${run.stderr || run.stdout}`);
    if (run.stdout.trim() !== 'null') throw new Error(`unexpected result: ${run.stdout}${run.stderr}`);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});
