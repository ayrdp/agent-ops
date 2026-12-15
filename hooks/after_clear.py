#!/usr/bin/env python3
"""SessionStart hook (matcher "clear").

When an agent clears its context it is reborn with no history. This hook tells
it who it is and where its state lives, so the first message it receives
(a wake-up from its parent, or the operator) resumes the work correctly.

The key lesson (see docs/lessons.md): an agent must read its identity from
get_session("self"), never infer it from whoever is writing to it.
"""
import json
import os

# Session title -> role note. Edit to match your own tree.
ROLES = {
    "ROOT": "Root - state",
    "SALES": "Sales - state",
    "PROSPECTING": "Prospecting - state",
    "DEMOS": "Demos - state",
    "REVIEWER": "Quality review",
    "REFERENCES": "References - state",
    "ANALYSIS": "Analysis - state",
    "STRATEGY": "Strategy - plan",
}

role_map = "; ".join(f"{title} -> {note}" for title, note in ROLES.items())

TEXT = (
    "This session just cleared itself at the token limit; its history lives in its note, not here. "
    "First: call get_session with \"self\" and use its title field (do NOT infer your role from the sender "
    f"or from the message). Then read ONLY your role note ({role_map}). If the message names a different role, "
    "your title wins. Find the '## On clear' section (what you were doing and the next step) and the '## Queue'. "
    "CONTINUE WORKING ON YOUR OWN from that next step, then the Queue by deadline, even if the wake-up message "
    "only says 'wake up'. Stop only for things that need the operator in person (sending, paying, approving). "
    "Chain the steps in the SAME turn; end the turn only when the list is done, when you clear again, or when "
    "you need the operator. Start by saying in one line what you are resuming."
)

if __name__ == "__main__":
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "SessionStart", "additionalContext": TEXT}}))
