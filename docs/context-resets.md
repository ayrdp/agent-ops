# Context resets and self-wake-up

## Problem

Long-running agents accumulate context. Past ~150k tokens each message gets slower and more expensive, and quality drops. Spawning a fresh "replacement" agent creates duplicates that disagree with each other. What I wanted: the **same** agent empties itself and carries on, with no human typing "continue".

## Protocol

**At the limit** (`token_guard.py` injects these rules on every message once the transcript shows ≥150k):

1. Stop taking new work. Incoming requests go to the `## Queue` of its note; the requester gets one line back.
2. A **leaf** writes 1-3 lines in its lead's note. If unfinished, it adds `CONTINUE <title>: <next step>` to the lead's Queue, then archives itself.
3. A **lead / fixed role / root** replaces `## On clear` in its note: what it was doing, the exact next step, files and ids.
4. It sends its parent: `CLEARED <its id>: wake me in 1 min`. (Not the root to its own children; see lessons #4.)
5. It calls `clear_session("self")` as the **last** call of the turn.

**The clear** (`self_close_allow.py`): approved only for `self`; writes `cleared/<id>.json`.

**The wake-up** (`token_guard.py` on the parent's next message):

1. The parent waits 60 s (a background until-loop on the marker's age).
2. `list_events(id, limit=1)`. Still has messages → the clear hasn't happened yet: check again at 2 min and don't touch the marker.
3. Zero messages → if it's a key agent or has children, send: *"Wake up: you cleared yourself at the token limit. You are <TITLE>: confirm with get_session self, read your role note and its Queue, and continue."* Otherwise archive it.
4. The woken agent deletes its own marker. Markers older than 2 h expire (the clear never happened).

**The rebirth** (`after_clear.py`, SessionStart with matcher `clear`): confirm identity with `get_session("self")`, read only your own note, resume from *next step*, then the Queue by deadline. Chain the steps in one turn; stop only for things that need the operator.

**Safety net:** a scheduled task every two hours does the wake-up procedure for any marker still pending (mainly agents with no parent).

## Numbers

- A lead that clears comes back at ~70k tokens of startup context instead of dragging 300-600k per message.
- No clones: one slot per role, always.
- I decided *against* running the safety net every hour: the explicit `CLEARED` notice already wakes agents within a minute, and 9 extra runs a day cost tokens without adding coverage.

## Testing

`tests/test_hooks.py` feeds fake hook input over stdin: a transcript over the limit, a child end-of-turn notice with a fresh marker, a self-clear vs. a clear of another session. Run with `python3 -m unittest discover tests`.
