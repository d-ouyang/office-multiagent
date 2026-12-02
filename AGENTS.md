# 本仓库的代理规约

这是 office-multiagent（办公多智能体）。人读 `docs/` 里的迭代文档和 `docs/PLAN-*.md`；本文件是给代理看的短规约。

当前迭代以 `docs/PLAN-2.5.0-p1-skill-layer.md` 的任务清单为准。汇报做到哪、还剩什么时，先读那份文件。文件里没有的项，就说没有，不要用对话记忆补上。

## 一次改动的负责人

- **生产代码** → 先写一条失败测试，运行并确认失败落在断言上（collection error / ImportError / KeyError 不算红），再写刚好让它通过的代码。写在测试之前的生产代码删掉重来。
- **缺陷、测试失败、意外行为** → 先查根因再改代码。
- **说「完成 / 修好了 / 测试过了」之前** → 跑对应测试命令，读完输出再下结论。

## 测试命令与判据

在 `backend/` 下：

```bash
../.venv_test/bin/python -m pytest tests/test_skill_layer.py -x
```

- `backend/pytest.ini` 已固定 `--basetemp=.pytest_tmp`。不要改成系统临时目录。
- 改文件用编辑器或 Python，不用 `sed`（沙箱里是 BSD sed）。
- 全量：`../.venv_test/bin/python -m pytest`。判据是失败清单不新增。对照要在基线提交上跑同一套命令。
- 单测不得真调云端 LLM（`tests/conftest.py` 会清空 key）。

## 边界

- `config/agents.yaml` 的 Agent 语义与 tools 白名单是根。Skill 命中时只做本轮临时收窄，不持久改写这份文件。
- `backend/app/skills/registry.py` 与 `base.py` 的对外接口保持稳定。新业务 skill 只加目录里的 `spec.yaml` + `prompt.md`。
- `graph.py` / `brain.py` / `react.py` 的编排结构，当前任务没有写明要动就不改。
- 密钥只在 `.env`，不进代码、不进仓库。

## 版本纪律

- tag 形如 `vX.Y.Z-pN.M`。打之前先看 `git tag`，旧 tag 不重打。
- 打 tag 的同一次提交里要有迭代记录、`docs/RELEASES.md` 条目，并把 `frontend/src/version.ts` 改成这个 tag。
- 用户没有明确说推远程时，不 push。用户没有明确说打 tag 时，不打 tag（tag 会触发 CI 部署）。
- 还不能单独使用的半成品不打 tag。
- 生产代码改动前，在回复里说明改动点。

## 完成的定义

一条任务同时满足下面三条才算完成：

1. 对应测试先红在断言，再绿，输出已读过。
2. 任务清单里该条已勾上。
3. 这一块单独 commit，不把后面的任务提前做进来。
