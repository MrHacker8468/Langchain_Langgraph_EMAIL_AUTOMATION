import os
import smtplib
import unittest
from unittest.mock import patch

from email_sender import is_valid_email_address, send_email


class EmailSenderTests(unittest.TestCase):
    def test_validates_single_email_addresses(self):
        self.assertTrue(is_valid_email_address("person@example.com"))
        self.assertFalse(is_valid_email_address("Name <person@example.com>"))
        self.assertFalse(is_valid_email_address("person@example"))
        self.assertFalse(is_valid_email_address("person @example.com"))

    @patch.dict(
        os.environ,
        {
            "SMTP_SENDER_EMAIL": "sender@example.com",
            "SMTP_APP_PASSWORD": "test-password",
        },
        clear=False,
    )
    @patch("email_sender.smtplib.SMTP")
    def test_sends_plain_text_message_over_tls(self, smtp_class):
        server = smtp_class.return_value.__enter__.return_value

        send_email("recipient@example.com", "Hello", "A plain text message.")

        smtp_class.assert_called_once_with("smtp.gmail.com", 587, timeout=30)
        server.starttls.assert_called_once_with()
        server.login.assert_called_once_with("sender@example.com", "test-password")
        message = server.send_message.call_args.args[0]
        self.assertEqual(message["To"], "recipient@example.com")
        self.assertEqual(message["Subject"], "Hello")
        self.assertEqual(message.get_content(), "A plain text message.\n")

    @patch.dict(os.environ, {}, clear=True)
    def test_requires_smtp_credentials(self):
        with self.assertRaisesRegex(ValueError, "SMTP_SENDER_EMAIL"):
            send_email("recipient@example.com", "Hello", "Body")

    @patch.dict(
        os.environ,
        {
            "SMTP_SENDER_EMAIL": "sender@example.com",
            "SMTP_APP_PASSWORD": "test-password",
        },
        clear=False,
    )
    @patch("email_sender.smtplib.SMTP")
    def test_raises_when_recipient_is_refused(self, smtp_class):
        server = smtp_class.return_value.__enter__.return_value
        server.send_message.return_value = {"recipient@example.com": (550, b"refused")}

        with self.assertRaises(smtplib.SMTPRecipientsRefused):
            send_email("recipient@example.com", "Hello", "Body")


if __name__ == "__main__":
    unittest.main()
