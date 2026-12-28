"""Process local GuardDuty findings imported through Security Hub CSPM."""
import hashlib
import json
import os


def process(event, store, hub, *, account, region, bucket, key_arn):
    """Write one minimal report per finding revision, then acknowledge it."""
    provider = f"arn:aws:securityhub:{region}::product/aws/guardduty"
    if not all(event.get(k) == v for k, v in {
        "source": "aws.securityhub",
        "detail-type": "Security Hub Findings - Imported",
        "region": region,
        "account": account,
    }.items()):
        return 0

    handled = 0
    for row in event["detail"]["findings"]:
        severity = row.get("Severity", {}).get("Label")
        if (row.get("ProductArn") != provider or row.get("AwsAccountId") != account
                or row.get("Region") != region or row.get("RecordState") != "ACTIVE"
                or row.get("Workflow", {}).get("Status") != "NEW"
                or severity not in ("HIGH", "CRITICAL")):
            continue
        # Deliberately omit descriptions, network addresses, account IDs and raw resources.
        finding = row["Id"]
        revision = row["UpdatedAt"]
        if not all(isinstance(v, str) and v for v in (finding, revision)):
            raise ValueError("Missing finding ID or update timestamp")
        reference = hashlib.sha256(finding.encode()).hexdigest()
        version = hashlib.sha256(revision.encode()).hexdigest()
        body = {"reference": reference, "updated_at": revision,
                "region": region, "severity": severity, "provider": "GuardDuty"}
        try:
            store.put_object(
                Bucket=bucket, Key=f"incidents/{reference}/{version}.json",
                Body=json.dumps(body, sort_keys=True).encode(),
                ContentType="application/json", IfNoneMatch="*",
                ExpectedBucketOwner=account, ServerSideEncryption="aws:kms",
                SSEKMSKeyId=key_arn,
            )
        except Exception as exc:
            # A previous attempt may have persisted the object before acknowledgment.
            if getattr(exc, "response", {}).get("Error", {}).get("Code") != "PreconditionFailed":
                raise
        result = hub.batch_update_findings(
            FindingIdentifiers=[{"Id": finding, "ProductArn": provider}],
            Workflow={"Status": "NOTIFIED"},
        )
        if result.get("UnprocessedFindings") or not result.get("ProcessedFindings"):
            raise RuntimeError("Security Hub did not confirm the workflow update")
        handled += 1
    return handled


def handler(event, context):
    """Lambda entry point. The execution account comes from the function ARN."""
    import boto3

    return process(event, boto3.client("s3"), boto3.client("securityhub"),
                   account=context.invoked_function_arn.split(":")[4],
                   region=os.environ["AWS_REGION"], bucket=os.environ["REPORT_BUCKET"],
                   key_arn=os.environ["REPORT_KEY_ARN"])
