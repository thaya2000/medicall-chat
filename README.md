# MediCall AI

After a medicine delivery, the customer gets a private chat link. The assistant asks whether
everything arrived, sends health concerns to a pharmacist and problems to staff, and gives the
owner a daily summary.

```mermaid
flowchart LR
    A[Order delivered] --> B[n8n emails chat link] --> C[Customer chats]
    C --> D[Message sorted] --> E{Needs a person?}
    E -- Yes --> F[Staff queue and alert email]
    E -- No --> G[Recorded]
```

## Safety

- Without a model key, the assistant only sends fixed, pre-written replies.
- With a key (`OPENAI_API_KEY` or `GEMINI_API_KEY`), the model sorts messages and words replies.
  Health and wrong-medicine cases still get the fixed safety text. Messages go to that provider.
- Staff can reply in the chat from the handoff queue. The assistant then stops answering,
  except to give the safety text for a health message.
- A keyword check sends health and medicine-use concerns to a pharmacist, whatever the model says.
  Keywords cannot catch every wording, so staff should still read the conversations.
- A case never becomes less serious during a chat.
- Staff screens and data need the staff key. A customer link shows only that order's chat.

## Run it

Backend (Python 3.11):

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # set STAFF_KEY
uvicorn app.main:app
```

Website:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

With both running, `python backend/scripts/demo_data.py` adds made-up orders and prints chat links.
Email and schedules: see [n8n setup](backend/n8n/n8n-setup-guide.md). Tests:
`pip install -r requirements-dev.txt && pytest`.

## Before real patients

Add HTTPS, separate staff accounts, database backups, request limits on the public chat, a
pharmacist's review of the keywords and replies, and a data protection review.
