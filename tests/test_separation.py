"""Separation of concerns: issuer, verifier, student wallet and demo home are separate apps.

Each runs as its own service on its own port (its own browser origin) and gets only the data
access its role needs. These tests pin that down so it cannot quietly regress.
"""
import subprocess
import time

import pytest
import requests

from conftest import ACTIVE, ADMIN, HOME, VERIFIER, WALLET, admin_session, present
from test_wallet_docs import wallet_issue


def env_of(container: str) -> str:
    return subprocess.run(["docker", "exec", container, "env"], capture_output=True, text=True, check=True).stdout


def test_each_app_has_its_own_origin():
    ports = {u.rsplit(":", 1)[1] for u in (HOME, ADMIN, VERIFIER, WALLET)}
    assert len(ports) == 4
    for base in (HOME, ADMIN, VERIFIER, WALLET):
        assert requests.get(f"{base}/health", timeout=10).status_code == 200


def test_verifier_serves_no_wallet_or_docs():
    assert requests.get(f"{VERIFIER}/wallet", timeout=10).status_code == 404
    assert requests.get(f"{VERIFIER}/docs", timeout=10).status_code == 404


def test_only_the_issuer_is_configured_for_ku_database():
    assert "inji_certify" in env_of("ku-admin-portal")
    for c in ("ku-verifier-pages", "ku-student-wallet", "ku-demo-home"):
        assert "inji_certify" not in env_of(c), c
    assert "KUVC_DATABASE_URL" not in env_of("ku-student-wallet")


def test_verifier_login_cannot_reach_ku_database():
    r = subprocess.run(["docker", "exec", "-e", "PGPASSWORD=ku_verifier_local", "ku-postgres", "psql", "-h", "127.0.0.1",
                        "-U", "ku_verifier", "-d", "inji_certify", "-c", "SELECT 1"], capture_output=True, text=True)
    assert r.returncode != 0 and "CONNECT privilege" in r.stderr


def test_verifier_publishes_only_anonymous_stats():
    stats = requests.get(f"{VERIFIER}/api/stats", timeout=10).json()
    for row in stats["recent"]:
        assert set(row) == {"timestamp", "page", "credential_type", "result", "duration_ms"}


def test_issuer_sees_wallet_issued_credential_in_certify_ledger():
    vc, _ = wallet_issue(ACTIVE, "KUStudentHealthCredential", "ku_student_health_vc_ldp")
    rows = admin_session().get(f"{ADMIN}/api/issued", params={"student_id": ACTIVE}, timeout=30).json()
    row = next(r for r in rows if r["credential_id"] == vc["id"])
    assert row["portal_id"] is None                  # KU holds no copy of a wallet credential
    assert row["slot"][1] == int(vc["credentialStatus"]["statusListIndex"])


@pytest.mark.slow
def test_issuer_revokes_wallet_credential_via_ledger():
    vc, _ = wallet_issue(ACTIVE, "KUStudentIDCredential", "ku_student_id_vc_ldp")
    assert present("library", vc)["result"] == "SUCCESS"
    adm = admin_session()
    rows = adm.get(f"{ADMIN}/api/issued", params={"student_id": ACTIVE}, timeout=30).json()
    lid = next(r["lid"] for r in rows if r["credential_id"] == vc["id"])
    assert adm.post(f"{ADMIN}/api/issued/{lid}/revoke", timeout=30).json()["revoked"] is True
    deadline = time.time() + 120
    while time.time() < deadline:
        if present("library", vc)["result"] == "REVOKED":
            break
        time.sleep(10)
    assert present("library", vc)["result"] == "REVOKED"
    s = requests.post(f"{WALLET}/api/status", json={"vc": vc}, timeout=60).json()
    assert s["status"] == "REVOKED"
