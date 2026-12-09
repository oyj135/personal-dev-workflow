#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { createInterface } = require('node:readline');
const { parseArgs } = require('node:util');
const { files: bundleFiles } = require('../package.json');

const bundleDir = 'docs/dev-workflow';
const pointer = '开始任务前读取项目根目录的 `AGENTS.md`，按其阅读顺序和执行规则工作。\n';
const agents = {
  codex: { label: 'Codex' },
  claude: { label: 'Claude Code', entry: ['CLAUDE.md', '@AGENTS.md\n'] },
  cursor: {
    label: 'Cursor',
    entry: [
      '.cursor/rules/dev-workflow.mdc',
      '---\ndescription: 个人 AI 开发工作流入口\nalwaysApply: true\n---\n\n' + pointer,
    ],
  },
  gemini: { label: 'Gemini CLI', entry: ['GEMINI.md', '@./AGENTS.md\n'] },
  copilot: { label: 'GitHub Copilot', entry: ['.github/copilot-instructions.md', pointer] },
  opencode: { label: 'OpenCode' },
};
const agentNames = Object.keys(agents);
const helpText = `用法：personal-dev-workflow init [--target <已有目录>] [--agents <列表|all|none>] [--dry-run]

  --target     目标项目根目录，默认当前目录
  --agents     逗号分隔：${agentNames.join(', ')}
               交互终端默认询问；非交互终端默认只生成共用入口
  --dry-run    预检冲突并显示将生成的路径，不写入
  -h, --help   显示帮助
`;

async function selectAgents(input, output) {
  const rl = createInterface({ input, output, prompt: '选择（逗号分隔编号、回车仅共用入口、q 取消）：' });
  rl.once('SIGINT', () => rl.close());
  try {
    const lines = rl[Symbol.asyncIterator]();
    output.write(agentNames.map((name, index) => `  ${index + 1}. ${agents[name].label}`).join('\n') + '\n');
    rl.prompt();
    for await (const line of lines) {
      const answer = line.trim();
      if (!answer) return [];
      if (answer.toLowerCase() === 'q') return null;
      const choices = answer.split(',').map((choice) => choice.trim());
      if (choices.every((choice) => /^[1-9]\d*$/.test(choice) && Number(choice) <= agentNames.length)) {
        return [...new Set(choices.map((choice) => agentNames[Number(choice) - 1]))];
      }
      output.write('请输入菜单中的编号。\n');
      rl.prompt();
    }
    return null;
  } finally {
    rl.close();
  }
}

function statIfPresent(file) {
  try {
    return fs.lstatSync(file, { bigint: true });
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    return undefined;
  }
}

function checkTargets(root, rootStat, files) {
  const actualRoot = statIfPresent(root);
  if (!actualRoot?.isDirectory() || !sameEntry(actualRoot, rootStat)) {
    throw new Error(`初始化期间目标目录发生变化：${root}`);
  }
  const directories = new Map([['.', rootStat]]);
  const problems = new Set();

  function checkDirectory(relative) {
    if (directories.has(relative)) return !problems.has(relative);
    if (!checkDirectory(path.posix.dirname(relative))) return false;
    const stat = statIfPresent(path.join(root, relative));
    directories.set(relative, stat);
    if (stat && (relative === bundleDir || !stat.isDirectory())) {
      problems.add(relative);
      return false;
    }
    return true;
  }

  for (const relative of files.keys()) {
    if (checkDirectory(path.posix.dirname(relative)) && statIfPresent(path.join(root, relative))) {
      problems.add(relative);
    }
  }
  if (problems.size) {
    throw new Error(`目标路径冲突，未写入任何文件（${root}）：\n  ${[...problems].join('\n  ')}\n请参照接入指南手动合并。`);
  }
  return directories;
}

function sameEntry(left, right) {
  return left && right && left.dev === right.dev && left.ino === right.ino;
}

function writeTargets(root, files, directories) {
  const created = new Map();

  function verifyDirectory(relative) {
    if (relative !== '.') verifyDirectory(path.posix.dirname(relative));
    const actual = statIfPresent(path.join(root, relative));
    if (!actual?.isDirectory() || !sameEntry(actual, directories.get(relative))) {
      throw new Error(`初始化期间目录发生变化：${relative}`);
    }
  }

  try {
    for (const [relative, stat] of directories) {
      if (stat) continue;
      verifyDirectory(path.posix.dirname(relative));
      const destination = path.join(root, relative);
      fs.mkdirSync(destination);
      created.set(relative, undefined);
      const owner = fs.lstatSync(destination, { bigint: true });
      if (!owner.isDirectory()) throw new Error(`初始化期间目录发生变化：${relative}`);
      created.set(relative, owner);
      directories.set(relative, owner);
    }
    for (const [relative, content] of files) {
      verifyDirectory(path.posix.dirname(relative));
      const fd = fs.openSync(path.join(root, relative), 'wx');
      created.set(relative, undefined);
      try {
        created.set(relative, fs.fstatSync(fd, { bigint: true }));
        fs.writeFileSync(fd, content);
      } finally {
        fs.closeSync(fd);
      }
    }
  } catch (error) {
    const leftovers = [];
    for (const [relative, owner] of [...created].reverse()) {
      try {
        verifyDirectory(path.posix.dirname(relative));
        const destination = path.join(root, relative);
        const actual = statIfPresent(destination);
        if (!actual) continue;
        if (!sameEntry(actual, owner)) {
          leftovers.push(relative);
          continue;
        }
        if (owner.isDirectory()) fs.rmdirSync(destination);
        else fs.unlinkSync(destination);
      } catch {
        leftovers.push(relative);
      }
    }
    throw new Error(leftovers.length
      ? `${error.message}\n未自动清理的路径，请检查：\n  ${leftovers.join('\n  ')}`
      : `${error.message}\n本次新增的内容已清理。`, { cause: error });
  }
}

async function main(argv, { input = process.stdin, output = process.stdout } = {}) {
  const [command, ...args] = argv;
  if (command === undefined || command === '--help' || command === '-h') {
    output.write(helpText);
    return 0;
  }
  if (command !== 'init') throw new Error(`未知命令：${command}。请运行 --help。`);
  const { values } = parseArgs({
    args,
    options: {
      target: { type: 'string' },
      agents: { type: 'string' },
      'dry-run': { type: 'boolean' },
      help: { type: 'boolean', short: 'h' },
    },
  });
  if (values.help) {
    output.write(helpText);
    return 0;
  }

  if (values.target === '') throw new Error('--target 必须指向已有的项目目录。');
  const target = path.resolve(values.target ?? '.');
  const rootStat = statIfPresent(target);
  if (!rootStat?.isDirectory()) throw new Error(`目标必须是已有的普通目录：${target}`);
  const root = fs.realpathSync(target);

  let selected = [];
  if (values.agents === 'all') selected = agentNames;
  else if (values.agents !== undefined && values.agents !== 'none') {
    selected = [...new Set(values.agents.split(',').map((name) => name.trim()))];
    if (selected.some((name) => !Object.hasOwn(agents, name))) {
      throw new Error(`无效的 --agents：${values.agents}。可选：${agentNames.join(', ')}、all 或 none。`);
    }
  } else if (values.agents === undefined && input.isTTY && output.isTTY) {
    selected = await selectAgents(input, output);
    if (selected === null) {
      output.write('已取消初始化，未写入文件。\n');
      return 130;
    }
  }

  const files = new Map(bundleFiles.map((relative) => [
    `${bundleDir}/${relative}`,
    fs.readFileSync(path.join(__dirname, '..', relative)),
  ]));
  files.set('AGENTS.md', files.get(`${bundleDir}/adapters/AGENTS.template.md`));
  files.set('docs/project.md', files.get(`${bundleDir}/templates/project.md`));
  for (const name of selected) {
    const { entry } = agents[name];
    if (entry) files.set(...entry);
  }
  const directories = checkTargets(root, rootStat, files);
  if (!values['dry-run']) writeTargets(root, files, directories);

  const roots = [bundleDir + '/', ...[...files.keys()].filter((file) => !file.startsWith(bundleDir + '/'))];
  const labels = selected.map((name) => agents[name].label).join('、') || '仅共用入口';
  output.write(`${values['dry-run'] ? '预检通过，未写入' : '初始化完成'}：${root}\n`);
  output.write(`Agent：${labels}\n  ${roots.join('\n  ')}\n`);
  if (!values['dry-run']) {
    output.write(`填写 docs/project.md 和 AGENTS.md 中的项目事实，再按 ${bundleDir}/docs/adoption.md 试跑。\n`);
  }
  return 0;
}

if (require.main === module) {
  main(process.argv.slice(2)).then(
    (code) => { process.exitCode = code; },
    (error) => { console.error(`[personal-dev-workflow] ${error.message}`); process.exitCode = 1; },
  );
}

module.exports = { main };
