"""Webcam -> metric hand state, using MediaPipe Hand Landmarker.

All 3D quantities are in simulator axes: x = your right, y = forward (away from
you, toward the camera), z = up.  Only numpy/OpenCV/MediaPipe are needed, so this
file also runs on the second laptop.
"""
import json
import shutil
import socket
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

MODEL = Path(__file__).resolve().parent / "models" / "hand_landmarker.task"

# flipped-image MediaPipe axes (right, down, away from camera) -> sim axes
CAM2SIM = np.array([[1, 0, 0], [0, 0, -1], [0, -1, 0]], float)
PALM_PAIRS = [(0, 5), (0, 9), (0, 17), (5, 17), (1, 17)]
BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10),
         (10, 11), (11, 12), (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18),
         (18, 19), (19, 20), (0, 17)]


@dataclass
class HandState:
    pos: np.ndarray     # palm centre, metres, camera-relative
    rot: np.ndarray     # 3x3 palm orientation
    pinch: float        # thumb-index distance / palm length (about 0.1 closed, 1.0 open)
    roll: float         # rotation of the hand in the image plane, radians (+ = clockwise to you)
    stamp: float
    curls: np.ndarray = None  # (4,) curls of [index, middle, ring, pinky] in [0, 1]
    pitch: float = 0.0        # wrist pitch (bend up/down), radians
    yaw: float = 0.0          # wrist yaw (bend left/right), radians

    def to_json(self):
        curls_list = self.curls.tolist() if self.curls is not None else [0.0, 0.0, 0.0, 0.0]
        return json.dumps({"pos": self.pos.tolist(), "rot": self.rot.tolist(),
                           "pinch": self.pinch, "roll": self.roll,
                           "curls": curls_list, "pitch": self.pitch, "yaw": self.yaw}).encode()

    @classmethod
    def from_json(cls, raw):
        d = json.loads(raw)
        pos, rot = np.array(d["pos"], float), np.array(d["rot"], float)
        if pos.shape != (3,) or rot.shape != (3, 3) or not np.isfinite(pos).all():
            raise ValueError("bad hand packet")
        curls = np.array(d.get("curls", [0.0, 0.0, 0.0, 0.0]), float)
        pitch = float(d.get("pitch", 0.0))
        yaw = float(d.get("yaw", 0.0))
        return cls(pos, rot, float(d["pinch"]), float(d["roll"]), time.monotonic(),
                   curls=curls, pitch=pitch, yaw=yaw)


class OneEuro:
    """One Euro filter: heavy smoothing when still, little lag when moving fast."""

    def __init__(self, min_cutoff=1.2, beta=0.8, d_cutoff=1.0):
        self.min_cutoff, self.beta, self.d_cutoff = min_cutoff, beta, d_cutoff
        self.x = self.dx = self.t = None

    @staticmethod
    def _alpha(cutoff, dt):
        return 1 / (1 + 1 / (2 * np.pi * cutoff * dt))

    def __call__(self, x, t):
        x = np.asarray(x, float)
        if self.t is None or t - self.t > 0.3:
            self.x, self.dx, self.t = x, np.zeros_like(x), t
            return x
        dt = max(t - self.t, 1e-3)
        dx = (x - self.x) / dt
        self.dx = self.dx + self._alpha(self.d_cutoff, dt) * (dx - self.dx)
        cutoff = self.min_cutoff + self.beta * np.linalg.norm(self.dx)
        self.x = self.x + self._alpha(cutoff, dt) * (x - self.x)
        self.t = t
        return self.x


def orthonormal(R):
    u, _, vt = np.linalg.svd(R)
    if np.linalg.det(u @ vt) < 0:
        u[:, -1] *= -1
    return u @ vt


def hand_state(image_lm, world_lm, width, height, hfov_deg, stamp):
    """image_lm: (21,2) pixels in the mirrored image; world_lm: (21,3) MediaPipe metres."""
    f = width / 2 / np.tan(np.radians(hfov_deg) / 2)
    # depth: metric palm lengths (projected) against their length in pixels
    metric = sum(np.linalg.norm(world_lm[a, :2] - world_lm[b, :2]) for a, b in PALM_PAIRS)
    pixels = sum(np.linalg.norm(image_lm[a] - image_lm[b]) for a, b in PALM_PAIRS)
    z = f * metric / max(pixels, 1.0)
    u, v = image_lm[[0, 5, 17]].mean(axis=0)
    cam = np.array([(u - width / 2) * z / f, (v - height / 2) * z / f, z])
    pos = CAM2SIM @ cam
    pos[1] = -z  # nearer the camera = further forward

    pts = world_lm @ CAM2SIM.T
    fwd = pts[9] - pts[0]
    across = pts[5] - pts[17]
    fwd_norm = np.linalg.norm(fwd)
    fwd_u = fwd / max(fwd_norm, 1e-6)
    across = across - fwd_u * (across @ fwd_u)
    across = across / max(np.linalg.norm(across), 1e-6)
    rot = np.column_stack([across, fwd_u, np.cross(across, fwd_u)])

    palm_len = max(fwd_norm, 1e-4)
    pinch = np.linalg.norm(world_lm[4] - world_lm[8]) / palm_len
    axis = image_lm[9] - image_lm[0]
    roll = float(np.arctan2(axis[0], -axis[1]))

    # Wrist pitch (sagittal bend) and yaw (lateral bend)
    pitch = float(np.arctan2(fwd[1], fwd[2]))
    yaw = float(np.arctan2(fwd[0], np.sqrt(fwd[1]**2 + fwd[2]**2)))

    # Individual finger curls in [0.0 (open/straight), 1.0 (fully curled into fist)]
    # Tip distances normalized by palm length:
    d_idx = np.linalg.norm(world_lm[8] - world_lm[0]) / palm_len
    d_mid = np.linalg.norm(world_lm[12] - world_lm[0]) / palm_len
    d_rng = np.linalg.norm(world_lm[16] - world_lm[0]) / palm_len
    d_pnk = np.linalg.norm(world_lm[20] - world_lm[0]) / palm_len

    curl_idx = float(np.clip((1.75 - d_idx) / (1.75 - 0.75), 0.0, 1.0))
    curl_mid = float(np.clip((1.85 - d_mid) / (1.85 - 0.75), 0.0, 1.0))
    curl_rng = float(np.clip((1.75 - d_rng) / (1.75 - 0.75), 0.0, 1.0))
    curl_pnk = float(np.clip((1.55 - d_pnk) / (1.55 - 0.65), 0.0, 1.0))
    curls = np.array([curl_idx, curl_mid, curl_rng, curl_pnk], dtype=float)

    return HandState(pos, rot, float(pinch), roll, stamp, curls=curls, pitch=pitch, yaw=yaw)


def tune_camera(device):
    """Stop UVC webcams from dropping to ~7 fps in dim light."""
    if shutil.which("v4l2-ctl"):
        subprocess.run(["v4l2-ctl", "-d", f"/dev/video{device}", "-c", "exposure_dynamic_framerate=0"],
                       capture_output=True)


class CameraTracker:
    """Reads the webcam and runs MediaPipe in a background thread."""

    def __init__(self, device=0, width=640, height=480, hfov_deg=65.0, on_state=None):
        import mediapipe as mp
        from mediapipe.tasks import python as mp_tasks
        from mediapipe.tasks.python import vision

        if not MODEL.exists():
            raise SystemExit(f"Missing {MODEL}; run setup.sh")
        self.mp = mp
        self.landmarker = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
            base_options=mp_tasks.BaseOptions(model_asset_path=str(MODEL)),
            running_mode=vision.RunningMode.VIDEO, num_hands=1,
            min_hand_detection_confidence=0.5, min_tracking_confidence=0.5))
        tune_camera(device)
        self.cap = cv2.VideoCapture(device, cv2.CAP_V4L2)
        if not self.cap.isOpened():
            raise SystemExit(f"Cannot open camera {device}")
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.hfov, self.on_state = hfov_deg, on_state
        self.frame = np.zeros((height, width, 3), np.uint8)
        self.state = None
        self.points = None  # (21, 2) landmarks as fractions of the image, for previews
        self.seq = 0        # number of frames processed
        self.fps = 0.0
        self.dark = False
        self.error = None
        self._stop = False
        # Frames are grabbed on their own thread, so processing always gets the newest
        # one instead of waiting for the next (which halves the rate on slower CPUs).
        self._latest, self._new = None, threading.Condition()
        self._grabber = threading.Thread(target=self._grab, daemon=True)
        self._grabber.start()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _grab(self):
        while not self._stop:
            ok, frame = self.cap.read()
            with self._new:
                self._latest = (ok, frame, time.monotonic())
                self._new.notify()
            if not ok:
                time.sleep(0.05)

    def _run(self):
        pos_f, roll_f, pinch_f = OneEuro(), OneEuro(1.5, 0.5), OneEuro(3.0, 2.0)
        rot_f = OneEuro(1.5, 0.5)
        curls_f = OneEuro(2.0, 1.0)
        pitch_f = OneEuro(1.5, 0.5)
        yaw_f = OneEuro(1.5, 0.5)
        t0, last, ts_ms = time.monotonic(), time.monotonic(), 0
        while not self._stop:
            with self._new:
                if self._latest is None:
                    self._new.wait(0.5)
                item, self._latest = self._latest, None
            if item is None or not item[0]:
                self.error = "camera stopped delivering frames"
                self.state = None
                continue
            self.error = None
            _, frame, grabbed = item
            now = time.monotonic()
            self.fps = 0.9 * self.fps + 0.1 / max(now - last, 1e-3)
            last = now
            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            self.dark = frame[::16, ::16].mean() < 40
            ts_ms = max(ts_ms + 1, int((now - t0) * 1000))
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = self.landmarker.detect_for_video(
                self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb), ts_ms)
            state, points = None, None
            if res.hand_landmarks:
                img = np.array([[p.x * w, p.y * h] for p in res.hand_landmarks[0]])
                world = np.array([[p.x, p.y, p.z] for p in res.hand_world_landmarks[0]])
                s = hand_state(img, world, w, h, self.hfov, now)
                s.pos = pos_f(s.pos, now)
                s.rot = orthonormal(rot_f(s.rot, now))
                s.roll = float(roll_f(s.roll, now))
                s.pinch = float(pinch_f(s.pinch, now))
                s.curls = curls_f(s.curls, now)
                s.pitch = float(pitch_f(s.pitch, now))
                s.yaw = float(yaw_f(s.yaw, now))
                state = s
                points = img / [w, h]
                for a, b in BONES:
                    cv2.line(frame, img[a].astype(int).tolist(), img[b].astype(int).tolist(), (0, 220, 0), 2)
                cv2.line(frame, img[4].astype(int).tolist(), img[8].astype(int).tolist(), (0, 200, 255), 2)
            self.frame, self.state, self.points = frame, state, points
            self.seq += 1
            if state is not None and self.on_state:
                self.on_state(state)

    def read(self):
        s = self.state
        return s if s is not None and time.monotonic() - s.stamp < 0.2 else None

    def close(self):
        self._stop = True
        self._thread.join(timeout=2)
        self._grabber.join(timeout=2)
        self.cap.release()


class UdpHand:
    """Hand state streamed from another machine by remote_hand.py."""

    def __init__(self, port):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", port))
        self.sock.setblocking(False)
        self.state = None

    def read(self):
        while True:
            try:
                raw = self.sock.recv(4096)
            except BlockingIOError:
                break
            try:
                self.state = HandState.from_json(raw)
            except (ValueError, KeyError, TypeError):
                pass
        s = self.state
        return s if s is not None and time.monotonic() - s.stamp < 0.25 else None

    def close(self):
        self.sock.close()


class SshHand:
    """Starts remote_hand.py on another machine over SSH and reads its results.

    Needs key-based login; no network ports or firewall rules. Closing the
    connection stops the remote tracker and frees its camera.
    """

    def __init__(self, host, camera=0, hfov_deg=65.0, log="hp_camera.log"):
        remote = ("cd ~/hand_teleop && exec ~/envs/hand-teleop/bin/python -u remote_hand.py "
                  f"--stdout --camera {int(camera)} --hfov {float(hfov_deg)}")
        self.log = Path(log)
        self._log_file = open(self.log, "w")
        self.proc = subprocess.Popen(
            ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "-o", "ServerAliveInterval=2",
             "--", host, remote],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self._log_file, text=True)
        self.state = self.points = None
        self.fps, self.dark, self.last = 0.0, False, 0.0
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        for line in self.proc.stdout:
            try:
                d = json.loads(line)
                state = HandState.from_json(json.dumps(d["hand"])) if d["hand"] else None
                points = None if d["points"] is None else np.array(d["points"], float).reshape(21, 2)
                self.fps, self.dark = float(d["fps"]), bool(d["dark"])
            except (ValueError, KeyError, TypeError):
                continue
            self.state, self.points, self.last = state, points, time.monotonic()

    def read(self):
        s = self.state
        return s if s is not None and time.monotonic() - s.stamp < 0.25 else None

    def status(self):
        if self.proc.poll() is not None:
            return f"stopped (see {self.log.name})"
        if not self.last:
            return "starting..."
        if time.monotonic() - self.last > 1:
            return "no data"
        if self.dark:
            return "image is dark"
        return f"{'hand ok' if self.read() else 'no hand'}  {self.fps:.0f} fps"

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            self.proc.kill()
        self._log_file.close()
