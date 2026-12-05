# Changelog

## [v0.5.0] - 未发布

把“写手、提取、总审”多代理工作流接入 v0.4 内核，并补上剧本专用的确定性检查。本项目从集纲已定开始接手。

### 新增

- **写作简报** `writer_brief.md`：`unit prepare` 在 `context.md` 之外额外生成，只含本集任务、节拍、结尾、相关人物与设定、作者要求（转写为自然语言）和上集结尾，不含 run ID、实体 ID、JSON 字段或检查规则。
- **剧本 lint**（`screenplay.py`）：场景标头、`人物：` 行、`△` 动作、对白、场号重复、空场、动作段里的内心描述、未知说话人、对白引号。字数只在作者给单元设了 `target_length` 时才检查，不预设任何平台标准。
- `unit lint --unit <ID> --draft <文件>`：在提取之前检查写手的纯文本正文。
- `batch plan [--from <ID>] [--size N]`：按 `state_hint` 判断哪些单元可以同时写，分出波次，并为每个单元生成批量写作简报。提取、check、accept 仍按顺序串行。
- 单元可选字段：`beats`、`hook`、`state_hint`、`target_length`。
- Skill 改为编排说明，新增 `references/writer.md`、`extractor.md`、`reviewer.md` 三份子代理指令。写作标准基于本仓库 legacy 参考文档重写。

### 变更

- 剧本载体的 `unit check` 用 lint 取代原来“至少一个 △”的检查：lint 的 error 会阻断接受，warning 只记入报告，由总审判断。
- 工具版本 0.5.0 可以直接打开 0.4.0 作品锁（`COMPATIBLE_VERSIONS`），无需迁移。使用了新单元字段的作品不能再用 0.4.0 工具打开。

### 验证

- 新增 17 个测试，核心测试共 50 个，legacy 17 个，均在 Windows 本地通过。
- 用一部 3 集剧集样例，以真实子代理跑通批量规划 → 并行写作 → lint → 提取 → check → 总审 → accept。样例见 `examples/multi-agent-sample/`。

## [v0.4.0] - 2026-09-08

本次发布来自 `refactor/harness` 分支，替换该分支的项目布局；`main` 和旧标签保持不变。

### 新增与重构

- 独立、无第三方运行依赖的 Python 核心；工具、Skill安装副本、作品目录分离。
- 人物、技能、资源、作者政策和章节大纲独立持久化；每章构建上下文。
- prepare → submit → check → accept 工作流，正文与状态通过可恢复事务共同接受。
- 技能成本、冷却、版本冲突、重复接受、上下文预算和手工篡改检查。
- 历史写前状态、章节重新审查、独立修订副本、v2复制迁移与来源归档。
- 宿主AI从资料包填写结构化提案；独立Skill安装器备份旧版本。
- 修复并保留 legacy 兼容层，恢复原 GPLv3 LICENSE，更新中英文 README。

### 安装与迁移

需要 Python 3.10+。下载本 Release 的 Source code，解压后执行 `python scripts/harness.py --help`。安装Skill请执行：

```text
python scripts/install_skill.py --destination <skills目录>/write-chinese-long-screenplay --backup-root <备份目录>
```

不要把整个新仓库直接复制到skills目录。旧dsh根目录插件安装方式不适用于新布局。作品必须与工具分开保存；升级前备份，v2作品使用 `project migrate --help` 的复制迁移入口并审定报告。内部开发版0.3.0项目继续使用原工具，不手改版本锁。

### 验证与边界

Windows本地验证：核心33测、legacy17测；跨平台CI已配置，发布时以对应提交的 Actions 结果为准。工程测试不代表文学质量评估。

不内置模型API，不提供云同步或分布式写锁。语义审查依赖作者/宿主，无法证明小说没有语义问题；v3剧本不宣称完全移植旧场次约束。

### 版本说明

本地开发曾标记0.3.0；远端已有v0.3.1，因此此次正式发布编号为v0.4.0，不改写旧Release和标签。


本项目采用[语义化版本](https://semver.org/lang/zh-CN/)。

## [v0.3.1] - 2026-08-23

### 修复

- 新增无依赖的 dsh Cordis entry，按官方 `ctx.skills` provider 注册根目录 `SKILL.md`。
- 补齐 `package.json` 的 `main` / `exports`，避免 bundle patch 解析到自身时触发 `ERR_MODULE_NOT_FOUND`。
- 更新 dsh 安装说明，明确使用 `dsh plugin --profile web add` 并重启 Web profile。

## [v0.3.0] - 2026-08-23

### 新增

- 将 Skill 升级为中文长篇写作总路由，支持小说模式与剧本模式。
- 新增作者决策门禁：探索、待确认、唯一正史和废案四种状态。
- 新增 `references/novel-mode.md` 与 `assets/novel-project-template/`。
- 新增 `scripts/validate_novel_project.py`，检查小说项目结构、决策状态和正史中的未决方案残留。
- `scripts/init_project.py` 新增 `--mode novel`。

### 兼容性

- 默认模式仍为 `screenplay`，既有电影、剧集、短剧和动画项目初始化参数保持兼容。
- 原有剧本场次写入、严格校验、自然中文审查和编译流程保持不变。
