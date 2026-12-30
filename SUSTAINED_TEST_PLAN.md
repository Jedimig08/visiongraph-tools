# Sustained test plan (proposal for Miguel's go-ahead)
Status: proposal, not Miguel's decision. No long runs until Miguel sets priorities.
Order: 1 clean TCL decoded table 640x480/960x720/1280x720/1920x1080 x colour/mono/GL/raw cooldowns; 2 Galaxy 1920x1440 GL then 1440x1080/960x720 GL/colour alternating; 3 benchmark-default candidates real-gray+calibration-feasible only; 4 background-load then up to 5h soak chosen candidate only.
Tiers ~60s/~10min/~1h/up to 5h final only. One clean run per phone, CommandHub foreground, TCL torch on/off, sustained_probe discard warmup/backlog, main repo clean.
Per-run table scoped: phone,res,mode,duration,enc/dec fps,B vs T step,p95,dropped,spread,brightness,calibration lock/loss,thermal drift,bugs. Decoded>encoded invalid.
