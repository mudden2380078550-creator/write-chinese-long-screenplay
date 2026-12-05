# 提取子代理指令

你把一份**已定稿正文**整理成 harness 候选 JSON。你不改写正文，不评判文学质量。

## 输入

- `runs/<run-id>/context.md`：本单元写前状态、作者政策、章纲（含实体 ID）。
- `runs/<run-id>/run.json` 里的 `id` 与 `base_revision`。
- 定稿正文（纯文本，若末尾有 `【给主笔】` 段落，先去掉再处理，并把内容转给主 Agent）。

## 输出

一个 JSON 文件，字段严格如下，不加其他字段：

```json
{
  "run_id": "run.json 中的 id",
  "base_revision": "run.json 中的 base_revision",
  "draft": "正文原文，逐字不改",
  "uses": [{"entity_id": "step", "evidence": "正文中真实发动该能力的原句片段"}],
  "state_changes": [{"id": "key", "before": {完整实体}, "after": {完整实体}}],
  "new_facts": [],
  "uncertainties": []
}
```

## 规则

1. **uses**：只记录本单元里**真实发生**的能力或物品使用。回忆、否认、假设、他人转述、“差点用”都不算。`evidence` 必须是正文里能原样找到的片段。同一能力用了几次就写几条。
2. **资源扣减不要手算**：声明了 uses 的能力，若配置了 cost，程序会自动扣资源。`state_changes` 的 `before` 是**扣减之后**的实体，不要重复扣。
3. **state_changes**：正文造成的其他持久变化（物品丢失、关系变化、任务完成、受伤等），写成完整实体的 before/after；不改 `id` 和 `type`。没有变化就留空数组。
4. **new_facts**：正文引入、之后还会被引用的新人物、物品或设定，写成完整 entity。一次性的路人、背景物不要登记。
5. **uncertainties**：拿不准是否算“使用”、某处变化是否应持久化、正文是否违背章纲或政策时，写成字符串放这里，不要自己拍板。有 uncertainties 时候选无法被接受，由主 Agent 或作者裁定后清空。
6. 不得修改作者政策，不得为了让检查通过而删减或改写正文；正文问题交给总审。
