"""Two-camera angle calibration for hand teleoperation.

Measures the angle and cross-talk between the front camera (ASUS) and
side camera (HP), decoupling left/right motion from forward/back motion.

Usage:
    ./run.sh calibrate --side right --hp overhead@192.168.0.17
"""
import argparse
import json
import os
import time
from pathlib import Path

import cv2
import numpy as np

from tracker import BONES, CameraTracker, SshHand, UdpHand

ROOT = Path(__file__).resolve().parent
WINDOW = "camera calibration"


def text(img, s, org, color=(255, 255, 255), scale=0.6, thickness=1):
    cv2.putText(img, s, (org[0] + 1, org[1] + 1), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thickness + 1, cv2.LINE_AA)
    cv2.putText(img, s, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def draw_side_preview(canvas, side, box_xywh):
    x, y, w, h = box_xywh
    box = np.full((h, w, 3), 30, np.uint8)
    if side.points is not None and side.read() is not None:
        pts = (side.points * [w, h]).astype(int)
        for a, b in BONES:
            cv2.line(box, pts[a].tolist(), pts[b].tolist(), (0, 220, 0), 1)
        # Draw palm center
        palm = pts[[0, 5, 17]].mean(axis=0).astype(int)
        cv2.circle(box, tuple(palm), 4, (0, 255, 255), -1)
    text(box, f"HP: {side.status()}", (8, 20), scale=0.45, color=(200, 200, 200))
    canvas[y:y + h, x:x + w] = box


def fit_line(x, y):
    """Linear regression y = a * x + b, returning (a, b, r_squared)."""
    if len(x) < 10:
        return 0.0, 0.0, 0.0
    x, y = np.asarray(x, float), np.asarray(y, float)
    dx = x - x.mean()
    dy = y - y.mean()
    sxx = np.sum(dx * dx)
    syy = np.sum(dy * dy)
    sxy = np.sum(dx * dy)
    if sxx < 1e-6:
        return 0.0, 0.0, 0.0
    a = sxy / sxx
    b = y.mean() - a * x.mean()
    r2 = (sxy * sxy) / (sxx * syy) if syy > 1e-6 else 0.0
    return a, b, r2


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--camera", type=int, default=0, help="front camera device index")
    p.add_argument("--side", choices=["right", "left"], default="right",
                   help="side camera placement relative to you")
    p.add_argument("--hp", metavar="USER@HOST", default="overhead@192.168.0.17",
                   help="SSH host for the HP side camera")
    p.add_argument("--port", type=int, default=5005)
    p.add_argument("--hfov", type=float, default=65.0)
    p.add_argument("--out", default=str(ROOT / "calibration.json"), help="output calibration file")
    args = p.parse_args()

    print(f"Connecting to front camera {args.camera} and HP camera via {args.hp}...")
    front = CameraTracker(args.camera, hfov_deg=args.hfov)
    side = SshHand(args.hp, hfov_deg=args.hfov, log=ROOT / "hp_camera.log") if args.hp else UdpHand(args.port)
    sign = -1.0 if args.side == "right" else 1.0

    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW, 1100, 680)

    # Calibration state machine:
    # 0: WAITING_HAND
    # 1: HOLD_STILL (2.5s) -> collect baseline & static orientation
    # 2: SWIPE_LR (4.0s)   -> move left/right, measure alpha (leakage)
    # 3: SWIPE_FB (4.0s)   -> move forward/back, verify beta & sign
    # 4: COMPLETE          -> live test mode & accept/save
    state = 0
    stage_start = 0.0

    lr_front_x = []
    lr_side_x = []
    fb_front_y = []
    fb_side_x = []

    alpha = 0.0
    beta = 1.0
    angle_deg = 90.0
    r2_lr = 0.0
    rot_angle_deg = 90.0

    ref_front = None
    ref_side = None

    FRAMES_NEEDED = 75  # ~2.5 to 3 seconds at 25-30 fps

    try:
        while True:
            t_now = time.monotonic()
            h = front.read()
            s = side.read()
            both_seen = (h is not None) and (s is not None)

            # Build UI Canvas
            canvas = np.zeros((680, 1100, 3), np.uint8)

            # Left side: Front camera feed
            front_view = front.frame.copy()
            h_f, w_f = front_view.shape[:2]
            front_small = cv2.resize(front_view, (640, 480))
            canvas[120:600, 30:670] = front_small
            cv2.rectangle(canvas, (30, 120), (670, 600), (80, 80, 80), 1)

            # Right side: Side preview box in top corner
            draw_side_preview(canvas, side, (710, 120, 350, 260))
            cv2.rectangle(canvas, (710, 120), (1060, 380), (80, 80, 80), 1)

            # Header Banner
            text(canvas, "CAMERA ANGLE CALIBRATION", (30, 45), color=(0, 255, 255), scale=0.9, thickness=2)
            sub = f"Front: ASUS (/dev/video{args.camera})  |  Side: HP ({args.side} side @ {args.hp})"
            text(canvas, sub, (30, 80), color=(180, 180, 180), scale=0.55)

            # Bottom status banner
            fps_str = f"Front: {front.fps:.0f} fps  |  HP: {side.fps:.0f} fps"
            text(canvas, fps_str, (30, 640), color=(150, 150, 150), scale=0.5)

            # Calibration Logic
            if state == 0:
                # WAITING_HAND
                msg = "Waiting for hand in view of BOTH cameras..."
                color = (0, 165, 255)
                if both_seen:
                    msg = "Hand detected in both! Hold hand steady and press SPACE to start"
                    color = (0, 255, 0)
                text(canvas, msg, (710, 420), color=color, scale=0.55, thickness=1)
                text(canvas, "Press SPACE to begin", (710, 460), color=(255, 255, 255), scale=0.7, thickness=2)

            elif state == 1:
                # HOLD_STILL
                dur = t_now - stage_start
                prog = min(dur / 2.0, 1.0)
                text(canvas, "STEP 1: HOLD HAND STEADY", (710, 420), color=(0, 255, 255), scale=0.65, thickness=2)
                text(canvas, "Keep hand open facing ASUS...", (710, 455), color=(220, 220, 220), scale=0.55)

                # Progress bar
                cv2.rectangle(canvas, (710, 480), (1050, 500), (60, 60, 60), -1)
                cv2.rectangle(canvas, (710, 480), (710 + int(340 * prog), 500), (0, 255, 0), -1)

                if both_seen:
                    # Estimate orientation yaw angle
                    R_rel = s.rot @ h.rot.T
                    # Yaw angle in horizontal plane
                    yaw = np.arctan2(R_rel[0, 1], R_rel[0, 0])
                    rot_angle_deg = abs(np.degrees(yaw))
                    ref_front = h.pos.copy()
                    ref_side = s.pos.copy()

                if prog >= 1.0:
                    state = 2
                    stage_start = time.monotonic()
                    lr_front_x.clear()
                    lr_side_x.clear()

            elif state == 2:
                # SWIPE_LR
                dur = t_now - stage_start
                prog = min(dur / 4.0, 1.0)
                text(canvas, "STEP 2: SWIPE LEFT <---> RIGHT", (710, 420), color=(0, 255, 255), scale=0.65, thickness=2)
                text(canvas, "Move across front screen smoothly", (710, 450), color=(220, 220, 220), scale=0.52)
                text(canvas, "(keep forward/back steady)", (710, 475), color=(180, 180, 0), scale=0.52)

                cv2.rectangle(canvas, (710, 495), (1050, 515), (60, 60, 60), -1)
                cv2.rectangle(canvas, (710, 495), (710 + int(340 * prog), 515), (0, 255, 255), -1)

                if both_seen:
                    dx_f = h.pos[0] - ref_front[0]
                    dx_s = sign * (s.pos[0] - ref_side[0])
                    lr_front_x.append(dx_f)
                    lr_side_x.append(dx_s)

                if prog >= 1.0 and len(lr_front_x) >= 20:
                    slope, _, r2 = fit_line(lr_front_x, lr_side_x)
                    alpha = slope
                    r2_lr = r2
                    state = 3
                    stage_start = time.monotonic()
                    fb_front_y.clear()
                    fb_side_x.clear()

            elif state == 3:
                # SWIPE_FB
                dur = t_now - stage_start
                prog = min(dur / 4.0, 1.0)
                text(canvas, "STEP 3: SWIPE FORWARD <---> BACK", (710, 420), color=(0, 255, 255), scale=0.65, thickness=2)
                text(canvas, "Move toward/away from front screen", (710, 450), color=(220, 220, 220), scale=0.52)
                text(canvas, "(keep left/right steady)", (710, 475), color=(180, 180, 0), scale=0.52)

                cv2.rectangle(canvas, (710, 495), (1050, 515), (60, 60, 60), -1)
                cv2.rectangle(canvas, (710, 495), (710 + int(340 * prog), 515), (0, 255, 255), -1)

                if both_seen:
                    dy_f = h.pos[1] - ref_front[1]
                    dx_s = sign * (s.pos[0] - ref_side[0])
                    fb_front_y.append(dy_f)
                    fb_side_x.append(dx_s)

                if prog >= 1.0 and len(fb_side_x) >= 20:
                    # Calculate angle
                    # alpha = cos(theta) (leakage ratio)
                    # beta = sin(theta) = sqrt(max(0.05, 1 - alpha^2))
                    clamped_alpha = np.clip(abs(alpha), 0.0, 0.95)
                    angle_rad = np.arccos(clamped_alpha)
                    angle_deg = float(np.degrees(angle_rad))
                    beta = float(np.sin(angle_rad))
                    state = 4

            elif state == 4:
                # COMPLETE & LIVE TEST
                text(canvas, "CALIBRATION COMPLETE!", (710, 415), color=(0, 255, 0), scale=0.75, thickness=2)
                text(canvas, f"Measured Angle: {angle_deg:.1f} deg", (710, 450), color=(255, 255, 255), scale=0.7, thickness=2)
                text(canvas, f"Leakage (alpha): {alpha:+.3f}  (R^2={r2_lr:.2f})", (710, 480), color=(200, 200, 200), scale=0.55)
                text(canvas, f"Forward gain (beta): {beta:.3f}", (710, 505), color=(200, 200, 200), scale=0.55)

                # Real-time decoupled verification indicators
                if both_seen and ref_front is not None and ref_side is not None:
                    dx_f = h.pos[0] - ref_front[0]
                    dx_s = sign * (s.pos[0] - ref_side[0])
                    # Clean decoupled forward/back
                    dy_decoupled = (dx_s - alpha * dx_f) / beta

                    # Draw motion meters
                    text(canvas, "Test: Move left/right -> Forward bar should stay near 0", (710, 540), color=(0, 255, 255), scale=0.45)

                    # Bar 1: Left/Right
                    cv2.rectangle(canvas, (710, 555), (1050, 570), (40, 40, 40), -1)
                    center_x = 880
                    val_x = np.clip(int(dx_f * 500), -160, 160)
                    cv2.rectangle(canvas, (center_x, 555), (center_x + val_x, 570), (255, 100, 100), -1)
                    text(canvas, f"Left/Right: {dx_f*100:+.1f}cm", (710, 550), color=(200, 200, 200), scale=0.4)

                    # Bar 2: Decoupled Forward/Back
                    cv2.rectangle(canvas, (710, 595), (1050, 610), (40, 40, 40), -1)
                    val_y = np.clip(int(dy_decoupled * 500), -160, 160)
                    cv2.rectangle(canvas, (center_x, 595), (center_x + val_y, 610), (100, 255, 100), -1)
                    text(canvas, f"Decoupled Fwd/Back: {dy_decoupled*100:+.1f}cm", (710, 590), color=(200, 200, 200), scale=0.4)

                text(canvas, "ENTER: Save & Exit  |  r: Retry  |  q: Quit", (710, 640), color=(0, 255, 255), scale=0.55)

            cv2.imshow(WINDOW, canvas)
            key = cv2.waitKey(20) & 0xFF

            if key in (ord("q"), 27):
                print("Calibration cancelled by user.")
                break
            elif key == ord(" ") and state == 0 and both_seen:
                state = 1
                stage_start = time.monotonic()
            elif key == ord("r"):
                state = 0
                print("Retrying calibration...")
            elif key in (13, 10) and state == 4:
                # Save calibration result
                calib = {
                    "angle_deg": round(angle_deg, 2),
                    "alpha": round(float(alpha), 4),
                    "beta": round(float(beta), 4),
                    "side": args.side,
                    "r2": round(float(r2_lr), 3),
                    "calibrated_at": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                out_path = Path(args.out)
                with open(out_path, "w") as f:
                    json.dump(calib, f, indent=2)
                print(f"\n[OK] Calibration saved to {out_path}:")
                print(json.dumps(calib, indent=2))
                break

    finally:
        front.close()
        side.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
