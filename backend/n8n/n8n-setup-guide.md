# n8n setup

n8n does two things: it emails each delivered order its chat link, and it emails staff about cases
that need a person. All sorting and safety decisions stay in the backend.

1. Give n8n these environment variables: `FASTAPI_BASE_URL`, `STAFF_KEY` (same value as the
   backend) and `OWNER_EMAIL`. Set `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`.
2. Import `medicall-ai-chat-workflow.json` and `medicall-ai-daily-summary-workflow.json`.
3. Attach your SMTP credential to each email node.
4. Set `FRONTEND_URL` on the backend to the public address of the website, so the emailed links open.
5. Press **Run now** with a made-up order first, then activate the workflows.
