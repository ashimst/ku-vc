#!/usr/bin/env python3
"""Prepare the KU-VC stack for a live presentation.

  1. Resets demo activity: the portal's demo-wallet copies and 'issued since' marker (issuer side),
     and the verifier's own anonymous log (verifier side). Students are untouched.
  2. Issues a realistic set of credentials through the Admin Portal API.
  3. Runs REAL verifications against every verifier page — valid, tampered, expired,
     wrong-type, rule-failure — so the dashboard shows genuine numbers.
  4. Revokes one credential (it shows as REVOKED ~1 minute later).
  5. Exports a demo-kit/ folder: QR PNGs + JSON files, a fallback if a camera fails on stage.

Usage:  cd ~/ku-vc && .venv/bin/python scripts/prepare_demo.py [--no-reset]
Every number on the dashboard afterwards comes from actual Inji Verify calls.
SYNTHETIC DATA ONLY. Apache 2.0 License.
"""
import argparse
import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kuvc import qr  # noqa: E402

ADMIN, VERIFIER = "http://127.0.0.1:8501", "http://127.0.0.1:8502"
KIT = ROOT / "demo-kit"
# The Issuer portal requires a login; scripts authenticate with the same password as the
# sign-in page, sent as X-Admin-Key (KU_ADMIN_PASSWORD, as in infra/.env).
admin = requests.Session()
admin.headers["X-Admin-Key"] = os.environ.get("KU_ADMIN_PASSWORD", "ku-admin-2026")

# (student, type, short name used for files)
ISSUE = [
    ("KU-2025-SOE-0016", "id", "anjali_student_id"),        # active, the "hero" student
    ("KU-2025-SOE-0016", "health", "anjali_health_card"),
    ("KU-2025-SOE-0016", "fitness", "anjali_fitness"),
    ("KU-2023-SOA-0006", "fitness", "kabita_fitness_UNFIT"),  # unfit -> Sports Meet rejects
    ("KU-2020-SOS-0001", "id", "aayush_student_id_EXPIRED"),  # valid_until 2024-12-31
    ("KU-2026-SOMED-0011", "health", "health_card_no_allergies"),
    ("KU-2025-SOE-0016", "id", "anjali_student_id_TO_REVOKE"),
]


def present(page: str, data) -> str:
    r = requests.post(f"{VERIFIER}/api/verify/{page}", json={"data": data}, timeout=60)
    r.raise_for_status()
    return r.json()["result"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-reset", action="store_true")
    args = ap.parse_args()

    if not args.no_reset:
        admin.post(f"{ADMIN}/api/demo/reset", timeout=30).raise_for_status()
        # The verifier keeps its log in its own database (ku_verifier), so it is cleared there.
        subprocess.run(["docker", "exec", "ku-postgres", "psql", "-q", "-U", "ku_verifier", "-d", "ku_verifier",
                        "-c", "TRUNCATE verify_logs RESTART IDENTITY"], check=True)
        print("✓ demo activity reset (issuer portal + verifier log)")

    KIT.mkdir(exist_ok=True)
    vcs, ids = {}, {}
    for sid, ctype, name in ISSUE:
        r = admin.post(f"{ADMIN}/api/issue", json={"student_id": sid, "type": ctype}, timeout=60)
        r.raise_for_status()
        ids[name], vcs[name] = r.json()["id"], r.json()["credential"]
        (KIT / f"{name}.json").write_text(json.dumps(vcs[name], indent=2, ensure_ascii=False), encoding="utf-8")
        (KIT / f"{name}_qr.png").write_bytes(qr.png(vcs[name], box_size=5))
        print(f"✓ issued {name:30} -> admin portal /credentials/{ids[name]}")

    forged = copy.deepcopy(vcs["anjali_student_id"])
    forged["credentialSubject"]["full_name"] = "Forged Name"
    (KIT / "TAMPERED_student_id.json").write_text(json.dumps(forged, indent=2, ensure_ascii=False), encoding="utf-8")
    (KIT / "TAMPERED_student_id_qr.png").write_bytes(qr.png(forged, box_size=5))

    plan = [
        ("library", "anjali_student_id"), ("library", "anjali_student_id"),
        ("library", "aayush_student_id_EXPIRED"), ("library", "anjali_health_card"),
        ("clinic", "anjali_health_card"), ("clinic", "health_card_no_allergies"),
        ("employer", "anjali_fitness"), ("employer", "kabita_fitness_UNFIT"),
        ("sports-meet", "anjali_fitness"), ("sports-meet", "kabita_fitness_UNFIT"),
    ]
    for page, name in plan:
        print(f"  verify {name:30} at {page:12} -> {present(page, qr.encode(vcs[name]))}")
    print(f"  verify {'TAMPERED_student_id':30} at {'library':12} -> {present('library', forged)}")

    r = admin.post(f"{ADMIN}/api/credentials/{ids['anjali_student_id_TO_REVOKE']}/revoke", timeout=30)
    r.raise_for_status()
    print(f"✓ revoked credential #{ids['anjali_student_id_TO_REVOKE']} "
          "(verifiers report REVOKED after Certify's next status-list run, ≤ ~1 min)")
    print(f"\nDemo kit written to {KIT}\nDashboard: {ADMIN}/   Verifiers: {VERIFIER}/")


if __name__ == "__main__":
    main()
