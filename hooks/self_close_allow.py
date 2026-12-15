#!/usr/bin/env python3
"""PreToolUse hook: let an agent clear or archive *itself*, and nothing else.

1. Auto-approves clear_session / archive_session only when the target is
   "self". Any other target goes through the normal permission flow. The
   tool input is never modified.
2. On clear_session("self") it writes cleared/<session-id>.json, so the next
   agent that receives a message wakes this one up (see token_guard.py).

Why: the permission layer was denying self-clears, which left saturated
agents stuck at 330k tokens with nobody noticing (docs/lessons.md, #1).
"""
import json
import os
import sys
import time

TOOLS = {"mcp__ccd_session_mgmt__clear_session", "mcp__ccd_session_mgmt__archive_session"}
MARKER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cleared")


def leave_marker():
    sid = os.environ.get("CLAUDE_CODE_HOST_SESSION_ID", "")
    if not sid.startswith("local_"):
        return
    try:
        os.makedirs(MARKER_DIR, exist_ok=True)
        with open(os.path.join(MARKER_DIR, sid + ".json"), "w") as f:
            json.dump({"id": sid, "at": time.time()}, f)
    except OSError:
        pass


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    tool = data.get("tool_name")
    if tool not in TOOLS:
        return
    if (data.get("tool_input") or {}).get("session_id") != "self":
        return
    if tool.endswith("clear_session"):
        leave_marker()
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "allow",
        "permissionDecisionReason": "Agent closing itself at the token limit (self only)."}}))


if __name__ == "__main__":
    main()
