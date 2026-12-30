#!/usr/bin/env python3
"""Adaptive lag guard, phone-local only. No raw.
Ladder steps down res/fps until decoded keeps up: dec>=0.95*enc,
gap_p95 <= 2.5 frame intervals, last10 >=0.9*first10. Lag = INVALID,
wrong data worse than little data (Miguel rule 2026-12-30).
Usage phone: python3 lag_guard.py --hub-url http://127.0.0.1:8080 --camera-id 2 --mode gl --ladder 1920x1440@30,1440x1080@30,1280x720@30,960x720@30,960x720@20,640x480@20,640x480@15
TCL: --camera-id 0 --mode mono --torch on --ladder 1280x720@30,960x720@30,960x720@20,640x480@20,640x480@15,480x360@15
"""
import argparse, json, subprocess, sys
p=argparse.ArgumentParser(); p.add_argument('--hub-url',required=True); p.add_argument('--camera-id',required=True); p.add_argument('--mode',required=True); p.add_argument('--ladder',required=True); p.add_argument('--seconds',type=float,default=30); p.add_argument('--torch'); p.add_argument('--min-bright',type=float,default=0); p.add_argument('--probe',default='sustained_probe.py')
a=p.parse_args()
for step in a.ladder.split(','):
    res,fps=step.split('@'); fps=int(fps)
    cmd=[sys.executable,a.probe,'--hub-url',a.hub_url,'--camera-id',a.camera_id,'--res',res,'--mode',a.mode,'--fps',str(fps),'--warmup','5','--seconds',str(a.seconds),'--min-bright',str(a.min_bright),'--label',f'lagguard-{res}@{fps}']
    if a.torch: cmd+=['--torch',a.torch]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=a.seconds+90)
    try: d=json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: print(json.dumps({'step':step,'verdict':'INVALID no output','stderr':r.stderr[-300:]}),flush=True); continue
    enc,dec=d.get('enc_fps') or 0,d.get('dec_fps') or 0
    lag = (enc and dec < enc*0.95) or (d.get('gap_p95_ms') or 999) > 2500/fps or ((d.get('dec_fps_last10s') or 0) < 0.9*(d.get('dec_fps_first10s') or 1))
    d['lag_guard']='LAG INVALID step down' if lag else 'NO LAG candidate'
    print(json.dumps(d),flush=True)
    if not lag and d.get('verdict')=='ok':
        print(json.dumps({'selected':step,'rule':'phone-local no-lag'}),flush=True); break
