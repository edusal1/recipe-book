import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import dashboard  # noqa: E402
import log  # noqa: E402


def make(tmp_path):
    p = tmp_path / "picks_log.csv"
    p.write_text("# c\ndate,league,home,away,kickoff_utc,market,my_prob,status,result,final_score,note\n")
    return p


def test_add_and_settle(tmp_path):
    p = make(tmp_path)
    log.add_pick(p, date="2026-12-27", league="Premier League", home="Arsenal", away="Chelsea",
                 kickoff_utc="2026-12-27T15:00Z", market="Arsenal", my_prob="55%", note="home form")
    rows = log.read_rows(p)
    assert rows[0]["status"] == "open" and rows[0]["my_prob"] == "0.55"
    assert log.settle(p, "Arsenal", "Arsenal", "2-1")
    assert log.read_rows(p)[0]["status"] == "hit"


def test_miss_and_summary(tmp_path):
    p = make(tmp_path)
    log.add_pick(p, date="d", league="L", home="A", away="B", kickoff_utc="t", market="A", my_prob="60%", note="")
    log.add_pick(p, date="d", league="L", home="C", away="D", kickoff_utc="t", market="C", my_prob="40%", note="")
    log.settle(p, "A", "B", "0-1")   # market "A" did not win -> miss
    log.settle(p, "C", "C", "2-0")   # hit
    s = log.summary(log.read_rows(p))
    assert s["settled"] == 2 and s["hits"] == 1 and s["hit_rate"] == 0.5
    assert s["brier"] == (0.6 ** 2 + 0.6 ** 2) / 2


def test_bad_probability_rejected(tmp_path):
    p = make(tmp_path)
    try:
        log.add_pick(p, date="d", league="L", home="A", away="B", kickoff_utc="t", market="A", my_prob="150", note="")
        assert False, "should have raised"
    except ValueError:
        pass


def test_dashboard_builds_and_escapes(tmp_path):
    rows = [{"date": "d", "league": "L", "home": "<b>A</b>", "away": "B", "kickoff_utc": "t",
             "market": "A", "my_prob": "0.55", "status": "open", "result": "", "final_score": "",
             "note": "x"}]
    page = dashboard.build(rows)
    assert "&lt;b&gt;A&lt;/b&gt;" in page and "Only 0 settled picks" in page
