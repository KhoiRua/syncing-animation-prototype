# Syncing dots — animation prototype

A small, self-contained HTML/CSS/JS prototype for the **data-syncing / loading** indicator
used on the WorldCup app's live match-detail screen.

Five dots slide and brighten in sequence (staggered ease-in-out) to signal that match data
is being synced in real time. Built as a tuning lab so the motion can be dialed in before
exporting to Lottie.

## Live preview

Open `index.html` in any browser, or view it via GitHub Pages once enabled.

## Motion scenarios

| Mode | What it does |
|------|--------------|
| **Wave** *(default)* | Dots slide right + brighten, the lit "crest" ripples left→right. |
| **Caravan** | Each dot makes a full left↔right round-trip per loop (inchworm sweep). |
| **Pulse** | No horizontal travel — dots just light up in sequence (classic loader). |

Live controls: duration, stagger, slide amplitude, dot count, gap, glow, easing, direction,
peak/base colour, play/pause, and a reduced-motion toggle.

## Design tokens (from Figma)

- 5 dots, 6px diameter
- base colour `#313b53` (`illustration/neutral/soft`)
- peak / active colour `#8ea7d8`

## Best practices applied

- Animates **only `transform` and `opacity`** → runs on the GPU compositor, no layout/paint.
- Negative `animation-delay` for the stagger → the loop is seamless from frame 0.
- Honors `prefers-reduced-motion` → falls back to a calm opacity breathe.
- Pure CSS keyframes; JS only updates CSS custom properties.

## Lottie export

Everything maps 1:1 to After Effects / Lottie (position · scale · opacity with ease-in-out
keyframes), so the prototype can be reproduced as a `.json` Lottie with one dot layer
duplicated five times, each offset in time.
