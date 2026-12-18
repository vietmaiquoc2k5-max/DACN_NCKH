"""Exercise real OpenCV background subtraction on a sequence, without model weights."""
import numpy as np

from baselines.baseline_b1 import RuleBasedFireSmokeDetector


def test_static_sign_is_suppressed_but_moving_color_survives() -> None:
    """A static orange distractor must disappear only in the temporal mode."""
    motion = RuleBasedFireSmokeDetector(use_motion=True)
    color = RuleBasedFireSmokeDetector(use_motion=False)
    still = np.zeros((96, 192, 3), np.uint8)
    still[20:60, 10:50] = (10, 140, 250)
    for _ in range(40):
        motion.detect(still)
    assert any(d["class_name"] == "fire" for d in color.detect(still))
    assert not motion.detect(still)
    for x in (65, 100, 135):
        frame = still.copy()
        frame[20:60, x:x+30] = (10, 140, 250)
        fire = [d for d in motion.detect(frame) if d["class_name"] == "fire"]
        assert len(fire) == 1
        assert fire[0]["box"][0] >= 60
        assert fire[0]["box"][0] < x + 15 < fire[0]["box"][2]
