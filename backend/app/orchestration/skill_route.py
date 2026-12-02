"""本轮 skill 挂载点。会话在创建 brain 之前经这里读注册表。

命中时只改这一轮的 AgentSpec 副本：工具收成「Agent 白名单 ∩ skill 声明 ∩ 已注册工具」，
prompt 前缀拼上 skill 的 prompt.md。agents.yaml 不改。
"""
from __future__ import annotations

import logging
from dataclasses import replace

from .agents import AgentSpec, build_registry_for_spec
from .tools import ToolRegistry

logger = logging.getLogger(__name__)


def apply_skill_to_turn(
    text: str,
    spec: AgentSpec,
    base: ToolRegistry,
) -> tuple[AgentSpec, ToolRegistry]:
    """命中 skill 则临时收窄本轮工具并前置 prompt；未命中则工具集合与原来一致。"""
    from ..skills.registry import SkillRegistry

    matched = SkillRegistry.load().match(text or "")
    if matched is None:
        return spec, build_registry_for_spec(spec, base)

    agent_tools = set(spec.tools)
    allowed: list[str] = []
    for name in matched.tools:
        if not base.has(name):
            logger.warning(
                "skill %s 声明了未注册工具 %s（跳过=对该 skill 能力缺失）",
                matched.name,
                name,
            )
            continue
        if name not in agent_tools:
            continue
        allowed.append(name)
    prompt = (matched.prompt or "").strip()
    system = spec.system_prompt
    if prompt:
        system = f"{prompt}\n\n{system}" if system else prompt
    turned = replace(spec, tools=allowed, system_prompt=system)
    return turned, build_registry_for_spec(turned, base)
