#!/usr/bin/env python3
"""Alternating candidate soak. Run in VisionGraph checkout on phone.
Example Galaxy: python3 soak_runner.py --hub-url http://127.0.0.1:8080 --camera-id 2 --cells 1920x1440:gl,960x720:gl --minutes 10 --cpu-load 1
TCL: --camera-id 0 --cells 1280x720:mono,960x720:mono --torch on --min-bright 20
"""
import argparse, json, subprocess, sys, time, multiprocessing
def burn():
    x=0
    while True: x=(x+1)%1000000
p=argparse.ArgumentParser(); p.add_argument('--hub-url',required=True); p.add_argument('--camera-id',required=True); p.add_argument('--cells',required=True); p.add_argument('--minutes',type=float,default=10); p.add_argument('--cell-seconds',type=float,default=120); p.add_argument('--cpu-load',type=int,default=0); p.add_argument('--torch'); p.add_argument('--torch-delay',type=float,default=0); p.add_argument('--min-bright',type=float,default=0); p.add_argument('--probe',default='sustained_probe.py')
a=p.parse_args(); cells=[c.split(':') for c in a.cells.split(',')]
ctx=multiprocessing.get_context('fork')
workers=[ctx.Process(target=burn,daemon=True) for _ in range(a.cpu_load)]
[w.start() for w in workers]
end=time.monotonic()+a.minutes*60; i=0
try:
 while time.monotonic()<end:
  res,mode=cells[i%len(cells)]; i+=1
  cmd=[sys.executable,a.probe,'--hub-url',a.hub_url,'--camera-id',a.camera_id,'--res',res,'--mode',mode,'--warmup','5','--seconds',str(min(a.cell_seconds,max(10,end-time.monotonic()))),'--min-bright',str(a.min_bright),'--label',f'soak{i}']
  if a.torch: cmd += ['--torch',a.torch,'--torch-delay',str(a.torch_delay)]
  print(json.dumps({'event':'cell_start','i':i,'res':res,'mode':mode,'t':time.time()}),flush=True)
  try:
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=a.cell_seconds+60)
   print(r.stdout.strip() or json.dumps({'verdict':'INVALID no output','stderr':r.stderr[-500:]}),flush=True)
  except subprocess.TimeoutExpired:
   print(json.dumps({'res':res,'mode':mode,'verdict':'INVALID timeout/stall'}),flush=True)
  time.sleep(5)
finally:
 [w.terminate() for w in workers]
