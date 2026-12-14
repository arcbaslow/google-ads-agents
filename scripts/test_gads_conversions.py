import json
import sys
from unittest.mock import Mock

import gads_conversions
import gads_gtag
import pytest
from google.api_core import exceptions as api_errors


def test_empty_upload_diagnostics_do_not_claim_success(monkeypatch):
    search = Mock(return_value=[])
    monkeypatch.setattr(gads_conversions.gads_client, "search_stream", search)
    result = gads_conversions.upload_diagnostics("123-456-7890")
    assert result["upload_diagnostics"] == []
    assert result["limitations"]
    assert search.call_args.args[0] == "1234567890"
    assert "FROM offline_conversion_upload_client_summary" in search.call_args.args[1]


def test_conversion_read_failure_does_not_become_empty_success(monkeypatch):
    monkeypatch.setattr(gads_conversions.gads_client, "search_stream",
                        Mock(side_effect=PermissionError("test denial")))
    with pytest.raises(PermissionError):
        gads_conversions.upload_diagnostics("123")


@pytest.mark.parametrize("html,signals", [
    (b"<html>no tag</html>", []),
    (b"<!-- ad_user_data ad_personalization -->", ["ad_user_data", "ad_personalization"]),
])
def test_static_consent_evidence_never_claims_runtime_verification(monkeypatch, html, signals):
    response = Mock()
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)
    response.read.return_value = html
    monkeypatch.setattr(gads_gtag.urllib.request, "urlopen", Mock(return_value=response))
    result = gads_gtag.scan_site("https://example.test")
    assert result["consent_evidence"]["mentioned_in_html"] == signals
    assert result["consent_evidence"]["runtime_verified"] is False
    assert result["consent_evidence"]["limitations"]

@pytest.mark.parametrize("flags,expected", [
    ([False], [("no_primary_conversion", "info")]),
    ([], [("no_conversion_actions", "critical")]),
    ([True], []),
])
def test_health_cli_inventory(monkeypatch, capsys, flags, expected):
    rows = [{"conversion_action": {"primary_for_goal": flag}} for flag in flags]
    search = Mock(return_value=rows)
    monkeypatch.setattr(gads_conversions.gads_client, "search_stream", search)
    monkeypatch.setattr(sys, "argv", ["gads_conversions", "--customer", "123", "--health", "--json"])
    assert gads_conversions.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["conversion_actions"] == rows
    assert result["summary"] == {"total": len(rows), "primary_for_goal": sum(flags),
                                 "campaign_bidding_eligibility": "unverified"}
    assert [(f["code"], f["severity"]) for f in result["findings"]] == expected
    search.assert_called_once_with("123", gads_conversions.gads_query.conversion_actions())


def test_health_cli_failed_read(monkeypatch, capsys):
    search = Mock(side_effect=api_errors.PermissionDenied("denied"))
    monkeypatch.setattr(gads_conversions.gads_client, "search_stream", search)
    monkeypatch.setattr(sys, "argv", ["gads_conversions", "--customer", "123", "--health", "--json"])
    assert gads_conversions.main() == 3
    result = json.loads(capsys.readouterr().out)
    assert result["error_code"] == "permission_denied"
    assert "summary" not in result
