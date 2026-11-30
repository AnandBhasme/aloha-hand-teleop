"""Run on the second laptop: track a hand there and stream it to the sim machine.

    python remote_hand.py --host <sim machine IP>

Use it as the only hand source (teleop.py --source udp) or as a side camera that
supplies accurate forward/back motion (teleop.py --side right|left).
Only landmark-derived numbers are sent, never video.

teleop.py --hp user@host starts this file over SSH with --stdout, in which case
nothing needs to be run by hand here.
"""
import argparse
import json
import os
import socket
import sys
import threading
import time

import cv2

from tracker import CameraTracker

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--host", help="send UDP to this address")
p.add_argument("--stdout", action="store_true", help="write results to stdout (used over SSH)")
p.add_argument("--port", type=int, default=5005)
p.add_argument("--camera", type=int, default=0)
p.add_argument("--hfov", type=float, default=65.0)
p.add_argument("--no-preview", action="store_true")
args = p.parse_args()
if bool(args.host) == args.stdout:
    p.error("give exactly one of --host or --stdout")

if args.stdout:
    cam = CameraTracker(args.camera, hfov_deg=args.hfov)
    closed = threading.Event()
    # stdin reaching end-of-file means the SSH connection is gone: release the camera
    threading.Thread(target=lambda: (sys.stdin.read(), closed.set()), daemon=True).start()
    seq = 0
    try:
        while not closed.wait(0.005):
            if cam.seq == seq:
                continue
            seq = cam.seq
            state, points = cam.state, cam.points
            print(json.dumps({"hand": json.loads(state.to_json()) if state else None,
                              "points": None if points is None else points.round(3).ravel().tolist(),
                              "fps": round(cam.fps, 1), "dark": bool(cam.dark)}), flush=True)
    except (BrokenPipeError, KeyboardInterrupt):
        pass
    cam.close()
    os._exit(0)

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
cam = CameraTracker(args.camera, hfov_deg=args.hfov,
                    on_state=lambda s: sock.sendto(s.to_json(), (args.host, args.port)))
print(f"Streaming to {args.host}:{args.port}. Ctrl+C (or q in the preview) to stop.")
try:
    while True:
        if args.no_preview:
            time.sleep(1)
            print(f"\rfps {cam.fps:4.1f}  hand {'yes' if cam.read() else 'no '}", end="", flush=True)
            continue
        view = cam.frame.copy()
        msg = "TOO DARK" if cam.dark else ("hand ok" if cam.read() else "no hand")
        cv2.putText(view, f"{msg}  {cam.fps:.0f} fps", (10, 28), 0, 0.8, (0, 255, 255), 2)
        cv2.imshow("remote hand", view)
        if cv2.waitKey(30) & 0xFF == ord("q"):
            break
except KeyboardInterrupt:
    pass
finally:
    cam.close()
