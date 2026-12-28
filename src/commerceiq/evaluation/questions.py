"""Load the evaluation questions."""

import json
from pathlib import Path

from commerceiq.security.access import ROLE_ACCESS


def load_questions(kb_dir: Path) -> list[dict]:
    """Return all evaluation questions of the knowledge base."""
    path = kb_dir / "evaluation" / "rag_evaluation_questions.json"
    return json.loads(path.read_text(encoding="utf-8"))["questions"]


def lowest_role(levels: set[str]) -> str:
    """Return the first role that may read all these access levels."""
    return next(role for role, allowed in ROLE_ACCESS.items() if levels <= set(allowed))
