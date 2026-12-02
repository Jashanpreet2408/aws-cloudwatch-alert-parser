"""
AWS CloudWatch Alert Parser & Incident Router (AWS Lambda)
Parses CloudWatch Alarm payloads delivered via SNS, evaluates severity,
and outputs a structured incident payload ready for ServiceNow / Jira.
"""

import json
from datetime import datetime, timezone
from typing import Any, Dict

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
    trigger = sns_message.get("Trigger", {})
    metric = trigger.get("MetricName", "UnknownMetric")
    state = sns_message.get("NewStateValue", "UNKNOWN")

    return {
        "incident_id": f"INC-{int(datetime.now(timezone.utc).timestamp())}",
        "alarm_name": sns_message.get("AlarmName", "Unnamed Alarm"),
        "severity": determine_severity(metric, state),
        "state": state,
        "metric": metric,
        "region": sns_message.get("Region", "us-east-1"),
        "reason": sns_message.get("NewStateReason", "No details provided"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def lambda_handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    records = event.get("Records", [])
    incidents = []
    for record in records:
        raw_msg = record.get("Sns", {}).get("Message", "{}")
        sns_payload = json.loads(raw_msg) if isinstance(raw_msg, str) else raw_msg
        incidents.append(parse_alarm(sns_payload))
    return {"statusCode": 200, "processed_incidents": incidents}


if __name__ == "__main__":
    sample_event = {
        "Records": [{
            "Sns": {
                "Message": json.dumps({
                    "AlarmName": "Prod-EC2-Node-Down",
                    "NewStateValue": "ALARM",
                    "NewStateReason": "Threshold Crossed: 1 datapoint [1.0] >= 1.0",
                    "Region": "US East (N. Virginia)",
                    "Trigger": {"MetricName": "StatusCheckFailed"}
                })
            }
        }]
    }
    print(json.dumps(lambda_handler(sample_event), indent=2))
