"""In-app documentation: renders the repository's own Markdown files inside the demo site,
so the docs and the live demo are one place, with Mermaid diagrams drawn in the browser.

Only the files listed in PAGES are served (no arbitrary file access).
Apache 2.0 License.
"""
import html
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import markdown
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

REPO = Path(os.environ.get("KUVC_REPO_DIR", Path(__file__).resolve().parents[1]))
router = APIRouter(tags=["docs"])


@dataclass(frozen=True)
class Page:
    slug: str
    path: str        # relative to the repo root
    title: str
    group: str
    blurb: str


PAGES: list[Page] = [
    Page("overview", "README.md", "Project overview", "Start here", "What KU-VC is, screens, quick start"),
    Page("demo-script", "DEMO.md", "Presentation script", "Start here", "12-minute live demo, fallbacks, Q&A"),
    Page("wallets", "docs/WALLET.md", "Student wallets", "How it works", "Browser wallet and MOSIP Inji Web, step by step"),
    Page("architecture", "docs/ARCHITECTURE.md", "Architecture", "How it works", "Components, flows, network, data model"),
    Page("security", "SECURITY_PRIVACY.md", "Security & privacy", "How it works", "Threat model, data minimisation, exposure rules"),
    Page("extending", "docs/EXTENDING.md", "Extending in Python", "Build on it", "New desks, rules, scripts, credential types"),
    Page("evidence", "PROPOSAL_EVIDENCE.md", "Proposal evidence", "For reviewers", "What was built and measured, mapped to Track 5"),
    Page("limitations", "KNOWN_LIMITATIONS.md", "Known limitations", "For reviewers", "What does not work yet, and why"),
    Page("migration", "MIGRATION_NOTES.md", "Migration notes", "Operate it", "Phase 1 → 2 changes, Inji rc.1 quirks"),
    Page("recording", "record-demo.md", "Recording the demo", "Operate it", "Shot list for a demo video"),
    Page("setup-log", "SETUP_LOG.md", "Setup log", "Operate it", "Phase 1 environment log"),
]
BY_SLUG = {p.slug: p for p in PAGES}
BY_PATH = {p.path.lower(): p for p in PAGES}
GROUPS = list(dict.fromkeys(p.group for p in PAGES))


def _link_target(href: str, current: Page) -> str | None:
    """Map a relative Markdown link to an in-app URL, or None if it has no page here."""
    if re.match(r"^(https?:|mailto:|#|/)", href):
        return href
    path, _, frag = href.partition("#")
    base = Path(current.path).parent
    resolved = os.path.normpath(base / path).replace("\\", "/").lower()
    if resolved in BY_PATH:
        return f"/docs/{BY_PATH[resolved].slug}" + (f"#{frag}" if frag else "")
    if resolved.startswith("docs/") and Path(REPO, resolved).is_file():
        return "/docs/files/" + resolved[len("docs/"):]
    return None


@lru_cache(maxsize=64)
def _render(slug: str, mtime: float) -> tuple[str, list[dict]]:
    page = BY_SLUG[slug]
    md = markdown.Markdown(extensions=["fenced_code", "tables", "toc", "sane_lists", "attr_list"],
                           extension_configs={"toc": {"permalink": False}})
    body = md.convert((REPO / page.path).read_text(encoding="utf-8"))

    # ```mermaid blocks -> <pre class="mermaid"> (mermaid.js reads the decoded text)
    body = re.sub(r'<pre><code class="language-mermaid">(.*?)</code></pre>',
                  r'<pre class="mermaid">\1</pre>', body, flags=re.S)

    def fix(m: re.Match) -> str:
        attr, href = m.group(1), html.unescape(m.group(2))
        target = _link_target(href, page)
        if target is None:
            return f'data-repo-path="{html.escape(href)}"'
        return f'{attr}="{html.escape(target)}"'

    body = re.sub(r'(href|src)="([^"]+)"', fix, body)
    # links whose target has no page here become plain text (keep the words)
    body = re.sub(r'<a data-repo-path="([^"]*)">(.*?)</a>', r'<span class="repo-path" title="\1">\2</span>', body)
    toc = [{"id": t["id"], "name": html.unescape(t["name"])}
           for top in md.toc_tokens for t in (top.get("children") or [])]
    return body, toc


def register(app, templates):
    from fastapi.staticfiles import StaticFiles
    app.mount("/docs/files", StaticFiles(directory=REPO / "docs"), name="docs-files")

    @router.get("/docs", response_class=HTMLResponse)
    def docs_home(request: Request):
        return templates.TemplateResponse(request, "tour.html", {"pages": PAGES, "groups": GROUPS, "active": "docs",
                                                                "doc_active": "tour"})

    @router.get("/docs/{slug}", response_class=HTMLResponse)
    def docs_page(request: Request, slug: str):
        page = BY_SLUG.get(slug)
        if not page or not (REPO / page.path).is_file():
            raise HTTPException(404, "No such document")
        body, toc = _render(slug, (REPO / page.path).stat().st_mtime)
        return templates.TemplateResponse(request, "docs_page.html",
                                          {"page": page, "body": body, "toc": toc, "pages": PAGES,
                                           "groups": GROUPS, "active": "docs", "doc_active": slug})

    app.include_router(router)
