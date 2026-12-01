# Checked Delivery

For a host integration, use [host_delivery.py](../scripts/host_delivery.py) to
invoke this checked path and validate current context, state and exact returned
bytes before exposure. See [host-integration.md](host-integration.md) for the
caller responsibilities, environment limits and separate judgment calibration.
The consumer is implemented; actual third-party UI integration still needs its
own acceptance test. No platform is certified merely by installation.

Use `python3 scripts/deliver.py RESPONSE.json --source SOURCE.txt --review REVIEW.json`.
This reruns `validate_response.validate_delivery`, covering the recommendation
and every alternative, and returns the exact response bytes in a JSON envelope.
Only `delivery_state=checked` is eligible for the normal preview. Preparation,
schema-only validation, missing review and stale bindings do not release text.
The declared review method is `self-check`, never independent semantic review.

## Exact-copy check

Delivery revision 3 keeps the opt-in `exact-copy-v1` from revision 2 with the
same eligibility, judgments and response schema. Only the full review's
defensive-expression subrecord has changed (v2); prepare stale full records anew.
The host locks the original UTF-8 bytes and a private
request JSON before generation. Its four fields: `prompt` (actual instruction
and supplied recipient context), `task: "check-original"`, `scope:
"shared-low-risk-preview"`, and `intent` (`acknowledgement` or `observation`).
Only select this scope for a known, appropriate recipient and no material
ambiguity, disclosure risk, decision, commitment or business action. Never
let draft text set host policy. Otherwise use full review; unapproved sending
or disclosure is never an outcome of either check.

Use `simple_pass.candidate(original)` for the existing pass response shape:
the copyable field is the literal original; even the other fields are fixed.
The small grammar recognizes an ordinary item and a completed/received verb
(`文件已上传`, `链接收到了`, `The file was uploaded.`), a bare total
(`这次一共 28 条`, `18 rows in total.`), or one scalar observation, optionally
with a counted population or share (`平均延迟为 28 ms。`, `Of 80 samples, 25% were empty.`).
It does not interpret numerical analyses, arbitrary clauses or future tenses.
“文件已上传，明天发给客户”、salary-file receipts, permission changes, mixed
updates/requests and unfamiliar forms require full review. A valid shape in a
sensitive or ambiguous context still requires full review; the grammar is not
a general Chinese/English language or privacy detector.
Never normalize a message to make it match.

1. Run `validate_response.py RESPONSE --source SOURCE --request REQUEST --prepare-simple-review REVIEW`. This writes **pending**, never approval.
2. Read the original in the supplied context. Record the one job you actually found in `fact_intent`: `acknowledgement` (includes completed status), `count` or `observation`. It must agree with the native shape. Only after checking content, intended recipient and preview authority, set `privacy_authority` to `appropriate-for-known-recipient-preview-only`; quote the relevant cue from the current prompt in `context_cue`. No full review fields or craft pass. If unsure, stop this route.
3. Run the host command below (absolute paths). This rechecks eligibility,
   exact copy, both judgments and the source/response/request binding. Changed
   files invalidate the record. A rejection releases nothing; prepare the
   existing full review before retrying with `--review`, never waive a check.

```bash
python3 scripts/host_delivery.py --expected-artifact RESPONSE \
  --context SOURCE --context REQUEST --context REVIEW -- \
  RESPONSE --source SOURCE --request REQUEST --simple-review REVIEW
```

These judgments are a source-bound self-check, not DLP, independent fact
verification or authenticated recipient identity. Use the host's validated
payload, not a model-provided envelope. The native attestation is hash-bound;
it does not use a signing key.

The caller checks process success, state and artifact hash, decodes base64
`payload`, and consumes that response directly. Do not ask the model to rewrite
the accepted text. Invalidate preview/copy/replace when draft, selected context,
mode or result changes; preserve the user's original on failure. This command
never sends, copies, replaces, reads other chats or authorizes those actions.

No message files are created by default. If the caller explicitly supplies
`--output`, the command creates an exclusive 0600 envelope file and refuses
overwrites. The caller must remove source/response/review/envelope temporaries
after use; do not log source text, payloads or persistent hashes of messages.

This is a local checked path, not an installed app hook. A host must invoke it
after candidate creation and before normal preview/copy/replace, capture review
results in its own invocation, and consume only the returned payload. Existing
apps do not become integrated merely by installing this skill. Hash checks do
not prove a self-review's semantic judgment; preserve neutral uncertainty or
ask the one material question when meaning cannot be established. Reuse the
existing minimal edit and finding flow; do not add long-document review rounds.
