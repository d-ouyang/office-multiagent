# PLAN-2.5.0-p1 — Skill 层接线（P0，3 天）

> 对应能力盘点：`../office-能力盘点与演进路线.md` §四 L5。
> 现状：`backend/app/skills/` 401 行（base/registry + doc_writing），**`orchestration/` 零 import——有骨架没接线**。
> 本迭代目标：让 Skill 层真正参与路由。完成标志：**新增一个业务 skill 只写 yaml+md，不改任何 Python**。

---

## 非目标（明确不做）

- ❌ 不改 `graph.py` / `brain.py` / `react.py` 的编排结构
- ❌ 不做 skill 间组合/嵌套/热更新
- ❌ 不动 `config/agents.yaml` 的 7 个 Agent 语义（tools 白名单仍是根）
- ❌ 不做管理端 UI

## 执行规约（沿用 rag-qa p4.6 的 TDD 纪律）

1. 每条任务：**先写失败测试 → 跑一次确认红在断言**（collection error / ImportError / KeyError 属假红）→ 最小实现到绿 → 立刻勾选
2. 天然会绿的反向用例 → 做变异验证并记三行（改动前 passed / 变异后 failed + 断言原文行号 / 恢复后 passed）
3. 测试命令：`../.venv_test/bin/python -m pytest tests/test_skill_layer.py -x`（pytest.ini 已固定 basetemp）
4. 完成一块就 commit，不攒大提交

---

## 任务清单（按序执行，红→绿逐条）

### T1 键集与加载（红→绿）✅

- 写 `tests/test_skill_layer.py::test_registry_loads_enabled_skills`
  - 红：`SkillRegistry.load()` 当前无人调用、返回为空
  - 断言：加载 `app/skills/` 下 `enabled: true` 的 skill（现仅 doc_writing），字段含 `name/triggers/tools/prompt`
  - 断言：`enabled: false` 的 skill 不进注册表
- 实现：打通 `app/skills/registry.py` 的目录扫描 + yaml 解析（骨架已在，补齐即可）

### T2 路由挂载点（红→绿，本迭代核心）✅

- 写 `test_route_hit_injects_skill_prompt_and_narrows_tools`
  - 红：命中 `doc_writing` 的 trigger（如用户输入含「生成报告」）时，该轮
    ① 工具白名单 == spec.yaml 声明的 tools 交集 ② prompt 前缀含 skill 的 prompt.md 内容
  - 实现：在 `orchestration/` 的会话入口（brain/`_prepare` 之前）读注册表 → 命中则改写本轮 `AgentSpec.tools` 子集 + 拼 prompt 段
- 写 `test_no_hit_keeps_registry_snapshot`
  - 未命中任何 skill → 工具集合与改造前**完全一致**（先拍快照，逐键对比）
- 写 `test_unknown_tool_in_skill_is_skipped`
  - skill 声明了未注册的工具名 → 跳过 + `logger.warning`，不抛异常

### T3 隔离验证（变异）✅

- 变异：注释掉挂载点 import → T2 三条测试必须全红（证明测试真的锁住了行为）→ 恢复
- 回归：`../.venv_test/bin/python -m pytest`（全量）——除既有已知失败外不得新增

### T4 真实验证（第二个 skill）✅

- 手写一个新业务 skill（例：`chart_analysis`：trigger「画个图/对比图」，tools `[render_chart, clean_table]`），**只写 yaml+md，不改 Python**
- 验收：不重启改代码的前提下，重启 backend 后该 skill 生效
- 这是「扩展方式升级」的最终证明

### T5 收口（文档与回归 ✅，tag 待确认）

- 全量回归对照（基线 commit 上跑同一套，比对失败清单——只看「不新增」）
- 迭代文档 `docs/v2.5.0-p1-skill-layer.md` + RELEASES/CHANGELOG 条目 + `.env PROJECT_VERSION=2.5.0-p1`
- tag：`v2.5.0-p1.1`（旧 tag 不重打；打 tag 前全量回归必须过）

---

## 边界与禁区（AGENTS.md 之外的补充）

- `config/agents.yaml`：只在 skill 命中时做**本轮临时收窄**，不持久改写
- `app/skills/`：`registry.py`/`base.py` 是 p1 参考实现，接口不动，只补实现
- office 测试环境坑：pytest 用 `--basetemp`；沙箱环境别用 sed 改文件（BSD sed），用 python
- 生产代码改动前先说改动点；tag 触发 CI 部署，打不打等用户确认

---

*来源：rag-qa v4.1.0-p4.6 迭代验证过的模式（OpenSpec/TDD/变异验证）裁剪到 office 栈。*
*估算：T1~T5 共 3 个工作日。*
