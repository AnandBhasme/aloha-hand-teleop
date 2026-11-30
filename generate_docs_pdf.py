"""Generates a publication-grade PDF technical document explaining the
One-Hand Dual-Camera ALOHA 2 Teleoperation System.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS_DIR = ROOT / "docs"
HTML_PATH = DOCS_DIR / "hand_teleop_manual.html"
PDF_PATH = ROOT.parent / "Hand_Teleop_System_Documentation.pdf"

HTML_CONTENT = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>One-Hand Dual-Camera Teleoperation for Simulated ALOHA 2 Arm</title>
<style>
  @page {
    size: A4;
    margin: 18mm 16mm 18mm 16mm;
    @top-right {
      content: "Technical Reference & Systems Manual";
      font-family: 'DejaVu Sans', sans-serif;
      font-size: 7.5pt;
      color: #94a3b8;
    }
    @bottom-right {
      content: "Page " counter(page) " of " counter(pages);
      font-family: 'DejaVu Sans', sans-serif;
      font-size: 8pt;
      color: #64748b;
    }
    @bottom-left {
      content: "ALOHA 2 Teleoperation & Demonstration System";
      font-family: 'DejaVu Sans', sans-serif;
      font-size: 8pt;
      color: #64748b;
    }
  }

  @page:first {
    @top-right { content: none; }
    @bottom-left { content: none; }
    @bottom-right { content: none; }
  }

  body {
    font-family: 'DejaVu Sans', Arial, sans-serif;
    color: #1e293b;
    font-size: 9.1pt;
    line-height: 1.52;
    margin: 0;
    padding: 0;
  }

  h1, h2, h3, h4 {
    color: #0f172a;
    font-weight: 700;
  }

  h1 {
    font-size: 21pt;
    line-height: 1.2;
    margin-bottom: 5px;
  }

  .subtitle {
    font-size: 10.5pt;
    color: #475569;
    margin-bottom: 16px;
    font-weight: 400;
    line-height: 1.4;
  }

  .meta-box {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 10px 14px;
    font-size: 8.5pt;
    margin-bottom: 18px;
    display: table;
    width: 100%;
    box-sizing: border-box;
  }
  .meta-col {
    display: table-cell;
    width: 33.3%;
    vertical-align: top;
  }
  .meta-label {
    font-weight: bold;
    color: #0369a1;
    text-transform: uppercase;
    font-size: 7.5pt;
    letter-spacing: 0.5px;
    margin-bottom: 2px;
  }

  h2 {
    font-size: 12.5pt;
    border-bottom: 1.5px solid #0284c7;
    padding-bottom: 3px;
    margin-top: 18px;
    margin-bottom: 8px;
    page-break-after: avoid;
  }

  h3 {
    font-size: 10.2pt;
    color: #0369a1;
    margin-top: 12px;
    margin-bottom: 5px;
    page-break-after: avoid;
  }

  p {
    margin-top: 0;
    margin-bottom: 7px;
    text-align: justify;
  }

  table:not(.matrix) {
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 10px 0;
    font-size: 8.4pt;
    page-break-inside: avoid;
  }
  th, td {
    padding: 4.5px 7px;
    border: 1px solid #cbd5e1;
    text-align: left;
  }
  th {
    background: #1e293b;
    color: #ffffff;
    font-weight: 600;
  }
  tr:nth-child(even) td {
    background: #f8fafc;
  }

  .math-block {
    background: #f8fafc;
    border-left: 3.5px solid #0284c7;
    border-top: 1px solid #e2e8f0;
    border-right: 1px solid #e2e8f0;
    border-bottom: 1px solid #e2e8f0;
    padding: 7px 11px;
    margin: 7px 0;
    font-family: 'DejaVu Serif', Georgia, serif;
    font-size: 9pt;
    color: #0f172a;
    page-break-inside: avoid;
    line-height: 1.45;
  }
  .math-title {
    font-family: 'DejaVu Sans', sans-serif;
    font-weight: bold;
    font-size: 7.8pt;
    color: #0284c7;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 3px;
  }

  .frac {
    display: inline-block;
    vertical-align: middle;
    text-align: center;
    margin: 0 2px;
  }
  .frac .num {
    display: block;
    border-bottom: 1px solid #1e293b;
    padding: 0 2px;
  }
  .frac .den {
    display: block;
    padding: 0 2px;
  }

  .matrix { width: auto !important;
    display: inline-table;
    vertical-align: middle;
    border-left: 2px solid #1e293b;
    border-right: 2px solid #1e293b;
    border-collapse: collapse;
    margin: 0 3px;
  }
  .matrix td {
    padding: 1.5px 4px;
    text-align: center;
    border: none;
    font-size: 8.2pt;
    background: transparent !important;
  }

  code {
    font-family: 'DejaVu Sans Mono', monospace;
    font-size: 8pt;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    color: #0f172a;
  }

  pre {
    background: #0f172a;
    color: #f8fafc;
    padding: 7px 10px;
    border-radius: 5px;
    font-family: 'DejaVu Sans Mono', monospace;
    font-size: 7.8pt;
    line-height: 1.38;
    overflow-x: hidden;
    white-space: pre-wrap;
    margin: 6px 0 10px 0;
    page-break-inside: avoid;
  }

  .callout {
    border-radius: 5px;
    padding: 7px 11px;
    margin: 8px 0;
    font-size: 8.4pt;
    page-break-inside: avoid;
  }
  .callout-note {
    background: #f0f9ff;
    border-left: 3.5px solid #0284c7;
    color: #0369a1;
  }
  .callout-tip {
    background: #f0fdf4;
    border-left: 3.5px solid #16a34a;
    color: #15803d;
  }
  .callout-title {
    font-weight: bold;
    margin-bottom: 2px;
  }

  .kbd {
    display: inline-block;
    padding: 1px 4px;
    font-size: 7.2pt;
    font-family: 'DejaVu Sans Mono', monospace;
    background: #e2e8f0;
    border: 1px solid #cbd5e1;
    border-radius: 3px;
    box-shadow: 0 1px 0 rgba(0,0,0,0.15);
  }

  .system-diagram {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 10px;
    margin: 10px 0;
    page-break-inside: avoid;
  }
  .node-box {
    border-radius: 5px;
    padding: 8px;
    margin-bottom: 6px;
  }
  .master-box {
    background: #ffffff;
    border: 1.5px solid #0284c7;
  }
  .remote-box {
    background: #ffffff;
    border: 1.5px solid #0f766e;
  }
  .box-tag {
    font-size: 7.5pt;
    font-weight: bold;
    letter-spacing: 0.5px;
    margin-bottom: 5px;
  }
  .master-box .box-tag { color: #0284c7; }
  .remote-box .box-tag { color: #0f766e; }
  .flow-row {
    display: table;
    width: 100%;
  }
  .flow-step {
    display: table-cell;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    border-radius: 4px;
    padding: 4px 6px;
    text-align: center;
    font-size: 7.6pt;
    width: 28%;
    vertical-align: middle;
  }
  .flow-arrow {
    display: table-cell;
    text-align: center;
    font-weight: bold;
    color: #64748b;
    font-size: 9pt;
    width: 8%;
    vertical-align: middle;
  }
  .comm-channel {
    text-align: center;
    font-size: 7.6pt;
    color: #475569;
    font-weight: bold;
    padding: 3px 0;
    border-top: 1px dashed #cbd5e1;
    border-bottom: 1px dashed #cbd5e1;
    margin: 6px 0;
    background: #f1f5f9;
  }
</style>
</head>
<body>

<!-- Title Block -->
<h1>One-Hand Dual-Camera Teleoperation System</h1>
<div class="subtitle">
  Zero-Hardware, Real-Time Vision-Based Teleoperation for MuJoCo Simulated ALOHA 2 Manipulation<br>
  Theory, Mathematical Kinematics, Signal Processing, and Operational Reference Manual
</div>

<div class="meta-box">
  <div class="meta-col">
    <div class="meta-label">System Architecture</div>
    Dual-Webcam Stereo-Decoupled Setup<br>
    Primary: ASUS Laptop (Sim &amp; Master)<br>
    Secondary: HP Laptop (Side Tracker)
  </div>
  <div class="meta-col">
    <div class="meta-label">Target Robot Model</div>
    ALOHA 2 Single-Arm Workcell<br>
    MuJoCo Physics Engine (v3.x)<br>
    7-DoF Action Space (6 Joints + Gripper)
  </div>
  <div class="meta-col">
    <div class="meta-label">Imitation Learning Target</div>
    Action Chunking with Transformers (ACT)<br>
    Diffusion Policy (DDIM/DDPM)<br>
    HuggingFace LeRobot v2.0 Format
  </div>
</div>

<h2>1. Executive Summary &amp; System Philosophy</h2>
<p>
Collecting high-quality expert demonstrations for robotic manipulation traditionally requires expensive, cumbersome physical hardware such as bilateral master-slave teleoperation rigs (e.g. physical ALOHA leader arms, GELLO devices, or haptic 6-DoF controllers). This system introduces a <strong>zero-hardware, low-cost vision alternative</strong> that drives a simulated ALOHA 2 arm in MuJoCo using only one human hand and two commodity laptop webcams.
</p>
<p>
The core philosophy is strict decoupling of <strong>lightweight data collection on consumer machines</strong> from <strong>compute-intensive policy training on remote GPU clusters</strong>:
</p>
<ul>
  <li><strong>Zero Hardware Burden:</strong> No specialized gloves, markers, leader arms, or depth sensors are required.</li>
  <li><strong>Dual-Perspective Geometry:</strong> Uses the primary laptop webcam (ASUS) for lateral (X), vertical (Z), wrist twist, and pinch detection, combined with a secondary laptop webcam (HP) over SSH/UDP for forward/back (Y) depth motion.</li>
  <li><strong>Decoupled Non-Orthogonal Calibration:</strong> Automatically models and cancels cross-talk when cameras are not placed at an exact 90&deg; right angle.</li>
  <li><strong>Dual Operational Modes:</strong> Supports both Cartesian End-Effector IK mode (natural pick-and-place) and Direct Manual Actuator Mode (individual finger curl and wrist joint articulation with zero spatial movement).</li>
  <li><strong>Asynchronous Zero-Latency HDF5 Storage:</strong> Keeps physics trajectories in RAM at 30&ndash;60 Hz during teleoperation and renders multi-view RGB camera frames (overhead + eye-in-hand wrist camera) post-demonstration.</li>
</ul>

<h2>2. Hardware &amp; Network Topology</h2>

<div class="system-diagram">
  <div class="node-box master-box">
    <div class="box-tag">PRIMARY WORKSTATION &bull; ASUS LAPTOP (MASTER / SIMULATOR)</div>
    <div class="flow-row">
      <div class="flow-step"><b>Front Camera</b> (/dev/video0)<br>30 FPS UVC Video</div>
      <div class="flow-arrow">&rarr;</div>
      <div class="flow-step"><b>CameraTracker</b><br>MediaPipe HandLandmarker</div>
      <div class="flow-arrow">&rarr;</div>
      <div class="flow-step"><b>1-Euro Filter</b><br>Low-latency Smoothing</div>
    </div>
    <div class="flow-row" style="margin-top: 6px;">
      <div class="flow-step"><b>SideDepth Fusion</b><br>Decouples &Delta;Y &minus; &alpha;&Delta;X</div>
      <div class="flow-arrow">&rarr;</div>
      <div class="flow-step"><b>Mapper (EE / Manual)</b><br>Damped IK / Joint Angles</div>
      <div class="flow-arrow">&rarr;</div>
      <div class="flow-step"><b>MuJoCo ALOHA 2</b><br>25 Hz Physics Simulation</div>
    </div>
  </div>
  
  <div class="comm-channel">
    &uarr; &darr; SSH Stdio Stream / UDP 5005 &bull; Remote Hand Landmarks JSON (30 FPS, Key Auth)
  </div>
  
  <div class="node-box remote-box">
    <div class="box-tag">SECONDARY TRACKER NODE &bull; HP LAPTOP (SIDE EYE: overhead@192.168.0.17)</div>
    <div class="flow-row">
      <div class="flow-step"><b>Side Camera</b> (/dev/video0)<br>Angle &theta; &approx; 35&deg;&ndash;70&deg; right</div>
      <div class="flow-arrow">&rarr;</div>
      <div class="flow-step"><b>remote_hand.py</b><br>Headless Python uv venv</div>
      <div class="flow-arrow">&rarr;</div>
      <div class="flow-step"><b>SSH / UDP Streamer</b><br>3D Metric Hand Landmarks</div>
    </div>
  </div>
</div>

<h3>2.1 Node Roles</h3>
<table>
  <thead>
    <tr>
      <th>Node</th>
      <th>Network / OS</th>
      <th>Hardware Role</th>
      <th>Software Components</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>ASUS (Primary)</strong></td>
      <td>Local Linux Node</td>
      <td>Front webcam facing user; hosts the simulation and display</td>
      <td><code>teleop.py</code>, <code>sim.py</code>, <code>mapping.py</code>, <code>recorder.py</code>, <code>tracker.py</code></td>
    </tr>
    <tr>
      <td><strong>HP (Secondary)</strong></td>
      <td><code>overhead@192.168.0.17</code> (SSH Key Auth)</td>
      <td>Side webcam placed on the user's right side (60&ndash;100 cm away)</td>
      <td><code>remote_hand.py</code>, <code>tracker.py</code> (runs headless inside Python venv)</td>
    </tr>
  </tbody>
</table>

<h2>3. Mathematical Formulations &amp; Algorithms</h2>

<h3>3.1 Metric Depth &amp; Camera-to-Simulator Transform</h3>
<p>
The local camera pipeline uses Google MediaPipe Hand Landmarker to produce 21 pixel-space coordinates <b>u</b><sub><i>i</i></sub> = (<i>u</i><sub><i>i</i></sub>, <i>v</i><sub><i>i</i></sub>) in the mirrored video frame and 21 metric 3D coordinates <b>w</b><sub><i>i</i></sub> = (<i>w</i><sub><i>i,x</i></sub>, <i>w</i><sub><i>i,y</i></sub>, <i>w</i><sub><i>i,z</i></sub>) &isin; &real;<sup>3</sup> relative to the palm geometric center.
</p>
<p>
Given a pinhole camera model with horizontal field of view HFOV (default 65&deg;) and image width <i>W</i>, the focal length in pixels is:
</p>
<div class="math-block">
  <div class="math-title">Focal Length &amp; Metric Distance Projection</div>
  <i>f</i> = <div class="frac"><span class="num"><i>W</i></span><span class="den">2 &middot; tan(HFOV / 2)</span></div>
  &emsp;&emsp;
  Depth <i>Z</i> = <i>f</i> &middot; <div class="frac"><span class="num">&sum;<sub>(<i>a,b</i>) &isin; <i>P</i></sub> ||<b>w</b><sub><i>a</i></sub> &minus; <b>w</b><sub><i>b</i></sub>||<sub>2</sub></span><span class="den">max(1.0, &sum;<sub>(<i>a,b</i>) &isin; <i>P</i></sub> ||<b>u</b><sub><i>a</i></sub> &minus; <b>u</b><sub><i>b</i></sub>||<sub>2</sub>)</span></div>
  <br>
  where <i>P</i> = {(0,5), (0,9), (0,17), (5,17), (1,17)} represents the invariant palm metacarpal bone pairs.
</div>
<p>
The optical camera coordinate frame is converted to the MuJoCo simulation world frame (<i>X</i> = right, <i>Y</i> = forward, <i>Z</i> = up) via matrix <b>C</b><sub>cam&rarr;sim</sub>:
</p>
<div class="math-block">
  <div class="math-title">Coordinate Frame Conversion</div>
  <b>C</b><sub>cam&rarr;sim</sub> = 
  <table class="matrix">
    <tr><td>1</td><td>0</td><td>0</td></tr>
    <tr><td>0</td><td>0</td><td>&minus;1</td></tr>
    <tr><td>0</td><td>&minus;1</td><td>0</td></tr>
  </table>,
  &emsp;&emsp;
  <b>p</b><sub>sim</sub> = <b>C</b><sub>cam&rarr;sim</sub> &middot; 
  <table class="matrix">
    <tr><td>(<i>u</i> &minus; <i>W</i>/2) &middot; <i>Z</i> / <i>f</i></td></tr>
    <tr><td>(<i>v</i> &minus; <i>H</i>/2) &middot; <i>Z</i> / <i>f</i></td></tr>
    <tr><td><i>Z</i></td></tr>
  </table>
</div>

<h3>3.2 Signal Conditioning: The 1-Euro Adaptive Filter</h3>
<p>
Raw human hand landmarks suffer from a fundamental trade-off: high-frequency physiological tremor and sensor jitter when stationary versus phase lag during rapid motion. To achieve sub-millimeter precision without latency, all 3D positions, rotations, and finger curls are filtered with a <strong>1-Euro adaptive low-pass filter</strong>.
</p>
<p>
Let <i>x</i><sub><i>k</i></sub> be the raw measurement at time <i>t</i><sub><i>k</i></sub>, with &Delta;<i>t</i> = <i>t</i><sub><i>k</i></sub> &minus; <i>t</i><sub><i>k</i>&minus;1</sub>. The filtered derivative and state are updated recursively:
</p>
<div class="math-block">
  <div class="math-title">1-Euro Filter Update Equations</div>
  &alpha;<sub><i>d</i></sub> = <div class="frac"><span class="num">1</span><span class="den">1 + (2&pi; <i>f</i><sub><i>c,d</i></sub> &Delta;<i>t</i>)<sup>&minus;1</sup></span></div>,
  &emsp;&emsp;
  d&#770;<i>x</i><sub><i>k</i></sub> = &alpha;<sub><i>d</i></sub> &middot; <div class="frac"><span class="num"><i>x</i><sub><i>k</i></sub> &minus; <i>x&#770;</i><sub><i>k</i>&minus;1</sub></span><span class="den">&Delta;<i>t</i></span></div> + (1 &minus; &alpha;<sub><i>d</i></sub>) &middot; d&#770;<i>x</i><sub><i>k</i>&minus;1</sub>
  <br>
  <i>f</i><sub><i>c</i></sub> = <i>f</i><sub><i>c</i>,min</sub> + &beta; &middot; ||d&#770;<i>x</i><sub><i>k</i></sub>||,
  &emsp;&emsp;
  &alpha; = <div class="frac"><span class="num">1</span><span class="den">1 + (2&pi; <i>f</i><sub><i>c</i></sub> &Delta;<i>t</i>)<sup>&minus;1</sup></span></div>,
  &emsp;&emsp;
  <i>x&#770;</i><sub><i>k</i></sub> = &alpha; &middot; <i>x</i><sub><i>k</i></sub> + (1 &minus; &alpha;) &middot; <i>x&#770;</i><sub><i>k</i>&minus;1</sub>
</div>
<p>
<strong>Parameters configured in <code>tracker.py</code>:</strong>
<i>f</i><sub><i>c</i>,min</sub> = 1.2 Hz (heavy smoothing while still), &beta; = 0.8 (instant responsiveness during velocity bursts), and derivative cutoff <i>f</i><sub><i>c,d</i></sub> = 1.0 Hz.
</p>

<h3>3.3 Multi-Camera Non-Orthogonal Decoupling &amp; Calibration</h3>
<p>
When the secondary laptop is placed at an arbitrary angle &theta; &ne; 90&deg; relative to the operator's line of sight, horizontal motion seen by the side camera <i>x</i><sub>side</sub> is a linear mixture of true forward motion &Delta;<i>Y</i> and true sideways motion &Delta;<i>X</i>:
</p>
<div class="math-block">
  <div class="math-title">Side Camera Projection Equation</div>
  &Delta;<i>x</i><sub>side, signed</sub> = &beta; &middot; &Delta;<i>Y</i><sub>true</sub> + &alpha; &middot; &Delta;<i>X</i><sub>front</sub>
</div>
<p>
If left uncalibrated, sideways hand movement &Delta;<i>X</i> severely leaks into false forward/back movement. In our empirical calibration where &alpha; = &minus;0.8147 and &theta; = 35.44&deg;, over 81% of sideways hand motion leaked into depth drift.
</p>

<h4>Calibration Routine (Ordinary Least Squares):</h4>
<p>
During the interactive <code>calibrate.py</code> procedure, the operator performs a guided horizontal sweep (&Delta;<i>Y</i> &approx; 0). Over <i>N</i> collected sample frames, the leakage coefficient &alpha; and goodness of fit <i>R</i><sup>2</sup> are computed via linear regression:
</p>
<div class="math-block">
  <div class="math-title">Least-Squares Leakage Estimation</div>
  &alpha; = <div class="frac"><span class="num">&sum;<sub><i>i</i>=1</sub><sup><i>N</i></sup> (<i>x</i><sub>front,<i>i</i></sub> &minus; <i>x&#772;</i><sub>front</sub>)(<i>x</i><sub>side,<i>i</i></sub> &minus; <i>x&#772;</i><sub>side</sub>)</span><span class="den">&sum;<sub><i>i</i>=1</sub><sup><i>N</i></sup> (<i>x</i><sub>front,<i>i</i></sub> &minus; <i>x&#772;</i><sub>front</sub>)<sup>2</sup></span></div>,
  &emsp;&emsp;
  <i>R</i><sup>2</sup> = <div class="frac"><span class="num">[&sum; (<i>x</i><sub>front,<i>i</i></sub> &minus; <i>x&#772;</i><sub>front</sub>)(<i>x</i><sub>side,<i>i</i></sub> &minus; <i>x&#772;</i><sub>side</sub>)]<sup>2</sup></span><span class="den">&sum; (<i>x</i><sub>front,<i>i</i></sub> &minus; <i>x&#772;</i><sub>front</sub>)<sup>2</sup> &middot; &sum; (<i>x</i><sub>side,<i>i</i></sub> &minus; <i>x&#772;</i><sub>side</sub>)<sup>2</sup></span></div>
  <br>
  &beta; = &radic;<span style="border-top:1px solid #1e293b;">max(0.1, 1.0 &minus; &alpha;<sup>2</sup>)</span>,
  &emsp;&emsp;
  &theta; = arccos(|&alpha;|) &middot; <div class="frac"><span class="num">180&deg;</span><span class="den">&pi;</span></div>
</div>

<h4>Real-Time Decoupling in <code>SideDepth</code>:</h4>
<p>
During teleoperation, the true forward displacement is continuously extracted by subtracting the front camera's horizontal component:
</p>
<div class="math-block">
  <div class="math-title">Decoupled Forward Position Equation</div>
  &Delta;<i>Y</i><sub>decoupled</sub> = <div class="frac"><span class="num"><i>x</i><sub>side, signed</sub> &minus; &alpha; &middot; <i>x</i><sub>front</sub></span><span class="den">&beta;</span></div>
</div>
<p>
When moving strictly sideways (&Delta;<i>x</i><sub>side</sub> = &alpha;&Delta;<i>X</i>), the numerator evaluates to exactly zero, producing complete physical decoupling.
</p>

<h3>3.4 Differential Inverse Kinematics (IK)</h3>
<p>
In End-Effector mode (<code>--mode ee</code>), Cartesian displacements &Delta;<b>p</b><sub>target</sub> and target rotations <b>R</b><sub>target</sub> are mapped to the 6 revolute arm joints <b>q</b> &isin; &real;<sup>6</sup> using Damped Least Squares (Levenberg-Marquardt) Jacobian inverse:
</p>
<div class="math-block">
  <div class="math-title">Damped Least Squares Inverse Kinematics</div>
  <b>J</b>(<b>q</b>) = <table class="matrix"><tr><td><b>J</b><sub>pos</sub></td></tr><tr><td><b>J</b><sub>rot</sub></td></tr></table> &isin; &real;<sup>6 &times; 6</sup>,
  &emsp;&emsp;
  &Delta;<b>x</b> = <table class="matrix"><tr><td><b>p</b><sub>target</sub> &minus; <b>p</b><sub>current</sub></td></tr><tr><td>rotvec(<b>R</b><sub>target</sub> <b>R</b><sub>current</sub><sup><i>T</i></sup>)</td></tr></table>,
  &emsp;&emsp;
  &Delta;<b>q</b> = <b>J</b><sup><i>T</i></sup> (<b>J</b> <b>J</b><sup><i>T</i></sup> + &lambda;<sup>2</sup> <b>I</b>)<sup>&minus;1</sup> &Delta;<b>x</b>
</div>
<ul>
  <li><strong>Damping Factor:</strong> &lambda; = 0.01 provides numerical robustness in the vicinity of kinematic singularities.</li>
  <li><strong>Joint Step Clamping:</strong> |&Delta;<i>q</i><sub><i>i</i></sub>| &le; &Delta;<i>q</i><sub>max</sub> = (2.5 rad/s) / CONTROL_HZ = 0.10 rad/step.</li>
  <li><strong>Workspace Enclosure:</strong> End-effector positions are strictly bounded by <b>p</b><sub>target</sub> &isin; [<b>p</b><sub>lo</sub>, <b>p</b><sub>hi</sub>], preventing table collisions.</li>
</ul>

<h3>3.5 Direct Manual Actuator Kinematics</h3>
<p>
In Manual Actuator mode (<code>--mode manual</code>), hand translation in space is completely eliminated (&Delta;<i>X</i>, &Delta;<i>Y</i>, &Delta;<i>Z</i> &equiv; 0). The 7 actuators are driven purely by hand articulations:
</p>

<h4>Scale-Invariant Finger Curl Metric:</h4>
<p>
For fingers <i>i</i> &isin; {index, middle, ring, pinky}, let <i>L</i><sub>palm</sub> = ||<b>w</b><sub>mcp,9</sub> &minus; <b>w</b><sub>wrist</sub>|| be the metric palm scale:
</p>
<div class="math-block">
  <div class="math-title">Normalized Finger Curl Formulation (0.0 = Straight, 1.0 = Curled Fist)</div>
  <i>d</i><sub><i>i</i></sub> = <div class="frac"><span class="num">||<b>w</b><sub>tip,<i>i</i></sub> &minus; <b>w</b><sub>wrist</sub>||</span><span class="den"><i>L</i><sub>palm</sub></span></div>
  <br>
  <i>c</i><sub>index</sub> = clip<div class="frac"><span class="num">1.75 &minus; <i>d</i><sub>index</sub></span><span class="den">1.75 &minus; 0.75</span></div>,
  &emsp;
  <i>c</i><sub>middle</sub> = clip<div class="frac"><span class="num">1.85 &minus; <i>d</i><sub>middle</sub></span><span class="den">1.85 &minus; 0.75</span></div>,
  &emsp;
  <i>c</i><sub>ring</sub> = clip<div class="frac"><span class="num">1.75 &minus; <i>d</i><sub>ring</sub></span><span class="den">1.75 &minus; 0.75</span></div>,
  &emsp;
  <i>c</i><sub>pinky</sub> = clip<div class="frac"><span class="num">1.55 &minus; <i>d</i><sub>pinky</sub></span><span class="den">1.55 &minus; 0.65</span></div>
</div>

<h4>Wrist Articulation Angles:</h4>
<div class="math-block">
  <div class="math-title">Wrist Sagittal Pitch and Lateral Yaw</div>
  &theta;<sub>pitch</sub> = arctan2(<i>f</i><sub>palm,<i>y</i></sub>, <i>f</i><sub>palm,<i>z</i></sub>),
  &emsp;&emsp;
  &theta;<sub>yaw</sub> = arctan2(<i>f</i><sub>palm,<i>x</i></sub>, &radic;<span style="border-top:1px solid #1e293b;"><i>f</i><sub>palm,<i>y</i></sub><sup>2</sup> + <i>f</i><sub>palm,<i>z</i></sub><sup>2</sup></span>),
  &emsp;&emsp;
  &theta;<sub>roll</sub> = arctan2(&Delta;<i>u</i>, &minus;&Delta;<i>v</i>)
</div>

<h4>Actuator Mapping Equations:</h4>
<div class="math-block">
  <div class="math-title">Manual Joint Offset Vector (&Delta;<b>q</b> = gain &middot; <b>k</b> &circ; &Delta;<b>u</b>)</div>
  <table class="matrix">
    <tr><td>&Delta;<i>q</i><sub>waist</sub></td></tr>
    <tr><td>&Delta;<i>q</i><sub>shoulder</sub></td></tr>
    <tr><td>&Delta;<i>q</i><sub>elbow</sub></td></tr>
    <tr><td>&Delta;<i>q</i><sub>forearm_roll</sub></td></tr>
    <tr><td>&Delta;<i>q</i><sub>wrist_angle</sub></td></tr>
    <tr><td>&Delta;<i>q</i><sub>wrist_rotate</sub></td></tr>
  </table>
  = gain &middot; 
  <table class="matrix">
    <tr><td>+2.5 &middot; (&theta;<sub>yaw</sub> &minus; &theta;<sub>yaw,ref</sub>)</td></tr>
    <tr><td>&minus;2.0 &middot; (<i>c</i><sub>index</sub> &minus; <i>c</i><sub>index,ref</sub>)</td></tr>
    <tr><td>&minus;2.5 &middot; (<i>c</i><sub>middle</sub> &minus; <i>c</i><sub>middle,ref</sub>)</td></tr>
    <tr><td>+3.0 &middot; (<i>c</i><sub>ring</sub> &minus; <i>c</i><sub>ring,ref</sub>)</td></tr>
    <tr><td>&minus;2.5 &middot; (&theta;<sub>pitch</sub> &minus; &theta;<sub>pitch,ref</sub>)</td></tr>
    <tr><td>&minus;2.5 &middot; (&theta;<sub>roll</sub> &minus; &theta;<sub>roll,ref</sub>)</td></tr>
  </table>
</div>

<h3>3.6 Gripper Pinch &amp; Safety Latch Mechanism</h3>
<p>
Gripper displacement <i>g</i> &isin; [0.0, 1.0] is driven by the ratio of thumb-index distance to palm length:
</p>
<div class="math-block">
  <div class="math-title">Pinch to Gripper Transfer Function</div>
  <i>p</i> = <div class="frac"><span class="num">||<b>w</b><sub>thumb_tip</sub> &minus; <b>w</b><sub>index_tip</sub>||</span><span class="den"><i>L</i><sub>palm</sub></span></div>,
  &emsp;&emsp;
  <i>g</i> = clip<div class="frac"><span class="num"><i>p</i> &minus; 0.25</span><span class="den">0.90 &minus; 0.25</span></div>,
  &emsp;&emsp;
  <i>g</i><sub>target</sub> = 0.0 if <i>g</i> &lt; 0.15 else <i>g</i>
</div>
<div class="callout callout-tip">
  <div class="callout-title">Safety Clutch Latch</div>
  When the user re-engages the clutch while holding an object, the gripper will not move until the human pinch matches the held gripper state (|<i>g</i><sub>want</sub> &minus; <i>g</i><sub>held</sub>| &lt; 0.35). This prevents accidentally dropping grasped objects upon clutching.
</div>

<h2>4. Operational Modes: End-Effector vs. Manual</h2>

<table>
  <thead>
    <tr>
      <th>Feature</th>
      <th>Cartesian End-Effector Mode (<code>--mode ee</code>)</th>
      <th>Manual Actuator Mode (<code>--mode manual</code>)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Core Concept</strong></td>
      <td>Human hand position maps to 3D gripper position in space via Inverse Kinematics.</td>
      <td>Hand spatial position is <strong>ignored</strong>; hand gestures directly drive individual robot joints.</td>
    </tr>
    <tr>
      <td><strong>Best Used For</strong></td>
      <td>Collecting fluid, natural pick-and-place trajectories for imitation learning.</td>
      <td>Testing individual actuators, fine joint alignment, and precision motor calibration.</td>
    </tr>
    <tr>
      <td><strong>Hand Translation</strong></td>
      <td>Left/Right &rarr; Gripper X; Up/Down &rarr; Gripper Z; Fwd/Back &rarr; Gripper Y.</td>
      <td><strong>Zero movement</strong> (you can move your hand freely in space without moving arm).</td>
    </tr>
    <tr>
      <td><strong>Arm Base (Waist)</strong></td>
      <td>Solved automatically by IK to achieve Cartesian target.</td>
      <td>Driven by <strong>Wrist Yaw</strong> (angling hand left/right turns base).</td>
    </tr>
    <tr>
      <td><strong>Upper Arm / Elbow</strong></td>
      <td>Solved automatically by IK.</td>
      <td><strong>Index Finger</strong> drives Shoulder; <strong>Middle Finger</strong> drives Elbow.</td>
    </tr>
    <tr>
      <td><strong>Wrist Orientation</strong></td>
      <td>Wrist twist yaws gripper top-down (or full 3-axis with <code>--orientation full</code>).</td>
      <td><strong>Wrist Pitch</strong> pitches wrist; <strong>Wrist Roll</strong> spins gripper; <strong>Ring Finger</strong> rolls forearm.</td>
    </tr>
    <tr>
      <td><strong>Gripper</strong></td>
      <td>Thumb-index pinch (0 = closed, 1 = open).</td>
      <td>Thumb-index pinch (0 = closed, 1 = open).</td>
    </tr>
    <tr>
      <td><strong>Clutch Action</strong></td>
      <td><span class="kbd">SPACE</span> anchors Cartesian EE reference.</td>
      <td><span class="kbd">SPACE</span> anchors finger curl and wrist angle baseline references.</td>
    </tr>
  </tbody>
</table>

<h2>5. Machine Learning Models &amp; Policy Pipeline</h2>

<h3>5.1 Vision Perception Model: MediaPipe HandLandmarker</h3>
<ul>
  <li><strong>Architecture:</strong> Two-stage detector-tracker pipeline utilizing a lightweight MobileNet-based palm detector followed by a 3D hand landmark regressor.</li>
  <li><strong>Artifact:</strong> Stored locally in <code>hand_teleop/models/hand_landmarker.task</code>.</li>
  <li><strong>Inference Mode:</strong> Configured for <code>RunningMode.VIDEO</code> with real-time frame timestamps, tracking 21 keypoints at 30 fps on CPU without GPU overhead.</li>
</ul>

<h3>5.2 Physics Simulation Model: MuJoCo ALOHA 2</h3>
<ul>
  <li><strong>Workcell Model:</strong> Compiled dynamically from <code>mujoco_menagerie/aloha/scene.xml</code>.</li>
  <li><strong>Dynamics &amp; Contact:</strong> Simulates table contacts, dual parallel-jaw fingers, and a red cube target using elliptic cone friction (<code>condim=4</code>, friction coefficients 1.0, 0.01, 0.001).</li>
  <li><strong>Control Rate:</strong> 25 Hz simulation step (<code>CONTROL_HZ = 25</code>).</li>
  <li><strong>Visual Cameras:</strong> Contains 9 internal cameras. Demonstrations render:
    <ul>
      <li><code>top_work</code>: High-resolution overhead stationary perspective (240 &times; 320 &times; 3).</li>
      <li><code>wrist_cam_right</code>: Eye-in-hand camera mounted directly on <code>right/gripper_base</code>.</li>
    </ul>
  </li>
</ul>

<h3>5.3 Downstream Imitation Learning Policies</h3>
<p>
Demonstrations collected with this system are formatted by <code>to_lerobot.py</code> to train state-of-the-art imitation learning architectures:
</p>
<ol>
  <li><strong>Action Chunking with Transformers (ACT):</strong>
    A Conditional Variational Autoencoder (CVAE) that generates trajectory chunks (<i>k</i>=50) to overcome compounding execution error. Visual features are extracted with ResNet-18 backbones from both <code>top</code> and <code>wrist</code> images, fused with joint observations <b>q</b>, and decoded using DETR-style transformer blocks with temporal ensembling.
  </li>
  <li><strong>Diffusion Policy (DDIM / DDPM):</strong>
    Formulates robot action generation as a denoising diffusion process over trajectory space <b>A</b> &isin; &real;<sup><i>T</i><sub><i>a</i></sub> &times; <i>D</i><sub><i>a</i></sub></sup>, capturing complex multi-modal human demonstrations without mode collapse.
  </li>
</ol>

<h2>6. Demonstration Data Schema (HDF5 &amp; LeRobot)</h2>

<p>
Each demonstration is saved to <code>hand_teleop/data/demos/episode_N.hdf5</code> with the standard ACT / LeRobot layout:
</p>

<table>
  <thead>
    <tr>
      <th>HDF5 Key</th>
      <th>Shape</th>
      <th>Type</th>
      <th>Description</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><code>/action</code></td>
      <td>(<i>T</i>, 7)</td>
      <td><code>float32</code></td>
      <td>Target commands: 6 joint angles (radians) + gripper state [0, 1].</td>
    </tr>
    <tr>
      <td><code>/observations/qpos</code></td>
      <td>(<i>T</i>, 7)</td>
      <td><code>float32</code></td>
      <td>Current joint positions (rad) and gripper opening distance.</td>
    </tr>
    <tr>
      <td><code>/observations/qvel</code></td>
      <td>(<i>T</i>, 7)</td>
      <td><code>float32</code></td>
      <td>Current joint velocities (rad/s) and finger velocity.</td>
    </tr>
    <tr>
      <td><code>/observations/images/top</code></td>
      <td>(<i>T</i>, 240, 320, 3)</td>
      <td><code>uint8</code></td>
      <td>Synchronized overhead workspace RGB video stream.</td>
    </tr>
    <tr>
      <td><code>/observations/images/wrist</code></td>
      <td>(<i>T</i>, 240, 320, 3)</td>
      <td><code>uint8</code></td>
      <td>Synchronized gripper-mounted eye-in-hand RGB video stream.</td>
    </tr>
    <tr>
      <td><code>/sim_qpos</code></td>
      <td>(<i>T</i>, <i>n</i><sub><i>q</i></sub>)</td>
      <td><code>float64</code></td>
      <td>Complete MuJoCo generalized coordinates (permits offline re-rendering from any viewpoint).</td>
    </tr>
    <tr>
      <td><code>Attributes</code></td>
      <td>&mdash;</td>
      <td><code>meta</code></td>
      <td><code>fps=25</code>, <code>success=True/False</code>, <code>mode=ee/manual</code>, <code>task=...</code></td>
    </tr>
  </tbody>
</table>

<h2>7. Complete Operational Command Reference</h2>

<h3>7.1 Environment Setup</h3>
<pre><code># 1. Activate hand-teleop environment on ASUS
source ~/envs/hand-teleop/bin/activate

# 2. Deploy tracker code to HP laptop over SSH
cd hand_teleop
./pack.sh hp overhead@192.168.0.17

# 3. Verify camera permissions and connectivity
ssh overhead@192.168.0.17 "echo HP SSH OK"</code></pre>

<h3>7.2 Interactive Calibration</h3>
<pre><code># Run 10-second interactive geometric calibration
./run.sh calibrate --side right --hp overhead@192.168.0.17

# Steps during calibration:
# 1. Press SPACE when hand is visible in both cameras.
# 2. Hold hand open & steady facing front camera (2 seconds).
# 3. Swipe hand smoothly Left <--> Right parallel to screen (4 seconds).
# 4. Swipe hand smoothly Forward <--> Back toward screen (4 seconds).
# 5. Check measured angle and press ENTER to save calibration.json.</code></pre>

<h3>7.3 Demonstration Collection</h3>
<pre><code># Default End-Effector Mode (Cartesian IK)
./run.sh teleop --side right --hp overhead@192.168.0.17

# Direct Manual Actuator Mode (Finger curls & wrist articulations)
./run.sh teleop --mode manual --side right --hp overhead@192.168.0.17

# Single-Camera Fallback (ASUS only; monocular depth)
./run.sh teleop --mode ee</code></pre>

<h3>7.4 Runtime Teleoperation Keyboard Controls</h3>
<table>
  <thead>
    <tr>
      <th>Key</th>
      <th>Function</th>
      <th>Operational Behavior</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><span class="kbd">SPACE</span></td>
      <td><strong>Clutch / Engage / Pause</strong></td>
      <td>Toggles arm tracking. While paused, move hand freely back to a comfortable origin.</td>
    </tr>
    <tr>
      <td><span class="kbd">ENTER</span></td>
      <td><strong>Force Save Episode</strong></td>
      <td>Saves demonstration immediately (successful episodes auto-save upon goal contact).</td>
    </tr>
    <tr>
      <td><span class="kbd">BACKSPACE</span></td>
      <td><strong>Discard Episode</strong></td>
      <td>Throws away current trajectory, clears buffer, and resets the MuJoCo scene.</td>
    </tr>
    <tr>
      <td><span class="kbd">m</span></td>
      <td><strong>Toggle Manual Mode</strong></td>
      <td>Switches instantaneously between Cartesian EE mode and Manual Actuator mode.</td>
    </tr>
    <tr>
      <td><span class="kbd">j</span></td>
      <td><strong>Cycle Mapping Modes</strong></td>
      <td>Cycles sequentially: <code>ee</code> &rarr; <code>manual</code> &rarr; <code>joints</code>.</td>
    </tr>
    <tr>
      <td><span class="kbd">o</span></td>
      <td><strong>Toggle Orientation Mode</strong></td>
      <td>Switches between <code>easy</code> (twist only) and <code>full</code> (3D rotational tracking).</td>
    </tr>
    <tr>
      <td><span class="kbd">+</span> / <span class="kbd">-</span></td>
      <td><strong>Adjust Motion Gain</strong></td>
      <td>Increases or decreases movement sensitivity in increments of 0.1.</td>
    </tr>
    <tr>
      <td><span class="kbd">q</span> / <span class="kbd">ESC</span></td>
      <td><strong>Quit</strong></td>
      <td>Terminates teleoperation, safely stops remote SSH camera process, and closes windows.</td>
    </tr>
  </tbody>
</table>

<h3>7.5 Demonstration Review, Export &amp; Training</h3>
<pre><code># 1. Review summary table of all recorded demonstrations
./run.sh review data/demos

# 2. Watch playback of specific episode (side-by-side Top & Wrist cameras)
./run.sh review data/demos --play 16

# 3. Reject fumbled or poor demonstrations
./run.sh review data/demos --reject 4 9

# 4. Package demonstrations for transfer to GPU cluster
./pack.sh train data/demos                # Generates dist/train_demos.tar

# 5. Convert to HuggingFace LeRobot v2.0 format (run in lerobot environment)
python to_lerobot.py data/demos data/lerobot/demos

# 6. Train policy on GPU cluster (SLURM / HPC node)
./train.sh data/demos act 40000           # Or: diffusion 40000

# 7. Evaluate trained checkpoint in simulation (headless EGL)
./run.sh eval runs/latest/checkpoints/last/pretrained_model --episodes 50</code></pre>

<h2>8. Troubleshooting &amp; Diagnostics Matrix</h2>

<table>
  <thead>
    <tr>
      <th>Observed Symptom</th>
      <th>Underlying Root Cause</th>
      <th>Corrective Action</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Arm drifts forward/back when moving left/right</strong></td>
      <td>Side camera placement is non-orthogonal (&theta; &ne; 90&deg;) without decoupling.</td>
      <td>Run <code>./run.sh calibrate</code>. The measured leakage &alpha; will be saved to <code>calibration.json</code> and applied automatically.</td>
    </tr>
    <tr>
      <td><strong>Webcam frame rate drops to ~7&ndash;10 fps</strong></td>
      <td>Linux UVC auto-exposure dynamically slows shutter in indoor lighting.</td>
      <td>Run <code>v4l2-ctl -c exposure_dynamic_framerate=0</code> (handled automatically by <code>tracker.tune_camera()</code>) and add ambient room light.</td>
    </tr>
    <tr>
      <td><strong>Side camera reads "stopped" or "no data"</strong></td>
      <td>SSH connection failed or remote camera in use by another process.</td>
      <td>Inspect <code>hand_teleop/hp_camera.log</code>. Test <code>ssh overhead@192.168.0.17</code> to ensure passwordless key login works.</td>
    </tr>
    <tr>
      <td><strong>Gripper will not fully close or drop cube</strong></td>
      <td>Thumb-index pinch metric exceeds default thresholds.</td>
      <td>Adjust <code>PINCH_CLOSED</code> (default 0.25) or <code>PINCH_OPEN</code> (default 0.90) in <code>hand_teleop/mapping.py</code> to fit operator hand size.</td>
    </tr>
    <tr>
      <td><strong>Arm snaps back upon engaging clutch</strong></td>
      <td>Reference hand pose not anchored cleanly at start.</td>
      <td>Always press <span class="kbd">SPACE</span> while your hand is held steady in clear camera view. The system re-anchors references on every un-pause.</td>
    </tr>
    <tr>
      <td><strong>Episode discarded with "time limit"</strong></td>
      <td>Episode duration exceeded <code>--max-seconds 40</code> without achieving goal.</td>
      <td>Move continuously toward the cube. If you fumble, press <span class="kbd">BACKSPACE</span> immediately to reset instead of waiting for timeout.</td>
    </tr>
  </tbody>
</table>

<div class="callout callout-note">
  <div class="callout-title">Operator Best Practices for Imitation Learning</div>
  Imitation policies (ACT and Diffusion) learn human error as readily as human competence. 
  <ul>
    <li>Perform 5 practice episodes before recording genuine demonstrations.</li>
    <li>Keep hand trajectories smooth, minimizing hesitation or jitter near contact.</li>
    <li>Aim for 50 clean, consistent demonstrations before launching initial training runs on the HPC cluster.</li>
  </ul>
</div>

</body>
</html>
"""

def generate_pdf():
    print("Writing HTML documentation template...")
    HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(HTML_CONTENT)
    print(f"Wrote HTML to {HTML_PATH}")

    print("Compiling PDF with WeasyPrint via uvx...")
    cmd = ["uvx", "weasyprint", str(HTML_PATH), str(PDF_PATH)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"Error compiling PDF: {res.stderr}")
        raise RuntimeError(res.stderr)
    print(f"[OK] Generated PDF successfully at {PDF_PATH}")
    print(f"File size: {PDF_PATH.stat().st_size / 1024:.1f} KB")

if __name__ == "__main__":
    generate_pdf()
