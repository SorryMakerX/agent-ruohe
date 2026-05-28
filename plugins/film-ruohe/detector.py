from __future__ import annotations

SYSTEM_MESSAGE_PREFIXES = (
    "[IMPORTANT:",
    "[Background process",
    "[SYSTEM:",
    "[System",
    "<system-reminder",
    "<!-- OMO_INTERNAL",
    "Background process",
    "Review the conversation above",
    "exit code",
    "Command:",
    "---CHECK---",
    "=== ",
    "total ",
    "-rw-",
)


def _is_system_message(text: str) -> bool:
    raw = text.strip()
    if not raw:
        return True
    for prefix in SYSTEM_MESSAGE_PREFIXES:
        if raw.startswith(prefix):
            return True
    if raw.startswith("# Cron") or raw.startswith("**Job ID"):
        return True
    return False
