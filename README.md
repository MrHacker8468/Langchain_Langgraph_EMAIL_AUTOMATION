# Gemini email workflow

A small email workflow built with LangGraph, LangChain, Gemini Flash, and Streamlit. Enter the recipient and describe the email. Gemini plans, drafts, and reviews the message. You can inspect the recipient, subject, and body before explicitly confirming the send through Gmail SMTP.

## Workflow nodes

1. **Plan** — organize the requested email and tone.
2. **Draft email** — create a subject and plain-text body.
3. **Review** — check the draft against the request and recipient.
4. **Confirm** — let the user inspect and approve the exact message.
5. **Send email** — send only after user confirmation and a passing review.
6. **Final status** — report `SENT`, `AWAITING_CONFIRMATION`, `NEEDS_REVIEW`, or `FAILED`.

A rejected draft cannot be sent. The terminal workflow also requires typing `SEND` before sending.

## Configure credentials

Use the variable names in `.env.example` and add the mail settings to your existing local `.env` without replacing your Gemini key:

- `GEMINI_API_KEY` — your Gemini API key.
- `SMTP_SENDER_EMAIL` — the Gmail account to send from.
- `SMTP_APP_PASSWORD` — a Gmail app password for that account.

Do not commit `.env` or put credentials in Python source files. If an app password was previously hard-coded in another script, revoke it and use a newly generated one.

## Start the webpage

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Review the displayed recipient and message, tick the confirmation checkbox, and choose **Send this email** to send it.

## Run in the terminal

```powershell
python main.py
```

Type `SEND` after reviewing the displayed draft to send it.

## Run tests

The standard-library test suite mocks SMTP and never sends real email:

```powershell
python -m unittest discover -s tests -v
```
