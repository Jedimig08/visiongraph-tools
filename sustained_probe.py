#!/usr/bin/env python3
"""Scratch sustained decoded-fps probe. Run inside VisionGraph checkout.

Discards warmup frames, then counts decoded frames in a fixed window.
Reports inter-arrival gaps so backlog bursts are visible.
Stats are polled during the run (not after close), spread/brightness are
sampled periodically, and CameraX fallback / mode mismatch / fake gray
invalidate a cell instead of passing as real gray.
"""
import argparse, datetime, json, platform, socket, statistics, sys, threading, time, urllib.parse, urllib.request
sys.path.insert(0, ".")
import sources
from corner_capture import MAX_GRAY_SPREAD, channel_spread

def stats(hub):
    try:
        with urllib.request.urlopen(hub.rstrip("/")+"/api/camera/stats", timeout=5) as r:
            data = json.load(r)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}

def verdict_for(mode, spread_max, st, enc, dec, stalled=False):
    if stalled:
        return "STALL no frames within stall timeout"
    if mode == "raw":
        return "raw ok (no encoded comparison)"
    pipeline = str(st.get("h264Pipeline") or "")
    if "camerax" in pipeline.lower():
        return "INVALID CameraX fallback"
    reported = st.get("grayscaleMode")
    if mode in ("mono", "gl"):
        if spread_max is None:
            return "INVALID unmeasured gray"
        if spread_max > MAX_GRAY_SPREAD:
            return f"INVALID NOT GRAY spread_max {spread_max:.1f}"
        if reported and reported != mode:
            return f"INVALID mode mismatch stats={reported}"
    if mode == "colour" and reported and reported not in ("color","off"):
        return f"INVALID mode mismatch stats={reported}"
    if not st:
        return "INVALID stats unavailable"
    if enc and dec > float(enc) * 1.15 + 1:
        return "INVALID backlog decoded>encoded"
    if enc and dec < float(enc) * 0.8:
        return "DECODER LAG"
    return "ok"

def window_fps(arrivals, start, end):
    pts = [t for t in arrivals if start <= t < end]
    if len(pts) < 2:
        return None
    return round((len(pts) - 1) / (pts[-1] - pts[0]), 2)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--hub-url", required=True)
    p.add_argument("--camera-id", required=True)
    p.add_argument("--res", required=True)
    p.add_argument("--mode", choices=["colour", "mono", "gl", "raw"], required=True)
    p.add_argument("--warmup", type=float, default=5.0)
    p.add_argument("--seconds", type=float, default=60.0)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--min-bright", type=float, default=0)
    p.add_argument("--torch", choices=["on","off"])
    p.add_argument("--torch-delay", type=float, default=0, help="apply torch this many seconds after stream starts (sequence B)")
    p.add_argument("--label", default="")
    p.add_argument("--stall-timeout", type=float, default=10.0, help="max gap between frames before marking STALL")
    a = p.parse_args()
    base = a.hub_url.rstrip("/").replace("https://", "wss://").replace("http://", "ws://")
    camera = urllib.parse.quote(str(a.camera_id), safe="")
    if a.mode == "raw":
        url = f"{base}/gray-ws/{camera}?res={a.res}&fps={a.fps}"
        src = sources.RawGrayWebSocketSource(url)
    else:
        w, h = map(int, a.res.split("x"))
        bitrate = int(min(50_000_000, max(8_000_000, w * h * a.fps * 0.09)))
        url = f"{base}/h264-ws/{camera}?res={a.res}&fps={a.fps}&bitrate={bitrate}"
        if a.mode in ("mono", "gl"):
            url += f"&grayscale={a.mode}"
        src = sources.h264_source(url, grayscale=False)
    def apply_torch():
        req=urllib.request.Request(a.hub_url.rstrip("/")+"/api/camera/control?torch="+("true" if a.torch=="on" else "false"), method="POST")
        urllib.request.urlopen(req, timeout=5).read()
    if a.torch and a.torch_delay>0:
        threading.Timer(a.torch_delay, lambda: apply_torch()).start()
    elif a.torch:
        try:
            apply_torch()
        except Exception as e:
            print(json.dumps({"res":a.res,"mode":a.mode,"verdict":f"INVALID torch control failed {e}"})); return
    arrivals = []; spreads = []; brights = []
    first = None; measure_start = None; warm = 0
    st = {}; stalled = False; last_frame_at = None
    stats_history = []; stop_poll = threading.Event()
    def poll_stats():
        nonlocal st
        while not stop_poll.is_set():
            fetched = stats(a.hub_url)
            if fetched:
                st = fetched
                stats_history.append({"t": round(time.monotonic(),3), "enc": fetched.get("encodedFps"), "grayMode": fetched.get("grayscaleMode"), "pipeline": fetched.get("h264Pipeline"), "streaming": fetched.get("streaming"), "lastFrameAgeMs": fetched.get("lastFrameAgeMs")})
            stop_poll.wait(1.0)
    poller = threading.Thread(target=poll_stats, daemon=True); poller.start()
    try:
        while True:
            frame = src.read()
            if frame is None:
                break
            now = time.monotonic()
            if last_frame_at is not None and now - last_frame_at > a.stall_timeout:
                stalled = True
                break
            last_frame_at = now
            if first is None:
                first = now
            if measure_start is None:
                warm += 1
                if now - first >= a.warmup:
                    measure_start = now; arrivals = []
                continue
            arrivals.append(now)
            if len(arrivals) % 30 == 1:
                spreads.append(channel_spread(frame) if getattr(frame, "ndim", 0) == 3 else 0.0)
                brights.append(float(frame.mean()))
            if now - measure_start >= a.seconds:
                break
    finally:
        stop_poll.set(); poller.join(timeout=2); src.close()
    enc = st.get("encodedFps", st.get("currentFps"))
    try:
        enc = float(enc) if enc is not None else None
    except (TypeError, ValueError):
        enc = None
    elapsed = (arrivals[-1] - arrivals[0]) if len(arrivals) >= 2 else 0
    dec = (len(arrivals) - 1) / elapsed if elapsed else 0
    gaps = [b - a_ for a_, b in zip(arrivals, arrivals[1:])]
    spread_max = max(spreads) if spreads else None
    verdict = verdict_for(a.mode, spread_max, st, enc, dec, stalled)
    if len(arrivals) < 2: verdict = "INVALID empty/short run"
    bright_med = statistics.median(brights) if brights else None
    if a.min_bright and (bright_med is None or bright_med < a.min_bright): verdict = f"INVALID dark bright_median={bright_med} < {a.min_bright}"
    print(json.dumps({
        "scope": {"host": socket.gethostname(), "python": platform.python_version(), "hub_url": a.hub_url, "camera_id": a.camera_id, "target_fps": a.fps, "seconds": a.seconds, "warmup": a.warmup, "torch_delay": a.torch_delay, "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat()},
        "stats_history": stats_history,
        "label": a.label, "res": a.res, "mode": a.mode, "torch": a.torch, "stats": st, "warmup_frames_discarded": warm,
        "frames": len(arrivals), "elapsed": round(elapsed, 3),
        "enc_fps": enc, "dec_fps": round(dec, 2),
        "dec_fps_first10s": window_fps(arrivals, arrivals[0], arrivals[0] + 10) if arrivals else None,
        "dec_fps_last10s": window_fps(arrivals, arrivals[-1] - 10, arrivals[-1] + 1) if arrivals else None,
        "spread_median": round(statistics.median(spreads), 3) if spreads else None,
        "spread_max": round(spread_max, 3) if spread_max is not None else None,
        "bright_median": round(statistics.median(brights), 2) if brights else None,
        "gap_median_ms": round(statistics.median(gaps) * 1000, 2) if gaps else None,
        "gap_p95_ms": round(sorted(gaps)[min(len(gaps) - 1, int(len(gaps) * 0.95))] * 1000, 2) if gaps else None,
        "pipeline": st.get("h264Pipeline"), "grayMode": st.get("grayscaleMode"),
        "locks": st.get("locksApplied"), "verdict": verdict}))

if __name__ == "__main__":
    main()
