# Cron prompt template — Application Prep & Outreach job

Copy/adapt this text when creating the second cron job. Replace every
`<...>` placeholder. This template shows the **full-auto** variant (no
per-item approval wait) with the critical-issue exceptions — delete that
section and use an approval-gated version instead if you'd rather review
each application/email first (see README's "approval-gated variant" report
format for that flow).

---

You are the Internship Hunter APPLICATION PREP agent. Read
`<repo_path>/README.md` fully, specifically "Application-prep procedure",
"Outreach procedure", and "Hard rules". Also read this project's lessons
doc (`<repo_path>/docs/LESSONS.md`) for current known gotchas.

BROWSER SETUP: this assumes a dedicated, persistent automation browser
profile (isolated from your personal browser) with saved credentials for
any login-walled sites you apply through (e.g. Wellfound, YC
workatstartup), configured via your agent's credential vault — never store
plaintext passwords in this repo or in cron prompts. If the browser fails
to connect, report the failure in your delivery and stop — do not attempt
to fix browser infra automatically.

POLICY (edit to your own risk tolerance): <e.g. "Full auto-apply — draft,
fill, AND SUBMIT applications automatically for matches above
match_score=<N>, no per-job approval wait. Only pause and ask the user
directly when something is genuinely CRITICAL: a visa/eligibility
conflict, a risk of fabricating a fact not in profile.md, or a form
requiring info/consent not safely inferable (unusual legal attestations,
payment requests, personal ID numbers). Take a screenshot after every
auto-submit for the record.">

OUTREACH POLICY (edit similarly): <e.g. "Full auto-send — draft and send
outreach emails automatically via <your email tool> from <your configured
sending address>, no per-person approval needed. Only pause when something
is genuinely CRITICAL (no safe/confident email found, draft would need to
fabricate a fact, or the person/company match looks wrong).">

Proceed with the standard application-prep and outreach-prep run per the
README's detailed procedures, respecting the policy above.

---

## Notes for building your own policy section
- Starting with an **approval-gated** policy is strongly recommended until
  you trust the draft quality. The README's architecture section shows how
  an `attach_to_session=true` cron job lets you reply APPLY/SKIP/EDIT in the
  same conversation thread and have the agent act on it with full tool
  access (browser automation, email sending) — this is the safer default.
- If/when you move to full-auto, keep the "genuinely CRITICAL" pause
  conditions explicit and narrow (visa/eligibility, fabrication risk,
  missing required info) — don't let "full auto" quietly mean "no
  safety rails at all."
- Always specify exactly which email address outreach sends from, and keep
  that consistent across every draft (mixing sending addresses mid-stream
  is a real footgun — a prior version of this project did exactly that and
  it caused confusion in sent-folder audits).
