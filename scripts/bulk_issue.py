#!/usr/bin/env python3
"""EXTENSION EXAMPLE — bulk-issue credentials for a whole school (e.g. start of semester).

    .venv/bin/python scripts/bulk_issue.py --school "School of Engineering" --type id
    .venv/bin/python scripts/bulk_issue.py --school "School of Law" --type fitness --limit 3

Shows how a new back-office feature is ~40 lines of Python on top of the Admin Portal API
(which itself uses the kuvc library). Results go through the normal issuance path, so they
appear on the dashboard and can be revoked like any other credential.
SYNTHETIC DATA ONLY. Apache 2.0 License.
"""
import argparse
import os
import time

import requests

ADMIN = "http://127.0.0.1:8501"
admin = requests.Session()   # the Issuer portal requires a login; scripts send its password as X-Admin-Key
admin.headers["X-Admin-Key"] = os.environ.get("KU_ADMIN_PASSWORD", "ku-admin-2026")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--school", required=True, help='e.g. "School of Engineering"')
    ap.add_argument("--type", default="id", choices=["id", "health", "fitness"])
    ap.add_argument("--limit", type=int, default=0, help="issue for at most N students (0 = all)")
    a = ap.parse_args()

    students = admin.get(f"{ADMIN}/api/students", params={"school": a.school}, timeout=30).json()
    if a.limit:
        students = students[: a.limit]
    print(f"Issuing '{a.type}' credentials for {len(students)} active students in {a.school}…")

    ok, failed, t0 = 0, [], time.perf_counter()
    for st in students:
        r = admin.post(f"{ADMIN}/api/issue", json={"student_id": st["student_id"], "type": a.type}, timeout=60)
        if r.status_code == 200:
            ok += 1
            print(f"  ✓ {st['student_id']:20} {st['full_name']:24} -> credential #{r.json()['id']}")
        else:
            failed.append(st["student_id"])
            print(f"  ✕ {st['student_id']:20} {r.json().get('error', r.text)[:80]}")
    dt = time.perf_counter() - t0
    print(f"\nDone: {ok} issued, {len(failed)} failed in {dt:.1f}s "
          f"({dt / max(len(students), 1):.2f}s per credential).")


if __name__ == "__main__":
    main()
