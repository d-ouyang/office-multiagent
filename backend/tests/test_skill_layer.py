"""Skill 层接线：注册表只收录 enabled 的 skill，命中后收窄本轮工具并前置 prompt。"""
import logging
import shutil
from pathlib import Path

from app.core.config import settings
from app.orchestration.agents import AgentSpec, build_registry_for_spec
from app.orchestration.skill_route import apply_skill_to_turn
from app.orchestration.tools import ToolRegistry, ToolSpec
from app.skills.registry import SkillRegistry

REAL_DOC_WRITING = Path(__file__).resolve().parents[1] / "app" / "skills" / "doc_writing"


def test_registry_loads_enabled_skills(tmp_path, monkeypatch):
    """扫描 skills 目录：enabled 的 skill 带上 name/triggers/tools/prompt；关闭的不进注册表。"""
    root = tmp_path / "skills"
    shutil.copytree(REAL_DOC_WRITING, root / "doc_writing")
    disabled = root / "draft_export"
    disabled.mkdir()
    (disabled / "spec.yaml").write_text(
        "name: draft_export\n"
        "enabled: false\n"
        "tools: [db_query]\n"
        "triggers:\n"
        "  - keywords: [草稿导出]\n",
        encoding="utf-8",
    )
    (disabled / "prompt.md").write_text("这是关闭的技能，不应进入注册表。", encoding="utf-8")
    monkeypatch.setattr(settings, "skills_dir", str(root))

    reg = SkillRegistry.load()

    spec = reg.get("doc_writing")
    assert spec is not None
    assert spec.name == "doc_writing"
    assert any(kw == "生成报告" for trigger in spec.triggers for kw in trigger.keywords)
    assert "write_document" in spec.tools
    assert "绝不编造" in spec.prompt
    assert reg.get("draft_export") is None


def _registry_snapshot(reg: ToolRegistry) -> dict[str, dict]:
    described = {item["name"]: item["description"] for item in reg.describe()}
    return {
        name: {
            "description": described[name],
            "schema": reg.schema_of(name),
            "tool_spec": reg.spec_of(name),
        }
        for name in reg.names()
    }


def _agent_with_tools(names: list[str]) -> tuple[AgentSpec, ToolRegistry]:
    base = ToolRegistry()
    schema = {"type": "object", "properties": {}, "additionalProperties": False}
    for name in names:
        base.register(name, lambda **kw: {}, description=f"工具 {name}", parameters=schema)
        base.set_spec(name, ToolSpec(risk_level="low", side_effect=False, idempotent=True, permission="fs:read"))
    spec = AgentSpec(
        agent_type="report_generation",
        name="报告",
        system_prompt="你负责出报告。",
        tools=list(names),
    )
    return spec, base


def test_route_hit_injects_skill_prompt_and_narrows_tools():
    """用户输入命中 doc_writing 时，本轮工具等于 skill 声明与白名单的交集，prompt 前缀含 prompt.md。"""
    skill = SkillRegistry.load().get("doc_writing")
    assert skill is not None and skill.prompt
    names = list(skill.tools) + ["db_query", "ask_user"]
    spec, base = _agent_with_tools(names)

    turned, tools = apply_skill_to_turn("帮我生成报告", spec, base)

    assert turned.tools == list(skill.tools)
    assert tools.names() == sorted(skill.tools)
    assert turned.system_prompt.startswith(skill.prompt)
    assert spec.system_prompt in turned.system_prompt
    assert spec.tools == names
    assert spec.system_prompt == "你负责出报告。"


def test_no_hit_keeps_registry_snapshot():
    """未命中任何 skill 时，本轮工具集合与改造前逐键一致。"""
    spec, base = _agent_with_tools(["write_document", "db_query", "ask_user"])
    before = _registry_snapshot(build_registry_for_spec(spec, base))

    turned, tools = apply_skill_to_turn("今天天气怎么样", spec, base)

    after = _registry_snapshot(tools)
    assert set(after) == set(before)
    for name in before:
        assert after[name] == before[name]
    assert turned.tools == spec.tools
    assert turned.system_prompt == spec.system_prompt


def test_unknown_tool_in_skill_is_skipped(tmp_path, monkeypatch, caplog):
    """skill 声明了未注册工具时跳过并记 warning，不抛异常。"""
    root = tmp_path / "skills" / "draft_export"
    root.mkdir(parents=True)
    (root / "spec.yaml").write_text(
        "name: draft_export\n"
        "enabled: true\n"
        "tools: [write_document, no_such_tool]\n"
        "triggers:\n"
        "  - keywords: [核对账单]\n",
        encoding="utf-8",
    )
    (root / "prompt.md").write_text("只使用已注册的工具。", encoding="utf-8")
    monkeypatch.setattr(settings, "skills_dir", str(root.parent))
    spec, base = _agent_with_tools(["write_document", "db_query"])

    with caplog.at_level(logging.WARNING):
        turned, tools = apply_skill_to_turn("请核对账单", spec, base)

    assert turned.tools == ["write_document"]
    assert tools.names() == ["write_document"]
    assert any(
        rec.levelno >= logging.WARNING and "no_such_tool" in rec.message
        for rec in caplog.records
    )


def test_chart_analysis_skill_activates_from_declaration_only():
    """第二个业务 skill 只靠 spec.yaml + prompt.md 进入本轮路由。"""
    skill = SkillRegistry.load().get("chart_analysis")
    assert skill is not None
    assert list(skill.tools) == ["render_chart", "clean_table"]
    keywords = {kw for trigger in skill.triggers for kw in trigger.keywords}
    assert "画个图" in keywords
    assert "对比图" in keywords
    assert "只画已经拿到的数据" in skill.prompt

    names = ["render_chart", "clean_table", "write_document", "db_query"]
    spec, base = _agent_with_tools(names)
    for text in ("帮我画个图", "做一张对比图"):
        turned, tools = apply_skill_to_turn(text, spec, base)
        assert turned.tools == ["render_chart", "clean_table"]
        assert tools.names() == ["clean_table", "render_chart"]
        assert turned.system_prompt.startswith(skill.prompt)
        assert spec.tools == names
        assert spec.system_prompt == "你负责出报告。"
