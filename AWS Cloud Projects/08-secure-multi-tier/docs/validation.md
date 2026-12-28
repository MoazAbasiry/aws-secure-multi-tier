# Validation and cleanup

[Project overview](../../../README.md) · [Implementation guide](implementation.md)

These are acceptance criteria for a future deployment. No live resource or compliance result is asserted. Use synthetic public data and redact secret values, account identifiers, personal data and full event payloads from shared evidence.

## Acceptance checks

| Area | Check | Expected result |
| --- | --- | --- |
| Web | Open the distribution root and request `GET /api/status`. Request the two origin URLs anonymously. | CloudFront serves the page and a small JSON response. Direct anonymous origin access fails. |
| Edge controls | Inspect the associated WAF rules. Request the temporary blocked path and then the home page. | The test path is blocked. The home page remains available. Verify Shield Standard coverage through configuration. |
| Database | Inspect RDS public access, security groups and the application connection's TLS status. | Public access is disabled. The app verifies the server certificate. TCP 5432 accepts only approved groups. |
| Encryption | Compare key IDs on the web and audit objects, RDS storage, the setup disk, secrets and SecureString metadata. | Expected keys are in use. The app cannot decrypt audit objects. |
| IAM | Evaluate application access to its own secret and the administrator secret with an authorized policy simulator. Inspect the permissions boundary. | The app has access only to its designated secret. Check resource policies and KMS policy separately. |
| SCP | Inspect the policy attachment and effective scope in an authorized member account. | The member-root restriction applies. Record as unavailable on standalone accounts. Avoid testing with root credentials. |
| Rotation | Compare version IDs before and after one successful rotation. Repeat the status request. | The current version changes, the API succeeds and CloudTrail records the rotation and secret access. |
| Audit | Confirm read and write management events, data event scope, all enabled Regions and signed digest delivery. | The trail contains the expected API events. Validation reports intact files for an interval with activity. |
| Repair | Evaluate the private test bucket without versioning. Check the SSM execution, re-evaluate the bucket and inspect other buckets. | Config transitions from noncompliant to compliant. Only the test bucket changes. |
| Response | Process a matching finding, replay the same revision and test a low-severity finding. | One report exists for the matching revision. No duplicate or low-severity report is created. |

## Interpreting security findings

Use [GuardDuty sample findings](https://docs.aws.amazon.com/guardduty/latest/ug/sample_findings.html) in an authorized lab. Samples contain synthetic information. Preserve the sample label and avoid generating real attacks.

| Finding family | Interpretation | First review |
| --- | --- | --- |
| Recon | Discovery or probing of resources and permissions | Identify the caller and compare activity to expected inventory tasks. |
| Backdoor | A workload might be communicating with an external control system. | Verify the affected resource and preserve relevant network and identity records. |
| CryptoCurrency | Activity may indicate unauthorized cryptocurrency mining. | Check workload ownership, unexpected resource use and recent identity changes. |

In the [EventBridge sandbox](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-event-pattern-sandbox.html), compare a sanitized imported event to the [filter](../examples/urgent-findings.json). Verify that the product ARN matches the configured Region. A filter match alone does not verify delivery. To validate the entire response, correlate the Security Hub finding, EventBridge invocation, encrypted report and workflow status. If delivery fails, inspect target permissions and the Lambda error logs before replay. Never mark an unresolved threat as resolved.

## Compliance mapping

In Security Hub CSPM, record the enabled standard versions, the evaluation time, the CIS security score and the related failed or unavailable controls. A standards score is an assessment of evaluated controls. It cannot establish PCI DSS certification.

| Security Hub control | CIS AWS Foundations v5.0.0 | PCI DSS v4.0.1 | Evidence |
| --- | --- | --- | --- |
| [CloudTrail.4](https://docs.aws.amazon.com/securityhub/latest/userguide/cloudtrail-controls.html) | 3.2 | 10.3.2 | Trail log file validation enabled, signed digest delivered and integrity verified |

For a completed UTC interval with a delivered digest, run the following with the audit role. Use the appropriate Region and trail ARN for the logs under review. A run with zero files does not establish integrity.

```bash
aws cloudtrail validate-logs --region us-east-1 \
  --trail-arn "$TRAIL_ARN" --start-time "$START_UTC" --end-time "$END_UTC"
```

## Cleanup sequence

1. Inventory project resources and confirm ownership. Preserve required audit evidence. Leave shared and pre-existing resources in place.
2. Disable project-specific event rules, automatic remediation and scheduled rotation. Remove the temporary WAF rule. Disable and remove the project distribution, then remove its origin access controls and project-only web ACL.
3. Remove project functions, temporary instances and unused volumes. Decide which database backups must be retained before deleting the lab database. Retained backups and snapshots may incur charges.
4. Release private endpoints when clients no longer need them. Allow Lambda network interfaces to detach before removing security groups, route tables, subnets and the VPC.
5. Remove test Config rules and restore project-only services to their prior state. Preserve the trail through cleanup, verify final log delivery and follow the applicable retention policy.
6. Remove only unneeded object versions, secrets, parameters and logs. Keep encryption keys accessible while retained data still depends on them. Retire unused roles and check billing after usage posts.
