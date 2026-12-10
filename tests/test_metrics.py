import numpy as np
import pytest

from energytracker import brief, metrics, signals
from energytracker.cli import demo_brief, main


def test_wind_capacity_factor_curve():
    cf = metrics.wind_capacity_factor([0.0, 3.0, 12.0, 20.0, 25.0, 30.0])
    assert cf.tolist() == [0.0, 0.0, 1.0, 1.0, 0.0, 0.0]
    mid = float(metrics.wind_capacity_factor(8.0))
    assert mid == pytest.approx((8**3 - 3**3) / (12**3 - 3**3))
    ws = np.linspace(3, 12, 20)
    assert np.all(np.diff(metrics.wind_capacity_factor(ws)) > 0)


def test_net_load():
    assert metrics.net_load([50.0, 60.0], [10.0, 5.0], [5.0, 0.0]).tolist() == [35.0, 55.0]


def test_brief_uses_metric_wording():
    sig = signals.evaluate(streak=4, revision=-6.0, typical_change=3.0, model_revisions=[-6.0, -4.0, 1.0],
                           regime_change_pts=12.0, week2_share=0.7, airmass_share=0.8)
    text = brief.render(init_label="X", total=38, revision=-6, vs_consensus=None, vs_normal=-4,
                        where="ERCOT, days 3 to 5", signals=sig, next_run="12Z",
                        metric=metrics.METRICS["wind_cf"], horizon_label="5-day")
    assert "Call: calmer. Confidence: high." in text
    assert "- 5-day: 38 %. −6 vs prior run, −4 vs normal." in text


def test_cli_demo_for_every_metric(capsys):
    for key in metrics.METRICS:
        assert metrics.METRICS[key].up_word in demo_brief(key)
    assert main(["demo-brief", "--metric", "cdd"]) == 0
    assert "Call: hotter." in capsys.readouterr().out
