"""Conversion action inventory and health checks."""

from __future__ import annotations

import argparse
import sys

import gads_client
import gads_errors
import gads_query
import gads_utils

UPLOAD_QUERY = """
    SELECT offline_conversion_upload_client_summary.client,
      offline_conversion_upload_client_summary.status,
      offline_conversion_upload_client_summary.alerts,
      offline_conversion_upload_client_summary.last_upload_date_time,
      offline_conversion_upload_client_summary.total_event_count,
      offline_conversion_upload_client_summary.successful_event_count,
      offline_conversion_upload_client_summary.pending_event_count,
      offline_conversion_upload_client_summary.daily_summaries
    FROM offline_conversion_upload_client_summary
"""


def upload_diagnostics(customer_id: str) -> dict:
    customer_id = gads_utils.normalize_customer_id(customer_id)
    return {"customer_id": customer_id,
            "upload_diagnostics": gads_client.search_stream(customer_id, UPLOAD_QUERY),
            "limitations": [
                "Recent offline import diagnostics by client; no rows does not establish healthy tracking.",
                "Not a test of browser events, runtime consent or enhanced-conversions-for-leads health.",
            ]}

def list_conversion_actions(customer_id: str) -> dict:
    rows = gads_client.search_stream(customer_id, gads_query.conversion_actions())
    primary = [r for r in rows if r.get("conversion_action", {}).get("primary_for_goal")]
    return {
        "customer_id": customer_id,
        "conversion_actions": rows,
        "summary": {
            "total": len(rows),
            "primary_for_goal": len(primary),
        },
    }


def health(customer_id: str) -> dict:
    data = list_conversion_actions(customer_id)
    findings = []
    if data["summary"]["total"] == 0:
        findings.append({
            "severity": "critical",
            "code": "no_conversion_actions",
            "message": "No conversion actions defined.",
        })
    elif data["summary"]["primary_for_goal"] == 0:
        findings.append({
            "severity": "info",
            "code": "no_primary_conversion",
            "message": "No conversion action in the inventory is marked Primary.",
        })
    data["summary"]["campaign_bidding_eligibility"] = "unverified"
    data["findings"] = findings
    return data


@gads_errors.cli
def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--customer", required=True)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--health", action="store_true")
    mode.add_argument("--diagnostics", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    cid = gads_utils.normalize_customer_id(args.customer)
    data = (upload_diagnostics(cid) if args.diagnostics
            else health(cid) if args.health else list_conversion_actions(cid))
    gads_utils.emit(data, args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
