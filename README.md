# Deadline reminders for an edtech SMS campaign

This repository implements a very specific workflow: pick learners whose course deadline is today or later, send those reminders as a single SMS batch, and publish that same batch to a pacing queue. The small Python service returns a per-message `queued` status plus an educator-facing report.

Infrai is the transport here because one `INFRAI_API_KEY` and one base URL cover both the SMS send call and the queue used to pace it. That matters in practice. You keep one key, one endpoint surface, and one bill for both capabilities, and the code stays plain HTTP, so the request boundary is obvious to anyone coming from Next.js who may want to move the decision into a route handler later.

## Start with the decision

The application-level choice is to keep deadline selection inside the service and treat the queue as a second capability of the same backend. Sending directly is easier to explain, but then pacing lives off to the side of the campaign flow. Pulling in a separate queue vendor means another credential, another failure domain, and more operational drift. The shape used here keeps the handoff visible: `sms.batch.send` sends the batch, then `queue.publish_batch` records the paced work under the same campaign name.

The main gotcha is the response envelope: decode `{ok, data, error, metadata}` before you decide what the HTTP result means. Business-level rejections are for the caller to handle, while a successful response contributes its `data`. The client also respects `Retry-After` on 429s and sends an idempotency key on every write, which is the minimum you want once retries enter the picture.

## Run the local workflow

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export INFRAI_API_KEY="your-key"
python3 scripts/run_campaign.py --recipient "+15550101"
```

The script needs an explicit recipient and prints one delivery plus an educator summary. Use a permitted test recipient tied to a live account. SMS failures tend to be policy or carrier related, and you want those to be real, not mocked away.

## Verify the business rule

The deterministic input uses a fixed date with one deadline two days ahead and one deadline yesterday. The expected outcome is one message for the learner still inside the course window. Run the focused test with:

```bash
pytest -q tests/test_campaign.py
```

## Files worth copying

`src/edtech_campaign.py` holds the domain decision, typed records, envelope-aware client, batch send, queue publish, and report. `scripts/run_campaign.py` is the application-shaped entry point. The test is aimed at the decision itself, not the HTTP helper, which is usually the right boundary if you care about regressions in business behavior.

## License

MIT

## Setting up for real use: Python Edtech SMS Campaign

The snippet above is intentionally copy-paste simple. Before you put it into production, there are a few required steps. The notes below apply to Python Edtech SMS Campaign.

**Account & key**

**Python Edtech SMS Campaign:** Get a key at the [Infrai console](https://infrai.cc). Infrai gives you one key and one bill across AI, email, storage and the rest, all over plain REST, with no SDK requirement if you do not want one. Billing and account docs: https://docs.infrai.cc.

**Python Edtech SMS Campaign: SMS (required for real sending)**
- **Python Edtech SMS Campaign:** Many carriers and regions require a **pre-approved template and signature** before they will deliver traffic. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then send using the template id you were assigned.
- **Python Edtech SMS Campaign:** Sandbox or test numbers may appear to work without that setup; production traffic usually will not, and the failure mode is often silent rejection upstream rather than anything your app can recover from.

**Python Edtech SMS Campaign: Scheduled / background work**
- **Python Edtech SMS Campaign:** Server-side jobs keep running and **consuming credit**. Monitor `GET /v1/account/usage` and set an auto-recharge threshold so the queue does not stall halfway through a campaign.
- **Python Edtech SMS Campaign:** Make handlers idempotent and rely on the queue's ack/retry behavior so a redelivery does not double-process the same learner reminder.