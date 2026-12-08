"""Scores the full pipeline (model + rules) on frozen set 7.

    python model/eval_blind7.py before     (run once, before any change)
    python model/eval_blind7.py            (writes the "after" numbers)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kagaz.analyzer import analyze  # noqa: E402

REPORT = ROOT / "results" / "blind7_report.json"


def score():
    rows = [json.loads(l) for l in (ROOT / "model" / "data" / "blind7.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    c = {f"{a}_as_{b}": 0 for a in ("scam", "genuine") for b in ("scam", "suspicious", "genuine")}
    misses = []
    for r in rows:
        v = analyze(r["text"])["verdict"]
        c[f"{r['label']}_as_{v}"] += 1
        if v != r["label"]:
            misses.append([r["label"], v, r["text"]])
    n_s = sum(r["label"] == "scam" for r in rows)
    n_g = len(rows) - n_s
    flagged = c["scam_as_scam"] + c["scam_as_suspicious"]
    return {"n": len(rows), **c,
            "correct_alarm": round((flagged + c["genuine_as_genuine"]) / len(rows), 4),   # scams flagged and real ones left alone
            "scam_flagged_rate": round(flagged / n_s, 4), "scam_caught_as_scam_rate": round(c["scam_as_scam"] / n_s, 4),
            "genuine_clean_rate": round(c["genuine_as_genuine"] / n_g, 4), "genuine_false_scam_rate": round(c["genuine_as_scam"] / n_g, 4),
            "misses": misses}


if __name__ == "__main__":
    stage = "before" if "before" in sys.argv[1:] else "after"
    all_ = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {}
    if stage == "before" and "before" in all_:
        sys.exit("The 'before' numbers are already saved and are not overwritten.")
    all_[stage] = score()
    REPORT.write_text(json.dumps(all_, indent=1, ensure_ascii=False), encoding="utf-8")
    print(stage, {k: v for k, v in all_[stage].items() if k != "misses"})
    if "--misses" in sys.argv:
        for m in all_[stage]["misses"]:
            print("  ", *m[:2], "|", m[2][:100])
