import numpy as np

from lightaudit.config import Config, real_panel
from lightaudit.regions import auto_exclude


def _scene(top_rgb):
    rng = np.random.default_rng(0)
    H, W = 120, 160
    rgb = np.zeros((H, W, 3), np.float32)
    ramp = np.linspace(0, 0.1, H // 2)[:, None, None]
    rgb[: H // 2] = np.asarray(top_rgb, np.float32) + ramp  # smooth sky-like gradient
    rgb[H // 2:] = 0.4 + 0.25 * rng.random((H - H // 2, W, 1))  # textured ground
    labels = np.zeros((H, W), np.int32)
    labels[: H // 2], labels[H // 2:] = 1, 2
    meta = [dict(id=1, name="region 1", source="sam", excluded=False), dict(id=2, name="region 2", source="sam", excluded=False)]
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8), labels, meta


def test_blue_sky_is_excluded_ground_is_not():
    rgb, labels, meta = _scene((0.3, 0.55, 0.8))
    out = {m["id"]: m for m in auto_exclude(rgb, labels, meta, Config())}
    assert out[1]["excluded"] and out[1]["exclude_reason"] == "looks like sky"
    assert not out[2]["excluded"]


def test_smooth_red_wall_at_top_is_kept():
    rgb, labels, meta = _scene((0.7, 0.25, 0.2))
    out = {m["id"]: m for m in auto_exclude(rgb, labels, meta, Config())}
    assert not out[1]["excluded"]


def test_real_photo_settings():
    cfg = real_panel(Config())
    assert cfg.shadow_levels_max == 1.0  # several-lights shadow test off on real photos
    assert cfg.kde_h == 22.0 and cfg.tau_panel == 2.14
