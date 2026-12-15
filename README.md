# agent-ops

**A small multi-agent system that runs most of a one-person web studio, and the plumbing that keeps long-running LLM agents reliable.**

I'm a second-year Computer Engineering student in Barcelona. I build custom websites for local businesses. Instead of hiring, I built a tree of LLM agents (on Claude Code) that prospects leads, drafts outreach, builds a tailored demo site for each business, reviews quality against award-winning references and analyses the funnel. I make the decisions and send the messages; the agents do the rest.

The prompts were the easy part. The hard part was making agents that run for weeks **stay coherent**: they fill their context, forget who they are after a reset, race each other's signals and get blocked by permissions. This repo is the part of the system that solves that, plus the design notes.

> Client data, CRM and business notes are not included. The hooks are the ones running in production, translated to English and with the role names made generic.

---

## How it is organised

```
ROOT                      coordinates; the only one that opens area leads
├── SALES                 area lead      note: Sales - state
├── PROSPECTING           area lead      note: Prospecting - state
├── DEMOS                 area lead      note: Demos - state
│   └── <one demo>        leaf task      (never opens sessions; archives itself)
├── REVIEWER              fixed role     note: Quality review
├── REFERENCES            area lead      note: References - state
├── ANALYSIS              area lead      note: Analysis - state
└── STRATEGY              area lead      note: Strategy - plan
```

- **Three levels, max.** Root → area leads → leaf tasks. Leaves never spawn sessions. That bound alone removed most of the chaos (duplicated "clones" of a lead, orphan sessions).
- **Shared memory is a Markdown vault** (~235 notes, Obsidian). Each role owns one state note with two sections: `## On clear` (handover: what I was doing, the exact next step, the files and ids I need) and `## Queue` (requests from other agents: date · who · deadline · what · where the detail is).
- **Agents talk through notes, not messages.** A message to a saturated agent gets lost and also cancels its pending reset; a line in its Queue survives both. At most, a one-line ping: "you have something in your Queue".

→ [docs/architecture.md](docs/architecture.md)

## Context resets without a human

Every agent has a ~150k-token budget. Past it, it writes its handover, notifies its parent and **clears itself**: same slot, same title, no clone. Then it has to come back on its own.

```
 agent A (lead)                 hooks                          parent P
 ──────────────                 ─────                          ────────
 hits 150k  ◄── token_guard.py injects shutdown rules
 writes "## On clear"
 sends P: "CLEARED <A>: wake me in 1 min" ─────────────────────► receives notice
 clear_session("self") ──► self_close_allow.py:                 token_guard.py tells P:
                           approve (self only)                  wait 60 s, then check A
                           + marker cleared/<A>.json
 [blank, no history]                                            list_events(A) == 0 ?
                                                                send "Wake up, you are <A's title>"
 after_clear.py: "confirm identity with ◄──────────────────────
 get_session(self), read your note"
 reads On clear + Queue, continues alone
```

Safety net: a scheduled task every two hours resolves any marker still pending.

→ [docs/context-resets.md](docs/context-resets.md)

| Hook | Event | What it does |
|---|---|---|
| [`token_guard.py`](hooks/token_guard.py) | UserPromptSubmit | Reads real context size from the transcript; injects shutdown rules past 150k; tells the receiver to wake any agent still blank |
| [`after_clear.py`](hooks/after_clear.py) | SessionStart (clear) | The reborn agent confirms its identity via `get_session(self)` and resumes from its note |
| [`self_close_allow.py`](hooks/self_close_allow.py) | PreToolUse | Auto-approves clear/archive **only when the target is self**; leaves the wake-up marker |

## Evaluation: nothing ships below 8/10

Every demo site goes through an independent reviewer agent that never edits code:

- Scores of 1-10 against a measured reference site on typography, spacing, imagery, motion, interaction, system and copy. **Below 8, it doesn't ship.** In doubt between 7 and 8, it's a 7.
- **Blind test:** a sub-agent gets screenshots of our site next to 3-4 top-tier sites from the same sector, without knowing which is ours, and is asked which one is out of place. If it picks ours, we iterate.
- **Measured, not eyeballed:** the same `getComputedStyle` script runs on the reference and on our site at 1440 and 390 px. Deviations over 15 % get fixed or justified in writing.
- Plus Lighthouse, link/image checks and a "does this look AI-made?" checklist of banned patterns.

→ [docs/evals.md](docs/evals.md)

## Results (13 Dec 2026)

| | |
|---|---|
| Businesses contacted | 168 |
| Replied | 68 (40 %) |
| Interested | 9 (5 %) |
| Demos / proposals | 4 (28 demo sites built in total) |
| Closed sales from this pipeline | 0 so far |

The volume isn't the problem: the funnel breaks between *replied* and *interested*, and at closing. Beauty salons via WhatsApp work (66 % reply, 12 % interest); cold email got 0 of 35. The analysis agent reports every conclusion with its sample size and confidence, so I don't fool myself with small numbers.

## What I learned

Real failures, each one now a rule in the hooks → [docs/lessons.md](docs/lessons.md):

1. **Permission deadlock:** a saturated agent at 330k tokens wasn't allowed to clear itself, and nobody noticed.
2. **Identity confusion:** after a reset, two agents believed they were whoever was messaging them.
3. **Race condition:** the parent's wake-up check ran before the child's clear had actually happened.
4. **Messages cancel resets:** any incoming message before the end of the turn silently discards the clear.
5. **Humans stay in the loop where it matters:** sending messages to real people, paying, and approving publication stay with me, by design.

## Run it

```bash
cp -r hooks your-project/_kit
cp .claude/settings.example.json your-project/.claude/settings.json   # adjust paths
python3 -m unittest discover tests
```

Edit `ROLES` in `after_clear.py` to match your tree, and use `templates/role-note.md` for each role.

---

Alvaro You · Barcelona · [LinkedIn](https://www.linkedin.com/in/alvaro-you-rueda/)
