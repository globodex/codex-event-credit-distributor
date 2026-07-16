# Email safety contract

Apply every rule to Gmail, Outlook, or another authorized mail connector.

## Draft creation

- Create drafts only after the allocation and representative template are reviewed.
- Use one recipient in `To`; keep CC and BCC empty.
- Use exactly one assigned credit URL from the current batch.
- Add no attachments unless the user separately requests and reviews them.
- Record the connector's returned draft ID against the batch ID and recipient.
- If any draft fails, stop and report it. Do not silently remap its link.

## Send authorization

Draft approval and send approval are separate decisions. Sending requires an explicit instruction that identifies the intended batch or exact count, such as: `Send only these 51 verified drafts.`

Immediately before sending, read each allow-listed draft and verify:

1. The draft ID is unique and belongs to the current batch.
2. `To` contains the expected single address.
3. CC and BCC are empty.
4. Subject and full body match the preview.
5. The body contains that recipient's assigned URL.
6. There are no attachments.
7. The message is still a draft.

Abort the batch if any check fails. Never select messages for sending solely by subject or Gmail search query.

## Post-send verification

- Count successful connector responses and failures.
- Verify each intended recipient in Sent.
- Confirm no allow-listed draft remains.
- Do not retry an uncertain send until Sent is checked; retries can duplicate email.
- Report allocated, sent, failed, and unused-link counts without printing live URLs.
