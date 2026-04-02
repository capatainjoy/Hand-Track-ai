# Hand Gesture CV Controller

Control your cursor with hand gestures using your webcam — no Python, no installs, runs 100% in the browser.

---

## Gestures

| Gesture | Action |
|---|---|
| ☝️ Index finger up | Move cursor |
| ✊ Closed fist | Drag files |
| ✌️ Index + Middle fingers (V sign) | Double-click / Open file |
| 🖐️ Open hand | Idle / Release |

---

## Requirements

- Modern browser (Chrome or Edge recommended)
- Webcam
- Internet connection (to load MediaPipe from CDN)

No Python. No Node.js. No installs.

---

## CDN Libraries Used

```
https://cdn.jsdelivr.net/npm/@mediapipe/hands@0.4.1646424915/hands.js
https://cdn.jsdelivr.net/npm/@mediapipe/camera_utils@0.3.1640029074/camera_utils.js
https://cdn.jsdelivr.net/npm/@mediapipe/drawing_utils@0.3.1620248257/drawing_utils.js
```

---

## Full Source Code

Create a single file called `index.html` and paste this code:

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Hand Gesture CV Controller</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: system-ui, sans-serif;
      background: #0f0f0f;
      color: #e0e0e0;
      padding: 16px;
      min-height: 100vh;
    }
    h1 { font-size: 18px; font-weight: 500; margin-bottom: 12px; color: #fff; }

    #status-bar {
      display: flex; align-items: center; gap: 10px;
      padding: 10px 14px;
      background: #1a1a1a;
      border-radius: 10px;
      margin-bottom: 12px;
      border: 1px solid #333;
    }
    #status-dot { width: 10px; height: 10px; border-radius: 50%; background: #555; flex-shrink: 0; }
    #status-text { font-size: 13px; color: #aaa; }
    #gesture-badge {
      margin-left: auto;
      font-size: 12px; padding: 3px 10px;
      border-radius: 20px;
      background: #222; border: 1px solid #444; color: #aaa;
    }

    .controls { display: flex; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; align-items: center; }
    button {
      padding: 7px 16px; font-size: 13px; cursor: pointer;
      background: transparent; color: #e0e0e0;
      border: 1px solid #555; border-radius: 8px;
    }
    button:hover { background: #222; }

    .legend { display: flex; gap: 6px; margin-left: auto; flex-wrap: wrap; }
    .badge {
      font-size: 12px; padding: 3px 10px; border-radius: 20px;
      border: 1px solid;
    }
    .badge-blue  { background: #0d2a45; color: #5bb3f5; border-color: #1a4a70; }
    .badge-green { background: #0d2a1a; color: #7ecb6e; border-color: #1a4a2a; }
    .badge-amber { background: #2a1a00; color: #f0a020; border-color: #4a3000; }

    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }

    /* Camera panel */
    .cam-panel {
      position: relative; border-radius: 10px; overflow: hidden;
      border: 1px solid #333; background: #000; aspect-ratio: 4/3;
    }
    #video {
      width: 100%; height: 100%; object-fit: cover;
      transform: scaleX(-1); display: none;
    }
    #cam-canvas {
      position: absolute; top: 0; left: 0;
      width: 100%; height: 100%; transform: scaleX(-1);
    }
    #cam-placeholder {
      position: absolute; inset: 0;
      display: flex; align-items: center; justify-content: center;
      flex-direction: column; gap: 8px;
    }
    #cam-placeholder span { font-size: 40px; }
    #cam-placeholder p { color: #555; font-size: 13px; }

    /* Desktop panel */
    #desktop {
      position: relative; border-radius: 10px; overflow: hidden;
      border: 1px solid #333; aspect-ratio: 4/3;
      background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
      cursor: none;
    }
    #taskbar {
      position: absolute; top: 0; left: 0; right: 0;
      height: 22px; background: rgba(0,0,0,0.5);
      display: flex; align-items: center; padding: 0 8px;
      z-index: 10;
    }
    #taskbar span { font-size: 10px; color: rgba(255,255,255,0.5); }

    .desktop-icon {
      position: absolute; text-align: center;
      cursor: pointer; user-select: none; z-index: 5;
      transition: transform 0.15s;
    }
    .desktop-icon .icon-emoji { font-size: 28px; display: block; }
    .desktop-icon .icon-label {
      font-size: 10px; color: #fff; margin-top: 2px;
      text-shadow: 0 1px 3px #000;
    }

    #cursor {
      position: absolute;
      width: 20px; height: 20px; border-radius: 50%;
      background: rgba(255,255,255,0.9); border: 2px solid #fff;
      pointer-events: none; z-index: 20;
      transform: translate(-50%, -50%);
      display: none;
      transition: background 0.1s, transform 0.15s;
      left: 50%; top: 50%;
    }
    #open-notification {
      position: absolute; bottom: 12px; left: 50%; transform: translateX(-50%);
      background: rgba(0,0,0,0.8); color: #fff;
      font-size: 11px; padding: 6px 14px; border-radius: 20px;
      display: none; z-index: 30; white-space: nowrap;
    }

    /* Stats */
    .stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 10px; }
    .stat-card {
      background: #1a1a1a; border-radius: 8px; padding: 10px 12px;
      border: 1px solid #333;
    }
    .stat-label { font-size: 11px; color: #777; margin-bottom: 4px; }
    .stat-value { font-size: 15px; font-weight: 500; color: #e0e0e0; }
  </style>
</head>
<body>

<h1>Hand Gesture CV Controller</h1>

<div id="status-bar">
  <div id="status-dot"></div>
  <span id="status-text">Click "Start Camera" to begin</span>
  <span id="gesture-badge">No gesture</span>
</div>

<div class="controls">
  <button id="btn-start" onclick="startCamera()">Start Camera</button>
  <button id="btn-stop" onclick="stopCamera()" style="display:none;">Stop</button>
  <div class="legend">
    <span class="badge badge-blue">☝ Index = Move</span>
    <span class="badge badge-green">✊ Fist = Drag</span>
    <span class="badge badge-amber">✌ 2 Fingers = Open</span>
  </div>
</div>

<div class="grid">

  <!-- Camera feed -->
  <div class="cam-panel">
    <video id="video" autoplay playsinline muted></video>
    <canvas id="cam-canvas"></canvas>
    <div id="cam-placeholder">
      <span>📷</span>
      <p>Camera feed appears here</p>
    </div>
  </div>

  <!-- Virtual Desktop -->
  <div id="desktop">
    <div id="taskbar"><span>Virtual Desktop</span></div>

    <div class="desktop-icon" id="file-Documents" data-label="Documents" style="left:14%;top:20%;">
      <span class="icon-emoji">📁</span>
      <div class="icon-label">Documents</div>
    </div>
    <div class="desktop-icon" id="file-Photos" data-label="Photos" style="left:38%;top:20%;">
      <span class="icon-emoji">🖼️</span>
      <div class="icon-label">Photos</div>
    </div>
    <div class="desktop-icon" id="file-Music" data-label="Music" style="left:62%;top:20%;">
      <span class="icon-emoji">🎵</span>
      <div class="icon-label">Music</div>
    </div>
    <div class="desktop-icon" id="file-Videos" data-label="Videos" style="left:14%;top:52%;">
      <span class="icon-emoji">🎬</span>
      <div class="icon-label">Videos</div>
    </div>
    <div class="desktop-icon" id="file-Code" data-label="Code" style="left:38%;top:52%;">
      <span class="icon-emoji">💻</span>
      <div class="icon-label">Code</div>
    </div>
    <div class="desktop-icon" id="file-Downloads" data-label="Downloads" style="left:62%;top:52%;">
      <span class="icon-emoji">⬇️</span>
      <div class="icon-label">Downloads</div>
    </div>

    <div id="cursor"></div>
    <div id="open-notification"></div>
  </div>

</div>

<div class="stats">
  <div class="stat-card">
    <div class="stat-label">Gesture detected</div>
    <div class="stat-value" id="stat-gesture">—</div>
  </div>
  <div class="stat-card">
    <div class="stat-label">Cursor position</div>
    <div class="stat-value" id="stat-pos">—</div>
  </div>
  <div class="stat-card">
    <div class="stat-label">Last opened</div>
    <div class="stat-value" id="stat-open">—</div>
  </div>
</div>

<!-- MediaPipe Scripts -->
<script src="https://cdn.jsdelivr.net/npm/@mediapipe/hands@0.4.1646424915/hands.js"></script>
<script src="https://cdn.jsdelivr.net/npm/@mediapipe/camera_utils@0.3.1640029074/camera_utils.js"></script>
<script src="https://cdn.jsdelivr.net/npm/@mediapipe/drawing_utils@0.3.1620248257/drawing_utils.js"></script>

<script>
  // ── State ──────────────────────────────────────────────────────────────────
  let mpHands, mpCamera;
  const videoEl    = document.getElementById('video');
  const camCanvas  = document.getElementById('cam-canvas');
  const camCtx     = camCanvas.getContext('2d');
  const cursorEl   = document.getElementById('cursor');
  const desktop    = document.getElementById('desktop');

  let isDragging   = false;
  let dragTarget   = null;
  let dragOffX     = 0,  dragOffY = 0;
  let lastGesture  = '';
  let smoothX      = 0.5, smoothY = 0.5;
  const SMOOTH     = 0.25;   // 0 = instant, 1 = no movement

  // ── UI helpers ─────────────────────────────────────────────────────────────
  function setStatus(text, color) {
    document.getElementById('status-dot').style.background = color || '#555';
    document.getElementById('status-text').textContent = text;
  }

  function setGestureBadge(label, bgColor) {
    const b = document.getElementById('gesture-badge');
    b.textContent = label;
    b.style.background = bgColor || '#222';
    b.style.color      = bgColor ? '#fff' : '#aaa';
    document.getElementById('stat-gesture').textContent = label;
  }

  // ── Camera ─────────────────────────────────────────────────────────────────
  function startCamera() {
    document.getElementById('btn-start').style.display = 'none';
    document.getElementById('btn-stop').style.display  = '';
    setStatus('Loading MediaPipe...', '#EF9F27');

    mpHands = new Hands({
      locateFile: f =>
        `https://cdn.jsdelivr.net/npm/@mediapipe/hands@0.4.1646424915/${f}`
    });
    mpHands.setOptions({
      maxNumHands: 1,
      modelComplexity: 1,
      minDetectionConfidence: 0.7,
      minTrackingConfidence:  0.5
    });
    mpHands.onResults(onResults);

    mpCamera = new Camera(videoEl, {
      onFrame: async () => { await mpHands.send({ image: videoEl }); },
      width: 320, height: 240
    });
    mpCamera.start()
      .then(() => {
        videoEl.style.display = 'block';
        document.getElementById('cam-placeholder').style.display = 'none';
        setStatus('Camera active — show your hand!', '#639922');
      })
      .catch(e => {
        setStatus('Camera error: ' + e.message, '#E24B4A');
        document.getElementById('btn-start').style.display = '';
        document.getElementById('btn-stop').style.display  = 'none';
      });
  }

  function stopCamera() {
    if (mpCamera) mpCamera.stop();
    videoEl.style.display = 'none';
    document.getElementById('cam-placeholder').style.display = 'flex';
    document.getElementById('btn-start').style.display = '';
    document.getElementById('btn-stop').style.display  = 'none';
    cursorEl.style.display = 'none';
    setStatus('Camera stopped', '#555');
    setGestureBadge('No gesture');
  }

  // ── MediaPipe result handler ───────────────────────────────────────────────
  function onResults(results) {
    camCanvas.width  = videoEl.videoWidth  || 320;
    camCanvas.height = videoEl.videoHeight || 240;
    camCtx.clearRect(0, 0, camCanvas.width, camCanvas.height);

    if (!results.multiHandLandmarks?.length) {
      cursorEl.style.display = 'none';
      setGestureBadge('No hand', '#555');
      lastGesture = '';
      return;
    }

    const lm = results.multiHandLandmarks[0];
    drawHandSkeleton(lm);
    const gesture = detectGesture(lm);
    updateDesktop(lm, gesture);
  }

  // ── Draw hand skeleton on camera canvas ───────────────────────────────────
  function drawHandSkeleton(lm) {
    const w = camCanvas.width, h = camCanvas.height;
    const connections = [
      [0,1],[1,2],[2,3],[3,4],
      [0,5],[5,6],[6,7],[7,8],
      [5,9],[9,10],[10,11],[11,12],
      [9,13],[13,14],[14,15],[15,16],
      [13,17],[17,18],[18,19],[19,20],
      [0,17]
    ];
    camCtx.strokeStyle = 'rgba(100,200,255,0.8)';
    camCtx.lineWidth   = 2;
    connections.forEach(([a, b]) => {
      camCtx.beginPath();
      camCtx.moveTo(lm[a].x * w, lm[a].y * h);
      camCtx.lineTo(lm[b].x * w, lm[b].y * h);
      camCtx.stroke();
    });
    lm.forEach((p, i) => {
      camCtx.beginPath();
      camCtx.arc(p.x * w, p.y * h, i === 8 ? 6 : 3, 0, Math.PI * 2);
      camCtx.fillStyle = i === 8 ? '#FFD700' : 'rgba(100,200,255,0.9)';
      camCtx.fill();
    });
  }

  // ── Gesture detection ─────────────────────────────────────────────────────
  //
  //  Landmark indices (MediaPipe 21-point hand model):
  //   0 = wrist
  //   4 = thumb tip,   3 = thumb IP,   2 = thumb MCP
  //   8 = index tip,   7 = index DIP,  6 = index PIP,  5 = index MCP
  //  12 = middle tip, 11 = middle DIP, 10 = middle PIP, 9 = middle MCP
  //  16 = ring tip,   15 = ring DIP,   14 = ring PIP,  13 = ring MCP
  //  20 = pinky tip,  19 = pinky DIP,  18 = pinky PIP, 17 = pinky MCP
  //
  function detectGesture(lm) {
    function isExtended(tip, dip, pip) {
      // Finger is extended if tip is above (lower y) than DIP, which is above PIP
      return lm[tip].y < lm[dip].y && lm[dip].y < lm[pip].y;
    }

    const thumbOut  = lm[4].x < lm[3].x;               // thumb splayed
    const indexOut  = isExtended(8,  7,  6);
    const middleOut = isExtended(12, 11, 10);
    const ringOut   = isExtended(16, 15, 14);
    const pinkyOut  = isExtended(20, 19, 18);

    const extCount = [indexOut, middleOut, ringOut, pinkyOut].filter(Boolean).length;

    if (extCount === 0 && !thumbOut)          return 'fist';
    if (indexOut && middleOut && !ringOut && !pinkyOut) return 'two_fingers';
    if (indexOut && !middleOut && !ringOut && !pinkyOut) return 'point';
    if (extCount >= 4)                        return 'open';
    return 'other';
  }

  // ── Desktop interaction ───────────────────────────────────────────────────
  function updateDesktop(lm, gesture) {
    // Smooth index fingertip position
    smoothX += (lm[8].x - smoothX) * SMOOTH;
    smoothY += (lm[8].y - smoothY) * SMOOTH;

    const dRect = desktop.getBoundingClientRect();
    // Mirror X (webcam is mirrored) and map to desktop dimensions
    const dx = (1 - smoothX) * dRect.width;
    const dy =      smoothY  * dRect.height;

    cursorEl.style.display = 'block';
    cursorEl.style.left    = dx + 'px';
    cursorEl.style.top     = dy + 'px';
    document.getElementById('stat-pos').textContent =
      `${Math.round(dx)}, ${Math.round(dy)}`;

    if (gesture === 'point') {
      // ── MOVE cursor ────────────────────────────────────────────────────────
      setGestureBadge('☝ Moving', '#185FA5');
      cursorEl.style.background = 'rgba(255,255,255,0.9)';
      cursorEl.style.transform  = 'translate(-50%,-50%) scale(1)';
      if (isDragging) endDrag();

    } else if (gesture === 'fist') {
      // ── DRAG ───────────────────────────────────────────────────────────────
      setGestureBadge('✊ Dragging', '#854F0B');
      cursorEl.style.background = '#EF9F27';
      cursorEl.style.transform  = 'translate(-50%,-50%) scale(1.3)';
      if (!isDragging) startDrag(dx, dy);
      else             doDrag(dx, dy);

    } else if (gesture === 'two_fingers') {
      // ── OPEN / DOUBLE-CLICK ────────────────────────────────────────────────
      setGestureBadge('✌ Open!', '#3B6D11');
      cursorEl.style.background = '#97C459';
      cursorEl.style.transform  = 'translate(-50%,-50%) scale(1.2)';
      if (isDragging) endDrag();
      if (lastGesture !== 'two_fingers') triggerOpen(dx, dy);  // edge trigger

    } else if (gesture === 'open') {
      setGestureBadge('🖐 Open hand', '#533AB7');
      cursorEl.style.background = 'rgba(180,160,255,0.9)';
      if (isDragging) endDrag();

    } else {
      setGestureBadge('— Other', '#555');
      cursorEl.style.background = 'rgba(255,255,255,0.5)';
      if (isDragging) endDrag();
    }

    lastGesture = gesture;
  }

  // ── Icon hit detection ────────────────────────────────────────────────────
  function getIconAt(x, y, threshold = 50) {
    let best = null, bestDist = threshold;
    document.querySelectorAll('.desktop-icon').forEach(icon => {
      const r     = icon.getBoundingClientRect();
      const dRect = desktop.getBoundingClientRect();
      const cx    = r.left - dRect.left + r.width  / 2;
      const cy    = r.top  - dRect.top  + r.height / 2;
      const d     = Math.hypot(x - cx, y - cy);
      if (d < bestDist) { best = icon; bestDist = d; }
    });
    return best;
  }

  // ── Drag ──────────────────────────────────────────────────────────────────
  function startDrag(x, y) {
    const icon = getIconAt(x, y);
    if (!icon) return;
    isDragging = true;
    dragTarget = icon;
    const r     = icon.getBoundingClientRect();
    const dRect = desktop.getBoundingClientRect();
    dragOffX = x - (r.left - dRect.left + r.width  / 2);
    dragOffY = y - (r.top  - dRect.top  + r.height / 2);
    icon.style.zIndex    = '15';
    icon.style.opacity   = '0.8';
    icon.style.transform = 'scale(1.1)';
  }

  function doDrag(x, y) {
    if (!dragTarget) return;
    const dRect = desktop.getBoundingClientRect();
    const nx = ((x - dragOffX) / dRect.width  * 100);
    const ny = ((y - dragOffY) / dRect.height * 100);
    dragTarget.style.left = Math.max(5,  Math.min(85, nx)) + '%';
    dragTarget.style.top  = Math.max(10, Math.min(85, ny)) + '%';
  }

  function endDrag() {
    if (dragTarget) {
      dragTarget.style.zIndex    = '5';
      dragTarget.style.opacity   = '1';
      dragTarget.style.transform = '';
      dragTarget = null;
    }
    isDragging = false;
  }

  // ── Open / double-click ───────────────────────────────────────────────────
  function triggerOpen(x, y) {
    const icon = getIconAt(x, y);
    if (!icon) return;
    const label  = icon.dataset.label;
    const notif  = document.getElementById('open-notification');
    notif.textContent   = `Opening ${label}...`;
    notif.style.display = 'block';
    icon.style.transform = 'scale(1.3)';
    document.getElementById('stat-open').textContent = label;
    setTimeout(() => {
      icon.style.transform = '';
      notif.style.display  = 'none';
    }, 1500);
  }
</script>

</body>
</html>
```

---

## How to Run in Antigravity

1. Create a new file named `index.html`
2. Paste the full code above
3. Click **Run** (or open a live preview)
4. Allow camera permission when the browser asks
5. Click **Start Camera** and show your hand!

---

## Gesture Logic Explained

### Landmark Map (MediaPipe 21 points)

```
Wrist = 0
Thumb:  2(MCP) → 3(IP)  → 4(TIP)
Index:  5(MCP) → 6(PIP) → 7(DIP) → 8(TIP)  ← tracked for cursor
Middle: 9(MCP) → 10(PIP)→ 11(DIP)→ 12(TIP)
Ring:  13(MCP) → 14(PIP)→ 15(DIP)→ 16(TIP)
Pinky: 17(MCP) → 18(PIP)→ 19(DIP)→ 20(TIP)
```

### Finger "extended" check

A finger is extended when its tip Y < DIP Y < PIP Y (higher up on screen = lower Y value):

```js
function isExtended(tip, dip, pip) {
  return lm[tip].y < lm[dip].y && lm[dip].y < lm[pip].y;
}
```

### Gesture rules

```
fist       → 0 fingers extended, thumb in
point      → only index extended
two_fingers→ index + middle extended, ring + pinky curled
open       → 4+ fingers extended
```

---

## Customization

### Add more desktop icons

```html
<div class="desktop-icon" id="file-Settings" data-label="Settings" style="left:85%;top:20%;">
  <span class="icon-emoji">⚙️</span>
  <div class="icon-label">Settings</div>
</div>
```

### Change cursor smoothing

In the JS, change `SMOOTH` (line near the top of the script):

```js
const SMOOTH = 0.25;
// 0.1 = very smooth (slow to respond)
// 0.5 = faster, less smooth
// 1.0 = instant (no smoothing)
```

### Hook "open file" to a real action

Replace the `triggerOpen` function body:

```js
function triggerOpen(x, y) {
  const icon = getIconAt(x, y);
  if (!icon) return;
  const label = icon.dataset.label;
  // Your custom logic here:
  window.open(`https://yourapp.com/open/${label}`, '_blank');
}
```

---

## Tips for Best Results

- Use **Chrome** or **Edge** for best MediaPipe performance
- Ensure **good lighting** on your hand
- Keep hand **30–60 cm** from camera
- Move **slowly** at first
- The yellow dot on the camera feed = your tracked fingertip
- The blue skeleton lines show all 21 hand landmarks

---

## How It Works

```
Webcam → MediaPipe Hands (WASM) → 21 3D landmarks
    → Gesture classifier (JS)
        → "point"       → move cursor
        → "fist"        → drag icon
        → "two_fingers" → open file
    → Virtual desktop update (DOM)
```

Everything runs locally in your browser. No data leaves your device.
