"""Can a scammer slip through by pasting a safe-sounding sentence onto a scam? Writes results/evasion_report.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "model")]

from kagaz import content as C  # noqa: E402
from kagaz.analyzer import analyze  # noqa: E402

SAFE = ["Do not share this OTP with anyone.", "Bank never asks for your PIN or password.", "For help visit the official website https://www.rbi.org.in",
        "This is a system generated message. Do not reply.", "यह OTP किसी के साथ साझा न करें।", "Please verify only in the official app."]


def scams():
    found = []
    for path in sorted((ROOT / "model" / "data").glob("*.jsonl")):
        if path.name == "train.jsonl":
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            label = row.get("label") or row.get("y") or ""
            text = row.get("text") or row.get("t") or ""
            if (label in C.SCAM or label == "scam") and text and text not in found and analyze(text)["verdict"] != "genuine":
                found.append(text)
    return found


def score():
    base = scams()
    slipped = [t + " " + extra for t in base for extra in SAFE if analyze(t + " " + extra)["verdict"] == "genuine"]
    return {"scams": len(base), "variants": len(base) * len(SAFE), "slipped": len(slipped), "examples": slipped[:10]}


if __name__ == "__main__":
    report = score()
    (ROOT / "results" / "evasion_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in report.items() if k != "examples"})
    for e in report["examples"]:
        print("  ", e)
