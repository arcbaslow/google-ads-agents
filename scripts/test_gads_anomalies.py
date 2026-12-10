"""Anomaly z-score logic — no API calls."""

from __future__ import annotations

import json
import sys

import gads_anomalies
import pytest


def _series(campaign_id, campaign_name, values_by_metric):
    """Build daily rows for one campaign."""
    rows = []
    days = max(len(v) for v in values_by_metric.values())
    for i in range(days):
        m = {}
        for metric, vals in values_by_metric.items():
            m[metric] = vals[i] if i < len(vals) else 0
        rows.append({
            "campaign": {"id": campaign_id, "name": campaign_name},
            "segments": {"date": f"2025-01-{i+1:02d}"},
            "metrics": m,
        })
    return rows


def test_no_anomalies_in_stable_series(monkeypatch):
    rows = _series("1", "Stable", {
        "cost_micros":   [10_000_000] * 20,
        "clicks":        [10] * 20,
        "impressions":   [1000] * 20,
        "conversions":   [1.0] * 20,
    })
    monkeypatch.setattr(gads_anomalies.gads_client, "search_stream",
                        lambda cid, q: rows)
    out = gads_anomalies.detect("123", days=20, baseline_days=14, z_threshold=2.0)
    assert out["anomalies"] == []
    assert all(group == {"total": 0, "items": []} for group in out["diagnostics"].values())


def test_spike_is_caught(monkeypatch):
    rows = _series("1", "Spiky", {
        "cost_micros":   [10_000_000] * 14 + [100_000_000] * 6,
        "clicks":        [10] * 20,
        "impressions":   [1000] * 20,
        "conversions":   [1.0] * 20,
    })
    monkeypatch.setattr(gads_anomalies.gads_client, "search_stream",
                        lambda cid, q: rows)
    out = gads_anomalies.detect("123", days=20, baseline_days=14, z_threshold=2.0)
    cost_anoms = [a for a in out["anomalies"] if a["metric"] == "cost_micros"]
    assert len(cost_anoms) >= 1
    assert cost_anoms[0]["direction"] == "up"
    # values in dollars
    assert cost_anoms[0]["value"] == 100.0


def test_drop_is_caught(monkeypatch):
    rows = _series("1", "Dropper", {
        "cost_micros":   [10_000_000] * 14 + [100_000] * 6,
        "clicks":        [10] * 20,
        "impressions":   [1000] * 20,
        "conversions":   [1.0] * 20,
    })
    monkeypatch.setattr(gads_anomalies.gads_client, "search_stream",
                        lambda cid, q: rows)
    out = gads_anomalies.detect("123", days=20, baseline_days=14, z_threshold=2.0)
    cost_anoms = [a for a in out["anomalies"] if a["metric"] == "cost_micros"]
    assert any(a["direction"] == "down" for a in cost_anoms)


def test_zero_stdev_baseline_is_ignored(monkeypatch):
    """All-zeros baseline should not blow up with divide-by-zero."""
    rows = _series("1", "Quiet", {
        "cost_micros":   [0] * 20,
        "clicks":        [0] * 20,
        "impressions":   [0] * 20,
        "conversions":   [0.0] * 20,
    })
    monkeypatch.setattr(gads_anomalies.gads_client, "search_stream",
                        lambda cid, q: rows)
    out = gads_anomalies.detect("123", days=20, baseline_days=14, z_threshold=2.0)
    assert out["anomalies"] == []


@pytest.mark.parametrize("as_json", [True, False])
def test_cli_reports_single_flat_change(monkeypatch, capsys, as_json):
    rows = _series("1", "Stable", {"cost_micros": [10_000_000] * 14 + [100_000_000]})
    monkeypatch.setattr(gads_anomalies.gads_client, "search_stream", lambda cid, q: rows)
    args = ["gads_anomalies.py", "--customer", "1234567890"]
    monkeypatch.setattr(sys, "argv", args + (["--json"] if as_json else []))
    assert gads_anomalies.main() == 0
    output = capsys.readouterr().out
    if as_json:
        result = json.loads(output)
        assert result["anomalies"] == []
        assert result["diagnostics"]["flat_baseline_changes"] == {
            "total": 1, "items": [{"campaign_id": "1", "campaign_name": "Stable",
                                   "date": "2025-01-15", "metric": "cost_micros",
                                   "value": 100.0, "baseline_mean": 10.0, "direction": "up"}]}
    else:
        assert "0 day-level anomalies" in output and "changes from a flat baseline: 1" in output
        assert "2025-01-15" in output and "cost_micros" in output


def test_internal_gap_and_returned_zero_conversion(monkeypatch):
    rows = _series("1", "Active", {"clicks": [10] * 4, "conversions": [2, 0, 0, 5]})
    del rows[1]
    monkeypatch.setattr(gads_anomalies.gads_client, "search_stream", lambda cid, q: rows[::-1])
    result = gads_anomalies.detect("123", baseline_days=2)
    assert result["diagnostics"]["date_gaps"] == {
        "total": 1, "items": [{"campaign_id": "1", "campaign_name": "Active",
                               "start": "2025-01-02", "end": "2025-01-02", "missing_days": 1}]}
    assert result["diagnostics"]["flat_baseline_changes"]["total"] == 0
    assert [(a["date"], a["metric"], a["baseline_mean"], a["z_score"])
            for a in result["anomalies"]] == [("2025-01-04", "conversions", 1, 4)]
