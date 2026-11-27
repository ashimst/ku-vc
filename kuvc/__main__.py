"""`python -m kuvc` — command-line tool for the KU-VC POC.

    python -m kuvc issue KU-2025-SOE-0016 --type id -o anjali_id.json
    python -m kuvc verify anjali_id.json
    python -m kuvc qr anjali_id.json -o anjali_id.png
    python -m kuvc revoke anjali_id.json
    python -m kuvc types

Talks to the Inji stack over HTTP (host ports by default; override with KUVC_* env vars).
"""
import argparse
import json
import sys
from pathlib import Path

from . import qr
from .credentials import CREDENTIAL_TYPES, get_type
from .issuer import IssuanceError, issue_credential
from .revocation import RevocationError, set_revoked
from .verifier import STATUS_TEXT, verify_credential

GREEN, RED, YELLOW, RESET = "\033[32m", "\033[31m", "\033[33m", "\033[0m"


def _load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_types(_):
    for c in CREDENTIAL_TYPES.values():
        print(f"{c.short:8} {c.config_id:28} {c.label_en} / {c.label_ne}")


def cmd_issue(a):
    vc = issue_credential(a.student_id, a.type)
    out = json.dumps(vc, indent=2, ensure_ascii=False)
    if a.output:
        Path(a.output).write_text(out, encoding="utf-8")
        print(f"{GREEN}Issued{RESET} {get_type(a.type).config_id} -> {a.output}")
    else:
        print(out)


def cmd_verify(a):
    res = verify_credential(_load(a.file))
    colour = GREEN if res.ok else (YELLOW if res.status in ("EXPIRED", "REVOKED") else RED)
    en, ne = STATUS_TEXT.get(res.status, (res.status, res.status))
    print(f"{colour}{res.status}{RESET}  {en} / {ne}  ({res.duration_ms} ms) {res.detail}")
    return 0 if res.ok else 1


def cmd_qr(a):
    Path(a.output).write_bytes(qr.png(_load(a.file)))
    print(f"PixelPass QR written to {a.output}")


def cmd_revoke(a):
    set_revoked(_load(a.file), revoked=not a.undo)
    print(f"{YELLOW}{'Un-revoked' if a.undo else 'Revoked'}{RESET} — Inji Verify reflects it after the "
          "status-list batch job runs (~1 minute).")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m kuvc", description="KU Verifiable Credential toolkit")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("types", help="list credential types").set_defaults(fn=cmd_types)
    s = sub.add_parser("issue", help="issue a credential for a student")
    s.add_argument("student_id")
    s.add_argument("--type", "-t", default="id", help="id | health | fitness")
    s.add_argument("--output", "-o")
    s.set_defaults(fn=cmd_issue)
    s = sub.add_parser("verify", help="verify a credential JSON file with Inji Verify")
    s.add_argument("file")
    s.set_defaults(fn=cmd_verify)
    s = sub.add_parser("qr", help="render a credential as a PixelPass QR PNG")
    s.add_argument("file")
    s.add_argument("--output", "-o", required=True)
    s.set_defaults(fn=cmd_qr)
    s = sub.add_parser("revoke", help="revoke a credential (Bitstring Status List)")
    s.add_argument("file")
    s.add_argument("--undo", action="store_true", help="clear the revocation bit instead")
    s.set_defaults(fn=cmd_revoke)
    a = p.parse_args(argv)
    try:
        return a.fn(a) or 0
    except (IssuanceError, RevocationError, KeyError) as e:
        print(f"{RED}Error:{RESET} {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
