# Project 08 · Secure multi-tier application

[Full project documentation](../../README.md) · [Implementation](docs/implementation.md) · [Validation and cleanup](docs/validation.md)

[![Secure AWS application architecture](architecture/AWS-Security.drawio.png)](architecture/AWS-Security.drawio.png)

The public read-only status page uses CloudFront, private S3 storage, AWS Lambda and PostgreSQL. The workload separates application credentials, audit access and incident response. The diagram shows the design for a cost-conscious lab in one AWS Region.

- Open the [editable source](architecture/AWS-Security.drawio) in [diagrams.net](https://app.diagrams.net/).
- Review the [EventBridge filter](examples/urgent-findings.json) for GuardDuty findings.
- Inspect the [Config rule](examples/versioning-rule.json) and [SSM remediation mapping](examples/versioning-remediation.json) together. The target bucket and execution role are placeholders.

[Response function](../../source/incident_response.py) · [Tests](../../source/test_incident_response.py) · [CloudFormation and deployment](../../deployment/README.md)
