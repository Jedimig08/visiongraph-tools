# Design notes (tools only, main push needs Miguel approval)

## Benchmark selection + per-camera config
- Score valid cells by pixels x actual decoded fps; real-gray (gl/mono, spread<=2) preferred over colour; lag/backlog/dark/CameraX/fake-gray invalid, never tuned to pass.
- Per-camera config keyed by camera ID: stream setup, per-resolution mode table, bootstrap scale. Current machine_config single camera_id is the gap.
- Default must be calibration-feasible, not just highest pixels >15fps (transport_check.py:258-279 known bug).

## Calibration bootstrap ladder
- Downscaled bootstrap scale ladder + full-resolution corner refinement/validation; preferred bootstrap scale per camera; ArUco IDs remain identity source; setup stays variable.

## Lens distortion
- Missing everywhere; blocks valid training data. Calibrate per camera/resolution, store with per-camera config, apply before pose.

## Sentinel / false-square
- Current 1 corner/15 frames, threshold max(12,2% diag) ~88px at 4K is too forgiving. Tighten + scene-change guard before autonomous movement; geometric IDs by position need false-square rejection.
