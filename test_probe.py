import sys, types
sys.modules.setdefault("sources", types.ModuleType("sources"))
cc = types.ModuleType("corner_capture"); cc.MAX_GRAY_SPREAD = 2.0; cc.channel_spread = lambda f: 0.0
sys.modules.setdefault("corner_capture", cc)
from sustained_probe import verdict_for, window_fps
def test_fake_gray_invalid(): assert "NOT GRAY" in verdict_for("mono", 47.0, {"grayscaleMode":"mono"}, 30, 30)
def test_unmeasured_gray_invalid(): assert "unmeasured" in verdict_for("gl", None, {"grayscaleMode":"gl"}, 30, 30)
def test_camerax_invalid(): assert "CameraX" in verdict_for("gl", 0.0, {"h264Pipeline":"CameraX","grayscaleMode":"gl"}, 30, 30)
def test_backlog_invalid(): assert "backlog" in verdict_for("gl", 0.0, {"grayscaleMode":"gl"}, 20, 30)
def test_lag(): assert verdict_for("gl", 0.0, {"grayscaleMode":"gl"}, 30, 20) == "DECODER LAG"
def test_ok_real_gray(): assert verdict_for("gl", 0.0, {"grayscaleMode":"gl"}, 30, 30) == "ok"
def test_window_fps(): assert window_fps([0,0.5,1.0],0,2)==2.0
def test_window_empty(): assert window_fps([],0,2) is None
