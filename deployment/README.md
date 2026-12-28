# Deployment guide

The [architecture guide](../AWS%20Cloud%20Projects/08-secure-multi-tier/docs/implementation.md) covers the full environment. The two components below can be integrated independently. They assume the supporting resources already exist.

## Before deployment

Use temporary credentials for an authorized lab account. Check the selected Region, cost estimate and IAM permissions. The examples target the standard AWS partition in `us-east-1`. Keep account-specific settings outside version control. Review the [validation plan](../AWS%20Cloud%20Projects/08-secure-multi-tier/docs/validation.md) before enabling automation.

## 1. AWS Config and Systems Manager

The [CloudFormation template](versioning.yaml) creates a managed Config rule and a remediation configuration. It requires an active Config recorder that covers S3 buckets. It does not create or delete any buckets.

1. Select an empty, disposable S3 general purpose bucket in the workload Region. Keep all public access blocked. Never target the site, incident or audit buckets.
2. Prepare an Automation role trusted by Systems Manager with versioning read and write permissions only on that bucket ARN. Check the provisioning identity can pass that role. Confirm the runbook is available in the Region.
3. In CloudFormation, create a stack with the supplied template. Provide the exact bucket name and role ARN. Keep `EnableAutomaticRepair` set to `false` initially.
4. Check the rule name in stack outputs. Inspect its scope and first evaluation in AWS Config. Verify that only the selected bucket is in scope.
5. Update the same stack with `EnableAutomaticRepair=true`. Review the change set and apply it. Inspect the Automation execution and re-evaluate the bucket. An existing noncompliant resource may be remediated as soon as automation is enabled.
6. For a failed run, check the Automation execution history, role trust, bucket permissions and Config remediation exceptions. Correct the cause before retrying.

Use the JSON examples only as an alternative manual configuration. They use a fixed rule name, while the stack chooses a unique one. Do not install both approaches for the same target.

**Rollback.** Disable automatic remediation, wait for executions to finish and delete the project stack. Deleting the stack leaves bucket versioning as configured. After a bucket has been versioned, versioning can be suspended but it cannot return to its original unversioned state. Delete all versions before retiring the empty lab bucket.

## 2. Security Hub and EventBridge

Run the local tests before integrating the [response function](../source/incident_response.py). Use a supported Python Lambda runtime with a current Boto3 client that accepts `IfNoneMatch` on PutObject. Package the module at the root of the function ZIP. For reproducible deployments bundle the tested SDK version with the package.

| Setting | Value |
| --- | --- |
| Handler | `incident_response.handler` |
| `REPORT_BUCKET` | Private general purpose bucket name in the same account and Region |
| `REPORT_KEY_ARN` | ARN of the customer managed KMS key for incident reports |
| Event source | Regional default EventBridge bus with the [urgent finding pattern](../AWS%20Cloud%20Projects/08-secure-multi-tier/examples/urgent-findings.json) |
| Network | Outside the application VPC, using regional AWS APIs |

1. Block public access and enforce TLS on the report bucket. Limit writes under `incidents/` to the response role. Require the selected key. Never use the audit archive as the output bucket.
2. Grant the role `s3:PutObject` under that prefix, `kms:GenerateDataKey` on the report key, log writes to its function log group and `securityhub:BatchUpdateFindings` with the narrowest supported scope. Do not grant deletion, secret access or permission to modify the application network.
3. Enable the GuardDuty integration with Security Hub CSPM. Match the product ARN in the example to the workload Region. The code accepts only events originating from its own account and Region.
4. Create the EventBridge rule and limit the Lambda invocation permission to its rule ARN. Configure bounded retries. Monitor EventBridge failed invocations separately from Lambda execution errors.
5. Test using synthetic findings. A successful write allows the handler to set the finding to `NOTIFIED`. A duplicate write can retry the acknowledgment. A storage failure stops processing before that acknowledgment. The function never resolves a finding or quarantines a resource.

**Rollback.** Disable the rule, remove the target and invocation permission, then remove the function after pending deliveries finish. Apply the lab retention policy to the incident reports.

## Operational metrics

Review failed invocations, Lambda errors and throttles, SSM execution failures, rotation failures and the age of the latest trail delivery. Investigate an unexpected absence of reports by checking the integration, filter and target in order. The source contains no third-party telemetry. AWS logs, service usage and retained resources can incur charges.

## AWS references

- [Config remediation configuration](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-config-remediationconfiguration.html)
- [S3 conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)
- [Security Hub workflow updates](https://docs.aws.amazon.com/securityhub/1.0/APIReference/API_BatchUpdateFindings.html)
