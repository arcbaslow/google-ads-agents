"""Offline pacing contract through the adapter, CLI and registered MCP tool."""

import asyncio
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from unittest.mock import patch

import gads_mcp
import gads_pacing
from mcp.server.fastmcp import FastMCP


def rows(cid="1", cost=10_000, name="Generic", **budget):
    return [{
        "campaign": {"id": cid, "name": name, "status": "ENABLED"},
        "campaign_budget": {
            "id": "7", "period": "DAILY", "amount_micros": "10000000000",
            "reference_count": "1", "explicitly_shared": False, **budget,
        },
        "metrics": {"cost_micros": str(cost * 1_000_000)},
        "segments": {"date": f"2026-10-{day:02}"},
    } for day in range(1, 21)]


class PacingTests(unittest.TestCase):
    def setUp(self):
        self.account = {"time_zone": "Asia/Almaty", "currency_code": "KZT"}
        self.data = rows()
        self.now = datetime(2026, 10, 20, 20, tzinfo=timezone.utc)
        clock = patch.object(gads_pacing, "datetime")
        clock.start().now.side_effect = lambda zone: self.now.astimezone(zone)
        self.addCleanup(clock.stop)
        transport = patch.object(gads_pacing.gads_client, "search_stream", side_effect=self.search)
        self.search_mock = transport.start()
        self.addCleanup(transport.stop)

    def search(self, customer, query):
        if "FROM customer" in query:
            return [{"customer": self.account}]
        self.assertIn("BETWEEN '2026-10-01' AND '2026-10-20'", query)
        self.assertIn("campaign_budget.id", query)
        self.assertIn("campaign.status = 'ENABLED'", query)
        return self.data

    def report(self):
        out = gads_pacing.analyze("1234567890")
        self.assertEqual(out["pacing_status"], "unscored")
        self.assertEqual(out["findings"], [])
        for item in out["campaigns"]:
            for key in ("expected_mtd", "projected_eom", "target_eom", "delta_pct"):
                self.assertIsNone(item[key])
        return out

    def test_constant_daily_control_cli(self):
        stdout = io.StringIO()
        with patch.object(sys, "argv", ["pacing", "--customer", "123-456-7890", "--json"]), redirect_stdout(stdout):
            self.assertEqual(gads_pacing.main(), 0)
        out = json.loads(stdout.getvalue())
        self.assertEqual(out["as_of"], "2026-10-20")
        self.assertEqual(out["days_elapsed"], 20)
        self.assertIn("KZT", out["summary"])
        self.assertIn("unscored", out["summary"])
        item, = out["campaigns"]
        self.assertEqual(item["mtd_spend"], 200_000)
        self.assertEqual(item["mtd_if_current_rate_unchanged"], 200_000)
        self.assertEqual(item["unscored_reason"], "history_unverified")
        self.assertFalse(item["brand"])

    def test_shared_sign_reversal_and_registered_tool_limit(self):
        # Even contradictory single-owner metadata cannot justify two full budgets.
        self.data = rows("1", 6000) + rows("2", 6000)
        items = self.report()["campaigns"]
        self.assertEqual([i["mtd_spend"] for i in items], [120_000, 120_000])
        self.assertTrue(all(i["unscored_reason"] == "shared_budget" for i in items))
        self.assertTrue(all(i["daily_budget"] is None for i in items))
        server = FastMCP("test")
        gads_mcp.register(server, provider_factory=lambda profile: object())
        _, result = asyncio.run(server.call_tool("anomalies_and_pacing", {
            "customer_id": "1234567890", "check": "pacing", "limit": 1,
        }))
        self.assertFalse(result["complete"])
        self.assertEqual(result["pacing"]["total"], 2)
        self.assertEqual(result["pacing"]["currency_code"], "KZT")
        self.assertEqual(result["pacing"]["campaigns"], items[:1])

    def test_paused_member_absent_and_brand_tag_preserved(self):
        self.data = rows(name="Search Brand", explicitly_shared=True)
        item, = self.report()["campaigns"]
        self.assertTrue(item["brand"])
        self.assertEqual(item["unscored_reason"], "shared_budget")
        self.assertIsNone(item["mtd_if_current_rate_unchanged"])

    def test_current_rate_cannot_establish_history(self):
        self.data = rows(cost=7500, amount_micros="5000000000")
        item, = self.report()["campaigns"]
        self.assertEqual(item["mtd_spend"], 150_000)
        self.assertEqual(item["mtd_if_current_rate_unchanged"], 100_000)
        for row in self.data[:10]:
            row["campaign_budget"]["amount_micros"] = "10000000000"
        item, = self.report()["campaigns"]
        self.assertEqual(item["unscored_reason"], "inconsistent_budget")
        self.assertIsNone(item["daily_budget"])

    def test_unsupported_snapshots_keep_cost(self):
        for budget in ({"period": "CUSTOM_PERIOD", "total_amount_micros": "8000000"},
                       {"period": "UNKNOWN"}, {"amount_micros": 0}, {"reference_count": "2"},
                       {"explicitly_shared": None}, {"id": None}, {}):
            with self.subTest(budget=budget):
                self.data = rows()
                for row in self.data:
                    if budget:
                        row["campaign_budget"].update(budget)
                    else:
                        del row["campaign_budget"]
                item, = self.report()["campaigns"]
                self.assertEqual(item["mtd_spend"], 200_000)
                self.assertIsNone(item["mtd_if_current_rate_unchanged"])

    def test_brand_by_search_terms(self):
        rules = gads_pacing.gads_brandguard.load_rules()
        rules["brand_terms"] = {"1234567890": ["acme"]}
        terms = [{"campaign": {"id": "1"}, "search_term_view": {"search_term": "acme bank"},
                  "metrics": {"clicks": 9}},
                 {"campaign": {"id": "1"}, "search_term_view": {"search_term": "bank"},
                  "metrics": {"clicks": 1}}]
        self.search_mock.side_effect = lambda c, q: terms if "search_term_view" in q else self.search(c, q)
        with (patch.object(gads_pacing.gads_brandguard, "load_rules", return_value=rules),
              patch.object(gads_pacing.gads_utils, "cache_get", return_value=None),
              patch.object(gads_pacing.gads_utils, "cache_set")):
            item, = self.report()["campaigns"]
        self.assertTrue(item["brand"])
        self.assertEqual(item["brand_reason"], "search_terms")
        self.assertEqual(item["brand_share"], 0.9)

    def test_unknown_currency(self):
        del self.account["currency_code"]
        out = self.report()
        self.assertIsNone(out["currency_code"])
        self.assertIn("currency unknown", out["summary"])
        self.assertNotIn("$", str(out))
        self.assertNotIn("USD", str(out))

    def test_no_closed_days_or_invalid_zone_stops_after_metadata(self):
        self.now = datetime(2026, 9, 30, 20, tzinfo=timezone.utc)
        self.assertEqual(self.report()["days_elapsed"], 0)
        self.account["time_zone"] = "Invalid/Zone"
        self.assertIsNone(self.report()["as_of"])
        self.account.clear()
        self.assertIsNone(self.report()["days_elapsed"])
        self.assertEqual(self.search_mock.call_count, 3)
