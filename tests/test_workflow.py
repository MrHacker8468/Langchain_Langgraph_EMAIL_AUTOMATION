import smtplib
import unittest
from unittest.mock import patch

from workflow import review_status, send_approved_email


class EmailWorkflowTests(unittest.TestCase):
    def test_approved_review_waits_for_user_confirmation(self):
        self.assertEqual(review_status(True), "AWAITING_CONFIRMATION")

    def test_rejected_review_cannot_be_sent(self):
        self.assertEqual(review_status(False), "NEEDS_REVIEW")
        state = {
            "recipient": "recipient@example.com",
            "subject": "Hello",
            "body": "Body",
            "review_approved": False,
        }

        with patch("workflow.send_email") as send_email:
            result = send_approved_email(state)

        send_email.assert_not_called()
        self.assertEqual(result["status"], "NEEDS_REVIEW")
        self.assertFalse(result["email_sent"])

    def test_approved_draft_sends_only_when_helper_is_called(self):
        state = {
            "recipient": "recipient@example.com",
            "subject": "Hello",
            "body": "Body",
            "review_approved": True,
        }

        with patch("workflow.send_email") as send_email:
            result = send_approved_email(state)

        send_email.assert_called_once_with(
            "recipient@example.com", "Hello", "Body"
        )
        self.assertEqual(result["status"], "SENT")
        self.assertTrue(result["email_sent"])

    def test_smtp_error_returns_safe_user_message(self):
        state = {
            "recipient": "recipient@example.com",
            "subject": "Hello",
            "body": "Body",
            "review_approved": True,
        }

        with patch(
            "workflow.send_email",
            side_effect=smtplib.SMTPException("sensitive server detail"),
        ):
            result = send_approved_email(state)

        self.assertEqual(result["status"], "FAILED")
        self.assertNotIn("sensitive server detail", result["send_error"])
        self.assertIn("SMTP settings", result["send_error"])


if __name__ == "__main__":
    unittest.main()
