# ALOHA 2 Dual-Camera Hand Teleoperation System

A zero-hardware, real-time teleoperation framework that enables single-hand demonstration collection for a simulated ALOHA 2 robot arm in MuJoCo using two consumer laptop webcams.

---

## Architecture Overview

Traditional bilateral teleoperation setups require physical leader arms or specialized hardware. This system uses computer vision to track hand poses and map them directly into robot control commands:

* **Primary Machine (e.g., ASUS Laptop):**
  * Runs the MuJoCo physics simulation at 25 Hz.
  * Front webcam tracks lateral motion ($X$), vertical motion ($Z$), hand rotation, and thumb-index pinch.
  * Hosts the interactive operator GUI, inverse kinematics solver, and HDF5 demonstration recorder.
* **Secondary Machine (e.g., HP Laptop):**
  * Positioned to the right or left of the operator (at roughly 60–100 cm distance).
  * Runs lightweight hand landmark detection and streams coordinate packets over an SSH pipe (or UDP).
  * Supplies high-accuracy forward/backward ($Y$) motion, decoupled from camera angle misalignment.

---

## Hardware & System Requirements

* **Primary PC:** Linux (Ubuntu 20.04+ or modern distribution) with Python 3.10+, an integrated or USB webcam, and an OpenGL-capable display.
* **Secondary PC:** Any laptop or single-board computer with a webcam and network connectivity to the primary machine.
* **Network:** Local Wi-Fi or Ethernet connection between both machines with passwordless SSH key authentication.

---

## Installation & Setup

### 1. Primary Machine Setup

Clone the repository and run the setup script:

```bash
git clone https://github.com/AnandBhasme/aloha-hand-teleop.git
cd aloha-hand-teleop
chmod +x *.sh
./setup.sh
```

`setup.sh` creates a dedicated virtual environment (`~/envs/hand-teleop`) using `uv` and downloads the MediaPipe hand landmark model.

### 2. Secondary Machine Setup

Ensure SSH key-based access from the primary machine to the secondary machine:

```bash
ssh-copy-id <USER>@<SECONDARY_IP>
```

Deploy the tracking scripts directly to the secondary machine:

```bash
./pack.sh hp <USER>@<SECONDARY_IP>
```

On the secondary machine, navigate to `~/hand_teleop` and run `./setup.sh` to initialize its environment.

---

## 10-Second Camera Calibration

If the secondary camera is not placed at an exact 90° right angle, lateral hand movement will leak into forward/backward drift. Run the interactive calibration script to compute and compensate for the camera angle:

```bash
./run.sh calibrate --side right --hp <USER>@<SECONDARY_IP>
```

### Steps:
1. Hold your hand in view of both cameras and press `SPACE`.
2. Keep your hand open and steady facing the front screen for 2 seconds.
3. Swipe smoothly **Left <--> Right** parallel to the screen for 4 seconds.
4. Swipe smoothly **Forward <--> Back** toward the screen for 4 seconds.
5. Review the measured angle and press `ENTER` to save to `calibration.json`.

---

## Teleoperation & Demonstration Collection

Start the teleoperation interface:

```bash
# Cartesian End-Effector Mode (Recommended for pick-and-place)
./run.sh teleop --side right --hp <USER>@<SECONDARY_IP>

# Direct Manual Actuator Mode (Joint-level control via finger curls)
./run.sh teleop --mode manual --side right --hp <USER>@<SECONDARY_IP>
```

### Keyboard Shortcuts

| Key | Action | Description |
|---|---|---|
| `SPACE` | **Engage / Clutch** | Pauses or resumes arm tracking. Move your hand to a comfortable rest position while paused. |
| `ENTER` | **Save Episode** | Manually saves the current episode (successful tasks auto-save upon goal completion). |
| `BACKSPACE` | **Discard Episode** | Resets the scene and clears the demonstration buffer if an error occurs. |
| `v` | **Cycle Camera Views** | Cycles between 4 display modes: `record` (wrist main+top inset), `top`, `dual`, and `operator`. |
| `f` | **Toggle Motion Frame** | Toggles motion perspective: `wrist` (aligned to wrist cam) $\leftrightarrow$ `world` (aligned to table/top view). |
| `m` | **Toggle Manual Mode** | Switches between Cartesian IK control and individual finger/wrist actuator control. |
| `j` | **Cycle Mapping** | Cycles between Cartesian mode (`ee`), manual actuator mode (`manual`), and joint mode (`joints`). |
| `o` | **Toggle Orientation** | Toggles easy gripper yaw twist vs full 3-axis rotational tracking. |
| `+` / `-` | **Adjust Sensitivity** | Adjusts end-effector motion gain by ±0.1. |
| `q` / `ESC` | **Quit** | Gracefully closes all windows and terminates the remote camera process. |

---

## Control Modes Explained

### 1. Cartesian End-Effector Mode (`--mode ee`)
Your hand movements translate directly into 3D Cartesian coordinates for the robot gripper:
* **Left / Right:** Gripper moves left / right.
* **Up / Down:** Gripper moves up / down.
* **Forward / Back:** Gripper moves forward / backward (captured by side camera).
* **Hand Twist:** Rotates the gripper yaw.
* **Thumb-Index Pinch:** Closes the parallel-jaw gripper.

### 2. Manual Actuator Mode (`--mode manual`)
Moving your hand in space produces **zero motion**. Instead, individual hand articulations drive the 7 actuators directly:
* **Wrist Yaw (tilt left/right):** Rotates `waist` joint.
* **Index Finger (curl/extend):** Moves `shoulder` joint.
* **Middle Finger (curl/extend):** Bends `elbow` joint.
* **Ring Finger (curl/extend):** Rotates `forearm_roll` joint.
* **Wrist Pitch (tilt up/down):** Moves `wrist_angle` joint.
* **Wrist Roll (twist hand):** Spins `wrist_rotate` joint.
* **Thumb-Index Pinch:** Closes/opens `gripper`.

---

## Camera View & Motion Perspective Modes (`--view`, `--frame`, keys `v` / `f`)

You can switch what you see and how hand motions translate during live teleoperation by pressing **`v`** (view mode) and **`f`** (motion frame), or passing `--view` and `--frame`:

* **`record` (Default):** 
  * **Main view (large 800×600):** **Wrist Camera** (`wrist_cam_right`) for high-precision eye-in-hand alignment.
  * **Inset view (400×300):** **Top View** (`top_work`) showing overhead table context.
  * **Hand Webcam (400×300):** Operator hand tracking preview.
  * **Motion Perspective:** Automatically aligned to the **Wrist Camera's perspective** (`--frame wrist`). Moving your hand **Right** moves the gripper Right in the wrist camera view; moving your hand **Forward** plunges along the camera optical axis towards the target; moving your hand **Up** moves the gripper Up in the wrist camera view.
* **`top`:** Inverts the views: **Top View** (`top_work`, large 800×600) + **Wrist Camera** (`wrist_cam_right`, 400×300) + hand webcam. Motion aligned to the overhead table coordinate frame.
* **`dual`:** Side-by-side view showing both recorded cameras at equal size (Wrist camera on left, Top view on right) with a corner picture-in-picture hand tracker. Motion aligned to wrist camera perspective.
* **`operator`:** Third-person view from where you sit (with table plumb-line marker) + side elevation view + hand webcam. Motion aligned to table/operator frame.

---

## Dataset Inspection & Training

### 1. Review Demonstrations
Review recorded episodes and verify visual quality:

```bash
# List all recorded demonstrations
./run.sh review data/demos

# Play back an episode showing synchronized Overhead and Eye-in-Hand camera views
./run.sh review data/demos --play 0

# Reject fumbled or poor demonstrations
./run.sh review data/demos --reject 2 5
```

### 2. Convert to HuggingFace LeRobot Format

```bash
python to_lerobot.py data/demos data/lerobot/demos
```

### 3. Policy Training (ACT or Diffusion Policy)

Demonstrations can be packaged and transferred to an HPC cluster for training:

```bash
./pack.sh train data/demos
```

On the training machine with GPU:

```bash
./train.sh data/demos act 40000        # Action Chunking with Transformers
./train.sh data/demos diffusion 40000  # Diffusion Policy
```

### 4. Headless Simulation Evaluation

```bash
./run.sh eval runs/latest/checkpoints/last/pretrained_model --episodes 50
```

---

## License

This project is licensed under the Apache License, Version 2.0.
