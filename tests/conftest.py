"""Shared fixtures for the KU-VC end-to-end suite. Requires the stack: infra/start.sh all"""
import sys
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))                       # kuvc
sys.path.insert(0, str(ROOT / "verifier-pages"))    # policies

HOME = "http://127.0.0.1:8500"       # demo home + docs
ADMIN = "http://127.0.0.1:8501"      # issuer
VERIFIER = "http://127.0.0.1:8502"   # verifier desks
WALLET = "http://127.0.0.1:8503"     # student wallet

ACTIVE = "KU-2025-SOE-0016"      # Anjali Ghimire, valid until 2029
EXPIRED = "KU-2020-SOS-0001"     # valid_until 2024-12-31
UNFIT = "KU-2023-SOA-0006"       # fitness_for_sports = unfit


def _up(url: str) -> bool:
    try:
        return requests.get(url, timeout=5).status_code == 200
    except requests.RequestException:
        return False


@pytest.fixture(scope="session", autouse=True)
def stack_running():
    needed = {"ku-auth": "http://127.0.0.1:8088/health", "admin": f"{ADMIN}/health",
              "verifier": f"{VERIFIER}/health", "wallet": f"{WALLET}/health", "home": f"{HOME}/health",
              "verify": "http://127.0.0.1:3000/"}
    down = [k for k, u in needed.items() if not _up(u)]
    if down:
        pytest.skip(f"Stack not running ({', '.join(down)} down) — run infra/start.sh all")


@pytest.fixture(scope="session")
def id_vc():
    from kuvc.issuer import issue_credential
    return issue_credential(ACTIVE, "id")


@pytest.fixture(scope="session")
def health_vc():
    from kuvc.issuer import issue_credential
    return issue_credential(ACTIVE, "health")


@pytest.fixture(scope="session")
def unfit_fitness_vc():
    from kuvc.issuer import issue_credential
    return issue_credential(UNFIT, "fitness")


def admin_session() -> requests.Session:
    s = requests.Session()
    r = s.post(f"{ADMIN}/login", data={"username": "admin", "password": "ku-admin-2026"}, allow_redirects=False, timeout=10)
    assert r.status_code == 302
    return s


def present(policy: str, data) -> dict:
    r = requests.post(f"{VERIFIER}/api/verify/{policy}", json={"data": data}, timeout=60)
    r.raise_for_status()
    return r.json()
