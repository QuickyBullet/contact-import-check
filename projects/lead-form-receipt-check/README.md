# Lead Form Receipt Check

Your site says “message sent.” Did the lead actually arrive?

A form that shows success when the server returns an error or an unrelated response can hide lost enquiries. This local JavaScript demonstration checks the server's receipt before confirming a submission. If a request was saved but its reply failed, a retry reuses the same submission ID.

[Browse the full project portfolio](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/PORTFOLIO.md) · [Automated checks](https://github.com/QuickyBullet/contact-import-check/actions/workflows/lead-form-receipt-check.yml)

## One request, two attempts

| Step | What the form may show | Leads saved |
| --- | --- | ---: |
| First request, server returns 503 after saving | Not confirmed | 1 |
| Retry with the same ID, valid receipt | Confirmed | 1 |
| HTTP 200 with another submission's receipt | Not confirmed | 1 |

[See the actual execution trace](examples/trace.txt) or open [the visual walkthrough](examples/preview.html) locally. Every row describes the fictional lead in the repeatable demo, not a client's production website.

## Run it

Requires Node.js 20 or newer. No packages, account or API credentials.

From the repository root, enter the project folder first.

```sh
cd projects/lead-form-receipt-check
node demo.js
node --test
```

The demo starts a temporary loopback HTTP server and sends three requests. The tests cover missing or incorrect receipts, rejected input, retry after failure, concurrent duplicate delivery and an altered request reusing the same ID.

## Limits

A real website needs a durable unique submission ID, a persistent backend that atomically records it, a form that retains that ID while retrying, and monitoring to detect unresolved enquiries. This demo stores records in process memory and does not send email or connect to any CRM. It proves the specified request/response behavior locally, not a full website deployment.
