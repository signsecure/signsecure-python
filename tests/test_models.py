import unittest

from signsecure import (
    CreateEnvelopeFromTemplateRequest,
    CreateTemplateRequest,
    CreditBalance,
    CreditTransaction,
    CreditUsage,
    SendReminderResponse,
    UpdateTemplateRequest,
    WorkflowRun,
)


class ModelContractTest(unittest.TestCase):
    def test_credits(self):
        member = CreditBalance.from_dict({
            "context": "workspace_member", "balance": 2,
            "allocatedCredits": 10, "usedAllocatedCredits": 0, "remainingCredits": 10,
        })
        self.assertTrue(member.is_organization_member)
        self.assertEqual(member.allocated, 10)
        self.assertEqual(member.used_allocated_credits, 0)
        self.assertEqual(member.to_dict()["remainingCredits"], 10)
        tx = CreditTransaction.from_dict({
            "id": "tx", "type": "consume", "amount": -1, "documentId": "doc",
            "balanceAfter": None,
        })
        self.assertIsNone(tx.balance_after)
        self.assertEqual(tx.document_id, tx.envelope_id)
        self.assertEqual(tx.to_dict()["documentId"], "doc")
        usage = CreditUsage.from_dict({"period": {"startDate": None}, "breakdown": {"stamp": 3}})
        self.assertIsNone(usage.start_date)
        self.assertEqual(usage.breakdown["stamp"], 3)

    def test_templates(self):
        fields = [{
            "fieldKey": "ok", "type": "checkbox", "id": "f", "pageNumber": 1,
            "x": 15, "y": 25, "height": 20, "width": 20, "assignee": {"type": "sender_prefill"},
        }]
        template = {"name": "NDA", "fileName": "a.pdf", "formFields": fields}
        self.assertEqual(CreateTemplateRequest.from_dict(template).to_dict(), template)
        self.assertEqual(UpdateTemplateRequest(form_fields=[]).to_dict(), {"formFields": []})
        body = {
            "title": "NDA",
            "recipientMapping": [{"templateRecipientId": "signer", "name": "Jay", "email": "jay@example.com"}],
            "prefillValues": [{"fieldId": "f", "fieldKey": "ok", "value": False}],
        }
        self.assertEqual(CreateEnvelopeFromTemplateRequest.from_dict(body).to_dict(), body)

    def test_dispatch(self):
        run = WorkflowRun.from_dict({
            "envelopeId": "d", "workflowDefinitionId": "wf", "workflowVersionId": "v",
            "approvalStatus": "not_required", "dispatch": {"attempted": True, "success": False},
        })
        self.assertIs(run.dispatch["success"], False)
        reminder = SendReminderResponse.from_dict({
            "deliveries": [{"channel": "email", "status": "queued"}],
            "resendAvailableAt": "2026-01-01T12:05:00Z",
        })
        self.assertEqual(reminder.deliveries[0]["status"], "queued")
        self.assertEqual(reminder.resend_available_at, "2026-01-01T12:05:00Z")
