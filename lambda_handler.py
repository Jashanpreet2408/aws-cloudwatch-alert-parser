"""AWS CloudWatch Alert Parser & Incident Router (AWS Lambda)."""
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List

CRITICAL_METRICS = {"StatusCheckFailed", "StatusCheckFailed_System", "NodeDown"}
HIGH_METRICS = {"CPUUtilization", "MemoryUtilization", "HTTPCode_ELB_5XX_Count"}


def determine_severity(metric_name: str, new_state: str) -> str:
    if new_state != "ALARM":
        return "INFO"
    if metric_name in CRITICAL_METRICS:
        return "P1 - CRITICAL"
    if metric_name in HIGH_METRICS:
        return "P2 - HIGH"
    return "P3 - MEDIUM"


def parse_alarm(sns_message: Dict[str, Any]) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    trigger = sns_message.get("Trigger")
    if not isinstance(trigger, dict):
        trigger = {}
    metric = trigger.get("MetricName") or "UnknownMetric"
    state = sns_message.get("NewStateValue") or "UNKNOWN"
    return {
        "incident_id": f"INC-{int(now.timestamp())}-{uuid.uuid4().hex[:6].upper()}",
        "alarm_name": sns_message.get("AlarmName") or "Unnamed Alarm",
        "severity": determine_severity(metric, state),
        "state": state,
        "metric": metric,
        "region": sns_message.get("Region") or "us-east-1",
        "reason": sns_message.get("NewStateReason") or "No details provided",
        "timestamp_utc": now.isoformat(),
    }


def lambda_handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    records = event.get("Records") if isinstance(event, dict) else []
    if not isinstance(records, list):
        records = []
    incidents: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []

    for idx, record in enumerate(records):
        if not isinstance(record, dict):
            errors.append({"record_index": idx, "error": "Record must be a JSON object"})
            continue
        sns = record.get("Sns")
        raw_msg = sns.get("Message", "{}") if isinstance(sns, dict) else "{}"
        try:
            payload = json.loads(raw_msg) if isinstance(raw_msg, str) else raw_msg
            if not isinstance(payload, dict):
                raise ValueError("SNS Message must decode to a JSON object")
        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            errors.append({"record_index": idx, "error": f"Invalid SNS payload: {exc}"})
            continue
        incidents.append(parse_alarm(payload))

    res: Dict[str, Any] = {"statusCode": 200 if not errors else 207, "processed_incidents": incidents}
    if errors:
        res["errors"] = errors
    return res


if __name__ == "__main__":
    sample = {"Records": [{"Sns": {"Message": json.dumps({
        "AlarmName": "Prod-EC2-Node-Down", "NewStateValue": "ALARM",
        "NewStateReason": "Threshold Crossed: 1 datapoint [1.0] >= 1.0.",
        "Region": "US East (N. Virginia)", "Trigger": {"MetricName": "StatusCheckFailed"}
    })}}]}
    print(json.dumps(lambda_handler(sample), indent=2))
