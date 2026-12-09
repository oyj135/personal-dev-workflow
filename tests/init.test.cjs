'use strict';

const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { PassThrough } = require('node:stream');
const test = require('node:test');
const { files: bundleFiles } = require('../package.json');
const { main } = require('../bin/dev-workflow.cjs');

const source = path.join(__dirname, '..');
const cli = path.join(source, 'bin', 'dev-workflow.cjs');
const bundle = 'docs/dev-workflow';

function tempProject(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'dev-workflow-测试 '));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  return root;
}

function run(root, ...args) {
  const result = spawnSync(process.execPath, [cli, 'init', ...args], {
    cwd: root, encoding: 'utf8', timeout: 10000,
  });
  assert.ifError(result.error);
  return result;
}

function read(root, relative) {
  return fs.readFileSync(path.join(root, relative), 'utf8');
}

function interactive(root, inputText) {
  const input = new PassThrough();
  const output = new PassThrough();
  input.isTTY = true;
  output.isTTY = true;
  let transcript = '';
  output.setEncoding('utf8').on('data', (chunk) => { transcript += chunk; });
  const result = main(['init', '--target', root], { input, output });
  input.end(inputText);
  return result.then((code) => ({ code, transcript }));
}

test('非交互默认只生成通用规则、项目档案和白名单素材', (t) => {
  const root = tempProject(t);
  fs.writeFileSync(path.join(root, 'README.md'), '项目自己的 README');
  const result = run(root);
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /仅共用入口/);
  assert.deepEqual(fs.readdirSync(root).sort(), ['AGENTS.md', 'README.md', 'docs']);
  assert.deepEqual(fs.readdirSync(path.join(root, 'docs')).sort(), ['dev-workflow', 'project.md']);
  assert.equal(read(root, 'README.md'), '项目自己的 README');
  assert.equal(read(root, 'AGENTS.md'), read(source, 'adapters/AGENTS.template.md'));
  assert.equal(read(root, 'docs/project.md'), read(source, 'templates/project.md'));
  const bundleRoot = path.join(root, bundle);
  const installed = fs.readdirSync(bundleRoot, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => path.relative(bundleRoot, path.join(entry.parentPath, entry.name)).split(path.sep).join('/'));
  assert.deepEqual(installed.sort(), [...bundleFiles].sort());
  assert.equal(fs.existsSync(path.join(bundleRoot, 'AGENTS.md')), false);
});

test('显式选择只生成所需的入口，目标可在调用目录之外', (t) => {
  const cwd = tempProject(t);
  const target = tempProject(t);
  const result = run(cwd, '--target', target, '--agents', 'claude,codex,opencode,claude');
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(fs.readdirSync(cwd), []);
  assert.deepEqual(fs.readdirSync(target).sort(), ['AGENTS.md', 'CLAUDE.md', 'docs']);
  assert.equal(read(target, 'CLAUDE.md'), '@AGENTS.md\n');
});

test('all 覆盖六种 Agent 的入口，不启用其他工具配置', (t) => {
  const root = tempProject(t);
  const result = run(root, '--agents', 'all');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /Codex、Claude Code、Cursor、Gemini CLI、GitHub Copilot、OpenCode/);
  assert.equal(read(root, 'CLAUDE.md'), '@AGENTS.md\n');
  assert.equal(read(root, 'GEMINI.md'), '@./AGENTS.md\n');
  assert.match(read(root, '.cursor/rules/dev-workflow.mdc'), /^---\n.+\nalwaysApply: true\n---\n\n.+`AGENTS\.md`/);
  assert.match(read(root, '.github/copilot-instructions.md'), /`AGENTS\.md`/);
  assert.deepEqual(fs.readdirSync(root).sort(), ['.cursor', '.github', 'AGENTS.md', 'CLAUDE.md', 'GEMINI.md', 'docs']);
  assert.deepEqual(fs.readdirSync(path.join(root, '.github')), ['copilot-instructions.md']);
  assert.deepEqual(fs.readdirSync(path.join(root, '.cursor')), ['rules']);
});

test('交互菜单可重选、去重和多选', async (t) => {
  const root = tempProject(t);
  const { code, transcript } = await interactive(root, '9\n2,4,2\n');
  assert.equal(code, 0);
  assert.match(transcript, /1\. Codex/);
  assert.match(transcript, /6\. OpenCode/);
  assert.match(transcript, /请输入菜单中的编号/);
  assert.deepEqual(fs.readdirSync(root).sort(), ['AGENTS.md', 'CLAUDE.md', 'GEMINI.md', 'docs']);
});

test('交互回车只生成共用入口，取消和 EOF 不落盘', async (t) => {
  const common = tempProject(t);
  assert.equal((await interactive(common, '\n')).code, 0);
  assert.deepEqual(fs.readdirSync(common).sort(), ['AGENTS.md', 'docs']);
  for (const input of ['q\n', '']) {
    const root = tempProject(t);
    const { code, transcript } = await interactive(root, input);
    assert.equal(code, 130);
    assert.match(transcript, /已取消初始化/);
    assert.deepEqual(fs.readdirSync(root), []);
  }
});

test('dry-run 显示选中的路径但不写入；也执行冲突检查', (t) => {
  const root = tempProject(t);
  const result = run(root, '--agents', 'cursor', '--dry-run');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /\.cursor\/rules\/dev-workflow\.mdc/);
  assert.match(result.stdout, /未写入/);
  assert.deepEqual(fs.readdirSync(root), []);
  fs.writeFileSync(path.join(root, 'AGENTS.md'), '已有规则');
  const conflict = run(root, '--agents', 'cursor', '--dry-run');
  assert.equal(conflict.status, 1);
  assert.match(conflict.stderr, /AGENTS\.md/);
  assert.deepEqual(fs.readdirSync(root), ['AGENTS.md']);
});

test('无效参数和不存在的目标目录不写入', (t) => {
  const root = tempProject(t);
  for (const args of [
    ['--agents', 'constructor'], ['--agents', 'claude,,cursor'], ['--unknown'],
    ['--target', ''], ['--target', '不存在'],
  ]) {
    assert.equal(run(root, ...args).status, 1, args.join(' '));
    assert.deepEqual(fs.readdirSync(root), []);
  }
});

test('重跑时完整报告已存在的目标，保留项目定制', (t) => {
  const root = tempProject(t);
  const first = run(root, '--agents', 'none');
  assert.equal(first.status, 0, first.stderr);
  fs.writeFileSync(path.join(root, 'AGENTS.md'), '本地定制');
  const result = run(root, '--agents', 'all');
  assert.equal(result.status, 1);
  for (const relative of [bundle, 'AGENTS.md', 'docs/project.md']) {
    assert.ok(result.stderr.includes(relative), result.stderr);
  }
  assert.deepEqual(fs.readdirSync(root).sort(), ['AGENTS.md', 'docs']);
  assert.equal(read(root, 'AGENTS.md'), '本地定制');
});

test('仅所选 Agent 的入口冲突也会在任何写入前停止', (t) => {
  const root = tempProject(t);
  fs.mkdirSync(path.join(root, '.github'));
  fs.writeFileSync(path.join(root, '.github', 'copilot-instructions.md'), '现有 Copilot 规则');
  const result = run(root, '--agents', 'all');
  assert.equal(result.status, 1);
  assert.match(result.stderr, /\.github\/copilot-instructions\.md/);
  assert.deepEqual(fs.readdirSync(root), ['.github']);
  assert.equal(read(root, '.github/copilot-instructions.md'), '现有 Copilot 规则');
});

test('拒绝非目录父路径及目录链接，不写到项目以外', (t) => {
  const root = tempProject(t);
  const outside = tempProject(t);
  fs.writeFileSync(path.join(root, '.github'), '不是目录');
  fs.symlinkSync(outside, path.join(root, 'docs'), 'junction');
  const result = run(root, '--agents', 'copilot');
  assert.equal(result.status, 1);
  assert.match(result.stderr, /\n  docs\n/);
  assert.match(result.stderr, /\n  \.github\n/);
  assert.deepEqual(fs.readdirSync(root).sort(), ['.github', 'docs']);
  assert.deepEqual(fs.readdirSync(outside), []);
});

test('中途写入失败时回收本次文件和空目录，保留既有内容', async (t) => {
  const root = tempProject(t);
  fs.mkdirSync(path.join(root, 'docs'));
  fs.writeFileSync(path.join(root, 'docs', 'notes.md'), '不要删除');
  const write = fs.writeFileSync;
  let writes = 0;
  t.mock.method(fs, 'writeFileSync', (fd, buffer) => {
    if (++writes === 3) {
      write(fd, buffer.subarray(0, 5));
      throw new Error('模拟部分写入失败');
    }
    write(fd, buffer);
  });
  await assert.rejects(main(['init', '--target', root, '--agents', 'all']), /模拟部分写入失败\n本次新增的内容已清理/);
  assert.deepEqual(fs.readdirSync(root), ['docs']);
  assert.deepEqual(fs.readdirSync(path.join(root, 'docs')), ['notes.md']);
  assert.equal(read(root, 'docs/notes.md'), '不要删除');
});
