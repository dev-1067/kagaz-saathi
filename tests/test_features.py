"""X-ray, verdict feedback (both databases), the practice drill and the frozen-set report."""
import json
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import boto3
import pytest
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "infra"), str(ROOT / "model")]

from kagaz.analyzer import analyze  # noqa: E402
from kagaz.drill import DRILL  # noqa: E402
from kagaz.store import Store  # noqa: E402

SCAMMY = "Dear customer your SBI account will be blocked today. Update KYC at sbi-kyc-update.in and share the OTP."


def test_xray_rebuilds_the_message_and_marks_real_words():
    for text in (SCAMMY, "842193 is your OTP. Do not share it with anyone.", "आपका खाता बंद हो जाएगा। तुरंत OTP बताइए।", "hello"):
        res = analyze(text)
        assert "".join(p["t"] for p in res["xray"]) == text
        assert {p["s"] for p in res["xray"] if p["s"]} <= set(res["signals"])
    marked = {p["t"].lower() for p in analyze(SCAMMY)["xray"] if p["s"]}
    assert "sbi-kyc-update.in" in marked and any("block" in m for m in marked)


def test_moving_money_to_a_safe_account_is_always_flagged():
    res = analyze("Move your balance to the secure account I give you today.")
    assert res["verdict"] != "genuine" and "pay_first" in res["signals"]


def test_drill_answers_never_contradict_the_checker():
    for item in DRILL:
        verdict = analyze(item["text"])["verdict"]
        assert (verdict != "genuine") == item["scam"], (verdict, item["text"])


def test_feedback_sqlite_and_old_databases_are_upgraded(tmp_path):
    path = tmp_path / "k.db"
    db = Store(path)
    db.c.execute("ALTER TABLE checks DROP COLUMN feedback")   # a database made before this feature
    db.c.commit()
    db = Store(path)
    uid = db.create_user("Asha", "asha@example.com", "Safe2026pw")
    cid = db.save_check(uid, SCAMMY, analyze(SCAMMY))
    assert db.checks(uid)[0]["feedback"] == 0
    assert db.set_feedback(uid, cid, -1) == 1 and db.checks(uid)[0]["feedback"] == -1
    assert db.set_feedback(uid + 1, cid, 1) == 0   # not your check


def test_feedback_dynamo():
    import dynamo_store
    with mock_aws():
        boto3.client("dynamodb", region_name="ap-southeast-2").create_table(
            TableName="t", BillingMode="PAY_PER_REQUEST", KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}, {"AttributeName": "sk", "AttributeType": "S"}])
        db = dynamo_store.DynamoStore("t", region="ap-southeast-2")
        uid = db.create_user("Asha", "asha@example.com", "Safe2026pw")
        cid = db.save_check(uid, SCAMMY, analyze(SCAMMY))
        assert db.checks(uid)[0]["feedback"] == 0
        assert db.set_feedback(uid, cid, 1) == 1 and db.checks(uid)[0]["feedback"] == 1
        assert db.set_feedback(uid, cid + 99, 1) == 0


def test_drill_and_feedback_over_http(tmp_path, monkeypatch):
    from kagaz import server as S
    monkeypatch.setattr(S, "DB", Store(tmp_path / "h.db"))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), S.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        items = json.loads(urllib.request.urlopen(base + "/api/drill").read())
        assert len(items) == 8 and {"text", "scam", "why"} <= set(items[0])
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(urllib.request.Request(base + "/api/check/feedback", data=b"{}", method="POST"))
        assert e.value.code == 401
    finally:
        srv.shutdown()


def test_frozen_set_report_matches_the_live_checker():
    from eval_blind7 import score
    saved = json.loads((ROOT / "results" / "blind7_report.json").read_text(encoding="utf-8"))
    now = score()
    assert abs(now["correct_alarm"] - saved["after"]["correct_alarm"]) < 0.001
    assert now["correct_alarm"] >= 0.95 and now["genuine_false_scam_rate"] == 0


def test_safe_sounding_sentences_cannot_hide_a_scam():
    from eval_evasion import score
    report = score()
    assert report["slipped"] == 0, report["examples"]
