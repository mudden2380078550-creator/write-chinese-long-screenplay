---
name: write-chinese-long-screenplay
description: Use when creating, continuing, revising, or reviewing Chinese screenplays (feature, series, short drama, animation) or novels that need persistent outlines, character state, abilities, inventory, continuity, or author controls. Drafts with isolated writer subagents, extracts state with an extractor, and gates acceptance with a reviewer, starting from an approved outline.
---

# 中文长篇创作 Harness

本 Skill 负责编排，附带的 harness 程序负责保存和提交作品状态。工具与每本作品各自独立，聊天历史不作为正典存储。

入口为本 Skill 目录下的 `scripts/harness.py`，用当前环境的 Python 3.10+ 执行，`--help` 查看命令。不要依赖上一次会话的 Python 绝对路径。

本 Skill 从**集纲/章纲已定**开始接手。扒剧、拆剧、策划、立项不在范围内；已有大纲通过资料包导入。

## 项目识别

- 有 `project.json`：执行 `project doctor --project <作品目录>`，按本流程工作。
- 只有 `project.md`：旧 v2 剧本工程。迁移用 `project migrate --source <旧目录> --root <新目录>`，查看迁移报告的 unresolved。
- 新项目：`project new --root <作品目录> --title <名称> --format <feature|series|short-drama|animation|novel>`。作品不要放进 Skill 或工具源码目录。

## 资料包导入

先读 [工作流与协议](references/harness-workflow.md)。`import stage --project <目录> --source <资料包>` 后读取原件与提案，由你把明确设定整理为 entities、policies、units 写入 `proposals/<source-id>.json`，再 `import apply`。冲突、推断和原创建议不冒充作者已定事实；只就影响方向的缺失或冲突询问作者，不要求作者手写 JSON。

集纲建议补充这些可选字段，便于写手和批量规划：`beats`（节拍数组）、`hook`（结尾停在哪）、`state_hint`（`{实体ID: 本集结束时的状态说明}`）、`target_length`（`{min, max}` 字符数，仅在作者有要求时填写）。

## 三类子代理

把创作和记账拆开，每个子代理只拿自己需要的材料，注意力集中在单一任务上。

| 角色 | 读什么 | 产出 | 指令 |
| --- | --- | --- | --- |
| 写手 | 只读 `writer_brief.md`（打回时加修改意见） | 纯文本正文 | [writer.md](references/writer.md) |
| 提取 | `context.md`、`run.json`、定稿正文 | 候选 JSON | [extractor.md](references/extractor.md) |
| 总审 | `context.md`、`candidate.json`、check 与 lint 结果 | review JSON 或打回意见 | [reviewer.md](references/reviewer.md) |

启动子代理时（如 `invoke_subagent`，`TypeName: "self"`），在提示词里写明它的角色、对应指令文件和输入文件的绝对路径。**不要**把 JSON 协议、检查规则或其他角色的指令交给写手。宿主不支持子代理时，在干净上下文里依次扮演三个角色，并保持同样的输入隔离。

## 单元流程

1. `unit prepare --project <目录> --unit <ID>` → 得到 `context_file`、`run_file`、`writer_brief_file`。预算不足时调整章纲范围或 `--budget`。
2. **写手**按简报写正文，存为文件。
3. `unit lint --project <目录> --unit <ID> --draft <正文文件>`：剧本格式与作者字数要求的机械检查。有 error 时把问题用自然语言转给写手修改，不必进入提取。
4. **提取**产出候选 JSON → `unit submit --run <ID> --input <候选>` → `unit check --run <ID>`。
5. **总审**读取 check 报告与 lint 结果，产出 review JSON → `unit check --run <ID> --review <JSON>`。
   - `fail`：把正文问题转给写手重写（回到第 2 步，沿用同一 run），提取问题转给提取子代理。默认最多打回 2 轮，仍不通过就停下，把问题和候选交给作者裁定。
6. 作者已授权写入正式章节且审查通过时，`unit accept --run <ID>`。只要求试写时停在候选阶段。
7. 下一单元重新 prepare。换会话后从 `project doctor`、`state show`、章纲和未完成 runs 恢复。

## 批量写作

`batch plan --project <目录> [--from <ID>] [--size 5]` 列出接下来的单元，并在 `runs/batch-*/` 下为每个单元生成写作简报。

- 同一 `wave` 的单元可以同时交给多个写手子代理。只有当前面单元的 `state_hint` 写明了共享人物或设定的结束状态时，后面的单元才会排进同一波次。
- 正文全部写完后，**按章节顺序**逐个执行单元流程的第 1、3–6 步。prepare 生成的简报以真实写前状态为准；若与批量简报出入较大，交总审判断是否需要重写。
- 提取、check、accept 永远串行，因为每个单元的写前状态取决于上一单元接受后的正典。

## 改稿与控制

作者要“废弃某能力”时，保存独立 policy，保留角色曾获得它的历史。scope 指定生效章节；`allow_use=false` 禁止发动，`allow_mention` 控制提及。

最新单元改稿用 `unit prepare --revision`；已有后续单元的历史改动，先 `revision impact`，再 `revision fork --project <原作品> --root <修订目录> --unit <起始ID>`。只复核既有单元用 `unit revalidate --unit <ID> --review <JSON>`，不重复扣资源。

不要直接编辑 canon、manuscript 或 project.json 绕过校验。WORKSPACE_CHANGED 表示正式文件被外部改动；RECOVERY_REQUIRED 先 `project recover`；REVISION_CONFLICT 重新读取项目并准备候选。程序只覆盖已实现的确定性规则，语义和文学判断由总审与作者负责。

## 写作方法参考

需要深入时按需阅读兼容层里的原有参考：`references/core-story-engine.md`（场景因果与价值变化）、`references/dialogue-engine.md`（对白）、`references/scene-dialogue-performance.md`（调度与表演）、`references/chinese-screenplay-format.md`（格式）、`references/continuity-revision.md`（连续性）、`references/natural-chinese.md`（中文表达，不要机械删词）。
