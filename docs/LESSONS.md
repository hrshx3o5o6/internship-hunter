# Lessons learned running this system for real

Operational gotchas discovered while actually running this pipeline over
several weeks against real job boards and a real email account. Generic
versions of each — your own setup will likely hit variants of these.

## Browser automation
- **React-controlled forms**: setting an input/textarea's `.value` directly
  via JS and dispatching a synthetic `Event('input', {bubbles:true})` does
  NOT reliably update React's internal state. The submit button can stay
  silently `disabled` even though the field visually shows the right text.
  ALWAYS verify `button.disabled === false` right before clicking
  submit/send. Fix: focus the field, then use real input simulation (e.g.
  CDP `Input.insertText`) instead of a raw `.value =` assignment — this
  fires real browser input events React recognizes.
- After clicking Send/Submit, always verify success via a secondary signal
  (button text changes to "Applied"/"Sent", a success toast, or checking
  the destination inbox/conversation list for the new message) — "no error
  was thrown" is not proof of a real submission.
- Some apply flows offer a "message `<Founder Name>` directly" option
  addressed to a specific named person instead of (or alongside) a generic
  company-wide apply box. Prefer the named-person option when available,
  and personalize the message to that specific person the same way outreach
  is personalized.
- **Tab hygiene**: close browser tabs as soon as you're done with them.
  Tabs piling up across many runs bloats memory and can cause
  provider-unavailable/idle-timeout errors in later runs. Use your
  browser's CDP `/json/close/<targetId>` (or equivalent) right after
  finishing with each tab.
- A `POST /json/close/<targetId>`-style endpoint returning 200 is not proof
  the tab actually closed on every Chrome build — re-check the tab list
  after a bulk-close if tab count matters.
- `click_at_xy`-style coordinate clicks can silently fail to focus/click an
  element even when it's visibly on-screen and `elementFromPoint` correctly
  identifies it (seen on high-DPI displays where viewport scaling was
  involved). If a click doesn't seem to register, fall back to JS
  `element.focus()` / `element.click()` directly rather than coordinate
  clicking.

## Platform rate limits
- Y Combinator's workatstartup apply flow enforces a **hard 5
  applications/week limit, account-wide** (not per-job). It fires a JS
  `alert()` on the apply dialog that looks like a normal dialog, not an
  error — always check for and dismiss this alert after clicking Send, and
  treat the application as NOT actually submitted if it fires. This limit
  cannot be bypassed; plan application order around it (highest-match-score
  jobs first) and lean on other sources (direct company careers pages,
  other job boards) to keep overall volume up.

## Email sending
- SMTP sends are generally NOT idempotent. Before ever retrying a send that
  "looked like it failed or hung," check the Sent folder first to confirm
  it didn't actually go through — a blind retry can produce a real
  duplicate delivered email.
- If your draft files store a human-readable "Subject: ..." header line
  followed by the body (for your own review convenience), make sure
  whatever you pass to your email tool's body argument contains ONLY the
  body text — not that header line — or the subject will appear twice: once
  correctly in the real email header, and once as literal visible text at
  the top of the body.
- A prior run's save-to-"Sent"-mailbox call created a cosmetic duplicate
  entry in the Sent folder on top of the auto-saved copy most providers
  already create — if your sent-folder audit shows what looks like a
  double-send, verify both copies are identical reads of the same single
  delivery before concluding it's a real bug.
- Always run a quick pre-send check against your Sent folder (search by
  subject/recipient) before sending anything — a prior run can send
  successfully but crash/exit before writing its own "sent" status to your
  tracking DB, leaving the DB thinking it's unsent and causing an
  accidental duplicate send on the next run.

## Drafting discipline
- Re-read any generated draft file immediately after writing it, before
  using it as the actual email/application body — it's easy for an
  internal report-template header or scratch note to end up as the literal
  first line of a real outbound message if you're reusing file-writing
  helpers across both purposes.
- Keep a single-purpose rule for any dual-track system (e.g.
  internship vs. contractor roles): never let a draft mention both tracks,
  even as a fallback phrase — detect which track the specific posting is
  asking for and frame the entire pitch around that term exclusively.
- When a company has both a named-person contact and a general HR/careers
  inbox with DIFFERENT addresses, it's fine (not a duplicate) to draft and
  send to both separately — the "don't send twice" dedup rule should only
  ever block re-sending to the exact same address.

## Data source reliability
- Direct/first-party listing sources (a platform's own jobs board, a
  company's own careers page) are far less likely to go stale by the time
  your application-prep run picks them up than third-party aggregator
  mirrors. Prioritize direct sources; treat aggregator-only listings as
  lower-confidence and verify against the company's own page before
  attempting to apply through them.
- A listing that 410s/404s between discovery and application-prep is
  common, not a bug — mark it skipped and move on. If you still want to
  reach the company, consider outreach to a known contact referencing the
  (now-closed) role as context instead.
- Technical paper author blocks (arXiv, conference proceedings, technical
  blog posts) are a disproportionately good source for HIGH-confidence
  emails — companies that publish papers frequently list real personal
  emails for several team members at once, often surfacing non-obvious
  technical contacts (not just the founder/CEO) who make excellent,
  genuinely relevant outreach targets.
- Login-walled job boards/forms (sites requiring sign-in with no safe
  password-manager-backed credential available) should be marked
  blocked/needs-manual-application rather than attempted via any kind of
  login or CAPTCHA bypass — this is a hard rule, not a judgment call.

## General cron/agent hygiene
- Cron jobs run in a fresh session with no memory of prior conversations —
  every prompt must be fully self-contained (paths, rules, format) since
  the job can't ask clarifying questions mid-run. If you want a job to
  build on its own previous output (for incremental dedup awareness beyond
  just your database), use your scheduler's "continuity" feature.
- If your scheduler supports attaching a cron delivery to a continuable
  conversation, that's the cleanest way to implement an approval-gated
  flow: the user replies in that same thread, and the same agent session
  continues with full tool access to act on the reply (fill form →
  screenshot → wait for final confirm → submit), rather than needing a
  second cron fire.
