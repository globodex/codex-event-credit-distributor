# Input formats

Use UTF-8 CSV files with a header row. Preserve row order because allocation is deterministic: attendee row 1 receives usable credit row 1.

## Attendees

Required columns:

- `name`: display name used for the allocation register.
- `email`: individual recipient address; matching is case-insensitive.

Optional column:

- `first_name`: greeting name. When omitted, use the first word from `name`.

Reject blank names, malformed addresses, and duplicate email addresses.

## Credit links

Accept the first available URL column from:

- `assigned_code_or_url`
- `credit_url`
- `url`
- `link`

When `newly_allocated` exists, include only values equal to `true`, `yes`, `y`, or `1` (case-insensitive). Normalize links without a scheme to `https://` and accept only `https://chatgpt.com/codex/p/<token>`.

Reject blank, malformed, and duplicate links. Extra usable links remain unallocated; fewer links than attendees is a blocking error.

## Private outputs

The preparation script writes:

- `allocation.csv`: the one-to-one recipient and link allow-list.
- `draft-previews.json`: exact draft subject and body for each recipient.
- `summary.json`: counts and deterministic batch ID without a list of links.

Keep these artifacts outside Git. Never use real attendee data or redeemable links in examples, fixtures, issues, pull requests, or logs.
