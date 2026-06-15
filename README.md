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

Live controls: duration, stagger, slide amplitude, dot count, dot size, gap, glow, easing,
direction, peak/base colour, play/pause, and a reduced-motion toggle.

## JSON spec (two-way sync)

The prototype includes a live JSON editor that mirrors every parameter. Changing a control
updates the JSON; editing valid JSON updates the controls and the animation. The JSON is the
hand-off "spec" — copy it and feed it to the Lottie generator below.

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

Everything maps 1:1 to Lottie (position · scale · opacity with bezier keyframes). The
[`lottie/`](lottie/) folder contains a generator that turns a JSON spec into a ready Lottie:

- [`lottie/generate_lottie.py`](lottie/generate_lottie.py) — edit `SPEC`, run `python generate_lottie.py`
- [`lottie/syncing-dots.json`](lottie/syncing-dots.json) — the generated Lottie (verified in lottie-web 5.12)
- [`lottie/lottie-preview.html`](lottie/lottie-preview.html) — open in a browser to preview it

Each dot becomes three shape layers (glow radial-gradient / base / core); the stagger is baked
as per-dot phase offsets, with keyframes on the true extrema so the loop is seamless.

```js
lottie.loadAnimation({ container: el, renderer: 'svg', loop: true, autoplay: true, path: 'lottie/syncing-dots.json' });
```
