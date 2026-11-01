# Internship Hunter — Discovery + Application System

An autonomous internship/contractor-role discovery, application, and outreach
pipeline built on [Hermes](https://hermes-agent.nousresearch.com/docs) cron
jobs. It watches YC/startup job boards (and more), scores matches against your
real resume, and — if you choose the full-auto policy — drafts and submits
applications and cold-outreach emails on your behalf.

**This is a framework, not a plug-and-play app.** It requires a running Hermes
install, your own `profile.md` (real resume facts — never fabricated), your
own email account configured for sending (via `himalaya` or equivalent), and
your own browser-automation setup for sites that need a login. See **Setup**
below.

## What it does
Every ~3 hours: discovers internship/contractor openings (configurable target
window, e.g. "Summer 2027 AI/ML/backend"), researches the company and 1-5
relevant people per company (founder/CTO/hiring manager + HR/recruiting),
actively looks for publicly available emails (never guesses/constructs one),
scores each job against your profile, dedupes against what's already known,
and sends you a report.

For strong matches, it can optionally go further: draft a tailored
application (resume variant + cover letter, grounded only in `profile.md`
facts) and a personalized outreach email to a relevant contact — either
holding each for your approval, or (if you opt into the full-auto policy)
filling and submitting automatically, only pausing for genuinely critical
issues (visa/eligibility conflicts, a fact it would need to fabricate, or a
form requiring information it doesn't safely have).

## Two cron jobs
1. **Discovery** — finds, scores, dedupes, and reports jobs/startups/contacts.
   Read-only: never applies, never emails anyone. See *Discovery procedure*.
2. **Application Prep & Outreach** — picks up strong matches from job 1,
   drafts application materials and outreach emails, and either requests your
   approval or auto-submits/auto-sends per your configured policy. See
   *Application-prep procedure* and *Outreach procedure*.

Both jobs are scheduled via Hermes's `cronjob_manage` tool (or the `hermes
cron` CLI) and deliver reports back to whichever channel you configure
(WhatsApp, Telegram, Slack, etc. — whatever Hermes has connected).

## Architecture
```
Cron job 1 (every ~3h) — DISCOVERY
  -> web_search/web_extract -> db_utils upserts (dedup) -> new_since_last_report()
  -> report to you

Cron job 2 (every ~3h, attached to a continuable conversation if you want
            per-item approval) — APPLICATION PREP + (optional) APPROVAL GATE
  -> db_utils.jobs_needing_application_prep(min_match_score=N)
  -> for each: pick_resume_variant() -> draft cover letter from profile.md (no fabrication)
  -> upsert_application(status='pending_review' or auto-submit per policy)
  -> [if approval-gated] you reply APPLY/SKIP/EDIT -> browser automation fills
     the real form, screenshots before final submit, waits for your go-ahead
  -> [if full-auto] fills + submits immediately, screenshots for the record
  -> same pattern for outreach: draft -> (approve or auto-send) -> log
```

## Files
- `db/schema.sql` — SQLite schema (companies, jobs, people, reports,
  discovery_events, applications, outreach, config). Run once:
  `sqlite3 db/hunter.db < db/schema.sql`
- `db/db_utils.py` — dedup-aware upsert helpers + application/outreach
  helpers (`pick_resume_variant`, `upsert_application`,
  `set_application_status`, `jobs_needing_application_prep`,
  `people_needing_outreach_prep`, `upsert_outreach`, `set_outreach_status`,
  `get_config`/`set_config`, etc.)
- `profile.md.example` — copy to `profile.md` and fill with your own real
  facts. This is the only source of truth the agent drafts from.
- `cron/discovery_job_prompt.md` — the Hermes cron prompt for job 1 (template,
  fill in your own target window/sources/policy).
- `cron/application_prep_job_prompt.md` — the Hermes cron prompt for job 2.
- `docs/LESSONS.md` — hard-won operational lessons from running this for
  real (browser-automation quirks, rate limits, email-sending gotchas).
- Directories you should create and `.gitignore` (already set up in this
  repo's `.gitignore`): `applications/`, `outreach/`, `reports/`, `logs/` —
  these will fill with YOUR real drafts/history and should never be
  committed to a shared/public repo.

## Setup
1. Install and configure [Hermes](https://hermes-agent.nousresearch.com/docs).
2. `git clone` this repo somewhere Hermes can read (e.g. `~/internship-hunter/`).
3. `cp profile.md.example profile.md` and fill in your real facts.
4. `sqlite3 db/hunter.db < db/schema.sql` to create a fresh, empty database.
5. Set up outbound email sending (e.g. `himalaya` CLI with your own account)
   and, if you want auto-apply on login-walled sites (Wellfound, YC
   workatstartup, etc.), set up a dedicated automation-browser profile with
   saved credentials via your agent's credential vault (never store
   passwords in plaintext config or in this repo).
6. Decide your approval policy: approval-gated (safer, recommended to start)
   or full-auto (faster, higher trust required). Edit the cron prompt
   templates in `cron/` to reflect your choice and your own target
   window/sources, then create the two cron jobs (`cronjob_manage` /
   `hermes cron create`) pointing at those prompts.
7. Set `config['outreach_cutoff_utc']` (via `db_utils.set_config`) if you want
   outreach to only ever touch companies/people discovered from a specific
   point forward (recommended — keeps outreach scope deliberate, not
   retroactive).

## Resume variants
`pick_resume_variant(title, description, technologies)` in `db_utils.py`
picks between whatever variants you define in `RESUME_MAP` (point
`RESUME_DIR`/`INTERNSHIP_HUNTER_RESUME_DIR` at your own resume folder). Start
with just a `"default"` entry; only add more variants if you genuinely
maintain multiple tailored resumes. Keep an `EXCLUDED_RESUMES` set for any
old/inaccurate files you don't want auto-selected.

## Hard rules (never violate, regardless of approval policy)
- NEVER fabricate a job, funding round, founder name, email, skill, metric,
  or achievement — for applications OR outreach. Only use real `profile.md`
  facts.
- Only report emails found via public, legitimate sources; always label
  confidence (HIGH = explicitly published; MEDIUM = reliable professional
  source like a GitHub/conference bio; LOW = inferred — never present LOW as
  verified). Outreach should only ever pick up HIGH/MEDIUM confidence emails.
- Every company/job/person/funding claim must carry a `source_url`.
- NEVER bypass CAPTCHAs, logins, or anti-bot systems on any application form.
  If a form blocks automated filling, stop and report the URL for manual
  application instead.
- Don't re-report/re-draft something already reported/drafted unless it
  materially changed.
- If nothing new/meaningful was found this cycle, send no report at all —
  don't manufacture noise.
- No credential storage in reports, drafts, or this repo, ever.

## WhatsApp/chat report formats
### Discovery report
```
INTERNSHIP HUNTER
<date> — <time>

NEW HIGH-RELEVANCE JOBS
1. <Company>
   <Title>
   <Location> / <Remote?>
   Match: <score>
   Why: <1-3 short bullets>
   Apply: <URL>

NEW STARTUP TARGETS
N. <Company> — <funding stage, funding source>
   Why relevant: <one line>
   Contact: <name> — LinkedIn: <url> — Email: <email or "none found"> (confidence: HIGH/MEDIUM/LOW)

SUMMARY
New jobs: X | New startups: X | New contacts: X | Emails found: X | Updated: X
```

### Application report (approval-gated variant)
```
INTERNSHIP HUNTER — APPLICATIONS READY FOR REVIEW
<date> — <time>

1. <Company> — <Title>
   Resume: <variant>
   Draft cover letter / short answers: "<excerpt>"
   Apply link: <URL>
   Notes: <any flagged uncertainty>

Reply per job: APPLY <n> | SKIP <n> | EDIT <n>: <feedback>
Batch replies supported: APPLY 3 9 14 / APPLY ALL / APPLY ALL >=80 / etc.
```

### Outreach report (full-auto variant)
```
INTERNSHIP HUNTER — OUTREACH SENT
<date> — <time>

1. <Person Name> (<role>) — <Company>
   Email: <email> (confidence: HIGH/MEDIUM)
   Subject: <subject line>
   Status: Sent

Flagged (not sent, needs your input):
- <Person/Company> — <reason>
```

## Manual commands
- Trigger discovery now: `cronjob_manage(action='run', job_id='<discovery job id>')`
- Trigger application prep now: `cronjob_manage(action='run', job_id='<prep job id>')`
- Inspect DB: `sqlite3 db/hunter.db "select * from applications;"`
- Pause/remove either job: `cronjob_manage(action='pause'|'remove', job_id='<id>')`

## Explicit non-goals / hard boundaries
- No duplicate scheduler infra — two Hermes cron jobs are the entire loop.
- No fabricated resume content, cover letter claims, or outreach claims.
- Outreach is opt-in and go-forward-only by design (via
  `config['outreach_cutoff_utc']`) — it does not retroactively reach out to
  everything ever discovered.

## License
MIT — see `LICENSE`.
