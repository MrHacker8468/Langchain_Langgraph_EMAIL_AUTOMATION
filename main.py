import logging

from dotenv import load_dotenv

from email_sender import is_valid_email_address
from workflow import MODEL_NAME, build_workflow, send_approved_email


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main() -> None:
    load_dotenv()
    recipient = input("Who should receive the email? ").strip()
    if not is_valid_email_address(recipient):
        raise SystemExit("Enter a valid recipient email address.")

    task = input("What should the email say? ").strip()
    if not task:
        raise SystemExit("Describe the email before starting the workflow.")

    try:
        result = build_workflow().invoke(
            {"task": task, "recipient": recipient, "steps": {}}
        )
    except Exception:
        logger.exception("Email drafting or review workflow failed")
        raise SystemExit(
            "The draft could not be prepared. Check your Gemini configuration "
            "and application logs, then try again."
        ) from None

    print(f"\nModel: {MODEL_NAME}")
    print(f"To: {recipient}")
    print(f"Subject: {result.get('subject', '(no draft)')}")
    print(f"\nReview: {result.get('review_feedback', '(no review)')}")
    print(f"\nMessage:\n{result.get('body', '')}")

    if result.get("status") != "AWAITING_CONFIRMATION":
        print("\nStatus: NEEDS_REVIEW — email was not sent")
        return

    confirmation = input("\nType SEND to send this email: ").strip()
    if confirmation != "SEND":
        print("\nStatus: CANCELLED — email was not sent")
        return

    result = send_approved_email(result)
    if result.get("status") == "SENT":
        print("\nStatus: SENT")
    else:
        print(f"\nStatus: FAILED — {result.get('send_error', 'email was not sent')}")


if __name__ == "__main__":
    main()
