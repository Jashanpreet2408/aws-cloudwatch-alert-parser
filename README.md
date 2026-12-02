# AWS CloudWatch Alert Parser

![CI](https://github.com/Jashanpreet2408/aws-cloudwatch-alert-parser/actions/workflows/ci.yml/badge.svg)

Serverless Python AWS Lambda handler that ingests Amazon CloudWatch alarms delivered via Amazon SNS, assigns P1–P3 / INFO incident severity, and outputs standardized JSON payloads ready for ServiceNow or Jira ingestion.

## Architecture

`CloudWatch Alarm` -> `Amazon SNS` -> `AWS Lambda (lambda_handler.py)` -> `Standardized Incident JSON`

### Severity Classification

| Severity | Condition |
| :--- | :--- |
| **P1 - CRITICAL** | `ALARM` state on `StatusCheckFailed`, `StatusCheckFailed_System`, or `NodeDown` |
| **P2 - HIGH** | `ALARM` state on `CPUUtilization`, `MemoryUtilization`, or `HTTPCode_ELB_5XX_Count` |
| **P3 - MEDIUM** | `ALARM` state on any other metric |
| **INFO** | Any non-`ALARM` state (`OK`, `INSUFFICIENT_DATA`) |

## Example Output

~~~json
{
  "statusCode": 200,
  "processed_incidents": [
    {
      "incident_id": "INC-1733161200-A1B2C3",
      "alarm_name": "Prod-EC2-Node-Down",
      "severity": "P1 - CRITICAL",
      "state": "ALARM",
      "metric": "StatusCheckFailed",
      "region": "US East (N. Virginia)",
      "reason": "Threshold Crossed: 1 datapoint [1.0] >= 1.0.",
      "timestamp_utc": "2026-12-02T17:40:00+00:00"
    }
  ]
}
~~~

Malformed records inside a multi-record batch are captured under `"errors"` with HTTP status `207` so valid alarms continue processing.

## Quick Start & Tests

~~~bash
python lambda_handler.py
pip install pytest && pytest -v
~~~

## Project Structure

~~~text
aws-cloudwatch-alert-parser/
├── .github/workflows/ci.yml
├── samples/
├── tests/test_lambda_handler.py
├── lambda_handler.py
└── README.md
~~~
