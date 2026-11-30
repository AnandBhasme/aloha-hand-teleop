"""Teleoperate the simulated arm with one hand and record demonstrations.

Keys (click the window first):
    SPACE      engage / pause the arm (clutch: move your hand freely while paused)
    ENTER      save this episode now
    BACKSPACE  throw this episode away and reset
    m          toggle manual actuator mode (finger curls & wrist bends)
    j          cycle mapping modes: ee (Cartesian IK) <-> manual <-> joints
    o          orientation: easy (twist only) <-> full 3-axis
    + / -      motion gain
    q / ESC    quit
Successful episodes are saved automatically.
"""
import argparse
import json
import os
import time
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")

import cv2
import mujoco
import numpy as np

from mapping import Mapper
from recorder import Recorder
from sim import CONTROL_HZ, ROOT, PickPlaceEnv
from tracker import BONES, CameraTracker, SshHand, UdpHand

WINDOW = "hand teleop"


def text(img, s, org, color=(255, 255, 255), scale=0.55):
    # offset shadow at equal weight: OpenCV 5 changes glyph widths with thickness
    cv2.putText(img, s, (org[0] + 1, org[1] + 1), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.putText(img, s, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv2.LINE_AA)


class SideDepth:
    """Take forward/back motion from a side camera's sideways motion.

    Compensates for non-90 degree camera angles by subtracting out the
    front-camera left/right cross-talk.
    """

    def __init__(self, main, side, which, calib_path=None, angle_deg=None):
        self.main, self.side = main, side
        self.sign = -1.0 if which == "right" else 1.0
        self.side_ok = False
        self.alpha = 0.0
        self.beta = 1.0
        self.angle_deg = 90.0

        if calib_path and Path(calib_path).exists():
            try:
                with open(calib_path) as f:
                    d = json.load(f)
                self.alpha = float(d.get("alpha", 0.0))
                self.beta = float(d.get("beta", 1.0))
                self.angle_deg = float(d.get("angle_deg", 90.0))
                print(f"[SideDepth] Loaded calibration from {calib_path}: angle={self.angle_deg:.1f}°, alpha={self.alpha:+.3f}, beta={self.beta:.3f}")
            except Exception as e:
                print(f"[SideDepth] Warning: Failed to load calibration {calib_path}: {e}")
        elif angle_deg is not None:
            self.angle_deg = float(angle_deg)
            rad = np.radians(self.angle_deg)
            self.beta = float(np.sin(rad))
            self.alpha = float(np.cos(rad)) if which == "right" else float(-np.cos(rad))
            print(f"[SideDepth] Using manual angle={self.angle_deg:.1f}°: alpha={self.alpha:+.3f}, beta={self.beta:.3f}")

    def read(self):
        h, s = self.main.read(), self.side.read()
        self.side_ok = s is not None
        if h is None or s is None:
            return None
        pos = h.pos.copy()
        s_raw = self.sign * s.pos[0]
        # Decouple forward/back motion from sideways leakage:
        pos[1] = (s_raw - self.alpha * h.pos[0]) / self.beta
        return type(h)(pos, h.rot, h.pinch, h.roll, h.stamp,
                       curls=h.curls, pitch=h.pitch, yaw=h.yaw)


def side_preview(view, side):
    """Draw what the side camera sees (landmarks only) in a corner of the webcam view."""
    w, h = 240, 180
    box = np.full((h, w, 3), 30, np.uint8)
    if side.points is not None and side.read() is not None:
        pts = (side.points * [w, h]).astype(int)
        for a, b in BONES:
            cv2.line(box, pts[a].tolist(), pts[b].tolist(), (0, 220, 0), 1)
    text(box, "side: " + side.status(), (6, 16), scale=0.42)
    view[-h:, -w:] = box


def drop_marker(env, scene):
    """Dot on the table under the gripper plus a thin plumb line, for judging position.

    Added to the operator's views only; the recorded camera images never contain it.
    """
    pos, _ = env.ee_pose()
    foot = np.array([pos[0], pos[1], 0.002])
    for size, centre, rgba in [([0.012, 0.001, 0], foot, [0.1, 0.4, 1.0, 0.9]),
                               ([0.0012, pos[2] / 2, 0], (pos + foot) / 2, [0.1, 0.4, 1.0, 0.5])]:
        if scene.ngeom >= scene.maxgeom:
            return
        mujoco.mjv_initGeom(scene.geoms[scene.ngeom], mujoco.mjtGeom.mjGEOM_CYLINDER,
                            np.array(size, float), np.array(centre, float), np.eye(3).ravel(),
                            np.array(rgba, np.float32))
        scene.ngeom += 1


def compose(env, renderer, cam_view, lines, border):
    views = []
    for name in ("operator", "side"):
        renderer.update_scene(env.data, camera=name)
        drop_marker(env, renderer.scene)
        views.append(cv2.cvtColor(renderer.render(), cv2.COLOR_RGB2BGR))
    main, side = views
    text(main, "from your seat", (10, 470))
    inset = cv2.resize(side, (400, 300))
    text(inset, "side view", (8, 290))
    webcam = cv2.resize(cam_view, (400, 300))
    column = np.vstack([webcam, inset])
    big = cv2.resize(main, (800, 600))
    canvas = np.hstack([big, column])
    for i, (s, color) in enumerate(lines):
        text(canvas, s, (12, 26 + 24 * i), color, 0.6)
    if border:
        cv2.rectangle(canvas, (0, 0), (799, 599), border, 6)
    return canvas


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--source", choices=["camera", "udp"], default="camera",
                   help="udp: take the hand from remote_hand.py on another machine")
    p.add_argument("--side", choices=["right", "left"],
                   help="a second camera on your right/left side gives depth")
    p.add_argument("--hp", metavar="USER@HOST",
                   help="start the second camera on this machine over SSH (needs --side)")
    p.add_argument("--port", type=int, default=5005)
    p.add_argument("--hfov", type=float, default=65.0, help="webcam horizontal field of view, degrees")
    p.add_argument("--mode", choices=["ee", "joints", "manual"], default="ee",
                   help="ee: Cartesian IK | manual: independent finger/wrist actuators | joints: legacy spatial")
    p.add_argument("--orientation", choices=["easy", "full"], default="easy")
    p.add_argument("--gain", type=float, default=1.3)
    p.add_argument("--data", default=str(ROOT / "data" / "demos"))
    p.add_argument("--max-seconds", type=float, default=40)
    p.add_argument("--calib", default=str(ROOT / "calibration.json"),
                   help="path to calibration.json (defaults to ROOT/calibration.json if it exists)")
    p.add_argument("--angle", type=float, default=None,
                   help="override camera angle in degrees (e.g. 68)")
    args = p.parse_args()
    if args.source == "udp" and args.side:
        p.error("--side needs the local camera as the main source")
    if args.hp and not args.side:
        p.error("--hp needs --side right or --side left: where that laptop is relative to you")

    env = PickPlaceEnv()
    mapper = Mapper(env, args.mode, args.orientation, args.gain)
    recorder = Recorder(env, args.data)
    renderer = mujoco.Renderer(env.model, 480, 640)

    camera = remote = None
    if args.source == "camera":
        camera = CameraTracker(args.camera, hfov_deg=args.hfov)
        source = camera
        if args.side:
            if args.hp:
                remote = SshHand(args.hp, hfov_deg=args.hfov, log=ROOT / "hp_camera.log")
            calib_file = args.calib if (args.calib and Path(args.calib).exists()) else None
            source = SideDepth(camera, remote or UdpHand(args.port), args.side,
                               calib_path=calib_file, angle_deg=args.angle)
    else:
        source = UdpHand(args.port)

    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW, 1200, 600)

    wanted = False  # user pressed SPACE
    action = env.ctrl_action()
    message, message_until = "press SPACE with your hand in view", time.monotonic() + 6
    period, tick, loop_hz = 1 / CONTROL_HZ, time.monotonic(), float(CONTROL_HZ)

    def say(s, seconds=3):
        nonlocal message, message_until
        message, message_until = s, time.monotonic() + seconds
        print(s)

    def finish(success):
        nonlocal wanted, action
        wanted = False
        mapper.release()
        n = len(recorder)
        if n >= CONTROL_HZ:  # rendering the camera images takes a few seconds
            notice = np.zeros((600, 1200, 3), np.uint8)
            text(notice, "saving demo...", (460, 300), scale=1.2)
            cv2.imshow(WINDOW, notice)
            cv2.waitKey(1)
        path = recorder.save(success, {"mode": mapper.mode, "orientation": mapper.orientation,
                                       "depth": "side camera" if args.side else args.source})
        say(f"saved {path.name} ({n / CONTROL_HZ:.1f}s, {'success' if success else 'NOT successful'})"
            if path else "too short, not saved")
        env.reset()
        action = env.ctrl_action()

    try:
        while True:
            start = time.monotonic()
            hand = source.read()
            if wanted and hand is not None:
                if not mapper.engaged:
                    mapper.engage(hand)
                action = mapper(hand)
                recorder.add(action)
            elif mapper.engaged:
                mapper.release()  # hand lost: hold, re-anchor when it returns
            info = env.step(action)

            if info["success"] and len(recorder):
                finish(True)
            elif len(recorder) >= args.max_seconds * CONTROL_HZ:
                recorder.clear()
                wanted = False
                mapper.release()
                env.reset()
                action = env.ctrl_action()
                say("time limit: episode discarded")

            if not wanted:
                status, color = "PAUSED", (0, 200, 255)
            elif hand is None:
                status, color = "HAND NOT SEEN - holding", (0, 0, 255)
            else:
                status, color = "REC", (80, 255, 80)
            if mapper.mode == "manual":
                lines = [
                    (f"{status}  {len(recorder) / CONTROL_HZ:4.1f}s   demos: {recorder.count()}", color),
                    (f"MANUAL MODE (spatial movement ignored)  gain {mapper.gain:.1f}  {loop_hz:.0f} Hz", (0, 255, 255)),
                    ("Waist:Yaw | Shldr:Index | Elb:Middle | Roll:Ring | Wrist:Tilt/Twist | Grip:Pinch", (220, 220, 220)),
                ]
            else:
                lines = [
                    (f"{status}  {len(recorder) / CONTROL_HZ:4.1f}s   demos: {recorder.count()}", color),
                    (f"{mapper.mode} / {mapper.orientation}  gain {mapper.gain:.1f}  {loop_hz:.0f} Hz"
                     + (f"  cam {camera.fps:.0f} fps" if camera else "  (remote hand)"), (230, 230, 230)),
                ]
            if isinstance(source, SideDepth):
                side_status = f"side camera ok ({source.angle_deg:.0f}° calib)" if source.angle_deg != 90 else "side camera ok"
                lines.append((side_status, (80, 255, 80)) if source.side_ok
                             else ("side camera: no hand / no packets", (0, 0, 255)))
            if info["grasp"]:
                lines.append(("GRASP", (80, 255, 80)))
            if info["arm_table"]:
                lines.append(("arm touching table", (0, 0, 255)))
            if camera and camera.dark:
                lines.append(("camera image is dark: uncover lens / add light", (0, 0, 255)))
            if camera and camera.error:
                lines.append((camera.error, (0, 0, 255)))
            if time.monotonic() < message_until:
                lines.append((message, (255, 255, 0)))

            if camera:
                cam_view = camera.frame.copy()
                if remote:
                    side_preview(cam_view, remote)
            else:
                cam_view = np.zeros((480, 640, 3), np.uint8)
                text(cam_view, "hand from network: " + ("ok" if hand else "waiting"), (60, 240), scale=0.9)
            border = (0, 0, 255) if info["arm_table"] else (80, 255, 80) if info["grasp"] else None
            cv2.imshow(WINDOW, compose(env, renderer, cam_view, lines, border))

            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27) or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                break
            elif key == ord(" "):
                wanted = not wanted
                mapper.release()
            elif key == 13:
                finish(env.max_stage == 4)
            elif key == 8:
                recorder.clear()
                wanted = False
                mapper.release()
                env.reset()
                action = env.ctrl_action()
                say("discarded")
            elif key == ord("o"):
                mapper.orientation = "full" if mapper.orientation == "easy" else "easy"
                mapper.release()
            elif key == ord("m"):
                mapper.mode = "manual" if mapper.mode != "manual" else "ee"
                mapper.release()
                say(f"mode: {mapper.mode}")
            elif key == ord("j"):
                modes = ["ee", "manual", "joints"]
                mapper.mode = modes[(modes.index(mapper.mode) + 1) % len(modes)]
                mapper.release()
                say(f"mode: {mapper.mode}")
            elif key in (ord("+"), ord("=")):
                mapper.gain = min(mapper.gain + 0.1, 3.0)
                mapper.release()
            elif key == ord("-"):
                mapper.gain = max(mapper.gain - 0.1, 0.4)
                mapper.release()

            time.sleep(max(0.0, period - (time.monotonic() - start)))
            now = time.monotonic()
            loop_hz = 0.95 * loop_hz + 0.05 / max(now - tick, 1e-3)
            tick = now
    finally:
        if camera:
            camera.close()
        if remote:
            remote.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
