"""Decide which documents each role may read."""

ROLE_ACCESS = {
    "customer": ["public"],
    "agent": ["public", "internal"],
    "senior_agent": ["public", "internal", "restricted"],
}


def allowed_levels(role: str) -> list[str]:
    """Return the access levels of a role. An unknown role gets nothing."""
    if role not in ROLE_ACCESS:
        raise PermissionError(f"Unknown role: {role}")
    return ROLE_ACCESS[role]
