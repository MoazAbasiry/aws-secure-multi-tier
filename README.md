# Secure Multi-Tier Architecture with GuardDuty, KMS & Security Hub

**AWS Solutions Architect – Associate · Graduation Project 08 · Security**

[Architecture](#solution-architecture) · [Security controls](#security-controls) · [Incident response](#incident-response) · [Quick start](#quick-start) · [Deployment](deployment/README.md) · [Validation](AWS%20Cloud%20Projects/08-secure-multi-tier/docs/validation.md)

## Solution overview

A public status page needs to display one result from PostgreSQL. Visitors should never receive a database password or connect directly to the database. This design uses CloudFront as the public entry point, separates application access from password rotation and records sensitive AWS API activity for investigation.

**Project status** — The repository includes the architecture, a Python incident response function, offline unit tests and a CloudFormation template for one security control. The full application is documented as a design. Live AWS deployment and compliance scores have not been verified.

## Solution architecture

[![Three-tier AWS application with a private S3 origin, VPC-connected Lambda, private PostgreSQL, audit and automated incident response](AWS%20Cloud%20Projects/08-secure-multi-tier/architecture/AWS-Security.drawio.png)](AWS%20Cloud%20Projects/08-secure-multi-tier/architecture/AWS-Security.drawio.png)

[View at full resolution](AWS%20Cloud%20Projects/08-secure-multi-tier/architecture/AWS-Security.drawio.png) · [Editable draw.io source](AWS%20Cloud%20Projects/08-secure-multi-tier/architecture/AWS-Security.drawio)

### How a request reaches the database

1. **Web tier.** A browser requests the status page over HTTPS. CloudFront serves the static files from a private Amazon S3 REST origin. AWS WAF inspects requests and Shield Standard provides network-level DDoS protection.
2. **Application tier.** The browser calls `GET /api/status` on the same domain. CloudFront bypasses caching for this path and signs the request to an IAM-protected Lambda function URL. Separate origin access controls protect the two origins.
3. **Data tier.** Lambda reads the application credential and encrypted configuration through private endpoints. It verifies the RDS certificate, connects on TCP 5432 and reads a single synthetic status record with a restricted PostgreSQL login. Only the public status is returned.
4. **Credential rotation.** Secrets Manager invokes a separate Lambda every 30 days. It stages a new password, applies it, tests the login and promotes the working version. The application role cannot modify secrets or read the administrator password.

CloudFront authenticates to its origins. The status page is public. A workload that serves private records would also require user authentication and authorization.

### Network and availability

The workload runs in `us-east-1` inside a `10.8.0.0/16` VPC. CloudFront and the identity services operate outside the VPC. The Lambda icons represent regional functions with private network access through the application subnets.

| Subnet | Availability Zone A | Availability Zone B |
| --- | --- | --- |
| Private application | `10.8.10.0/24` · Lambda access and temporary EC2 setup | `10.8.11.0/24` · Lambda access and two interface endpoints |
| Private database | `10.8.20.0/24` · Active RDS PostgreSQL instance | `10.8.21.0/24` · Second subnet in the RDS subnet group |

The design keeps PostgreSQL and both interface endpoints in a single AZ each to limit lab costs. A database outage in A or an endpoint outage in B can interrupt requests. A production version would use Multi-AZ RDS and endpoints in both zones. The setup instance and its encrypted EBS volume are removed after initialization.

## Security controls

| Control | Design decision | Verification target |
| --- | --- | --- |
| WAF and Shield Standard | Associate the CloudFront web ACL with managed SQL injection and cross-site scripting protections. | A harmless test path is blocked and the normal page remains accessible. |
| AWS KMS | Use customer managed keys for S3, RDS, EBS, Secrets Manager and Parameter Store SecureString. Isolate audit data with a separate key and restrict service grants. | Resource metadata identifies the expected keys. The app cannot decrypt audit data. |
| Secrets Manager | Isolate the app login from the administrator login. Use a dedicated rotation function. | The current secret version changes and the API can still read the status. |
| IAM and Organizations | Use separate least-privilege roles and permissions boundaries. Deny member-account root actions through a scoped service control policy (SCP). | The app role cannot read the admin secret. Verify the SCP only in an authorized organization member account. |
| CloudTrail | Capture read and write management events across all enabled Regions, global events and selected workload data events. Enable log file validation. | Secret reads appear in the audit history and signed digests validate against the archived log files. |
| GuardDuty | Detect suspicious API activity, reconnaissance, backdoor activity and cryptocurrency mining. | Review the affected resource, finding type, severity and time of observation. |
| Security Hub CSPM | Aggregate supported findings and enable CIS AWS Foundations Benchmark and PCI DSS checks. | Record standard versions and the actual CIS score only after evaluation. |
| AWS Config and Systems Manager | Detect missing versioning on one designated test bucket and run a scoped Automation document. | The bucket becomes compliant without changes to the website or audit archive. |

## Incident response

Two independent workflows handle different risks.

**Suspicious activity.** GuardDuty sends a finding to Security Hub CSPM. An EventBridge rule selects active, new GuardDuty findings with high or critical severity. A response Lambda writes a redacted report to an encrypted S3 bucket. After confirming the write, it marks the finding `NOTIFIED` for analyst review. A stable report key prevents duplicate reports for the same revision.

**Configuration drift.** AWS Config checks versioning on one disposable private bucket. If versioning is off, Systems Manager runs `AWS-ConfigureS3BucketVersioning`. Config re-evaluates the same bucket. The remediation role has no access to modify the audit or website buckets.

## Quick start

### Run the tests locally

Download the repository with **Code → Download ZIP** or clone it with the HTTPS URL from the Code menu. Open the repository root in a terminal. Python 3.10 or later is sufficient for the local tests. No AWS account, credentials or third-party packages are required.

```bash
python3 -m unittest discover -s source -v
```

The eight tests use mock clients to check event filtering, minimal encrypted output, repeat deliveries, updated revisions, write failures, partial acknowledgment and missing identifiers. The expected result is eight passing tests. A passing suite verifies the handler logic locally. AWS permissions and service connectivity require separate validation.

### Customize the environment

| Input | Lab default | Change before deployment |
| --- | --- | --- |
| Region | `us-east-1` | Match the provider ARN in EventBridge and verify available zones. |
| Network | `10.8.0.0/16` | Choose nonoverlapping ranges for an existing network. |
| Incident output | `incidents/` prefix | Supply a private report bucket and customer managed key ARN. |
| Config repair | Automatic execution off in the template | Select one disposable bucket and a role restricted to it. Enable after reviewing scope. |

### Build and deploy

Follow the [full implementation sequence](AWS%20Cloud%20Projects/08-secure-multi-tier/docs/implementation.md) for the supporting infrastructure. The [deployment guide](deployment/README.md) covers two independent components. The Config stack creates the rule and its repair mapping. The Python function processes urgent findings routed through EventBridge. Neither component creates the complete three-tier environment.

## Repository guide

| Project file | Purpose |
| --- | --- |
| [Incident response source](source/incident_response.py) | Validate the finding, save a minimal encrypted report and update the workflow |
| [Unit tests](source/test_incident_response.py) | Exercise successful handling, input rejection and recovery without AWS calls |
| [CloudFormation template](deployment/versioning.yaml) | Configure a scoped versioning rule and SSM Automation mapping |
| [Implementation guide](AWS%20Cloud%20Projects/08-secure-multi-tier/docs/implementation.md) | Build order, network rules, roles, key grants, database initialization and rotation |
| [Validation and cleanup](AWS%20Cloud%20Projects/08-secure-multi-tier/docs/validation.md) | Acceptance checks, sample findings, control mapping, failure handling and resource removal |
| [EventBridge pattern](AWS%20Cloud%20Projects/08-secure-multi-tier/examples/urgent-findings.json) | Match urgent GuardDuty findings imported through Security Hub CSPM |
| [Config rule](AWS%20Cloud%20Projects/08-secure-multi-tier/examples/versioning-rule.json) | Limit the managed versioning check to a single bucket |
| [Remediation configuration](AWS%20Cloud%20Projects/08-secure-multi-tier/examples/versioning-remediation.json) | Map the bucket and execution role to the Systems Manager document |

The examples require account-specific values. They do not provision an AWS environment. The project files are grouped under [AWS Cloud Projects](AWS%20Cloud%20Projects/08-secure-multi-tier/).

## Cost and account limits

Check the [AWS account plan](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) and [pricing calculator](https://calculator.aws/) before deployment. RDS storage and compute, VPC interface endpoints, WAF, Config, keys, secrets and security services may generate charges. The baseline uses no NAT gateway. A standalone account cannot enforce the Organizations SCP. Joining an organization can change the account plan and credit eligibility.

## Operations and maintenance

Track failed EventBridge deliveries, Lambda errors, credential rotation failures and Config remediation exceptions. The responder records a pseudonymous finding reference instead of raw event content. The [operations guide](deployment/README.md#operational-metrics) explains failure handling. For validation and resource removal, follow the [acceptance checks](AWS%20Cloud%20Projects/08-secure-multi-tier/docs/validation.md).

[Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md) · [Change history](CHANGELOG.md) · [Attribution and licensing](NOTICE.md)

## References

- [AWS Well-Architected Framework – Security Pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html)
- [AWS Architecture Icons](https://aws.amazon.com/architecture/icons/)
- [AWS Solutions example used for repository structure](https://github.com/aws-solutions/dynamic-image-transformation-for-amazon-cloudfront/)
