import json
from pathlib import Path
import pytest
from lambda_handler import determine_severity, lambda_handler, parse_alarm

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"


@pytest.mark.parametrize("metric,state,expected", [
    ("StatusCheckFailed", "ALARM", "P1 - CRITICAL"),
    ("NodeDown", "ALARM", "P1 - CRITICAL"),
    ("CPUUtilization", "ALARM", "P2 - HIGH"),
    ("HTTPCode_ELB_5XX_Count", "ALARM", "P2 - HIGH"),
    ("DiskReadOps", "ALARM", "P3 - MEDIUM"),
    ("StatusCheckFailed", "OK", "INFO"),
    ("CPUUtilization", "INSUFFICIENT_DATA", "INFO"),
])
def test_determine_severity(metric, state, expected):
    assert determine_severity(metric, state) == expected


def test_critical_alarm_sample():
    event = json.loads((SAMPLES_DIR / "critical_alarm.json").read_text())
    res = lambda_handler(event)
    assert res["statusCode"] == 200 and "errors" not in res
    inc = res["processed_incidents"][0]
    assert inc["severity"] == "P1 - CRITICAL" and inc["incident_id"].startswith("INC-")


def test_ok_recovery_sample():
    event = json.loads((SAMPLES_DIR / "ok_recovery.json").read_text())
    res = lambda_handler(event)
    assert res["statusCode"] == 200
    assert res["processed_incidents"][0]["severity"] == "INFO"


def test_malformed_record_does_not_crash_batch():
    event = json.loads((SAMPLES_DIR / "malformed_event.json").read_text())
    res = lambda_handler(event)
    assert res["statusCode"] == 207
    assert len(res["processed_incidents"]) == 1 and len(res["errors"]) == 1
    assert res["processed_incidents"][0]["severity"] == "P2 - HIGH"


def test_null_trigger_and_missing_fields():
    inc = parse_alarm({"Trigger": None})
    assert inc["metric"] == "UnknownMetric" and inc["severity"] == "INFO"


def test_unique_incident_ids_within_same_batch():
    msg = json.dumps({"AlarmName": "A", "NewStateValue": "ALARM", "Trigger": {"MetricName": "NodeDown"}})
    res = lambda_handler({"Records": [{"Sns": {"Message": msg}}, {"Sns": {"Message": msg}}]})
    ids = [i["incident_id"] for i in res["processed_incidents"]]
    assert len(set(ids)) == 2
