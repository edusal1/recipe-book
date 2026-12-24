"""Paper-pick log: record picks, settle them after the match, and summarise hit rate."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE / "picks_log.csv"
FIELDS = ["date", "league", "home", "away", "kickoff_utc", "market", "my_prob",
          "status", "result", "final_score", "note"]


def read_rows(path: Path = LOG) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        lines = [ln for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
    return list(csv.DictReader(lines))


def write_rows(rows: list[dict], path: Path = LOG) -> None:
    header = ("# Paper picks only. No real money. One row per pick.\n"
              "# status: open (game not finished), hit, miss, void (postponed)\n")
    with path.open("w", newline="", encoding="utf-8") as f:
        f.write(header)
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def add_pick(path: Path, **fields) -> None:
    rows = read_rows(path)
    p = float(str(fields["my_prob"]).rstrip("%"))
    p = p / 100 if p > 1 else p
    if not 0 < p < 1:
        raise ValueError("my_prob must be between 0 and 100%")
    row = {k: "" for k in FIELDS}
    row.update({k: str(v) for k, v in fields.items()})
    row["my_prob"] = f"{p:.2f}"
    row["status"] = "open"
    rows.append(row)
    write_rows(rows, path)


def settle(path: Path, market_key: str, result: str, final_score: str) -> bool:
    """Mark the first open pick whose market matches market_key as hit or miss."""
    rows = read_rows(path)
    for r in rows:
        if r["status"] == "open" and market_key.lower() in f"{r['home']} {r['away']} {r['market']}".lower():
            outcome_hit = result.lower() == r["market"].lower()
            r["status"] = "hit" if outcome_hit else "miss"
            r["result"] = result
            r["final_score"] = final_score
            write_rows(rows, path)
            return True
    return False


def summary(rows: list[dict]) -> dict:
    done = [r for r in rows if r["status"] in ("hit", "miss")]
    hits = sum(1 for r in done if r["status"] == "hit")
    n = len(done)
    brier = None
    if n:
        brier = sum((float(r["my_prob"]) - (1.0 if r["status"] == "hit" else 0.0)) ** 2 for r in done) / n
    return {"picks": len(rows), "settled": n, "hits": hits,
            "hit_rate": (hits / n) if n else None, "brier": brier,
            "open": sum(1 for r in rows if r["status"] == "open")}


if __name__ == "__main__":
    s = summary(read_rows())
    print(s)
    sys.exit(0)
