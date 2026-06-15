#!/usr/bin/env python3
"""
Generate a Lottie (bodymovin) JSON for the WorldCup "syncing dots" loader,
plus a self-contained HTML preview.

Maps the prototype's JSON spec 1:1 onto Lottie shape layers:
  - pulse mode  -> no horizontal travel; each dot pulses scale + opacity
  - each dot = 3 layers: glow (radial gradient) / base (#313b53) / core (#8ea7d8)
  - cubic-bezier easing -> per-keyframe in/out tangents
  - stagger + direction -> per-dot phase offset
  - seamless loop -> keyframes placed on the true extrema (incl. ones just
    outside [0, T]) so every rendered segment is a full, exact bezier curve
    and value(0) == value(T).

Run:  python generate_lottie.py
"""
import json
import os

# ----------------------------------------------------------------------------
# 1. The spec (from the prototype's JSON editor)
# ----------------------------------------------------------------------------
SPEC = {
    "mode": "pulse",
    "duration": 2000,
    "stagger": 110,
    "amplitude": 4,
    "dotCount": 7,
    "dotSize": 8,
    "gap": 8,
    "glow": 16,
    "easing": "cubic-bezier(.65,0,.35,1)",
    "direction": "rtl",
    "baseColor": "#313b53",
    "peakColor": "#8ea7d8",
}

FR = 60                                   # frames per second
T = round(SPEC["duration"] / 1000 * FR)   # loop length in frames (=120)
N = SPEC["dotCount"]
DOT = SPEC["dotSize"]
R = DOT / 2
PITCH = SPEC["dotSize"] + SPEC["gap"]
GLOW = SPEC["glow"]
STAG_F = SPEC["stagger"] / 1000 * FR      # stagger in frames (=6.6)

# animated ranges
S_MIN, S_MAX = 78.0, 118.0                # scale %  (0.78 -> 1.18)
O_MIN, O_MAX = 12.0, 100.0                # core opacity %
G_MIN, G_MAX = 10.0, 100.0               # glow layer opacity %

# easing -> bezier handles. cubic-bezier(x1,y1,x2,y2):
#   out tangent of start kf = (x1, y1);  in tangent of end kf = (x2, y2)
BEZ = [0.65, 0.0, 0.35, 1.0]
OUT1 = {"x": [BEZ[0]], "y": [BEZ[1]]}
IN1 = {"x": [BEZ[2]], "y": [BEZ[3]]}
OUT3 = {"x": [BEZ[0]] * 3, "y": [BEZ[1]] * 3}
IN3 = {"x": [BEZ[2]] * 3, "y": [BEZ[3]] * 3}


def hex_rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]


BASE_RGB = hex_rgb(SPEC["baseColor"])
PEAK_RGB = hex_rgb(SPEC["peakColor"])

# ----------------------------------------------------------------------------
# 2. Geometry (vector, scalable)
# ----------------------------------------------------------------------------
HALO = R + GLOW          # how far the glow reaches from a dot's centre
MARGIN = 4
CX0 = HALO + MARGIN      # centre x of the first dot
CY = HALO + MARGIN       # centre y of every dot
W = round(CX0 + (N - 1) * PITCH + HALO + MARGIN)
H = round(2 * (HALO + MARGIN))


# ----------------------------------------------------------------------------
# 3. Keyframe generation (seamless-loop extrema with exact bezier segments)
# ----------------------------------------------------------------------------
def extrema_kfs(t_peak, vmax, vmin, dims):
    """Keyframes for one pulsing property. Peaks at t_peak, troughs +/-T/2.
    Emit every extremum whose time lies in [-T/2, T+T/2] so the rendered
    window [0, T] is always bracketed by full segments on both sides."""
    out_t = OUT3 if dims == 3 else OUT1
    in_t = IN3 if dims == 3 else IN1
    half = T / 2
    kfs = []
    m = -4
    while m <= 6:
        e = t_peak + half * m
        if -half <= e <= T + half:
            val = vmax if (m % 2 == 0) else vmin   # m even = peak, odd = trough
            kfs.append({"t": round(e, 3), "s": list(val), "o": out_t, "i": in_t})
        m += 1
    return kfs


# ----------------------------------------------------------------------------
# 4. Shape groups
# ----------------------------------------------------------------------------
def tr():
    return {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]},
            "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0},
            "o": {"a": 0, "k": 100}, "sa": {"a": 0, "k": 0}, "sk": {"a": 0, "k": 0}}


def solid_group(dia, rgb, name):
    return {"ty": "gr", "nm": name, "it": [
        {"ty": "el", "d": 1, "s": {"a": 0, "k": [dia, dia]}, "p": {"a": 0, "k": [0, 0]}, "nm": "ellipse"},
        {"ty": "fl", "c": {"a": 0, "k": rgb + [1]}, "o": {"a": 0, "k": 100}, "r": 1, "bm": 0, "nm": "fill"},
        tr(),
    ]}


def glow_group(dia, rgb, name):
    rad = dia / 2
    grad = [
        0.0, rgb[0], rgb[1], rgb[2],
        0.5, rgb[0], rgb[1], rgb[2],
        1.0, rgb[0], rgb[1], rgb[2],
        0.0, 0.6,         # alpha stops: centre ...
        0.45, 0.18,
        1.0, 0.0,         # ... transparent edge
    ]
    return {"ty": "gr", "nm": name, "it": [
        {"ty": "el", "d": 1, "s": {"a": 0, "k": [dia, dia]}, "p": {"a": 0, "k": [0, 0]}, "nm": "ellipse"},
        {"ty": "gf", "o": {"a": 0, "k": 100}, "r": 1, "bm": 0,
         "g": {"p": 3, "k": {"a": 0, "k": grad}},
         "s": {"a": 0, "k": [0, 0]}, "e": {"a": 0, "k": [rad, 0]},
         "t": 2, "h": {"a": 0, "k": 0}, "a": {"a": 0, "k": 0}, "nm": "gradient"},
        tr(),
    ]}


def shape_layer(ind, nm, cx, scale_kfs, opacity, shape):
    return {"ddd": 0, "ind": ind, "ty": 4, "nm": nm, "sr": 1,
            "ks": {"o": opacity, "r": {"a": 0, "k": 0},
                   "p": {"a": 0, "k": [cx, CY, 0]}, "a": {"a": 0, "k": [0, 0, 0]},
                   "s": {"a": 1, "k": scale_kfs}},
            "ao": 0, "shapes": [shape], "ip": 0, "op": T, "st": 0, "bm": 0}


# ----------------------------------------------------------------------------
# 5. Build layers (glow at bottom, base middle, core on top)
# ----------------------------------------------------------------------------
cores, bases, glows = [], [], []
for i in range(N):
    phi = (N - 1 - i) * STAG_F if SPEC["direction"] == "rtl" else i * STAG_F
    t_peak = T / 2 - phi
    cx = CX0 + i * PITCH

    scale = extrema_kfs(t_peak, [S_MAX, S_MAX, 100], [S_MIN, S_MIN, 100], 3)
    core_o = {"a": 1, "k": extrema_kfs(t_peak, [O_MAX], [O_MIN], 1)}
    glow_o = {"a": 1, "k": extrema_kfs(t_peak, [G_MAX], [G_MIN], 1)}

    glows.append(shape_layer(0, f"glow {i}", cx, scale, glow_o, glow_group(2 * HALO, PEAK_RGB, "glow")))
    bases.append(shape_layer(0, f"base {i}", cx, scale, {"a": 0, "k": 100}, solid_group(DOT, BASE_RGB, "base")))
    cores.append(shape_layer(0, f"core {i}", cx, scale, core_o, solid_group(DOT, PEAK_RGB, "core")))

layers = cores + bases + glows
for idx, ly in enumerate(layers):
    ly["ind"] = idx + 1

data = {
    "v": "5.9.0", "fr": FR, "ip": 0, "op": T, "w": W, "h": H,
    "nm": "WorldCup Syncing Dots", "ddd": 0, "assets": [], "layers": layers,
    "meta": {"g": "syncing-dots generator", "spec": SPEC},
}

# ----------------------------------------------------------------------------
# 6. Write outputs
# ----------------------------------------------------------------------------
here = os.path.dirname(os.path.abspath(__file__))
json_path = os.path.join(here, "syncing-dots.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(data, f, separators=(",", ":"))

compact = json.dumps(data, separators=(",", ":"))
html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Syncing dots - Lottie preview</title>
<style>
  body{margin:0;background:#0a0e16;color:#e7ecf6;font:14px/1.5 system-ui,Segoe UI,Roboto,sans-serif;
       display:flex;flex-direction:column;gap:28px;align-items:center;padding:40px 20px 80px}
  h1{font-size:16px;font-weight:600;margin:0}
  .panel{background:#0e1320;border:1px solid #1b2233;border-radius:16px;padding:26px 30px;display:flex;
         flex-direction:column;align-items:center;gap:14px}
  .cap{font-size:12px;color:#5b6478;text-transform:uppercase;letter-spacing:1.4px}
  .ctx{display:flex;align-items:center;justify-content:space-between;gap:30px;min-width:320px}
  .ctx .lbl{color:#5b6478;font-size:15px}
  #natural{width:__W__px;height:__H__px}
  #big{width:__BW__px;height:__BH__px}
  .controls{display:flex;gap:10px}
  button{font:inherit;font-size:12px;color:#e7ecf6;background:#161d2c;border:1px solid #1b2233;
         border-radius:8px;padding:7px 12px;cursor:pointer}
</style></head><body>
<h1>WorldCup - syncing dots (Lottie)</h1>

<div class="panel">
  <span class="cap">In context</span>
  <div class="ctx">
    <span class="lbl">Highlights of match</span>
    <div id="natural"></div>
  </div>
</div>

<div class="panel">
  <span class="cap">Zoomed</span>
  <div id="big"></div>
  <div class="controls">
    <button onclick="all.forEach(a=>a.play())">Play</button>
    <button onclick="all.forEach(a=>a.pause())">Pause</button>
  </div>
</div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/bodymovin/5.12.2/lottie.min.js"></script>
<script>
  const animationData = __DATA__;
  const mk = id => lottie.loadAnimation({container:document.getElementById(id),
      renderer:'svg', loop:true, autoplay:true, animationData:JSON.parse(JSON.stringify(animationData))});
  const all = [mk('natural'), mk('big')];
</script>
</body></html>
"""
html = (html.replace("__DATA__", compact)
            .replace("__BW__", str(W * 5)).replace("__BH__", str(H * 5))
            .replace("__W__", str(W)).replace("__H__", str(H)))
for fname in ("lottie-preview.html", "index.html"):   # index.html = served root for previews
    with open(os.path.join(here, fname), "w", encoding="utf-8") as f:
        f.write(html)

print(f"loop: {T} frames @ {FR}fps  ({SPEC['duration']}ms)")
print(f"canvas: {W} x {H}px,  {N} dots,  {len(layers)} layers")
print(f"bytes: {len(compact)}")
print("wrote syncing-dots.json + lottie-preview.html")
