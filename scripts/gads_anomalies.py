"""Detect day-level anomalies in campaign metrics.

Pull daily campaign metrics for the last N days, compute a trailing
mean and standard deviation per campaign per metric, and flag any day
whose z-score exceeds a threshold. Returns the list of anomalies so
the agent layer can decide whether to surface them.

This is intentionally simple — a 14-observation baseline and a 2.0 z-score
default. Useful for "what happened on Tuesday" investigations and as
a daily monitor.
"""

from __future__ import annotations

import argparse
import statistics
import sys
from datetime import date, timedelta

import gads_client
import gads_errors
import gads_utils

METRICS = ("cost_micros", "conversions", "clicks", "impressions")


class _Examples:
    def __init__(self, limit: int):
        self.limit = limit
        self.items: list[dict] = []
        self.total = 0

    def add(self, item: dict) -> None:
        self.total += 1
        if len(self.items) < self.limit:
            self.items.append(item)

    def result(self) -> dict:
        return {"total": self.total, "items": self.items}


def _query(start: str, end: str) -> str:
    return f"""
        SELECT
          campaign.id,
          campaign.name,
          segments.date,
          metrics.cost_micros,
          metrics.clicks,
          metrics.impressions,
          metrics.conversions
        FROM campaign
        WHERE segments.date BETWEEN '{start}' AND '{end}'
          AND campaign.status = 'ENABLED'
        ORDER BY campaign.id, segments.date
    """


def detect(customer_id: str, days: int = 30, z_threshold: float = 2.0,
           baseline_days: int = 14, *, diagnostic_limit: int = 50) -> dict:
    start, end = gads_utils.date_range(days)
    rows = gads_client.search_stream(customer_id, _query(start, end))

    by_campaign: dict[str, list[dict]] = {}
    for row in rows:
        cid = row.get("campaign", {}).get("id")
        if not cid:
            continue
        by_campaign.setdefault(cid, []).append(row)

    anomalies: list[dict] = []
    gaps = _Examples(diagnostic_limit)
    flat = _Examples(diagnostic_limit)
    # GAQL orders campaigns by numeric ID and each campaign by date.
    for cid, series in by_campaign.items():
        series.sort(key=lambda r: r.get("segments", {}).get("date", ""))
        name = series[0].get("campaign", {}).get("name", cid)
        dates = [date.fromisoformat(row["segments"]["date"]) for row in series]
        for before, after in zip(dates, dates[1:]):
            missing = (after - before).days - 1
            if missing > 0:
                gaps.add({"campaign_id": cid, "campaign_name": name,
                          "start": (before + timedelta(days=1)).isoformat(),
                          "end": (after - timedelta(days=1)).isoformat(), "missing_days": missing})
        anomalies.extend(_scan_campaign(name, cid, series, z_threshold, baseline_days, flat))

    summary = f"{len(anomalies)} day-level anomalies across {len(by_campaign)} campaigns"
    if flat.total or gaps.total:
        summary += (f". Unscored changes from a flat baseline: {flat.total}. "
                    f"Internal date gaps (activity unknown): {gaps.total}.")

    return {
        "customer_id": customer_id,
        "date_range": {"start": start, "end": end},
        "z_threshold": z_threshold,
        "baseline_days": baseline_days,
        "anomalies": anomalies,
        "diagnostics": {"flat_baseline_changes": flat.result(), "date_gaps": gaps.result()},
        "summary": summary,
    }


def _scan_campaign(name: str, cid: str, series: list[dict],
                   z_threshold: float, baseline_days: int, flat: _Examples) -> list[dict]:
    out: list[dict] = []
    # Build per-metric series in date order
    for metric in METRICS:
        values: list[float] = []
        for row in series:
            m = row.get("metrics", {}).get(metric)
            values.append(float(m or 0))
        for i, value in enumerate(values):
            if i < baseline_days:
                continue
            window = values[i - baseline_days:i]
            mean = statistics.fmean(window)
            stdev = statistics.pstdev(window) or 0.0
            if stdev == 0 and value == window[0]:
                continue
            z = (value - mean) / stdev if stdev else None
            if z is not None and abs(z) < z_threshold:
                continue
            item = {
                "campaign_id": cid,
                "campaign_name": name,
                "date": series[i].get("segments", {}).get("date"),
                "metric": metric,
                "value": value if metric != "cost_micros" else gads_utils.micros_to_currency(value),
                "baseline_mean": mean if metric != "cost_micros" else gads_utils.micros_to_currency(mean),
                "direction": "up" if value > mean else "down",
            }
            if z is None:
                flat.add(item)
            else:
                out.append({**item, "z_score": round(z, 2)})
    return out


@gads_errors.cli
def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--customer", required=True)
    p.add_argument("--days", type=int, default=30)
    p.add_argument("--baseline-days", type=int, default=14)
    p.add_argument("--z", type=float, default=2.0)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    cid = gads_utils.normalize_customer_id(args.customer)
    result = detect(cid, args.days, args.z, args.baseline_days)
    gads_utils.emit(result, args.json)
    if not args.json:
        diagnostics = result["diagnostics"]
        for key, columns in (
            ("flat_baseline_changes", ["campaign_name", "date", "metric", "baseline_mean", "value"]),
            ("date_gaps", ["campaign_name", "start", "end", "missing_days"]),
        ):
            group = diagnostics[key]
            if group["items"]:
                print(f"\n{key} ({len(group['items'])} of {group['total']}):")
                print(gads_utils.table(group["items"], columns))
    return 0


if __name__ == "__main__":
    sys.exit(main())
