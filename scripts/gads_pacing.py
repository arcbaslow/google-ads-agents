"""Closed-day spend for currently enabled campaigns. Budget fields are snapshots."""

from __future__ import annotations

import argparse
import calendar
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import gads_brandguard
import gads_client
import gads_errors
import gads_utils

ACCOUNT = "SELECT customer.time_zone, customer.currency_code FROM customer LIMIT 1"
QUERY = """
    SELECT
      campaign.id,
      campaign.name,
      campaign.status,
      campaign_budget.id,
      campaign_budget.amount_micros,
      campaign_budget.period,
      campaign_budget.explicitly_shared,
      campaign_budget.reference_count,
      metrics.cost_micros,
      segments.date
    FROM campaign
    WHERE campaign.status = 'ENABLED'
      AND segments.date BETWEEN '{start}' AND '{end}'
"""


def _basis(budget, owners):
    if budget.get("period") == "CUSTOM_PERIOD":
        return "custom_period"
    if budget.get("period") != "DAILY" or not budget.get("id"):
        return "unknown_budget"
    references = int(budget.get("reference_count") or 0)
    if budget.get("explicitly_shared") or references > 1 or len(owners[budget["id"]]) > 1:
        return "shared_budget"
    if references != 1 or budget.get("explicitly_shared") is not False:
        return "unknown_membership"
    if int(budget.get("amount_micros") or 0) <= 0:
        return "missing_daily_amount"
    return "history_unverified"


def analyze(customer_id: str) -> dict:
    metadata = gads_client.search_stream(customer_id, ACCOUNT)
    account = metadata[0].get("customer", {}) if metadata else {}
    zone = account.get("time_zone")
    currency = account.get("currency_code") or None
    result = {
        "customer_id": customer_id, "time_zone": zone, "currency_code": currency,
        "as_of": None, "days_elapsed": None, "days_in_month": None,
        "pacing_status": "unscored", "campaigns": [], "findings": [],
    }
    try:
        today = datetime.now(ZoneInfo(zone or "")).date()
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        return {**result, "summary": "Pacing unavailable: unknown account time zone."}

    elapsed = today.day - 1
    result.update(days_elapsed=elapsed, days_in_month=calendar.monthrange(today.year, today.month)[1])
    if not elapsed:
        return {**result, "summary": "Pacing unavailable: no closed days this month."}

    start = today.replace(day=1).isoformat()
    end = (today - timedelta(days=1)).isoformat()
    result.update(as_of=end, date_range={"start": start, "end": end})
    rows = gads_client.search_stream(customer_id, QUERY.format(start=start, end=end))
    rules = gads_brandguard.load_rules()
    shares = gads_brandguard.brand_shares(customer_id, rules)

    grouped = defaultdict(list)
    owners = defaultdict(set)
    for row in rows:
        cid = row["campaign"]["id"]
        grouped[cid].append(row)
        owners[row.get("campaign_budget", {}).get("id")].add(cid)

    for cid, observations in grouped.items():
        name = observations[0]["campaign"].get("name")
        budget = observations[0].get("campaign_budget", {})
        if any(row.get("campaign_budget", {}) != budget for row in observations):
            budget = {}
            reason = "inconsistent_budget"
        else:
            reason = _basis(budget, owners)
        costs = [int(row.get("metrics", {}).get("cost_micros", 0)) for row in observations]
        # Current ownership and amount cannot establish historical membership or rate.
        daily = None
        if reason == "history_unverified" and currency:
            daily = gads_utils.micros_to_currency(budget["amount_micros"])
        result["campaigns"].append({
            "campaign_id": cid, "campaign_name": name,
            **gads_brandguard.classify(name, cid, shares, rules),
            "budget_id": budget.get("id"), "period": budget.get("period"),
            "mtd_spend": gads_utils.micros_to_currency(sum(costs)),
            "days_with_spend": sum(cost > 0 for cost in costs),
            "unscored_reason": reason, "daily_budget": daily,
            "mtd_if_current_rate_unchanged": daily * elapsed if daily else None,
            "expected_mtd": None, "projected_eom": None, "target_eom": None, "delta_pct": None,
        })

    items = result["campaigns"]
    items.sort(key=lambda item: -item["mtd_spend"])
    brand_count = sum(1 for item in items if item["brand"])
    result["summary"] = (
        f"{len(items)} enabled campaigns observed ({brand_count} brand), "
        f"MTD through {end} ({zone}, {currency or 'currency unknown'}). "
        "Pacing unscored: budget and membership history unverified."
    )
    return result


@gads_errors.cli
def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--customer", required=True)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    cid = gads_utils.normalize_customer_id(args.customer)
    gads_utils.emit(analyze(cid), args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
