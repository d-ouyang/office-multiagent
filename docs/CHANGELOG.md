# CHANGELOG

更早的发布说明在 `docs/RELEASES.md`。从 v2.5.0-p1 起，这里记每次迭代的变更摘要。

## 2.5.0-p1 — 2026-12-03

- 注册表只收录 `enabled: true` 的 skill。
- 命中触发词时，本轮工具收成 Agent 白名单与 skill 声明的交集，并把 `prompt.md` 接到系统提示词前面。未注册工具名只记 warning。
- 新增 `chart_analysis`（画个图 / 对比图 → `render_chart`、`clean_table`），只加 yaml 和 markdown。
- 全量对照基线 `0c6ce66`：失败清单没有新增（当前 663 passed / 3 skipped，基线 658 passed / 3 skipped）。
