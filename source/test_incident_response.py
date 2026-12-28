"""Run from repository root with python -m unittest discover -s source -v."""
import json
import unittest
from unittest.mock import Mock

from incident_response import process


class DeliveryError(Exception):
    def __init__(self, code):
        self.response = {"Error": {"Code": code}}


class ResponseTests(unittest.TestCase):
    def setUp(self):
        self.store, self.hub = Mock(), Mock()
        self.hub.batch_update_findings.return_value = {
            "ProcessedFindings": [{"Id": "sample"}], "UnprocessedFindings": []}
        self.row = {
            "Id": "synthetic-id", "UpdatedAt": "2026-01-01T00:00:00Z",
            "AwsAccountId": "000000000000", "Region": "us-east-1",
            "ProductArn": "arn:aws:securityhub:us-east-1::product/aws/guardduty",
            "Severity": {"Label": "HIGH"}, "RecordState": "ACTIVE",
            "Workflow": {"Status": "NEW"}, "Description": "private detail",
        }
        self.event = {
            "source": "aws.securityhub", "detail-type": "Security Hub Findings - Imported",
            "account": "000000000000", "region": "us-east-1",
            "detail": {"findings": [self.row]},
        }

    def send(self):
        return process(self.event, self.store, self.hub, account="000000000000",
                       region="us-east-1", bucket="example-private", key_arn="example-key")

    def test_report_is_minimal_and_encrypted(self):
        self.assertEqual(self.send(), 1)
        args = self.store.put_object.call_args.kwargs
        self.assertEqual(args["IfNoneMatch"], "*")
        self.assertEqual(args["ServerSideEncryption"], "aws:kms")
        self.assertEqual(args["SSEKMSKeyId"], "example-key")
        self.assertEqual(set(json.loads(args["Body"])),
                         {"reference", "updated_at", "region", "severity", "provider"})
        self.assertNotIn(b"private detail", args["Body"])
        self.assertNotIn(b"synthetic-id", args["Body"])
        self.assertEqual(self.hub.batch_update_findings.call_args.kwargs["Workflow"],
                         {"Status": "NOTIFIED"})

    def test_invalid_event_envelope(self):
        original = self.event.copy()
        for field in ("account", "region", "source", "detail-type"):
            self.event = {**original, field: "unexpected"}
            self.assertEqual(self.send(), 0)
        self.store.put_object.assert_not_called()

    def test_filter_each_finding_even_in_mixed_batches(self):
        rows = [{**self.row, k: v} for k, v in {
            "Severity": {"Label": "LOW"}, "Workflow": {"Status": "NOTIFIED"},
            "ProductArn": "different", "RecordState": "ARCHIVED",
            "AwsAccountId": "111111111111", "Region": "eu-west-1"}.items()]
        rows.append({**self.row, "Severity": {"Label": "CRITICAL"}})
        self.event["detail"]["findings"] = rows
        self.assertEqual(self.send(), 1)
        self.store.put_object.assert_called_once()

    def test_retry_after_duplicate_write(self):
        self.send()
        first = self.store.put_object.call_args.kwargs["Key"]
        self.store.put_object.side_effect = DeliveryError("PreconditionFailed")
        self.assertEqual(self.send(), 1)
        self.assertEqual(self.store.put_object.call_args.kwargs["Key"], first)
        self.assertEqual(self.hub.batch_update_findings.call_count, 2)

    def test_new_revision_gets_new_key(self):
        self.send()
        first = self.store.put_object.call_args.kwargs["Key"]
        self.row["UpdatedAt"] = "2026-01-02T00:00:00Z"
        self.send()
        self.assertNotEqual(self.store.put_object.call_args.kwargs["Key"], first)

    def test_storage_error_never_acknowledges(self):
        for code in ("AccessDenied", "ConditionalRequestConflict"):
            self.store.put_object.side_effect = DeliveryError(code)
            with self.assertRaises(DeliveryError):
                self.send()
        self.hub.batch_update_findings.assert_not_called()

    def test_partial_failure_can_retry(self):
        self.hub.batch_update_findings.return_value = {"UnprocessedFindings": [{}]}
        with self.assertRaises(RuntimeError):
            self.send()

    def test_missing_id_is_rejected(self):
        self.row.pop("Id")
        with self.assertRaises(KeyError):
            self.send()
        self.store.put_object.assert_not_called()
