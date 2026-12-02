"""Skill 层接线：注册表只收录 enabled 的 skill。"""
import shutil
from pathlib import Path

from app.core.config import settings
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
