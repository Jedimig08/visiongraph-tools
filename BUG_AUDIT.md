# Bug audit — measurement path (Jorge's Muse, 2026-12-30)
Scope: sustained_probe.py + transport_check.py/machine_config.py read-only. KNOWN = already tracked.
1 sustained_probe stats only after close -> poll during run [FIXED in probe above]
2 sustained_probe no CameraX/mismatch verdict [FIXED]
3 sustained_probe single-sample spread/brightness [FIXED periodic median/max]
4 sustained_probe no stall timeout [PARTIAL: gap detection, blocking read needs source timeout]
5 raw verdict always ok [FIXED separate]
6 decoded fps overestimate [FIXED (n-1)/(last-first)]
7 KNOWN transport_check default highest pixels >15fps, no calibration-feasible real-gray preference
8 transport_check no warmup/backlog discard, decoded>encoded not invalidated
9 transport_check colour valid despite stats unavailable/mismatch
10 transport_check single-sample spread/brightness
11 KNOWN per-camera config not keyed by camera ID
12 subset benchmark can silently change default mode
13 docs drift: VisionGraph/README.md:137-138 "tests all three detection geometric mode at 30 FPS"; CommandHub/README.md:236,320 CameraX wording, no Camera2 vs Camera2-primary now
choose_mode check: fake gray spread>MAX_GRAY_SPREAD=2.0 (corner_capture.py:44) cannot win; partial <=2.0 can; colour unverified can win.
Design order: 1 benchmark/per-camera, 2 calibration bootstrap ladder, 3 lens distortion then sentinel/false-square.
