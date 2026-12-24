"""Agent registry: available specialist agents."""

from proofgrid.agents.base import Agent
from proofgrid.agents.specialists import (
    DependencyAuditorAgent,
    IndependentVerifierAgent,
    ReleaseDecisionAgent,
    RemediationProposerAgent,
    RepoInspectorAgent,
    StaticAnalyzerAgent,
    TestExecutorAgent,
)

AGENTS: dict[str, type[Agent]] = {
    a.name: a for a in (
        RepoInspectorAgent(),
        StaticAnalyzerAgent(),
        TestExecutorAgent(),
        DependencyAuditorAgent(),
        RemediationProposerAgent(),
        IndependentVerifierAgent(),
        ReleaseDecisionAgent(),
    )
}


def get(name: str) -> Agent | None:
    return AGENTS.get(name)


def names() -> list[str]:
    return sorted(AGENTS)


def describe_all() -> list[dict]:
    return [agent.describe() for agent in AGENTS.values()]


__all__ = ["AGENTS", "describe_all", "get", "names"]


# mypy-friendly module-level annotation (AGENTS assigned above)
AGENTS: dict[str, type[Agent]]
