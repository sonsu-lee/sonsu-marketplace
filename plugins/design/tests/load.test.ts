import { cp, mkdtemp, rm } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'bun:test';

// 依存パッケージを入れていない環境でも拡張の入口が読み込めることを確かめる。
test('the extension entrypoint loads without optional browser dependencies', async () => {
  const root = await mkdtemp(join(tmpdir(), 'design-load-'));
  try {
    await cp(join(import.meta.dir, '../src'), join(root, 'src'), { recursive: true });
    const entry = join(root, 'src', 'index.ts');
    const run = spawnSync('bun', ['--no-install', '-e', `await import(${JSON.stringify(entry)})`], {
      cwd: root,
      encoding: 'utf8',
      timeout: 60_000,
    });
    if (run.status !== 0) throw new Error(`entrypoint failed: ${run.status}\n${run.stderr || run.stdout}`);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

// 依存が無いときに、キャプチャがインストール手順を案内することを確かめる。
test('capture explains how to install missing browser dependencies', async () => {
  const root = await mkdtemp(join(tmpdir(), 'design-load-'));
  try {
    await cp(join(import.meta.dir, '../src'), join(root, 'src'), { recursive: true });
    const entry = join(root, 'src', 'index.ts');
    const script = `
      const mod = await import(${JSON.stringify(entry)});
      const tools = {};
      const z = { object: () => ({ parse: value => value }), string: () => ({}) };
      const pi = { zod: z, on() {}, registerTool(tool) { tools[tool.name] = tool; }, registerCommand() {} };
      mod.default(pi);
      try {
        await tools.design_capture.execute('id', { id: 'page' }, undefined, undefined, {});
        console.log('NO_ERROR');
      } catch (error) {
        console.log(error.message);
      }
    `;
    const run = spawnSync('bun', ['--no-install', '-e', script], {
      cwd: root,
      encoding: 'utf8',
      timeout: 60_000,
    });
    if (run.status !== 0) throw new Error(`capture probe failed: ${run.status}\n${run.stderr || run.stdout}`);
    if (!run.stdout.includes('bun install --production --frozen-lockfile')) {
      throw new Error(`missing install hint: ${run.stdout}${run.stderr}`);
    }
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});
