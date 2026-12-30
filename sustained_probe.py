#!/usr/bin/env python3
"""Scratch sustained decoded-fps probe. Run inside VisionGraph checkout.

Discards warmup frames, then counts decoded frames in a fixed window.
Reports inter-arrival gaps so backlog bursts are visible.
"""
import argparse, json, statistics, sys, time, urllib.request
sys.path.insert(0, ".")
import sources
from corner_capture import channel_spread

def stats(hub):
    try:
        with urllib.request.urlopen(hub.rstrip("/")+"/api/camera/stats", timeout=5) as r:
            return json.load(r)
    except Exception:
        return {}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--hub-url", required=True)
    p.add_argument("--camera-id", required=True)
    p.add_argument("--res", required=True)
    p.add_argument("--mode", choices=["colour","mono","gl","raw"], required=True)
    p.add_argument("--warmup", type=float, default=5.0)
    p.add_argument("--seconds", type=float, default=60.0)
    p.add_argument("--fps", type=int, default=30)
    a=p.parse_args()
    base=a.hub_url.rstrip("/").replace("http://","ws://")
    if a.mode=="raw":
        url=f"{base}/gray-ws/{a.camera_id}?res={a.res}&fps={a.fps}"
        src=sources.RawGrayWebSocketSource(url)
    else:
        w,h=map(int,a.res.split("x")); bitrate=int(min(50_000_000,max(8_000_000,w*h*a.fps*0.09)))
        url=f"{base}/h264-ws/{a.camera_id}?res={a.res}&fps={a.fps}&bitrate={bitrate}"
        if a.mode in ("mono","gl"): url+=f"&grayscale={a.mode}"
        src=sources.h264_source(url, grayscale=False)
    arrivals=[]; spread=None; bright=None; first=None; measure_start=None; warm=0
    try:
        while True:
            frame=src.read()
            if frame is None: break
            now=time.monotonic()
            if first is None: first=now
            if measure_start is None:
                warm+=1
                if now-first>=a.warmup:
                    measure_start=now; arrivals=[]
                continue
            arrivals.append(now)
            if spread is None and len(arrivals)>10:
                spread=channel_spread(frame) if getattr(frame,"ndim",0)==3 else 0.0
                bright=float(frame.mean())
            if now-measure_start>=a.seconds: break
    finally:
        src.close()
    st=stats(a.hub_url); enc=st.get("encodedFps", st.get("currentFps"))
    elapsed=(arrivals[-1]-measure_start) if arrivals and measure_start else 0
    dec=len(arrivals)/elapsed if elapsed else 0
    gaps=[b-a for a,b in zip(arrivals,arrivals[1:])]
    verdict="ok"
    if enc and dec>float(enc)*1.15+1: verdict="INVALID backlog decoded>encoded"
    if enc and dec<float(enc)*0.8: verdict="DECODER LAG"
    print(json.dumps({"res":a.res,"mode":a.mode,"warmup_frames_discarded":warm,
      "frames":len(arrivals),"elapsed":round(elapsed,3),"enc_fps":enc,
      "dec_fps":round(dec,2),"spread":spread,"bright":bright,
      "gap_median_ms":round(statistics.median(gaps)*1000,2) if gaps else None,
      "gap_p95_ms":round(sorted(gaps)[int(len(gaps)*0.95)]*1000,2) if gaps else None,
      "pipeline":st.get("h264Pipeline"),"grayMode":st.get("grayscaleMode"),
      "locks":st.get("locksApplied"),"verdict":verdict}))
if __name__=="__main__": main()
