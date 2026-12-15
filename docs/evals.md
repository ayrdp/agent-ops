# Evaluation of generated websites

Goal: every demo site must look like a studio made it for *that* business, at the level of award-winning references. It must never look AI-made. "Looks fine" doesn't count.

## Separation of roles

The builder (DEMOS) never reviews its own work. The REVIEWER agent never edits code: it scores, writes orders and re-scores. Orders have a fixed format: *where* (section/selector) · *what fails* (which rule) · *what to do* (with the reference URL and measured value) · *done when* (acceptance criterion).

## Scoring

1-10 against a **measured anchor reference**, per axis: typography, spacing and grid, imagery, detail, motion, interaction, system, copy, plus "cover the name: could this only belong to this business?"

- **Below 8 doesn't ship.** Recalibrated after I saw an approved 8 and thought it looked "vibecoded": an 8 now means *at the level of the anchor*, not "correct". In doubt between 7 and 8, it's a 7.
- **Three gates before anything else**, any one fails the site: consistent imagery (same light, tone and crop), restraint (one accent colour, one hero idea) and a real system (all colours, type scale, spacing, one easing curve and two durations in `:root`; a grep finds any stray value).

## Measured similarity loop

1. Run the same `getComputedStyle` script on the reference and on our site at 1440 and 390 px, giving a table of `measure | reference | ours | deviation` per section (type sizes and line heights, row heights, section spacing, margins, text column width, % of screen with imagery, radii).
2. A deviation over 15 % is fixed, or justified in writing with a business reason.
3. Side-by-side screenshots at the same width and scroll position.
4. **Blind test:** a sub-agent that doesn't know which one is ours gets our screenshot plus 3-4 top-tier sites from the same sector. "Which one is out of place, and why?" If it picks ours, iterate.

The loop stops when every score is ≥8, no unjustified deviation exceeds 15 %, the blind test doesn't pick ours, and no reference is recognisably copied. Max 4 rounds: if it still fails, it's almost always the material (photos only the business has), and I'm told what's missing.

## Banned patterns ("looks AI-made")

Labels above headings, coloured italic in titles, pills, generic gradients, 3-4 card grids, rows of stats, arrows in buttons, decorative stripes, sparkle icons, stock icon sets, uneven spacing, the same fade on everything, emojis, initials-in-circles, filler titles, preloaders. Allowed only if it's part of the system, the anchor uses it, and the art direction justifies it.

## Also checked

Lighthouse; every image and link returns 200; the "useful function" actually works (e.g. opens WhatsApp with the right text); hover, menu and button states; `prefers-reduced-motion`; everything again at 390 px.
