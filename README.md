# AWS CloudWatch Alert Parser (Serverless Lambda)

Lightweight Python AWS Lambda handler that ingests Amazon CloudWatch alarms via Amazon SNS, classifies incident severity (P1 - CRITICAL to P3 - MEDIUM), and formats standardized JSON payloads for downstream ITSM ticketing platforms (ServiceNow / Jira).

## Architecture
CloudWatch Alarm -> Amazon SNS -> AWS Lambda (lambda_handler.py) -> Structured ITSM Payload

## Local Test
Run: python lambda_handler.py
