#!/usr/bin/env python3
"""UserPromptSubmit hook: context budget guard + wake-up dispatcher.

Runs before every message an agent receives. It does two things:

1. Context budget. Reads the real context size of the last turn from the
   transcript (`usage` of the last assistant message). Past TOKEN_LIMIT it
   injects the shutdown rules: stop taking new work, park incoming requests
   in the role note's queue, write a handover and clear itself.

2. Wake-up dispatch. `self_close_allow.py` leaves a marker file for every
   agent that clears itself. Whoever receives the next message is told to
   check those agents and wake them up (or archive them if they are
   disposable), so no agent stays blank waiting for a human.

See docs/context-resets.md for the protocol and the failure modes behind
each rule.
"""
import json
import os
import re
import sys
import time

TOKEN_LIMIT = 150_000   # soft limit: finish what you are doing and clear
HARD_LIMIT = 300_000    # hard limit: no new work at all

MARKER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cleared")
GRACE_SECONDS = 20       # a normal message may arrive before the clear has happened
MARKER_TTL = 2 * 3600    # a marker unresolved after 2 h means the clear never happened

ROOT_SESSION_ID = os.environ.get("AGENT_OPS_ROOT_ID", "<root-session-id>")


def last_context_size(transcript_path):
    """Context tokens of the most recent turn, read from the end of the transcript."""
    try:
        size = os.path.getsize(transcript_path)
        with open(transcript_path, "rb") as f:
            f.seek(max(0, size - 3_000_000))
            lines = f.read().decode("utf-8", "ignore").splitlines()
    except (OSError, TypeError):
        return 0
    for line in reversed(lines):
        if '"usage"' not in line:
            continue
        try:
            usage = json.loads(line).get("message", {}).get("usage") or {}
        except ValueError:
            continue
        total = (usage.get("input_tokens", 0)
                 + usage.get("cache_read_input_tokens", 0)
                 + usage.get("cache_creation_input_tokens", 0))
        if total:
            return total
    return 0


def pending_cleared(grace=GRACE_SECONDS):
    """Ids of agents that cleared themselves and may still be blank.

    An agent deletes its own marker as soon as it receives a message
    (it is awake). Stale markers expire after MARKER_TTL.
    """
    me = os.environ.get("CLAUDE_CODE_HOST_SESSION_ID", "")
    now, ids = time.time(), []
    try:
        names = os.listdir(MARKER_DIR)
    except OSError:
        return ids
    for name in names:
        if not name.endswith(".json"):
            continue
        path = os.path.join(MARKER_DIR, name)
        sid = name[:-5]
        try:
            age = now - os.path.getmtime(path)
            if sid == me or age > MARKER_TTL:
                os.remove(path)
                continue
        except OSError:
            continue
        if age >= grace:
            ids.append(sid)
    return ids


def wake_instructions(ids):
    if not ids:
        return ""
    return (
        "CLEARED AGENTS STILL BLANK: " + ", ".join(ids) + ". Before your own task, for each one: "
        "list_events with limit 1. If it already has messages, do nothing and do NOT delete its marker "
        "(the clear may not have happened yet; it deletes its own marker when it wakes). If it has 0 messages: "
        "if it is a key agent (root, an area lead, a fixed role) or has child sessions, send it one line: "
        "\"Wake up: you cleared yourself at the token limit. You are <TITLE>: confirm with get_session self, "
        "read only your role note (section 'On clear') and its Queue, and CONTINUE without waiting for the operator.\" "
        "(<TITLE> = that session's real title from get_session, never yours). Otherwise archive it. "
        "Then delete cleared/<id>.json. Do it in this same turn, even if the message is about something else."
    )


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return

    prompt = str(data.get("prompt", ""))
    # A child's end-of-turn notice only arrives after its turn (and its clear) is over,
    # so there is no need to wait. Waiting here used to leave children blank.
    child_notice = "finished a turn" in prompt or "side-sessions-event" in prompt
    extra = wake_instructions(pending_cleared(0 if child_notice else GRACE_SECONDS))

    # Explicit heads-up sent by an agent right before it clears itself.
    for sid in re.findall(r"CLEARED (local_[0-9a-f-]+)", prompt):
        extra += (
            f" CLEAR NOTICE from {sid}: wait 60 s (background until-loop on the age of cleared/{sid}.json), "
            "then run the CLEARED AGENTS procedure for it. If it still has messages after 60 s, check once more at 2 min."
        )

    tokens = last_context_size(data.get("transcript_path", ""))
    if tokens < TOKEN_LIMIT:
        if extra:
            emit(extra)
        return

    k = tokens // 1000
    queue_rule = (
        "Requests from other agents: do not do them. Append them to the '## Queue' of your role note "
        "(date · requester id · deadline · what) and answer the requester with ONE line: "
        "\"I'm saturated; your request is in the Queue of <note>, the fresh session will pick it up.\""
    )
    shutdown_rule = (
        "Shutdown: a leaf task writes 1-3 lines in its lead's note (plus 'CONTINUE <title>: <next step>' in the "
        "lead's Queue if unfinished) and archives itself. A lead, fixed role or root replaces the '## On clear' "
        "section of its note with what it was doing, the exact NEXT STEP and the files/ids it needs; then sends its "
        f"parent (or the root, {ROOT_SESSION_ID}) \"CLEARED <your id>: wake me in 1 min\"; then calls "
        "clear_session \"self\" as the LAST call of the turn. If permission is denied, do not retry or spawn a "
        "replacement: ask the operator in one line to press /clear on this session."
    )
    if tokens >= HARD_LIMIT:
        msg = (f"TOKEN WARNING: this session is at {k}k tokens per message (limit 150k). No new work. "
               + queue_rule + " " + shutdown_rule)
    else:
        msg = (f"TOKEN WARNING: this session is at {k}k tokens (limit 150k). Finish what you are doing and close. "
               + queue_rule + " " + shutdown_rule)
    emit((extra + " " + msg).strip())


def emit(text):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit", "additionalContext": text}}))


if __name__ == "__main__":
    main()
