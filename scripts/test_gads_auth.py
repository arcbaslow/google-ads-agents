"""Auth profile management. No live API calls."""

from __future__ import annotations

import json

import gads_auth
import pytest


def _ns(**kwargs):
    import argparse
    return argparse.Namespace(**kwargs)


def test_add_first_profile_becomes_active():
    gads_auth.add_profile("acme", "DEV_TOKEN_1", "1234567890")
    assert gads_auth.active_profile_name() == "acme"
    assert gads_auth.get_developer_token() == "DEV_TOKEN_1"
    assert gads_auth.get_login_customer_id() == "1234567890"


def test_second_profile_does_not_steal_active():
    gads_auth.add_profile("acme", "DEV_TOKEN_1", "1111111111")
    gads_auth.add_profile("widgets", "DEV_TOKEN_2", "2222222222")
    assert gads_auth.active_profile_name() == "acme"


def test_use_profile_switches_active():
    gads_auth.add_profile("acme", "DEV_TOKEN_1", "1111111111")
    gads_auth.add_profile("widgets", "DEV_TOKEN_2", "2222222222")
    gads_auth.use_profile("widgets")
    assert gads_auth.active_profile_name() == "widgets"
    assert gads_auth.get_developer_token() == "DEV_TOKEN_2"
    assert gads_auth.get_login_customer_id() == "2222222222"


def test_use_missing_profile_raises():
    name = "missing account & %TEMP%; test"
    with pytest.raises(gads_auth.AuthRequiredError) as exc:
        gads_auth.use_profile(name)
    assert str(exc.value) == (
        f"Profile '{name}' not found. Check existing names with --list-profiles. "
        "Only for a new profile, replace PROFILE_NAME with its name:\n"
        "  python scripts/gads_auth.py --add-profile PROFILE_NAME"
    )


def test_remove_active_falls_back_to_remaining():
    gads_auth.add_profile("a", "T1", "1")
    gads_auth.add_profile("b", "T2", "2")
    gads_auth.remove_profile("a")
    # the only remaining profile takes over
    assert gads_auth.active_profile_name() == "b"


def test_remove_only_profile_clears_active():
    gads_auth.add_profile("a", "T1", "1")
    gads_auth.remove_profile("a")
    assert gads_auth.active_profile_name() is None
    assert gads_auth.get_developer_token() is None


def test_env_overrides_profile_token(monkeypatch):
    gads_auth.add_profile("acme", "PROFILE_TOKEN", "1")
    monkeypatch.setenv("GOOGLE_ADS_DEVELOPER_TOKEN", "ENV_TOKEN")
    assert gads_auth.get_developer_token() == "ENV_TOKEN"


def test_env_overrides_login_customer_id(monkeypatch):
    gads_auth.add_profile("acme", "T", "1111111111")
    monkeypatch.setenv("GOOGLE_ADS_LOGIN_CUSTOMER_ID", "999-888-7777")
    assert gads_auth.get_login_customer_id() == "9998887777"


def test_flat_credentials_file_migrates():
    """Old single-token files should turn into a default profile."""
    gads_auth.CREDENTIALS_PATH.parent.mkdir(parents=True, exist_ok=True)
    gads_auth.CREDENTIALS_PATH.write_text(json.dumps({
        "developer_token": "LEGACY_TOKEN",
        "login_customer_id": "5555555555",
    }))
    # Triggers migration on read
    assert gads_auth.get_developer_token() == "LEGACY_TOKEN"
    assert gads_auth.active_profile_name() == "default"


def test_session_lifecycle():
    """Fresh session starts valid, can be expired by overwriting the marker."""
    from datetime import datetime, timedelta, timezone

    gads_auth.session_start()
    assert gads_auth.session_status()["valid"]

    # Pretend the session started 25h ago
    expired = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
    gads_auth.SESSION_PATH.write_text(json.dumps({"started_at": expired}))
    assert gads_auth.session_status()["valid"] is False
    with pytest.raises(gads_auth.SessionExpiredError):
        gads_auth.enforce_session()


def test_list_profiles_shape():
    gads_auth.add_profile("acme", "T1", "1")
    gads_auth.add_profile("widgets", "T2", None)
    out = gads_auth.list_profiles()
    assert out["active"] == "acme"
    assert set(out["profiles"].keys()) == {"acme", "widgets"}
    assert out["profiles"]["widgets"]["login_customer_id"] is None
    assert out["profiles"]["acme"]["developer_token"] == "set"


def test_login_customer_id_strips_dashes():
    gads_auth.add_profile("acme", "T", "123-456-7890")
    assert gads_auth.get_login_customer_id() == "1234567890"


def test_migrated_profile_defaults_to_gcloud_method():
    gads_auth.add_profile("acme", "DEV", "1")
    assert gads_auth.active_profile().get("auth_method", "gcloud_adc") == "gcloud_adc"


def test_set_auth_method_persists():
    gads_auth.add_profile("acme", "DEV", "1")
    gads_auth.set_auth_method("acme", "oauth_client")
    assert gads_auth.active_profile()["auth_method"] == "oauth_client"


def test_set_oauth_credentials_sets_method_and_fields():
    gads_auth.add_profile("acme", "DEV", "1")
    gads_auth.set_oauth_credentials("acme", "cid", "sec", "rtok")
    prof = gads_auth.active_profile()
    assert prof["auth_method"] == "oauth_client"
    assert prof["client_id"] == "cid"
    assert prof["client_secret"] == "sec"
    assert prof["refresh_token"] == "rtok"


def test_set_oauth_credentials_creates_and_activates_profile():
    gads_auth.set_oauth_credentials("fresh", "cid", "sec", "rtok")
    assert gads_auth.active_profile_name() == "fresh"
    assert gads_auth.active_profile()["refresh_token"] == "rtok"


def test_get_credentials_uses_selected_backend(monkeypatch):
    """get_credentials dispatches to the backend chosen for the active profile."""
    import gads_authflow

    gads_auth.add_profile("acme", "DEV", "1")
    gads_auth.session_start()

    sentinel = object()

    class FakeBackend:
        def credentials(self):
            return sentinel

    monkeypatch.setattr(gads_authflow, "select_backend", lambda name, prof, **kw: FakeBackend())
    assert gads_auth.get_credentials() is sentinel


def test_get_credentials_expired_session_raises(monkeypatch):
    from datetime import datetime, timedelta, timezone

    gads_auth.add_profile("acme", "DEV", "1")
    expired = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
    gads_auth.SESSION_PATH.write_text('{"started_at": "%s"}' % expired)
    with pytest.raises(gads_auth.SessionExpiredError):
        gads_auth.get_credentials()


def test_get_credentials_backend_failure_wraps_as_auth_required(monkeypatch):
    import gads_authflow

    gads_auth.add_profile("acme", "DEV", "1")
    gads_auth.session_start()

    class FailingBackend:
        def credentials(self):
            raise RuntimeError("boom")

    monkeypatch.setattr(gads_authflow, "select_backend", lambda name, prof, **kw: FailingBackend())
    with pytest.raises(gads_auth.AuthRequiredError):
        gads_auth.get_credentials()


def test_oauth_login_persists_token_and_starts_session(monkeypatch):
    """--oauth-login runs the (mocked) flow and stores the refresh token."""
    import google_auth_oauthlib.flow as flow_mod

    class FakeCreds:
        client_id = "cid"
        client_secret = "sec"
        refresh_token = "rtok"

    class FakeFlow:
        def run_local_server(self, **kwargs):
            return FakeCreds()

    monkeypatch.setattr(
        flow_mod.InstalledAppFlow,
        "from_client_secrets_file",
        classmethod(lambda cls, path, scopes: FakeFlow()),
    )

    args = _ns(
        oauth_login=True,
        client_secrets="client_secret.json",
        add_profile="acme",
        developer_token="DEV",
        login_customer_id="1234567890",
        no_browser=False,
    )
    assert gads_auth.cmd_oauth_login(args) == 0

    prof = gads_auth.active_profile()
    assert gads_auth.active_profile_name() == "acme"
    assert prof["auth_method"] == "oauth_client"
    assert prof["refresh_token"] == "rtok"
    assert gads_auth.get_developer_token() == "DEV"
    assert gads_auth.session_status()["valid"] is True


def test_oauth_login_requires_existing_or_new_profile(monkeypatch):
    args = _ns(
        oauth_login=True,
        client_secrets="client_secret.json",
        add_profile=None,
        developer_token=None,
        login_customer_id=None,
        no_browser=False,
    )
    # No active profile and no --add-profile: refuse before touching the flow.
    assert gads_auth.cmd_oauth_login(args) == 2


def test_set_oauth_manual_fallback(monkeypatch):
    gads_auth.add_profile("acme", "DEV", "1")
    args = _ns(
        set_oauth="acme",
        client_id="cid",
        client_secret="sec",
        refresh_token="rtok",
    )
    assert gads_auth.cmd_set_oauth(args) == 0
    prof = gads_auth.active_profile()
    assert prof["auth_method"] == "oauth_client"
    assert prof["refresh_token"] == "rtok"


def test_main_oauth_login_with_add_profile_runs_flow(monkeypatch):
    """main() must route --oauth-login even when --add-profile is also passed."""
    import sys

    import google_auth_oauthlib.flow as flow_mod

    class FakeCreds:
        client_id = "cid"
        client_secret = "sec"
        refresh_token = "rtok"

    class FakeFlow:
        def run_local_server(self, **kwargs):
            return FakeCreds()

    monkeypatch.setattr(
        flow_mod.InstalledAppFlow,
        "from_client_secrets_file",
        classmethod(lambda cls, path, scopes: FakeFlow()),
    )
    monkeypatch.setattr(sys, "argv", [
        "gads_auth.py", "--oauth-login",
        "--client-secrets", "client_secret.json",
        "--add-profile", "acme", "--developer-token", "DEV",
    ])

    assert gads_auth.main() == 0

    prof = gads_auth.active_profile()
    assert prof["auth_method"] == "oauth_client"
    assert prof["refresh_token"] == "rtok"


def test_expired_session_hint_is_method_aware():
    """An expired oauth_client profile points at --oauth-login, not gcloud."""
    from datetime import datetime, timedelta, timezone

    gads_auth.add_profile("acme", "DEV", "1")
    gads_auth.set_auth_method("acme", "oauth_client")
    expired = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
    gads_auth.SESSION_PATH.write_text(json.dumps({"started_at": expired}))

    with pytest.raises(gads_auth.SessionExpiredError) as exc:
        gads_auth.enforce_session()
    assert "--oauth-login" in str(exc.value)
    assert "application-default" not in str(exc.value)


def test_add_profile_without_legacy_token_keeps_session_gate():
    gads_auth.add_profile("cloud", login_customer_id="123-456-7890")
    assert gads_auth.get_developer_token() is None
    assert gads_auth.get_login_customer_id() == "1234567890"
    with pytest.raises(gads_auth.SessionExpiredError):
        gads_auth.get_credentials()


def test_add_profile_command_accepts_cloud_project_access(capsys):
    assert gads_auth.cmd_add_profile(_ns(
        add_profile="cloud", developer_token=None, login_customer_id=None,
    )) == 0
    assert gads_auth.active_profile_name() == "cloud"
    assert gads_auth.get_developer_token() is None


@pytest.mark.parametrize("method", ["gcloud_adc", "oauth_client"])
def test_cli_expired_profile_recovery(method, monkeypatch, capsys):
    import sys
    from types import SimpleNamespace
    from unittest.mock import Mock

    import gads_authflow
    from google_auth_oauthlib.flow import InstalledAppFlow

    def run(*args):
        monkeypatch.setattr(sys, "argv", ["gads_auth.py", *args])
        code = gads_auth.main()
        return code, json.loads(capsys.readouterr().out)

    name = "existing account & %TEMP%; test"
    gads_auth.add_profile(name, login_customer_id="123")
    gads_auth.set_auth_method(name, method)
    marker = '{"started_at":"2000-01-01T00:00:00+00:00"}'
    gads_auth.SESSION_PATH.write_text(marker)
    backend = Mock()
    backend.credentials.return_value = object()
    select = Mock(return_value=backend)
    monkeypatch.setattr(gads_authflow, "select_backend", select)
    code, expired = run("--check")
    assert code == 1
    assert expired["session"] == "expired"
    select.assert_not_called()
    assert gads_auth.SESSION_PATH.read_text() == marker

    if method == "gcloud_adc":
        expected = (
            f"{gads_auth.adc_command()}\n"
            "Replace PROFILE_NAME with your existing profile name:\n  "
            "python scripts/gads_auth.py --use-profile PROFILE_NAME"
        )
        recovery = ["--use-profile", name]
    else:
        expected = "python scripts/gads_auth.py --oauth-login --client-secrets client_secret.json"
        flow = Mock()
        flow.run_local_server.return_value = SimpleNamespace(
            client_id="cid", client_secret="sec", refresh_token="renewed"
        )
        monkeypatch.setattr(InstalledAppFlow, "from_client_secrets_file", Mock(return_value=flow))
        recovery = ["--oauth-login", "--client-secrets", "client_secret.json"]

    assert expired["hint"] == (
        f"Session expired (24h cap reached). Re-authenticate:\n  {expected}\n"
        "  python scripts/gads_auth.py --check"
    )
    assert run(*recovery)[0] == 0
    assert gads_auth.session_status()["valid"]
    renewed = gads_auth.SESSION_PATH.read_text()
    code, checked = run("--check")
    assert code == 0
    assert checked["active_profile"] == name
    assert checked["login_customer_id"] == "123"
    assert checked["developer_token"] == "missing"
    assert checked["adc"] == "ok"
    backend.credentials.assert_called_once_with()
    assert gads_auth.SESSION_PATH.read_text() == renewed
