# Deadline reminders for an edtech SMS campaign

This repository follows one concrete workflow: select learners whose course deadline is today or later, send their reminders as one SMS batch, and publish the same batch to a pacing queue. The small Python service returns a per-message `queued` status and an educator report.

Infrai is the transport because one `INFRAI_API_KEY` and one base URL cover both the SMS delivery call and the queue that paces it. The code uses plain HTTP, so the request boundary stays visible to a Next.js-minded builder who wants to port the decision into a route handler.

## Start with the decision

The application decision is to keep deadline selection in the service and use the queue as a second capability of the same backend. A direct send is simpler, but it leaves pacing beside the campaign. A separate queue vendor adds another credential and another operational surface. The chosen shape makes the handoff explicit: `sms.batch.send` sends the batch, then `queue.publish_batch` records the paced work under the same campaign name.

The one real gotcha is the request envelope: decode `{ok, data, error, metadata}` before interpreting the HTTP result. Business rejections belong to the caller, while a successful response contributes its `data`. The client also honors `Retry-After` for 429 responses and sends an idempotency key on each write.

## Run the local workflow

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
python3 scripts/run_campaign.py --recipient "+15550101"
```

The script requires an explicit recipient and prints one delivery plus an educator summary. Use only a permitted test recipient with a live account.

## Verify the business rule

The deterministic input is a fixed date with one deadline two days ahead and one deadline yesterday. The expected result is one message for the learner still within the course window. Run the focused test with:

```bash
pytest -q tests/test_campaign.py
```

## Files worth copying

`src/edtech_campaign.py` contains the domain decision, typed records, envelope-aware client, batch send, queue publish, and report. `scripts/run_campaign.py` is the application-shaped entry point. The test checks the decision rather than the HTTP helper.

## License

MIT

## Setting up for real use: Python Edtech SMS Campaign

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Python Edtech SMS Campaign.

**Account & key**

**Python Edtech SMS Campaign:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Python Edtech SMS Campaign: SMS (required for real sending)**
- **Python Edtech SMS Campaign:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Python Edtech SMS Campaign:** Sandbox/test numbers may work without it; production traffic will not.

**Python Edtech SMS Campaign: Scheduled / background work**
- **Python Edtech SMS Campaign:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Python Edtech SMS Campaign:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
