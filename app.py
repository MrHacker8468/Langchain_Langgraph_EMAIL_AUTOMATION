import logging

import streamlit as st
from dotenv import load_dotenv

from email_sender import is_valid_email_address
from workflow import MODEL_NAME, build_workflow, send_approved_email


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()
st.set_page_config(page_title="Email workflow", page_icon=":material/mail:", layout="wide")
st.title("Email workflow")
st.caption(
    "Describe the email and choose its recipient. Gemini plans, drafts, and reviews "
    "the message. You inspect it and confirm before anything is sent."
)

NODE_INFO = [
    ("plan", "Plan", "Organize the request."),
    ("draft", "Draft email", "Write the subject and message."),
    ("review", "Review", "Check the draft before sending."),
    ("send", "Send email", "Wait for your confirmation."),
    ("status", "Final status", "Report the workflow result."),
]


def render_flow(card_slots, step_states: dict[str, str]) -> None:
    icons = {
        "active": ":material/pending:",
        "complete": ":material/check_circle:",
        "failed": ":material/error:",
        "skipped": ":material/skip_next:",
        "waiting": ":material/radio_button_unchecked:",
    }
    labels = {
        "active": "ACTIVE",
        "complete": "DONE",
        "failed": "FAILED",
        "skipped": "SKIPPED",
        "waiting": "WAITING",
    }
    for slot, (key, title, description) in zip(card_slots, NODE_INFO):
        state = step_states.get(key, "waiting")
        with slot.container(border=True):
            st.markdown(f"**{title}**")
            st.markdown(f"{icons[state]} {labels[state]}")
            st.caption(description)


flow_columns = st.columns(
    [0.55, 2, 0.35, 2, 0.35, 2, 0.35, 2, 0.35, 2, 0.55],
    vertical_alignment="center",
)
flow_columns[0].markdown("**START**")
for index in (2, 4, 6, 8):
    flow_columns[index].markdown("→")
flow_columns[10].markdown("**END**")
card_slots = [flow_columns[index].empty() for index in (1, 3, 5, 7, 9)]
render_flow(card_slots, {})

with st.form("email_workflow"):
    recipient = st.text_input(
        "Who should receive the email?",
        placeholder="recipient@example.com",
    )
    task = st.text_area(
        "What should the email say?",
        placeholder="For example: Thank Alex for the meeting and ask if Tuesday afternoon works for a follow-up.",
        height=120,
    )
    submitted = st.form_submit_button(
        "Draft and review email",
        type="primary",
        icon=":material/draft:",
        width="stretch",
    )

if submitted:
    st.session_state.pop("email_workflow_state", None)
    recipient = recipient.strip()
    task = task.strip()
    if not is_valid_email_address(recipient):
        st.warning("Enter a valid recipient email address.")
    elif not task:
        st.warning("Describe the email before starting the workflow.")
    else:
        state = {"task": task, "recipient": recipient, "steps": {}}
        status_box = st.status("Drafting and reviewing…", expanded=True)
        try:
            result = build_workflow().invoke(state)
            state.update(result)
        except Exception:
            logger.exception("Email drafting or review workflow failed")
            state.update(
                {
                    "status": "FAILED",
                    "send_error": (
                        "The draft could not be prepared. Check your Gemini "
                        "configuration and application logs, then try again."
                    ),
                }
            )
        status_box.update(
            label=f"Workflow finished: {state.get('status', 'UNKNOWN')}",
            state="error" if state.get("status") == "FAILED" else "complete",
            expanded=False,
        )
        st.session_state["email_workflow_state"] = state

state = st.session_state.get("email_workflow_state")
if state:
    step_states = dict(state.get("steps", {}))
    if state.get("status") == "AWAITING_CONFIRMATION":
        step_states["send"] = "waiting"
    elif state.get("status") == "SENT":
        step_states["send"] = "complete"
    elif state.get("status") == "FAILED" and state.get("review_approved"):
        step_states["send"] = "failed"
    render_flow(card_slots, step_states)

    if state.get("status") == "AWAITING_CONFIRMATION":
        st.info("Review the recipient and message below. It will only be sent after you confirm.")
    elif state.get("status") == "NEEDS_REVIEW":
        st.warning("The draft did not pass review, so it cannot be sent.")
    elif state.get("status") == "SENT":
        st.success(f"Email sent to {state['recipient']}.", icon=":material/check_circle:")
        st.toast(f"Email sent to {state['recipient']}.", icon=":material/mark_email_read:")
    elif state.get("status") == "FAILED":
        st.error(state.get("send_error", "The email could not be sent."), title="Email not sent")

    if state.get("subject"):
        st.subheader("Email details")
        st.write(f"**To:** {state['recipient']}")
        st.write(f"**Subject:** {state['subject']}")
        st.text_area(
            "Message",
            value=state.get("body", ""),
            height=180,
            disabled=True,
            key="email_preview",
        )
        if state.get("review_feedback"):
            st.caption(f"Review: {state['review_feedback']}")

    if state.get("status") == "AWAITING_CONFIRMATION":
        with st.form("confirm_send"):
            confirmed = st.checkbox("I reviewed this email and want to send it.")
            send_clicked = st.form_submit_button(
                "Send this email",
                type="primary",
                icon=":material/send:",
                disabled=not confirmed,
            )
        if send_clicked:
            with st.status("Sending email…", expanded=False) as status_box:
                state = send_approved_email(state)
                status_box.update(
                    label="Email sent" if state.get("email_sent") else "Email not sent",
                    state="complete" if state.get("email_sent") else "error",
                )
            st.session_state["email_workflow_state"] = state
            st.rerun()

st.divider()
st.caption(f"Model: {MODEL_NAME} · Plan → Draft → Review → Confirm → Send")
