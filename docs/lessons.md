# Failure modes I hit, and the rule each one became

Dates are December 2026. Each one cost real work before it was fixed.

## 1. Permission deadlock (13 Dec)

**What happened:** REVIEWER grew past 330k tokens. The guard told it not to take work and not to spawn a replacement. The permission layer denied its `clear_session("self")`, because the tool is meant to be user-initiated and the app adds a field the auto-approver reads as modified input. Other agents kept sending it tasks by message, which also cancel a pending clear. Nobody noticed, and a client demo's review round sat idle.

**Rule:** `self_close_allow.py` auto-approves clear/archive **only** for `self`, never another target. If it's still denied, the agent doesn't retry or spawn a clone: it asks me in one line to press `/clear`. Requests to a saturated agent go to its Queue, not by message.

## 2. Identity confusion after a reset (14 Dec)

**What happened:** after clearing, ANALYSIS believed it was PROSPECTING and SALES believed it was ROOT. Each inferred its identity from whoever was messaging it, or from the work in front of it.

**Rule:** the wake-up message names the agent's real title (read by the parent from `get_session`), and the reborn agent must confirm it with `get_session("self")`. Its title wins over anything in the message.

## 3. Race between the wake-up check and the clear (15 Dec)

**What happened:** a child's end-of-turn notice reached its parent a few seconds after the clear. The guard waited 20 s before showing pending markers (to avoid checking before the clear happened), so the parent never saw it and the child stayed blank.

**Rule:** end-of-turn notices skip the grace period. The child also sends an explicit `CLEARED <id>` heads-up first; the parent waits 60 s, checks with `list_events`, and re-checks at 2 min if the child still has messages. The marker is only deleted by the woken agent itself.

## 4. A message cancels the clear (15 Dec)

**What happened:** the root sent `CLEARED` to a child it had opened. That child's end-of-turn notice came back to the root as an incoming message and silently cancelled the root's own clear.

**Rule:** the root never sends `CLEARED`; it's woken by the first notice from any child. In general, sending a message doesn't cancel your clear, but receiving one before your turn ends does.

## 5. Pinned sessions can't be cleared (15 Dec)

**What happened:** `clear_session("self")` returned success twice on the root, but nothing was cleared. Most likely cause: the session was pinned and open on my screen.

**Rule:** when that happens, the root writes its handover and asks me to press `/clear`. My `/clear` also goes through `after_clear.py`, so it resumes on its own.

## 6. Leaf tasks can't hand work back (15 Dec)

**What happened:** the auto-approver blocks `start_session`, so a lead couldn't open a continuation for a half-finished leaf without my click.

**Rule:** a leaf that stops halfway writes its NEXT STEP in its work's own state file and a `CONTINUE` line in its lead's Queue. The lead continues the work itself. A new leaf opens only if I click.

## 7. Agents waiting for permission to continue

**What happened:** woken agents said what they had pending and then waited for me to type "continue".

**Rule:** a woken agent continues alone and chains steps in one turn. It stops only for the operator's in-person actions: sending, paying, approving publication.
