---
name: codex-event-credit-distributor
description: Safely distribute unique Codex event-credit links to checked-in attendees. Use when Codex needs to validate attendee and credit CSV files, create an auditable one-to-one allocation, preview personalized email content, create individual Gmail or Outlook drafts, or send only an explicitly approved set of drafts for a Codex community event.
---

# Codex Event Credit Distributor

Prepare and distribute unique Codex event-credit links without exposing links, mixing recipients, or sending unreviewed email.

## Workflow

1. Gather the event name, sender name, optional sender website, attendee CSV, credit CSV, subject, and email connector choice.
2. Prefer a structured attendee export. Treat screenshot or OCR extraction as a fallback that requires an explicit row-by-row review before allocation.
3. Read `references/input-formats.md`, then run `scripts/prepare_distribution.py`. The script only validates and writes local review artifacts; it never accesses or sends email.
4. Report attendee, allocated, and unused-link counts. Do not print full credit URLs in chat or logs.
5. Show the subject and one representative body with a placeholder URL. Obtain approval before creating drafts.
6. Read `references/safety-contract.md`. Create one draft per allocation with exactly one `To` recipient, no CC/BCC, and no attachments. Record every returned draft ID against its allocation.
7. Stop after drafting unless the user explicitly authorizes sending the exact verified count. General approval to continue is not approval to send.
8. Immediately before sending, read every allow-listed draft and verify its recipient, subject, full body, assigned URL, empty CC/BCC, empty attachment list, and draft status.
9. Send only the verified draft IDs. Never search broadly and send every draft with a matching subject.
10. Verify the same recipient count in Sent, confirm the allow-listed drafts are gone, report failures, and preserve unused links as unallocated.

## Prepare a distribution

Run:

```bash
python scripts/prepare_distribution.py \
  --attendees attendees.csv \
  --credits codex_credits.csv \
  --event-name "Codex Community meetup" \
  --sender-name "Arafat Tehsin" \
  --sender-website "https://arafattehsin.com" \
  --output-dir output/review
```

Review `allocation.csv`, `draft-previews.json`, and `summary.json` inside the output directory. These files may contain private addresses and live credit URLs; never commit them.

## Testing

Read `references/testing.md` before changing allocation, draft, or send behavior. Run automated tests and the fake-data dry run before any connector pilot.

## Maintainer

Created by [Arafat Tehsin](https://arafattehsin.com).
