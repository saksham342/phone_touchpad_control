#!/usr/bin/env python3
import os, socket, secrets, logging
from flask import Flask, request, render_template_string
from flask_sock import Sock
from Xlib import X, display as xdisplay
from Xlib.ext import xtest

PORT = 5000
KEY = secrets.token_urlsafe(6)
os.environ.setdefault("DISPLAY", ":0")

app = Flask(__name__)
sock = Sock(app)
logging.getLogger("werkzeug").setLevel(logging.ERROR)

BTN = {"l": 1, "r": 3}


@app.route("/")
def index():
    if request.args.get("k") != KEY:
        return "Forbidden", 403
    return render_template_string(PAGE, key=KEY)


@sock.route("/ws")
def ws_handler(ws):
    if request.args.get("k") != KEY:
        ws.close()
        return
    try:  # disable Nagle for lower latency
        ws.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    except Exception:
        pass

    d = xdisplay.Display()
    held = set()

    def press(b):
        xtest.fake_input(d, X.ButtonPress, b)

    def release(b):
        xtest.fake_input(d, X.ButtonRelease, b)

    try:
        while True:
            msg = ws.receive()
            if msg is None:
                break
            p = msg.split(",")
            c = p[0]
            if c == "m":                      # relative move
                xtest.fake_input(d, X.MotionNotify, 1, x=int(p[1]), y=int(p[2]))
            elif c == "s":                    # scroll: n>0 down, n<0 up
                n = int(p[1])
                b = 5 if n > 0 else 4
                for _ in range(min(abs(n), 30)):
                    press(b); release(b)
            elif c == "d":
                b = BTN[p[1]]; held.add(b); press(b)
            elif c == "u":
                b = BTN[p[1]]; held.discard(b); release(b)
            elif c == "c":                    # click
                b = BTN[p[1]]; press(b); release(b)
            d.flush()
    except Exception:
        pass
    finally:
        try:
            for b in held:
                release(b)
            d.flush()
            d.close()
        except Exception:
            pass


PAGE = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover">
<title>Remote Touchpad</title>
<style>
  :root { --accent: #1f6feb; --accent2: #58a6ff; --btn-h: 22%; --scroll-w: 70px; }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent;
      user-select: none; -webkit-user-select: none; touch-action: none; }
  html, body { margin: 0; height: 100%; background: #0d0f14; overflow: hidden;
               font-family: system-ui, sans-serif; color: #7d8590; overscroll-behavior: none; }
  #app { display: flex; flex-direction: column; height: 100%; padding: 8px 10px 10px; gap: 10px; }

  #header { display: flex; align-items: center; justify-content: space-between; height: 30px; flex: none; }
  #status { font-size: 12px; color: #f85149; }
  #gear { width: 34px; height: 34px; border-radius: 50%; background: #21262d; border: 1px solid #30363d;
          color: #c9d1d9; font-size: 20px; line-height: 32px; text-align: center; }

  #top { display: flex; flex: 1; gap: 10px; min-height: 0; }
  #pad { flex: 1; background: #161b22; border: 2px solid #30363d; border-radius: 16px; }
  #scroll { width: var(--scroll-w); background: #161b22; border: 2px solid #30363d; border-radius: 16px;
            display: flex; align-items: center; justify-content: center; font-size: 12px;
            writing-mode: vertical-rl; letter-spacing: 3px; }
  #btns { display: flex; gap: 10px; height: var(--btn-h); flex: none; }
  .btn { flex: 1; background: #21262d; border: 2px solid #30363d; border-radius: 16px;
         display: flex; align-items: center; justify-content: center; font-size: 16px; color: #c9d1d9; }
  .btn.active, #pad.active, #scroll.active { background: var(--accent); border-color: var(--accent2); }

  /* settings panel */
  #overlay { position: fixed; inset: 0; background: rgba(0,0,0,.6); display: none;
             align-items: flex-end; justify-content: center; z-index: 10; }
  #overlay.open { display: flex; }
  #panel { width: 100%; max-width: 520px; max-height: 85%; background: #161b22; color: #c9d1d9;
           border: 1px solid #30363d; border-radius: 18px 18px 0 0; display: flex; flex-direction: column; }
  #panel, #panel * { touch-action: pan-y; }
  #phead { display: flex; justify-content: space-between; align-items: center; padding: 14px 16px;
           border-bottom: 1px solid #30363d; font-weight: 600; font-size: 16px; }
  #close { background: #21262d; border: 1px solid #30363d; color: #c9d1d9; border-radius: 8px;
           padding: 6px 14px; font-size: 14px; }
  #pbody { overflow-y: auto; padding: 4px 16px 20px; -webkit-overflow-scrolling: touch; }
  .group { margin: 18px 0 4px; font-size: 11px; letter-spacing: 1.5px; text-transform: uppercase; color: #58a6ff; }
  .row { display: flex; flex-direction: column; gap: 6px; padding: 10px 0; border-bottom: 1px solid #21262d; }
  .row.inline { flex-direction: row; align-items: center; justify-content: space-between; }
  .lbl { display: flex; justify-content: space-between; font-size: 14px; }
  .val { color: #8b949e; font-variant-numeric: tabular-nums; }
  input[type=range] { width: 100%; accent-color: var(--accent2); }
  select { background: #21262d; color: #c9d1d9; border: 1px solid #30363d; border-radius: 8px; padding: 6px 8px; font-size: 14px; }
  .sw { position: relative; width: 46px; height: 26px; flex: none; }
  .sw input { opacity: 0; width: 100%; height: 100%; margin: 0; position: absolute; z-index: 2; }
  .sw span { position: absolute; inset: 0; background: #30363d; border-radius: 26px; transition: .15s; }
  .sw span::after { content: ""; position: absolute; left: 3px; top: 3px; width: 20px; height: 20px;
                    background: #c9d1d9; border-radius: 50%; transition: .15s; }
  .sw input:checked + span { background: var(--accent); }
  .sw input:checked + span::after { transform: translateX(20px); }
  #reset { margin-top: 20px; width: 100%; padding: 12px; background: #3d1f1f; color: #ff7b72;
           border: 1px solid #6e3030; border-radius: 10px; font-size: 14px; }
</style>
</head>
<body>
<div id="app">
  <div id="header">
    <div id="status">● connecting</div>
    <div id="gear">&#9881;&#xFE0E;</div>
  </div>
  <div id="top">
    <div id="pad"></div>
    <div id="scroll">SCROLL</div>
  </div>
  <div id="btns">
    <div class="btn" id="lbtn">LEFT</div>
    <div class="btn" id="rbtn">RIGHT</div>
  </div>
</div>

<div id="overlay">
  <div id="panel">
    <div id="phead"><span>Touchpad settings</span><button id="close">Done</button></div>
    <div id="pbody"></div>
  </div>
</div>

<script>
const KEY = "{{ key }}";

// ================= settings =================
const DEFAULTS = {
  speed: 1.4, accel: 0.6, maxBoost: 2.5,
  scrollSpeed: 1.0, natural: true, twoScroll: true,
  tapClick: true, twoTapRight: true, tapDrag: true, tapTime: 250,
  haptic: true,
  showScroll: true, scrollSide: "right", scrollWidth: 70,
  showButtons: true, swapButtons: false, btnHeight: 22,
  accent: "blue", showStatus: true
};
const ACCENTS = {
  blue:   ["#1f6feb", "#58a6ff"], green: ["#238636", "#3fb950"],
  purple: ["#8957e5", "#bc8cff"], red:   ["#da3633", "#ff7b72"],
  orange: ["#d9730d", "#ffa657"]
};
const SCHEMA = [
  {g: "Pointer"},
  {k: "speed", t: "range", l: "Pointer speed", min: 0.3, max: 4, step: 0.05},
  {k: "accel", t: "range", l: "Acceleration", min: 0, max: 2, step: 0.05},
  {k: "maxBoost", t: "range", l: "Max acceleration boost", min: 0, max: 6, step: 0.1},
  {g: "Scrolling"},
  {k: "scrollSpeed", t: "range", l: "Scroll speed", min: 0.3, max: 4, step: 0.05},
  {k: "natural", t: "bool", l: "Natural scrolling (drag up = scroll down)"},
  {k: "twoScroll", t: "bool", l: "Two-finger scroll on pad"},
  {k: "showScroll", t: "bool", l: "Show scroll strip"},
  {k: "scrollSide", t: "select", l: "Scroll strip side", opts: [["right", "Right"], ["left", "Left"]]},
  {k: "scrollWidth", t: "range", l: "Scroll strip width (px)", min: 40, max: 140, step: 2},
  {g: "Tapping"},
  {k: "tapClick", t: "bool", l: "Tap to click"},
  {k: "twoTapRight", t: "bool", l: "Two-finger tap = right click"},
  {k: "tapDrag", t: "bool", l: "Tap-and-drag (tap, then touch and move)"},
  {k: "tapTime", t: "range", l: "Max tap duration (ms)", min: 100, max: 500, step: 10},
  {g: "Buttons"},
  {k: "showButtons", t: "bool", l: "Show click buttons"},
  {k: "swapButtons", t: "bool", l: "Swap left / right buttons"},
  {k: "btnHeight", t: "range", l: "Button height (%)", min: 10, max: 40, step: 1},
  {g: "Feedback & look"},
  {k: "haptic", t: "bool", l: "Vibrate on click (Android)"},
  {k: "accent", t: "select", l: "Accent colour", opts: Object.keys(ACCENTS).map(c => [c, c[0].toUpperCase() + c.slice(1)])},
  {k: "showStatus", t: "bool", l: "Show connection status"}
];

let S = Object.assign({}, DEFAULTS);
try { Object.assign(S, JSON.parse(localStorage.getItem("tp_settings_v1") || "{}")); } catch (e) {}
function saveSettings() { try { localStorage.setItem("tp_settings_v1", JSON.stringify(S)); } catch (e) {} }

function applySettings() {
  const r = document.documentElement.style;
  const a = ACCENTS[S.accent] || ACCENTS.blue;
  r.setProperty("--accent", a[0]); r.setProperty("--accent2", a[1]);
  r.setProperty("--btn-h", S.btnHeight + "%");
  r.setProperty("--scroll-w", S.scrollWidth + "px");
  const sc = document.getElementById("scroll");
  sc.style.display = S.showScroll ? "flex" : "none";
  sc.style.order = S.scrollSide === "left" ? "-1" : "0";
  const b = document.getElementById("btns");
  b.style.display = S.showButtons ? "flex" : "none";
  b.style.flexDirection = S.swapButtons ? "row-reverse" : "row";
  statusEl.style.visibility = S.showStatus ? "visible" : "hidden";
}

function buzz(ms) { if (S.haptic && navigator.vibrate) { try { navigator.vibrate(ms || 8); } catch (e) {} } }

// ---- build settings UI ----
const pbody = document.getElementById("pbody");
function fmt(v) { return Number.isInteger(v) ? String(v) : (+v).toFixed(2).replace(/0$/, ""); }
SCHEMA.forEach(it => {
  if (it.g) { const g = document.createElement("div"); g.className = "group"; g.textContent = it.g; pbody.appendChild(g); return; }
  const row = document.createElement("div");
  row.className = "row" + (it.t === "range" ? "" : " inline");
  if (it.t === "range") {
    row.innerHTML = '<div class="lbl"><span>' + it.l + '</span><span class="val"></span></div>' +
                    '<input type="range" min="' + it.min + '" max="' + it.max + '" step="' + it.step + '">';
    const inp = row.querySelector("input"), val = row.querySelector(".val");
    inp.value = S[it.k]; val.textContent = fmt(S[it.k]);
    inp.addEventListener("input", () => { S[it.k] = parseFloat(inp.value); val.textContent = fmt(S[it.k]); applySettings(); saveSettings(); });
  } else if (it.t === "bool") {
    row.innerHTML = '<span class="lbl">' + it.l + '</span><label class="sw"><input type="checkbox"><span></span></label>';
    const inp = row.querySelector("input");
    inp.checked = !!S[it.k];
    inp.addEventListener("change", () => { S[it.k] = inp.checked; applySettings(); saveSettings(); });
  } else if (it.t === "select") {
    row.innerHTML = '<span class="lbl">' + it.l + '</span><select>' +
      it.opts.map(o => '<option value="' + o[0] + '">' + o[1] + '</option>').join("") + '</select>';
    const sel = row.querySelector("select");
    sel.value = S[it.k];
    sel.addEventListener("change", () => { S[it.k] = sel.value; applySettings(); saveSettings(); });
  }
  pbody.appendChild(row);
});
const resetBtn = document.createElement("button");
resetBtn.id = "reset"; resetBtn.textContent = "Reset all to defaults";
resetBtn.addEventListener("click", () => {
  S = Object.assign({}, DEFAULTS); saveSettings(); applySettings();
  pbody.innerHTML = ""; location.reload();
});
pbody.appendChild(resetBtn);

const overlay = document.getElementById("overlay");
document.getElementById("gear").addEventListener("click", () => overlay.classList.add("open"));
document.getElementById("close").addEventListener("click", () => overlay.classList.remove("open"));
overlay.addEventListener("click", e => { if (e.target === overlay) overlay.classList.remove("open"); });

// ================= websocket =================
const statusEl = document.getElementById("status");
let ws = null, queue = [];
function connect() {
  const proto = location.protocol === "https:" ? "wss://" : "ws://";
  ws = new WebSocket(proto + location.host + "/ws?k=" + KEY);
  ws.onopen = () => { statusEl.style.color = "#3fb950"; statusEl.textContent = "● connected"; queue.forEach(m => ws.send(m)); queue = []; };
  ws.onclose = () => { statusEl.style.color = "#f85149"; statusEl.textContent = "● disconnected"; setTimeout(connect, 500); };
  ws.onerror = () => ws.close();
}
function send(m) {
  if (ws && ws.readyState === 1) ws.send(m);
  else if (m[0] === "u" || m[0] === "c") queue.push(m);   // don't lose releases/clicks
}
applySettings();
connect();

// ================= touchpad =================
const pad = document.getElementById("pad");
let lastX = 0, lastY = 0, lastT = 0;
let accX = 0, accY = 0, scAcc = 0;
let startT = 0, travel = 0, maxTouches = 0, active = false;
let lastTapEnd = 0, dragging = false;

function centroid(ts) {
  let x = 0, y = 0;
  for (const t of ts) { x += t.clientX; y += t.clientY; }
  return [x / ts.length, y / ts.length];
}

pad.addEventListener("touchstart", e => {
  e.preventDefault();
  pad.classList.add("active");
  if (!active) {
    startT = e.timeStamp; travel = 0; maxTouches = 0; active = true;
    if (S.tapDrag && e.touches.length === 1 && e.timeStamp - lastTapEnd < 300) {
      dragging = true; send("d,l");
    }
  }
  maxTouches = Math.max(maxTouches, e.touches.length);
  [lastX, lastY] = centroid(e.touches);
  lastT = e.timeStamp;
}, {passive: false});

pad.addEventListener("touchmove", e => {
  e.preventDefault();
  const [cx, cy] = centroid(e.touches);
  const dx = cx - lastX, dy = cy - lastY;
  const dt = Math.max(e.timeStamp - lastT, 1);
  lastX = cx; lastY = cy; lastT = e.timeStamp;
  travel += Math.abs(dx) + Math.abs(dy);

  if (e.touches.length >= 2 && S.twoScroll) {        // two-finger scroll
    scAcc += dy * (S.natural ? -1 : 1);
  } else {                                           // pointer move
    const speed = Math.hypot(dx, dy) / dt;           // px per ms
    const gain = S.speed * (1 + Math.min(speed * S.accel, S.maxBoost));
    accX += dx * gain; accY += dy * gain;
  }
}, {passive: false});

function endPad(e) {
  e.preventDefault();
  if (e.touches.length > 0) {                        // a finger lifted, others remain
    [lastX, lastY] = centroid(e.touches);
    lastT = e.timeStamp;
    return;
  }
  pad.classList.remove("active");
  if (dragging) {
    send("u,l"); dragging = false; lastTapEnd = 0;
  } else if (active && e.timeStamp - startT < S.tapTime && travel < 10) {
    if (maxTouches >= 2) {
      if (S.twoTapRight) { send("c,r"); buzz(); }
    } else if (S.tapClick) {
      send("c,l"); buzz(); lastTapEnd = e.timeStamp;
    }
  }
  active = false;
}
pad.addEventListener("touchend", endPad, {passive: false});
pad.addEventListener("touchcancel", endPad, {passive: false});

// ================= scroll strip =================
const sc = document.getElementById("scroll");
let scLastY = 0;
sc.addEventListener("touchstart", e => {
  e.preventDefault(); sc.classList.add("active");
  scLastY = e.touches[0].clientY;
}, {passive: false});
sc.addEventListener("touchmove", e => {
  e.preventDefault();
  const y = e.touches[0].clientY;
  scAcc += (y - scLastY) * (S.natural ? -1 : 1);
  scLastY = y;
}, {passive: false});
const scEnd = e => { e.preventDefault(); sc.classList.remove("active"); };
sc.addEventListener("touchend", scEnd, {passive: false});
sc.addEventListener("touchcancel", scEnd, {passive: false});

// ================= frame-synced sender =================
function frame() {
  const ix = Math.trunc(accX), iy = Math.trunc(accY);
  if (ix || iy) { accX -= ix; accY -= iy; send("m," + ix + "," + iy); }
  const step = 10 / S.scrollSpeed;
  const n = Math.trunc(scAcc / step);
  if (n) { scAcc -= n * step; send("s," + n); }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

// ================= buttons (hold = drag) =================
function bindBtn(id, b) {
  const el = document.getElementById(id);
  el.addEventListener("pointerdown", e => {
    e.preventDefault(); el.setPointerCapture(e.pointerId);
    el.classList.add("active"); send("d," + b); buzz();
  });
  const up = () => { if (el.classList.contains("active")) { el.classList.remove("active"); send("u," + b); } };
  el.addEventListener("pointerup", up);
  el.addEventListener("pointercancel", up);
}
bindBtn("lbtn", "l");
bindBtn("rbtn", "r");
document.addEventListener("contextmenu", e => e.preventDefault());
</script>
</body>
</html>
"""


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    try:  # fail early with a clear message if X isn't reachable
        xdisplay.Display().close()
    except Exception as e:
        raise SystemExit(f"Cannot open X display ({e}). Run from the desktop session on X11, not Wayland/SSH.")
    print("\n  Open this on your phone (same Wi-Fi):")
    print(f"  http://{lan_ip()}:{PORT}/?k={KEY}\n")
    app.run(host="0.0.0.0", port=PORT, threaded=True)
