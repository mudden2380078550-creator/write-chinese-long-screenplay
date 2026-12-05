# 多代理剧本写作样例：《夜班》（3 集）

本目录保存了一次完整的 v0.5.0 多代理剧本实跑产出，演示“写手、提取、总审”分离架构与 `batch plan` / `unit lint` 的实际运作方式。

## 文件说明

- [config.json](config.json)：初始配置（6 个实体、1 条全局硬政策 `no-cause`、3 集集纲；`e1`/`e2` 带 `state_hint`，`e3` 无 `state_hint`）。
- [manuscript.md](manuscript.md)：最终 `export` 导出的 3 集正典成稿（共 6,839 字符；`e3` 通过 `new_facts` 新增第 7 个实体 `register`）。

## 复现命令与多代理流程

1. 初始化并导入配置：
   ```text
   python scripts/harness.py project new --root ../sample-er --title 夜班 --format series
   python scripts/harness.py project configure --project ../sample-er --input examples/multi-agent-sample/config.json
   ```
2. 批量规划波次：
   ```text
   python scripts/harness.py batch plan --project ../sample-er --size 3
   ```
   因为 `e1` 的 `state_hint` 覆盖了与 `e2` 共享的 `zhou`，`e1` 与 `e2` 进入波次 1 并行写作；`e2` 未覆盖与 `e3` 共享的 `card`，`e3` 进入波次 2。
3. 波次 1（`e1`、`e2` 并行写作，然后按集顺序串行入库）：
   - 两个写手子代理分别只读 `references/writer.md` 与 `runs/batch-*/e1.md`（或 `e2.md`）写出纯文本初稿。
   - 对每一集依次执行 `unit prepare` → `unit lint` → 提取子代理（读 `references/extractor.md`、`context.md`、`run.json`、初稿；剥离写手末尾 `【给主笔】` 备注）→ `unit submit` → `unit check` → 总审子代理（读 `references/reviewer.md`、`context.md`、`candidate.json`、lint 与 check 报告）→ `unit check --review` → `unit accept`。
4. 波次 2（`e3` 接续真实正典）：
   - `e2` 接受后执行 `unit prepare --unit e3`，将真实写前状态与 `e2` 结尾注入 `writer_brief.md`。
   - 写手子代理产出 `e3` 初稿并在 `【给主笔】` 指出 `outline` 与 `beats[0]` 的细微冲突；提取子代理将其记入 `uncertainties` 触发 `UNRESOLVED_FACTS` 阻断；主笔按 `beats[0]` 裁定并清空 `uncertainties` 后，总审通过并完成 `unit accept`。
5. 完整性检查与导出：
   ```text
   python scripts/harness.py project doctor --project ../sample-er
   python scripts/harness.py export --project ../sample-er
   ```
