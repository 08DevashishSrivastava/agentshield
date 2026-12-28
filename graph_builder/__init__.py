"""Knowledge graph builder converting AgentShield reports and configs into graph primitives."""

from .builder import BuiltGraph, KnowledgeGraphBuilder
from .ids import make_entity_id

__all__ = [
    "BuiltGraph",
    "KnowledgeGraphBuilder",
    "make_entity_id",
]
