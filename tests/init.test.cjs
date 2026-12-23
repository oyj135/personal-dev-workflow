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
const bundle = 'docs';

function targetPath(relative) {
  if (relative === 'README.md' || relative.startsWith('assets/readme/')) return undefined;
  if (relative.startsWith('templates/')) return `docs/templates/${relative.slice('templates/'.length)}`;
  if (relative.startsWith('adapters/')) return `docs/adapters/${relative.slice('adapters/'.length)}`;
  if (relative.startsWith('scripts/')) return `docs/scripts/${relative.slice('scripts/'.length)}`;
  return relative;
}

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

function interactive(root, inputText, args = []) {
  const input = new PassThrough();
  const output = new PassThrough();
  input.isTTY = true;
  output.isTTY = true;
  let transcript = '';
  output.setEncoding('utf8').on('data', (chunk) => { transcript += chunk; });
  const result = main(['init', ...args, '--target', root], { input, output });
  let index = 0;
  const sendNext = () => {
    const newline = inputText.indexOf('\n', index);
    if (newline === -1) {
      if (index < inputText.length) input.write(inputText.slice(index));
      input.end();
      return;
    }
    input.write(inputText.slice(index, newline + 1));
    index = newline + 1;
    setImmediate(sendNext);
  };
  setImmediate(sendNext);
  return result.then((code) => ({ code, transcript }));
}

function installedFiles(root) {
  return fs.readdirSync(path.join(root, bundle), { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => path.relative(root, path.join(entry.parentPath, entry.name)).split(path.sep).join('/'))
    .sort();
}

function expectedBundleFiles(mode) {
  const omitted = mode === 'new-project'
    ? ['docs/workflows/existing-project.md', 'templates/project-map.md']
    : ['docs/workflows/new-project.md', 'templates/project-brief.md'];
  return bundleFiles.map(targetPath).filter((relative) => relative && !omitted.map(targetPath).includes(relative)).sort();
}

function assertLocalLinksResolve(root) {
  for (const relative of installedFiles(root).filter((file) => file.endsWith('.md'))) {
    const content = read(root, relative);
    for (const [, target] of content.matchAll(/\[[^\]]+\]\(([^)]+)\)/g)) {
      if (/^(https?:|mailto:|#|tel:)/.test(target)) continue;
      const local = target.split('#', 1)[0];
      assert.ok(fs.existsSync(path.resolve(root, path.dirname(relative), local)), `${relative} -> ${target}`);
    }
  }
}

function assertSkillRouting(root) {
  const pipeline = read(root, 'docs/shared/pipeline.md');
  const nodes = [...pipeline.matchAll(/^## (\d{2}) .+ \/ (wf-[\w-]+)$/gm)];
  const skills = installedFiles(root).filter((file) => file.endsWith('/SKILL.md'));
  assert.deepEqual(nodes.map(([, , name]) => `docs/adapters/skills/${name}/SKILL.md`).sort(), skills);
  for (const [, number, name] of nodes) {
    const skill = read(root, `docs/adapters/skills/${name}/SKILL.md`);
    assert.match(skill, new RegExp(`^name: ${name}$`, 'm'), name);
    assert.match(skill, new RegExp(`^# ${number} `, 'm'), name);
    assert.match(skill, new RegExp(`docs/shared/pipeline\\.md.*使用约定.*节点 ${number}\\b`), name);
    assert.doesNotMatch(skill, /docs\/project\.md/, `${name} 应通过使用约定定位项目档案`);
  }

  const conventions = pipeline.split(/^## 使用约定$/m)[1]?.split(/^## /m)[0];
  assert.match(conventions, /docs\/project\.md.*可选/);
  assert.match(conventions, /缺失.*核实.*命令.*路径/);
  assert.match(conventions, /risk-and-permissions\.md/);
  assert.match(conventions, /automation\.md/);
}

test('非交互缺少模式时失败且不写入', (t) => {
  const root = tempProject(t);
  fs.writeFileSync(path.join(root, 'README.md'), '项目自己的 README');
  const result = run(root);
  assert.equal(result.status, 1);
  assert.match(result.stderr, /init new-project.*init existing-project/);
  assert.deepEqual(fs.readdirSync(root), ['README.md']);
});

test('新项目模式仅分发新项目工作流和模板，不自动生成档案', (t) => {
  const root = tempProject(t);
  fs.writeFileSync(path.join(root, 'README.md'), '项目自己的 README');
  const result = run(root, 'new-project');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /新项目/);
  assert.equal(read(root, 'README.md'), '项目自己的 README');
  assert.match(read(root, 'AGENTS.md'), /docs\/workflows\/new-project\.md/);
  assert.doesNotMatch(read(root, 'AGENTS.md'), /existing-project\.md/);
  assert.equal(fs.existsSync(path.join(root, 'docs/project.md')), false);
  assert.equal(fs.existsSync(path.join(root, 'docs/project-map.md')), false);
  assert.equal(fs.existsSync(path.join(root, 'docs/dev-workflow')), false);
  assert.equal(fs.existsSync(path.join(root, 'docs/README.md')), false);
  assert.equal(fs.existsSync(path.join(root, 'assets/readme/workflow.svg')), false);
  assert.equal(read(root, 'docs/templates/README.md').includes('[项目地图](project-map.md)'), false);
  assert.deepEqual(installedFiles(root), expectedBundleFiles('new-project'));
  assertLocalLinksResolve(root);
  assertSkillRouting(root);
  assert.equal(fs.existsSync(path.join(root, 'docs/adapters/AGENTS.md')), false);
});

test('已有项目模式仅分发已有项目工作流和摸底模板，不自动生成档案', (t) => {
  const root = tempProject(t);
  fs.writeFileSync(path.join(root, 'src.js'), 'existing project');
  const result = run(root, 'existing-project');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /已有项目/);
  assert.match(read(root, 'AGENTS.md'), /docs\/workflows\/existing-project\.md/);
  assert.doesNotMatch(read(root, 'AGENTS.md'), /new-project\.md/);
  assert.equal(fs.existsSync(path.join(root, 'docs/project.md')), false);
  assert.equal(fs.existsSync(path.join(root, 'docs/project-map.md')), false);
  assert.equal(fs.existsSync(path.join(root, 'docs/dev-workflow')), false);
  assert.equal(read(root, 'docs/templates/README.md').includes('[项目地图](project-map.md)'), true);
  assert.equal(read(root, 'docs/templates/README.md').includes('[立项简报](project-brief.md)'), false);
  assert.deepEqual(installedFiles(root), expectedBundleFiles('existing-project'));
  assert.equal(fs.existsSync(path.join(root, 'assets/readme/workflow.svg')), false);
  assertLocalLinksResolve(root);
  assertSkillRouting(root);
});

test('新项目按接入指南转入维护后链接有效并保留原有记录', (t) => {
  const root = tempProject(t);
  const result = run(root, 'new-project', '--agents', 'none');
  assert.equal(result.status, 0, result.stderr);
  const guide = read(root, 'docs/adoption.md');
  const replacements = [...guide.matchAll(/`([^`]+)` → `([^`]+)`/g)]
    .filter(([, original]) => original.startsWith('../../templates/'));
  assert.equal(replacements.length, 2);
  let workflow = read(source, 'docs/workflows/existing-project.md');
  for (const [, original, adjusted] of replacements) {
    assert.ok(workflow.includes(original), original);
    workflow = workflow.replaceAll(original, adjusted);
  }
  fs.mkdirSync(path.join(root, 'docs/changes'));
  const change = '---\nchg: CHG-001\nstatus: 草稿\n---\n现有任务记录\n';
  fs.writeFileSync(path.join(root, 'docs/changes/CHG-001.md'), change);
  fs.writeFileSync(path.join(root, 'docs/workflows/existing-project.md'), workflow);
  fs.copyFileSync(path.join(source, 'templates/project-map.md'), path.join(root, 'docs/templates/project-map.md'));
  for (const relative of ['AGENTS.md', 'docs/adapters/AGENTS.template.md']) {
    fs.writeFileSync(path.join(root, relative), read(root, relative).replaceAll('docs/workflows/new-project.md', 'docs/workflows/existing-project.md'));
  }
  const heading = '## 已有项目：先只读摸底';
  const prompt = heading + read(source, 'adapters/prompts.md').split(heading)[1].split('## ')[0];
  fs.appendFileSync(path.join(root, 'docs/adapters/prompts.md'), '\n' + prompt);
  const indexRow = read(source, 'templates/README.md').split('\n').find((line) => line.startsWith('| [项目地图]'));
  fs.appendFileSync(path.join(root, 'docs/templates/README.md'), '\n' + indexRow + '\n');
  assertLocalLinksResolve(root);
  assert.equal(read(root, 'docs/changes/CHG-001.md'), change);
  assert.match(read(root, 'AGENTS.md'), /docs\/workflows\/existing-project\.md/);
  assert.equal(fs.existsSync(path.join(root, 'docs/project-map.md')), false);
});

test('原型 Skill 支持在获准位置交付无 CHG 的独立原型', (t) => {
  const root = tempProject(t);
  const result = run(root, 'new-project');
  assert.equal(result.status, 0, result.stderr);
  const design = read(root, 'docs/adapters/skills/wf-product-design/SKILL.md');
  const node = read(root, 'docs/shared/pipeline.md').split(/^## 02 /m)[1]?.split(/^## /m)[0];
  for (const section of [design, node]) {
    assert.match(section, /已确认.*需求.*验收/);
    assert.match(section, /独立原型.*无需 CHG/);
    assert.match(section, /获准.*位置/);
  }
});

test('实施 Skill 按失败分类判断修复范围和微小改动是否升级', (t) => {
  const root = tempProject(t);
  const result = run(root, 'existing-project');
  assert.equal(result.status, 0, result.stderr);
  const implementation = read(root, 'docs/adapters/skills/wf-implementation/SKILL.md');
  assert.match(implementation, /docs\/shared\/quality\.md.*失败处理/);
  assert.match(implementation, /docs\/shared\/change-cycle\.md.*微小改动/);
  assert.match(implementation, /既有失败.*不(?:因此)?升级/);
  assert.match(implementation, /本次引入.*批准范围内.*修复/);
  assert.match(implementation, /必需检查受阻.*暂停.*交付/);
  assert.match(implementation, /免 CHG 条件失效.*转入.*CHG/);
});

test('显式选择只生成所需的入口，目标可在调用目录之外', (t) => {
  const cwd = tempProject(t);
  const target = tempProject(t);
  const result = run(cwd, 'existing-project', '--target', target, '--agents', 'claude,codex,opencode,claude');
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(fs.readdirSync(cwd), []);
  assert.deepEqual(fs.readdirSync(target).sort(), ['AGENTS.md', 'CLAUDE.md', 'docs']);
  assert.equal(read(target, 'CLAUDE.md'), '@AGENTS.md\n');
  assert.equal(fs.existsSync(path.join(target, 'README.md')), false);
});

test('all 覆盖六种 Agent 的入口，不启用其他工具配置', (t) => {
  const root = tempProject(t);
  const result = run(root, 'new-project', '--agents', 'all');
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

test('交互模式选择后可重选 Agent、去重并多选', async (t) => {
  const root = tempProject(t);
  const { code, transcript } = await interactive(root, '2\n9\n2,4,2\n');
  assert.equal(code, 0);
  assert.match(transcript, /1\. 新项目/);
  assert.match(transcript, /2\. 已有项目/);
  assert.match(transcript, /1\. Codex/);
  assert.match(transcript, /6\. OpenCode/);
  assert.match(transcript, /回车或 0 跳过 Agent 入口/);
  assert.match(transcript, /请输入菜单中的编号/);
  assert.match(read(root, 'AGENTS.md'), /existing-project\.md/);
  assert.deepEqual(fs.readdirSync(root).sort(), ['AGENTS.md', 'GEMINI.md', 'CLAUDE.md', 'docs'].sort());
});

test('交互模式回车/无效选择可重试，取消和 EOF 不落盘', async (t) => {
  for (const [input, expectedCode] of [['1\n\n', 0], ['1\n0\n', 0], ['x\nq\n', 130], ['1\nq\n', 130], ['', 130]]) {
    const root = tempProject(t);
    const { code, transcript } = await interactive(root, input);
    assert.equal(code, expectedCode);
    if (expectedCode === 130) {
      assert.match(transcript, /已取消初始化/);
      assert.deepEqual(fs.readdirSync(root), []);
    } else {
      assert.deepEqual(fs.readdirSync(root).sort(), ['AGENTS.md', 'docs']);
      assert.match(read(root, 'AGENTS.md'), /new-project\.md/);
    }
  }
});

test('交互选择模式后显式 Agent 参数与参数错误都会关闭 readline', { timeout: 3000 }, async (t) => {
  const root = tempProject(t);
  const result = await interactive(root, '2\n', ['--agents', 'codex']);
  assert.equal(result.code, 0);
  assert.match(result.transcript, /初始化完成（已有项目）/);
  assert.match(read(root, 'AGENTS.md'), /existing-project\.md/);

  const invalidRoot = tempProject(t);
  await assert.rejects(
    interactive(invalidRoot, '1\n', ['--agents', 'unknown']),
    /无效的 --agents/,
  );
  assert.deepEqual(fs.readdirSync(invalidRoot), []);
});

test('dry-run 显示选中的路径但不写入；也执行冲突检查', (t) => {
  const root = tempProject(t);
  const result = run(root, 'existing-project', '--agents', 'cursor', '--dry-run');
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /docs\//);
  assert.match(result.stdout, /\.cursor\/rules\/dev-workflow\.mdc/);
  assert.match(result.stdout, /未写入/);
  assert.deepEqual(fs.readdirSync(root), []);
  fs.writeFileSync(path.join(root, 'AGENTS.md'), '已有规则');
  const conflict = run(root, 'existing-project', '--agents', 'cursor', '--dry-run');
  assert.equal(conflict.status, 1);
  assert.match(conflict.stderr, /AGENTS\.md/);
  assert.deepEqual(fs.readdirSync(root), ['AGENTS.md']);
});

test('无效参数和不存在的目标目录不写入', (t) => {
  const root = tempProject(t);
  for (const args of [
    ['new-project', '--agents', 'constructor'], ['new-project', '--agents', 'claude,,cursor'], ['new-project', '--unknown'],
    ['new-project', '--target', ''], ['existing-project', '--target', '不存在'], ['unrecognized-mode'],
  ]) {
    assert.equal(run(root, ...args).status, 1, args.join(' '));
    assert.deepEqual(fs.readdirSync(root), []);
  }
});

test('重跑时完整报告已存在的目标，保留项目定制', (t) => {
  const root = tempProject(t);
  const first = run(root, 'new-project', '--agents', 'none');
  assert.equal(first.status, 0, first.stderr);
  fs.writeFileSync(path.join(root, 'AGENTS.md'), '本地定制');
  const result = run(root, 'new-project', '--agents', 'all');
  assert.equal(result.status, 1);
  for (const relative of [bundle, 'AGENTS.md']) {
    assert.ok(result.stderr.includes(relative), result.stderr);
  }
  assert.deepEqual(fs.readdirSync(root).sort(), ['AGENTS.md', 'docs']);
  assert.equal(read(root, 'AGENTS.md'), '本地定制');
});

test('仅所选 Agent 的入口冲突也会在任何写入前停止', (t) => {
  const root = tempProject(t);
  fs.mkdirSync(path.join(root, '.github'));
  fs.writeFileSync(path.join(root, '.github', 'copilot-instructions.md'), '现有 Copilot 规则');
  const result = run(root, 'existing-project', '--agents', 'all');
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
  const result = run(root, 'new-project', '--agents', 'copilot');
  assert.equal(result.status, 1);
  assert.match(result.stderr, /\n  docs\n/);
  assert.match(result.stderr, /\n  \.github\n/);
  assert.deepEqual(fs.readdirSync(root).sort(), ['.github', 'docs']);
  assert.deepEqual(fs.readdirSync(outside), []);
});

test('复用已有 docs 目录并保留 README、无关文件和旧版布局', (t) => {
  const root = tempProject(t);
  fs.writeFileSync(path.join(root, 'README.md'), '项目 README');
  fs.mkdirSync(path.join(root, 'docs', 'shared'), { recursive: true });
  fs.writeFileSync(path.join(root, 'docs', 'shared', 'notes.md'), '已有说明');
  fs.mkdirSync(path.join(root, 'docs', 'dev-workflow'), { recursive: true });
  fs.writeFileSync(path.join(root, 'docs', 'dev-workflow', 'legacy.md'), '旧版内容');

  const result = run(root, 'existing-project', '--agents', 'none');
  assert.equal(result.status, 0, result.stderr);
  assert.equal(read(root, 'README.md'), '项目 README');
  assert.equal(read(root, 'docs/shared/notes.md'), '已有说明');
  assert.equal(read(root, 'docs/dev-workflow/legacy.md'), '旧版内容');
  assert.equal(fs.existsSync(path.join(root, 'docs/adoption.md')), true);
  assert.equal(fs.existsSync(path.join(root, 'docs/scripts/wf.py')), true);
  assert.equal(fs.existsSync(path.join(root, 'docs/README.md')), false);
});

test('任何已存在的素材目标冲突均在写入前报告', (t) => {
  const root = tempProject(t);
  fs.mkdirSync(path.join(root, 'docs', 'shared'), { recursive: true });
  fs.mkdirSync(path.join(root, 'docs', 'workflows'), { recursive: true });
  fs.writeFileSync(path.join(root, 'docs', 'shared', 'quality.md'), '已有规范');
  fs.mkdirSync(path.join(root, 'docs', 'workflows', 'existing-project.md'));

  const result = run(root, 'existing-project', '--agents', 'none');
  assert.equal(result.status, 1);
  assert.match(result.stderr, /docs\/shared\/quality\.md/);
  assert.match(result.stderr, /docs\/workflows\/existing-project\.md/);
  assert.equal(read(root, 'docs/shared/quality.md'), '已有规范');
  assert.deepEqual(fs.readdirSync(root).sort(), ['docs']);
  assert.deepEqual(fs.readdirSync(path.join(root, 'docs')).sort(), ['shared', 'workflows']);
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
  await assert.rejects(main(['init', 'existing-project', '--target', root, '--agents', 'all']), /模拟部分写入失败\n本次新增的内容已清理/);
  assert.deepEqual(fs.readdirSync(root), ['docs']);
  assert.deepEqual(fs.readdirSync(path.join(root, 'docs')), ['notes.md']);
  assert.equal(read(root, 'docs/notes.md'), '不要删除');
});
