# Codex Event Credit Distributor

A reusable Codex skill for safely assigning unique Codex event-credit links to checked-in attendees, preparing personalized email drafts, and sending only an explicitly approved set of messages.

Created by [Arafat Tehsin](https://arafattehsin.com) for the Codex community.

## Why this exists

Community event organisers often receive one credit link per attendee. The risky part is not writing the email—it is maintaining an exact one-to-one allocation, avoiding duplicate links, reviewing every draft, and ensuring that an unrelated Gmail or Outlook draft is never sent.

This skill turns that process into a repeatable, auditable workflow.

## Safety model

```mermaid
flowchart LR
    A["Attendee CSV"] --> C["Validate and allocate"]
    B["Credit-link CSV"] --> C
    C --> D["Private allocation and previews"]
    D --> E{"Approve draft creation?"}
    E -->|Yes| F["Create individual drafts"]
    E -->|No| X["Stop"]
    F --> G["Re-read and verify exact draft IDs"]
    G --> H{"Approve exact send count?"}
    H -->|Yes| I["Send allow-listed drafts only"]
    H -->|No| X
    I --> J["Verify Sent and remaining drafts"]
```

Draft creation and sending are deliberately separate approvals. The preparation script never accesses email and never sends messages.

## What it validates

- Required attendee names and email addresses
- Duplicate or malformed recipient addresses
- Duplicate, blank, inactive, or malformed credit links
- The number of usable links against the attendee count
- HTTPS `chatgpt.com/codex/p/...` link structure
- Deterministic allocation in input-row order
- Existing output protection to avoid accidental remapping

Extra links remain unallocated. Fewer links than attendees is a blocking error.

## Requirements

- Codex desktop app, CLI, or IDE extension
- Python 3.10 or later for deterministic CSV preparation
- A configured Gmail or Outlook connector only when creating or sending email

The Python script uses the standard library and has no third-party runtime dependencies.

## Install

Clone the repository into your Codex skills directory.

### macOS or Linux

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
git clone https://github.com/globodex/codex-event-credit-distributor.git \
  "${CODEX_HOME:-$HOME/.codex}/skills/codex-event-credit-distributor"
```

### Windows PowerShell

```powershell
$skills = if ($env:CODEX_HOME) {
    Join-Path $env:CODEX_HOME "skills"
} else {
    Join-Path $env:USERPROFILE ".codex\skills"
}

New-Item -ItemType Directory -Path $skills -Force | Out-Null
git clone https://github.com/globodex/codex-event-credit-distributor.git `
  (Join-Path $skills "codex-event-credit-distributor")
```

Restart Codex if the skill does not appear immediately.

## Input files

### Attendees CSV

```csv
name,first_name,email
Ada Example,Ada,ada@example.com
Grace Example,Grace,grace@example.com
```

`name` and `email` are required. `first_name` is optional; when omitted, the first word from `name` is used for the greeting.

### Credits CSV

The link column can be named `assigned_code_or_url`, `credit_url`, `url`, or `link`.

```csv
assigned_code_or_url,newly_allocated
chatgpt.com/codex/p/THISISNOTAREALCREDIT001,true
chatgpt.com/codex/p/THISISNOTAREALCREDIT002,true
```

When `newly_allocated` is present, only `true`, `yes`, `y`, or `1` rows are usable. Repository examples contain fictional, non-redeemable links only.

See [input formats](references/input-formats.md) for the complete contract.

## Use with Codex

Invoke the skill explicitly and provide the two input files:

```text
Use $codex-event-credit-distributor to prepare credit emails for my Codex
Community meetup. Use attendees.csv and codex_credits.csv. Create drafts for
review, but do not send anything.
```

Codex will:

1. Validate both CSV files.
2. Create a private one-to-one allocation and email previews.
3. Show counts and a representative message for review.
4. Create one draft per recipient only after approval.
5. Stop again before sending.
6. Send only the exact verified draft IDs after explicit confirmation.
7. Verify the messages in Sent and confirm that no allow-listed draft remains.

See the [email safety contract](references/safety-contract.md) for the mandatory guardrails.

## Prepare locally without email access

```bash
python scripts/prepare_distribution.py \
  --attendees examples/attendees.example.csv \
  --credits examples/credits.example.csv \
  --event-name "Codex Community test meetup" \
  --sender-name "Arafat Tehsin" \
  --sender-website "https://arafattehsin.com" \
  --output-dir output/test
```

The command creates:

- `allocation.csv` — the recipient-to-link allow-list
- `draft-previews.json` — the exact subject and body for each draft
- `summary.json` — counts, batch ID, and `email_action: none`

These outputs can contain private addresses and live links. The `output/` directory is ignored by Git.

## Test

Run the automated suite:

```bash
python -m unittest discover -s tests -v
```

Then run the fake-data preparation example above. A safe rerun without `--overwrite` should fail rather than replace the existing allocation.

The project has also been validated through:

- Codex skill structural validation
- Python compilation
- A fictional-data end-to-end dry run
- Duplicate-run protection
- An independent forward test
- A controlled three-address Gmail draft, send, Sent, and inbox pilot

See [testing](references/testing.md) for the complete three-gate process.

## Repository layout

```text
.
├── SKILL.md
├── agents/
│   └── openai.yaml
├── examples/
│   ├── attendees.example.csv
│   └── credits.example.csv
├── references/
│   ├── input-formats.md
│   ├── safety-contract.md
│   └── testing.md
├── scripts/
│   └── prepare_distribution.py
└── tests/
    └── test_prepare_distribution.py
```

## Contributing

Issues and pull requests are welcome. Never include real attendee information, redeemable credit links, Gmail draft IDs, or generated private output files in Git history, issues, test fixtures, or screenshots.

## License

Licensed under the [MIT License](LICENSE). Copyright © 2026 [Arafat Tehsin](https://arafattehsin.com).
