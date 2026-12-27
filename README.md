<div align="center">

# MediCall AI

**Post-delivery support chat for an online pharmacy, with safety rules the AI cannot override.**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-or_SQLite-4169E1?logo=postgresql&logoColor=white)
![n8n](https://img.shields.io/badge/n8n-workflows-EA4B71?logo=n8n&logoColor=white)

[Overview](#overview) | [Screenshots](#screenshots) | [Architecture](#architecture) | [Design decisions](#design-decisions) | [Run it](#run-it)

</div>

## Overview

A pharmacy needs to know that each delivery arrived complete, and to catch health concerns quickly.
MediCall sends the customer a private chat link, sorts every message, and passes anything risky
to a person.

| For the customer | For the staff |
| --- | --- |
| No account or app, only a private link | Handoff queue with the most urgent cases first |
| Order details and quick replies | Reply inside the same chat, resolve and undo |
| Told plainly when a person will take over | Dashboard, conversations and a daily summary |
| Light and dark themes | Light and dark themes |

## Screenshots

<table>
  <tr>
    <td width="28%" align="center"><img src="docs/screenshots/chat-light.png" alt="Customer chat with a reply from the pharmacy team"><br><sub>Customer chat</sub></td>
    <td width="72%" align="center"><img src="docs/screenshots/queue-light.png" alt="Handoff queue with a critical health concern first"><br><sub>Handoff queue</sub><br><br><img src="docs/screenshots/dashboard-dark.png" alt="Dashboard in the dark theme"><br><sub>Dashboard, dark theme</sub></td>
  </tr>
</table>

<sub>All names, numbers and orders shown are made up.</sub>

## Architecture

```mermaid
flowchart LR
    subgraph Automation
        N[n8n workflows]
    end
    subgraph App
        W[React website] -->|REST| A[FastAPI]
        A --> D[(PostgreSQL or SQLite)]
    end
    N -->|chat links, alerts, summaries| A
    A -.->|optional| M[OpenAI or Gemini]
    C([Customer]) --> W
    S([Staff]) --> W
```

What happens to each customer message:

```mermaid
flowchart TD
    A[Customer message] --> B[Sort by model, or keyword rules without one]
    B --> C[Medical keyword check has the final say]
    C --> D{Health or wrong medicine?}
    D -- Yes --> E[Fixed safety reply]
    D -- No --> F[Model words the reply, or a fixed one is used]
    E --> G[Record the case; it only gets more serious]
    F --> G
    G --> H{Needs a person?}
    H -- Yes --> I[Handoff queue and alert]
```

After a staff member joins a chat, the assistant stays quiet, except to repeat safety advice.

## Design decisions

In healthcare support, a wrong answer costs more than no answer.

| Risk | How it is handled |
| --- | --- |
| The model gives medical advice | Health and wrong-medicine cases always get fixed, pre-written text |
| The model misses a health concern | A keyword check runs after it and can only raise the alarm |
| The model is down or not configured | Keyword rules and fixed replies keep the chat working |
| The chat promises a pharmacist who is never told | Such a reply raises a real pharmacist case |
| A later "no thanks" hides an earlier problem | A case never becomes less serious |
| Someone reaches patient data | Staff data needs a staff key; a customer link opens one chat and expires |

**Limits:** keywords cannot catch every wording, so staff should still read conversations.
With a model key set, messages are sent to that provider.

## Run it

**Needs:** Python 3.11 and Node.js 20.19 or newer.

**1. API** (from the project folder)

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

In `.env`, set `STAFF_KEY`. To try it without PostgreSQL, set `DATABASE_URL=sqlite:///./medicall.db`.

```bash
uvicorn app.main:app
```

**2. Website** (second terminal)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173` and sign in with your staff key.

**3. Demo data** (third terminal)

```bash
python backend/scripts/demo_data.py
```

This adds made-up orders and prints a chat link for each.

| Optional setting | Adds |
| --- | --- |
| `GEMINI_API_KEY` or `OPENAI_API_KEY` | AI sorting and natural replies |
| `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` | Email alerts and daily summary |
| [n8n workflows](backend/n8n/n8n-setup-guide.md) | Automatic chat links and schedules |

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
```

The tests cover the safety rules, the chat flow, staff access and staff replies, without calling any model.

## Project layout

```text
backend/
  app/        API routes, services, models and prompts
  n8n/        workflows and setup guide
  tests/      safety rule and chat tests
frontend/
  src/        customer chat and staff screens
```

## Before real patients

This is a working prototype. Production use needs HTTPS, separate staff accounts, database backups,
request limits on the public chat, a pharmacist's review of the keywords and replies,
and a data protection review.
