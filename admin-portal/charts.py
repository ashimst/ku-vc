"""Tiny server-side SVG charts for the dashboard (no JS charting library needed).

Conventions (from the project's dataviz rules):
  * verification results use the fixed STATUS palette, always with a legend + label,
  * single-series charts use one blue; no legend box (the card title names it),
  * thin bars, 4px rounded data-ends, 2px surface gaps between stacked segments,
  * every mark carries an SVG <title> = native hover tooltip; a table view sits below.
"""
from html import escape

STATUS = {  # role -> (label, colour)
    "accepted": ("Accepted", "#0aac23"),
    "expired": ("Expired", "#fbb315"),
    "revoked": ("Revoked", "#8a4fd0"),   # matches the purple "revoked" pills/results across the UI
    "rejected": ("Rejected (invalid / wrong type / rule)", "#dc3c3d"),
}
SERIES_BLUE = "#2370cd"
INK, MUTED, GRID = "#14202e", "#5b6b7d", "#e6ebf1"


def status_role(result: str) -> str:
    return {"SUCCESS": "accepted", "EXPIRED": "expired", "REVOKED": "revoked"}.get(result, "rejected")


def stacked_hbars(rows: list[tuple[str, dict[str, int]]], width: int = 560) -> str:
    """rows: [(category label, {status_role: count})]. Horizontal stacked bars."""
    if not rows:
        return _empty(width)
    label_w, bar_h, gap, total_w = 170, 22, 14, width - 170 - 50
    max_total = max(sum(v.values()) for _, v in rows) or 1
    h = len(rows) * (bar_h + gap) + 8
    out = [f'<svg viewBox="0 0 {width} {h}" role="img" aria-label="Verifications by verifier and result">']
    for i, (cat, counts) in enumerate(rows):
        y = 4 + i * (bar_h + gap)
        out.append(f'<text x="{label_w - 10}" y="{y + bar_h / 2 + 4}" text-anchor="end" font-size="12" fill="{INK}">{escape(cat)}</text>')
        x = label_w
        segs = [(r, counts.get(r, 0)) for r in STATUS if counts.get(r, 0)]
        for j, (role, n) in enumerate(segs):
            w = max(n / max_total * total_w - (2 if j < len(segs) - 1 else 0), 2)
            rx = 4 if j == len(segs) - 1 else 0
            name, colour = STATUS[role]
            out.append(f'<g><title>{escape(cat)} — {name}: {n}</title>'
                       f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{bar_h}" rx="{rx}" fill="{colour}"/></g>')
            x += w + 2
        out.append(f'<text x="{x + 4:.1f}" y="{y + bar_h / 2 + 4}" font-size="12" fill="{MUTED}">{sum(counts.values())}</text>')
    out.append("</svg>")
    return "".join(out)


def columns(points: list[tuple[str, int]], width: int = 560, height: int = 180) -> str:
    """Single-series vertical columns (e.g. verifications per day)."""
    if not points or not any(v for _, v in points):
        return _empty(width)
    pad_l, pad_b, pad_t = 30, 24, 14
    plot_w, plot_h = width - pad_l - 6, height - pad_b - pad_t
    vmax = max(v for _, v in points) or 1
    step = plot_w / len(points)
    bw = min(34, step * 0.55)
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Verifications per day">']
    for frac in (0, .5, 1):
        y = pad_t + plot_h * (1 - frac)
        out.append(f'<line x1="{pad_l}" x2="{width - 6}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}"/>'
                   f'<text x="{pad_l - 6}" y="{y + 4:.1f}" text-anchor="end" font-size="10" fill="{MUTED}">{round(vmax * frac)}</text>')
    for i, (lbl, v) in enumerate(points):
        x = pad_l + i * step + (step - bw) / 2
        bh = v / vmax * plot_h
        y = pad_t + plot_h - bh
        if v:
            # rounded top only: rounded rect + square patch at the baseline
            out.append(f'<g><title>{escape(lbl)}: {v}</title>'
                       f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="4" fill="{SERIES_BLUE}"/>'
                       f'<rect x="{x:.1f}" y="{max(y, pad_t + plot_h - 4):.1f}" width="{bw:.1f}" height="{min(4, bh):.1f}" fill="{SERIES_BLUE}"/></g>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{height - 8}" text-anchor="middle" font-size="10" fill="{MUTED}">{escape(lbl)}</text>')
    out.append("</svg>")
    return "".join(out)


def hbars(rows: list[tuple[str, int]], width: int = 560) -> str:
    """Single-series horizontal bars (e.g. students per school)."""
    if not rows:
        return _empty(width)
    label_w, bar_h, gap = 190, 16, 10
    vmax = max(v for _, v in rows) or 1
    total_w = width - label_w - 40
    h = len(rows) * (bar_h + gap) + 6
    out = [f'<svg viewBox="0 0 {width} {h}" role="img" aria-label="Students per school">']
    for i, (lbl, v) in enumerate(rows):
        y = 3 + i * (bar_h + gap)
        w = max(v / vmax * total_w, 2)
        out.append(f'<text x="{label_w - 10}" y="{y + 12}" text-anchor="end" font-size="12" fill="{INK}">{escape(lbl)}</text>'
                   f'<g><title>{escape(lbl)}: {v}</title><rect x="{label_w}" y="{y}" width="{w:.1f}" height="{bar_h}" rx="4" fill="{SERIES_BLUE}"/></g>'
                   f'<text x="{label_w + w + 6:.1f}" y="{y + 12}" font-size="12" fill="{MUTED}">{v}</text>')
    out.append("</svg>")
    return "".join(out)


def legend() -> str:
    return '<div class="legend">' + "".join(
        f'<span><i style="background:{c}"></i>{escape(n)}</span>' for n, c in STATUS.values()) + "</div>"


def _empty(width: int) -> str:
    return (f'<svg viewBox="0 0 {width} 60"><text x="{width / 2}" y="34" text-anchor="middle" '
            f'font-size="13" fill="{MUTED}">No data yet — run a verification</text></svg>')
