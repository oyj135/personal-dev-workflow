#!/usr/bin/env node
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { createInterface } = require('node:readline');
const { parseArgs } = require('node:util');
const { files: bundleFiles } = require('../package.json');

const pointer = '开始任务前读取项目根目录的 `AGENTS.md`，按其阅读顺序和执行规则工作。\n';

function targetPath(sourcePath) {
  if (sourcePath === 'README.md' || sourcePath.startsWith('assets/readme/')) return undefined;
  if (sourcePath.startsWith('templates/')) return `docs/templates/${sourcePath.slice('templates/'.length)}`;
  if (sourcePath.startsWith('adapters/')) return `docs/adapters/${sourcePath.slice('adapters/'.length)}`;
  if (sourcePath.startsWith('scripts/')) return `docs/scripts/${sourcePath.slice('scripts/'.length)}`;
  return sourcePath;
}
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
const modes = {
  'new-project': { workflow: 'new-project.md', template: 'project-brief.md', label: '新项目' },
  'existing-project': { workflow: 'existing-project.md', template: 'project-map.md', label: '已有项目' },
};
const helpText = `用法：personal-dev-workflow init [new-project|existing-project] [--target <已有目录>] [--agents <列表|all|none>] [--dry-run]

  模式         必填；交互终端可在省略时选择
  --target     目标项目根目录，默认当前目录
  --agents     逗号分隔：${agentNames.join(', ')}
               交互终端默认询问；非交互终端默认不生成工具专属入口
  --dry-run    预检冲突并显示将生成的路径，不写入
  -h, --help   显示帮助
`;

function createPromptSession(input, output) {
  const rl = createInterface({ input, output });
  const queued = [];
  const waiting = [];
  let closed = false;
  rl.on('line', (line) => {
    const resolve = waiting.shift();
    if (resolve) resolve(line);
    else queued.push(line);
  });
  rl.once('close', () => {
    closed = true;
    while (waiting.length) waiting.shift()(null);
  });
  rl.once('SIGINT', () => rl.close());
  return {
    rl,
    readLine() {
      if (queued.length) return Promise.resolve(queued.shift());
      if (closed) return Promise.resolve(null);
      return new Promise((resolve) => waiting.push(resolve));
    },
  };
}

async function selectMode(session, output) {
  session.rl.setPrompt('选择项目类型（1 或 2，q 取消）：');
  output.write('  1. 新项目\n  2. 已有项目\n');
  session.rl.prompt();
  while (true) {
    const line = await session.readLine();
    if (line === null) return null;
    const answer = line.trim();
    if (answer === '1') return 'new-project';
    if (answer === '2') return 'existing-project';
    if (answer.toLowerCase() === 'q') return null;
    output.write('请输入 1 或 2。\n');
    session.rl.prompt();
  }
}

async function selectAgents(session, output) {
  session.rl.setPrompt('选择 Agent（逗号分隔编号可多选；回车或 0 跳过 Agent 入口，q 取消初始化）：');
  output.write('可选：为所选 AI 工具生成专属入口；跳过后仍会继续初始化通用工作流。\n');
  output.write(`${agentNames.map((name, index) => `  ${index + 1}. ${agents[name].label}`).join('\n')}\n  0. 跳过 Agent 入口（继续初始化）\n`);
  session.rl.prompt();
  while (true) {
    const line = await session.readLine();
    if (line === null) return null;
    const answer = line.trim();
    if (!answer || answer === '0') return [];
    if (answer.toLowerCase() === 'q') return null;
    const choices = answer.split(',').map((choice) => choice.trim());
    if (choices.every((choice) => /^[1-9]\d*$/.test(choice) && Number(choice) <= agentNames.length)) {
      return [...new Set(choices.map((choice) => agentNames[Number(choice) - 1]))];
    }
    output.write('请输入菜单中的编号，或输入 0 跳过。\n');
    session.rl.prompt();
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
    if (stat && !stat.isDirectory()) {
      problems.add(relative);
      return false;
    }
    return true;
  }

  for (const relative of files.keys()) {
    const parent = path.posix.dirname(relative);
    if (checkDirectory(parent) && statIfPresent(path.join(root, relative))) problems.add(relative);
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
  const [command, ...rawArgs] = argv;
  if (command === undefined || command === '--help' || command === '-h') {
    output.write(helpText);
    return 0;
  }
  if (command !== 'init') throw new Error(`未知命令：${command}。请运行 --help。`);
  const args = [...rawArgs];
  let mode = modes[args[0]] ? args.shift() : undefined;
  const { values, positionals } = parseArgs({
    args,
    allowPositionals: true,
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
  if (positionals.length) throw new Error(`未知初始化模式：${positionals[0]}。可选：${Object.keys(modes).join('、')}。`);
  let promptSession;
  if (!mode && input.isTTY && output.isTTY) {
    promptSession = createPromptSession(input, output);
    try {
      mode = await selectMode(promptSession, output);
      if (mode === null) {
        promptSession.rl.close();
        output.write('已取消初始化，未写入文件。\n');
        return 130;
      }
    } catch (error) {
      promptSession.rl.close();
      throw error;
    }
  }
  if (!mode) throw new Error(`非交互初始化必须指定模式：init new-project 或 init existing-project。`);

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
    promptSession ??= createPromptSession(input, output);
    try {
      selected = await selectAgents(promptSession, output);
      if (selected === null) {
        output.write('已取消初始化，未写入文件。\n');
        return 130;
      }
    } finally {
      promptSession.rl.close();
    }
  } else {
    promptSession?.rl.close();
  }

  const selectedMode = modes[mode];
  const otherMode = Object.keys(modes).find((name) => name !== mode);
  const excludedWorkflow = modes[otherMode].workflow;
  const excludedTemplate = modes[otherMode].template;
  const files = new Map();
  for (const relative of bundleFiles) {
    const destination = targetPath(relative);
    if (destination === undefined || relative === `docs/workflows/${excludedWorkflow}` || relative === `templates/${excludedTemplate}`) continue;
    let content = fs.readFileSync(path.join(__dirname, '..', relative), 'utf8');
    if (relative.endsWith('.md')) {
      if (relative === 'templates/README.md') {
        const excludedLabel = modes[otherMode].template === 'project-map.md' ? '项目地图' : '立项简报';
        content = content.split('\n').filter((line) => !line.includes(`| [${excludedLabel}](`)).join('\n');
      }
      if (relative === 'adapters/prompts.md') {
        const excludedHeading = modes[otherMode].template === 'project-map.md' ? '## 已有项目：先只读摸底' : '## 新项目：先定义，不写代码';
        const lines = content.split('\n');
        const start = lines.indexOf(excludedHeading);
        if (start !== -1) {
          let end = start + 1;
          while (end < lines.length && !lines[end].startsWith('## ')) end++;
          lines.splice(start, end - start);
          content = lines.join('\n');
        }
      }
      content = content.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (link, label, target) => {
        const [linkPath, ...anchor] = target.split('#');
        const basename = path.posix.basename(linkPath);
        if (basename === excludedWorkflow || basename === excludedTemplate) return label;
        if (!linkPath || /^(?:[a-z]+:|\/\/|\/)/i.test(linkPath)) return link;
        const sourceTarget = path.posix.normalize(path.posix.join(path.posix.dirname(relative), linkPath));
        const mappedTarget = targetPath(sourceTarget) ?? sourceTarget;
        const adjusted = path.posix.relative(path.posix.dirname(destination), mappedTarget) || path.posix.basename(mappedTarget);
        return `[${label}](${adjusted}${anchor.length ? `#${anchor.join('#')}` : ''})`;
      });
    }
    files.set(destination, Buffer.from(content));
  }
  let agentsTemplate = files.get('docs/adapters/AGENTS.template.md').toString('utf8');
  agentsTemplate = agentsTemplate
    .replace('docs/project.md：真实技术栈、运行/验证命令、配置边界。', 'docs/project.md（如已建立）：真实技术栈、运行/验证命令、配置边界；缺失时按需核实事实，不推断。')
    .replace('按阶段读取本项目已接入的启动工作流。', `按阶段读取 docs/workflows/${selectedMode.workflow}。`)
    .replace('产物路径按 docs/project.md 映射。', '产物路径按 docs/project.md 映射；未建立时先确认真实位置。');
  files.set('docs/adapters/AGENTS.template.md', Buffer.from(agentsTemplate));
  files.set('AGENTS.md', Buffer.from(agentsTemplate));
  for (const name of selected) {
    const { entry } = agents[name];
    if (entry) files.set(...entry);
  }
  const directories = checkTargets(root, rootStat, files);
  if (!values['dry-run']) writeTargets(root, files, directories);

  const roots = ['docs/', ...[...files.keys()].filter((file) => !file.startsWith('docs/'))];
  const labels = selected.map((name) => agents[name].label).join('、') || '仅共用入口';
  output.write(`${values['dry-run'] ? '预检通过，未写入' : '初始化完成'}（${selectedMode.label}）：${root}\n`);
  output.write(`Agent：${labels}\n  ${roots.join('\n  ')}\n`);
  if (!values['dry-run']) {
    output.write(`项目档案和模板均未自动创建；按需取用 docs/templates/ 中适用模板，再按 docs/adoption.md 试跑。\n`);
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
