#!/usr/bin/env python3
"""
Exports the live DID document from Inji Certify and publishes it (along with
KU JSON-LD @context files and the KU logo) to the gh-pages branch.
Apache 2.0 License
"""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
import requests


def run(cmd, cwd=None):
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def main():
    parser = argparse.ArgumentParser(description="Export Certify DID & publish to gh-pages")
    parser.add_argument("--certify-url", default="http://localhost:8091/.well-known/did.json")
    parser.add_argument("--repo-url", default="https://github.com/ashimst/ku-vc.git")
    parser.add_argument("--out-dir", default="/home/acer/ku-vc/did-web/output")
    parser.add_argument("--push", action="store_true", help="Push to gh-pages branch")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Fetching DID document from {args.certify_url} ...")
    resp = requests.get(args.certify_url, timeout=15)
    resp.raise_for_status()
    did_doc = resp.json()

    did_path = out_dir / "did.json"
    did_path.write_text(json.dumps(did_doc, indent=2) + "\n", encoding="utf-8")
    print(f"Saved DID document ({did_doc.get('id')}) to {did_path}")

    if not args.push:
        print("Dry-run complete. Pass --push to publish to gh-pages.")
        return

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        run(["git", "init", "-b", "gh-pages"], cwd=tmp_path)
        run(["git", "config", "user.name", "ashimst"], cwd=tmp_path)
        run(["git", "config", "user.email", "97670853+ashimst@users.noreply.github.com"], cwd=tmp_path)

        # Copy did.json (both root /did.json for did:web:ashimst.github.io:ku-vc and .well-known/did.json)
        shutil.copy2(did_path, tmp_path / "did.json")
        wk = tmp_path / ".well-known"
        wk.mkdir(exist_ok=True)
        shutil.copy2(did_path, wk / "did.json")

        # Copy JSON-LD contexts & logo
        ctx_dir = tmp_path / "contexts"
        ctx_dir.mkdir(exist_ok=True)
        tpl_root = Path("/home/acer/ku-vc/credential-templates")
        for f in tpl_root.glob("*-context.json"):
            shutil.copy2(f, ctx_dir / f.name)
        logo = tpl_root / "ku_logo.png"
        if logo.exists():
            shutil.copy2(logo, tmp_path / "ku_logo.png")

        (tmp_path / "index.html").write_text(
            "<html><body><h1>Kathmandu University (KU) VC Issuer DID</h1>"
            "<p><a href='did.json'>did.json</a></p></body></html>\n",
            encoding="utf-8",
        )

        run(["git", "add", "."], cwd=tmp_path)
        run(["git", "commit", "-m", "Publish KU did:web DID document and JSON-LD contexts"], cwd=tmp_path)
        run(["git", "remote", "add", "origin", args.repo_url], cwd=tmp_path)
        run(["git", "push", "-f", "origin", "gh-pages"], cwd=tmp_path)
        print("Published to gh-pages!")


if __name__ == "__main__":
    main()
