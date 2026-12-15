# Architecture

## The tree

| Level | Who | Can open sessions? | How it ends |
|---|---|---|---|
| Root | ROOT (pinned) | Only area leads | Clears itself at the limit |
| Area lead | SALES, PROSPECTING, DEMOS, REFERENCES, ANALYSIS, STRATEGY | Only leaf tasks of its own area | Clears itself at ~150k tokens or after a week |
| Fixed role | REVIEWER | No | Clears itself like a lead |
| Leaf task | one demo, one analysis | **Never** | Writes 1-3 lines in its lead's note and archives itself |

Rules that came from mistakes:

- **A lead never "hands over" by spawning a copy of itself.** That produced a "Sales" session inside SALES with half the context of each. A lead's handover is to clear itself, not to clone.
- **Cross-area work goes to the other area's note**, never by opening a session in another branch.
- **Titles are short, uppercase, and never contain dates.** The title is the agent's identity after a reset.

## Shared memory: one note per role

```markdown
## On clear
(replaced every time)
Doing: rebuilding the hero of demo X after review round 2.
Next step: apply orders 3-5 from review.md, then request round 3.
Files: demos/x/direccion.md, demos/x/review.md · ids: <reviewer-id>

## Queue
- [ ] 2026-12-14 · from ANALYSIS (<id>) · by 12-16 · re-score 3 demos · detail in Analysis - state
- [x] 2026-12-13 · from SALES (<id>) · by 12-13 · short link for lead Y · done
```

- **On clear** is a handover written for a reader with zero context: the exact next step, not a summary.
- **Queue** is the only place a request lives. Whoever asks writes the line; the owner does them by deadline, ticks them, and replies in one line.
- A small script (`estado.sh` in the original) prints every open Queue line across all notes, so any agent that starts can see deadlines even if the owner is down.

## Why notes instead of messages

- A message to a busy agent costs it a full turn with its whole history just to read it. A note costs nothing until it's read.
- A message to an agent about to clear **cancels the clear** (any incoming message before the end of the turn discards it). A note doesn't.
- A note survives the reset; a message is gone with the context.

## Scheduled tasks

Daily: lead prospecting, the day's sales messages, a sales reminder, the day's Instagram post. Weekly: analysis and a system check. Every two hours: the wake-up safety net. Each run archives itself as its last step, so runs don't pile up.

## Human in the loop

Agents draft; I send. Outreach messages land as iPhone reminders (EventKit) with a short WhatsApp/Instagram link, and I send them by hand. Anything that talks to a real person, spends money or publishes needs me. That's on purpose: it's the part where a mistake is expensive and hard to undo, and it costs me minutes a day.
