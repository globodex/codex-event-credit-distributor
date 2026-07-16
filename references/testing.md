# Testing

Use three gates. Do not push or distribute the skill until gates 1 and 2 pass. Run gate 3 before trusting a connector in a real event.

## Gate 1: automated tests

From the skill directory:

```bash
python -m unittest discover -s tests -v
python /path/to/skill-creator/scripts/quick_validate.py .
```

The suite covers successful allocation, surplus links, inactive links, malformed URLs, duplicate recipients, duplicate links, insufficient links, deterministic batch IDs, and output collision protection.

## Gate 2: fake-data dry run

```bash
python scripts/prepare_distribution.py \
  --attendees examples/attendees.example.csv \
  --credits examples/credits.example.csv \
  --event-name "Codex Community test meetup" \
  --sender-name "Arafat Tehsin" \
  --sender-website "https://arafattehsin.com" \
  --output-dir output/test
```

Expected result:

- Three allocations and one unused link.
- `email_action` equals `none`.
- Every draft has one unique recipient and one unique fake link.
- The sender name and website appear in each body.
- Running again without `--overwrite` fails safely.

Delete `output/test` after inspection. It is ignored by Git.

## Gate 3: connector pilot

Use two or three addresses controlled by the tester. Never use attendee addresses or live credits for the first connector test.

1. Replace the example recipients with controlled test addresses and use clearly non-redeemable test URLs.
2. Ask Codex to create drafts only.
3. Inspect every draft manually in Gmail or Outlook.
4. Authorize sending the exact pilot count.
5. Verify the messages in Sent and the receiving inboxes.
6. Confirm no unrelated draft moved and no pilot draft remains.

The connector pilot is an external write and requires the tester's explicit approval and controlled addresses.
