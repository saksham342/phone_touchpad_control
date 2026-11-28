# Remote Touchpad: Settings Edition

Use your phone as a wireless touchpad for your Kali Linux laptop. A single-file Flask app serves a web page; open it on your phone and control the laptop's mouse over your local network. This version has a full on-phone settings panel but no gyro control.

Save the script as `touchpad_basic.py`.

## Features

- Smooth touchpad over **WebSocket** (no per-move HTTP requests)
- Direct mouse injection via **python-xlib (XTEST)**, with no process spawning
- Frame-synced sending with sub-pixel accumulation and light pointer acceleration
- Left and right click buttons (hold for drag and drop)
- Scroll strip plus two-finger scroll on the pad
- Tap to click, two-finger tap for right click, tap-and-drag
- **Settings panel** (gear icon) to customize everything, saved on the phone
- Random **access key** generated on every start

## Requirements

- Kali Linux (or any Linux) running **X11**. Check with `echo $XDG_SESSION_TYPE`, which must print `x11`. Wayland does not work.
- Python 3
- Phone and laptop on the **same Wi-Fi network**

## Installation

```bash
sudo apt install -y python3-xlib python3-flask
pip install flask-sock --break-system-packages
```

`python3-flask-sock` is not in Kali's repos, so it is installed with pip.

Or use a virtual environment:

```bash
sudo apt install -y python3-venv
python3 -m venv --system-site-packages ~/tp-env
~/tp-env/bin/pip install flask flask-sock python-xlib
```

## Run

Run as your normal user (**not** with `sudo`), from a terminal inside the desktop session:

```bash
python3 touchpad_basic.py
# or: ~/tp-env/bin/python touchpad_basic.py
```

The script prints a link like:

```
http://192.168.1.25:5000/?k=AbCdEf
```

Open that exact link on your phone.

## Using it

| Action | How |
|---|---|
| Move cursor | Drag one finger on the pad |
| Left click | Tap the pad, or press **LEFT** |
| Right click | Two-finger tap, or press **RIGHT** |
| Drag and drop | Hold **LEFT** with one thumb and move on the pad with another finger, or tap then immediately touch and move (tap-and-drag) |
| Scroll | Drag the scroll strip, or two fingers on the pad |
| Settings | Tap the gear icon at the top right |

## Settings

Changes apply live and are stored in the phone's browser (`localStorage`), so they survive server restarts.

- **Pointer:** speed, acceleration, max acceleration boost
- **Scrolling:** scroll speed, natural scrolling, two-finger scroll, show or hide the strip, strip side, strip width
- **Tapping:** tap to click, two-finger tap for right click, tap-and-drag, max tap duration
- **Buttons:** show or hide, swap left and right (left-handed mode), button height
- **Feedback and look:** vibrate on click (Android only), accent colour, connection status
- **Reset all to defaults** at the bottom

If you hide both the strip and the buttons, the gear icon stays visible.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Unable to locate package python3-flask-sock` | Install it with pip as shown above |
| Page won't open | Check both devices are on the same network. Allow the port: `sudo ufw allow 5000/tcp` |
| `403 Forbidden` | The `?k=...` key is missing or stale. Use the full link printed at startup. |
| Status stays "disconnected" | Reload the page and confirm the server is still running |
| Cursor doesn't move | Run from a terminal inside the desktop session on X11. Don't use SSH or `sudo`. Try `export DISPLAY=:0`. |
| Scroll direction feels backwards | Toggle **Natural scrolling** in settings |
| Taps not registering | Raise **Max tap duration** in settings |
| Pointer too fast or slow | Adjust **Pointer speed** and **Acceleration** |

For the smoothest feel, use 5 GHz Wi-Fi or a phone hotspot, and disable Wi-Fi power saving: `sudo iw dev wlan0 set power_save off` (replace `wlan0` with your interface).

## Security

- The server listens on all interfaces (`0.0.0.0`), so anyone who knows the URL and key could control your mouse. The key is random per run and is required for both the page and the WebSocket.
- This version uses plain HTTP, so traffic on the network is not encrypted. Don't run it on public or untrusted Wi-Fi.
- Stop it with `Ctrl+C` when you're done.
- Only use it on machines you own.

## How it works

```
Phone browser  --WebSocket-->  Flask + flask-sock  --XTEST-->  X11 server (mouse)
 touch events                   key-checked, TCP_NODELAY
```

The page batches movement once per animation frame. The server turns messages (`m` move, `s` scroll, `d` press, `u` release, `c` click) into X11 input events. Held buttons are released automatically if the connection drops.

## Want gyro control?

Use the Gyro Edition (`README_gyro.md`). It adds tilt-to-move control and serves over HTTPS, which phones require for motion sensors.
