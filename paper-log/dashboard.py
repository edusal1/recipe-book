"""Builds dashboard.html from picks_log.csv. Open the result in any browser. Nothing is uploaded."""
from __future__ import annotations

import html
from pathlib import Path

from log import LOG, read_rows, summary

OUT = Path(__file__).resolve().parent / "dashboard.html"


def build(rows: list[dict]) -> str:
    s = summary(rows)
    rate = f"{s['hit_rate']:.0%}" if s["hit_rate"] is not None else "n/a yet"
    brier = f"{s['brier']:.3f}" if s["brier"] is not None else "n/a yet"
    warn = ("" if s["settled"] >= 30 else
            f"<p class='warn'>Only {s['settled']} settled picks. Aim for 30 to 50 before reading much into the hit rate.</p>")
    body = []
    for r in sorted(rows, key=lambda r: r["kickoff_utc"] or r["date"], reverse=True):
        cls = r["status"]
        body.append(
            f"<tr class='{cls}'><td>{html.escape(r['date'])}</td><td>{html.escape(r['league'])}</td>"
            f"<td>{html.escape(r['home'])} vs {html.escape(r['away'])}</td>"
            f"<td>{html.escape(r['market'])}</td><td>{float(r['my_prob']):.0%}</td>"
            f"<td>{html.escape(r['final_score'] or '-')}</td><td>{cls}</td>"
            f"<td>{html.escape(r['note'])}</td></tr>")
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Paper picks</title>
<style>
body{{font-family:-apple-system,system-ui,sans-serif;margin:24px;color:#222}}
.cards{{display:flex;gap:12px;margin-bottom:16px}}
.card{{border:1px solid #ddd;border-radius:10px;padding:12px 16px;min-width:130px}}
.big{{font-size:26px;font-weight:600}}
table{{border-collapse:collapse;width:100%;font-size:14px}}
th,td{{border-bottom:1px solid #eee;padding:6px 8px;text-align:left}}
tr.hit td:last-child{{color:#0a7d2c;font-weight:600}}
tr.miss td:last-child{{color:#b3261e;font-weight:600}}
tr.open td:last-child{{color:#666}}
.warn{{background:#fff7e0;padding:8px 12px;border-radius:8px}}
.note{{color:#666;font-size:13px}}
</style></head><body>
<h1>Paper picks</h1>
<p class="note">Paper only. No real money. Built from picks_log.csv.</p>
{warn}
<div class="cards">
<div class="card"><div>Picks</div><div class="big">{s['picks']}</div></div>
<div class="card"><div>Settled</div><div class="big">{s['settled']}</div></div>
<div class="card"><div>Hit rate</div><div class="big">{rate}</div></div>
<div class="card"><div>Brier score</div><div class="big">{brier}</div>
<div class="note">Lower is better. 0.25 is what a coin flip scores.</div></div>
<div class="card"><div>Still open</div><div class="big">{s['open']}</div></div>
</div>
<table><thead><tr><th>Date</th><th>League</th><th>Match</th><th>Pick</th><th>My chance</th>
<th>Final score</th><th>Result</th><th>Note</th></tr></thead><tbody>
{''.join(body)}
</tbody></table></body></html>"""


def main() -> None:
    rows = read_rows(LOG)
    OUT.write_text(build(rows), encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
