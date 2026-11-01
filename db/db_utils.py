"""
db_utils.py — persistence + dedup helpers for the Internship Hunter system.
DB: SQLite at ~/internship-hunter/db/hunter.db
No network calls here. No outbound contact actions of any kind.
"""
import sqlite3, os, re, datetime

DB_PATH = os.path.expanduser("~/internship-hunter/db/hunter.db")

def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c

def now():
    return datetime.datetime.now().isoformat(timespec="seconds")

def normalize_title(title: str) -> str:
    t = title.lower().strip()
    t = re.sub(r"\(.*?\)", "", t)
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    t = re.sub(r"\b(20\d{2}|summer|fall|spring|winter|intern(ship)?s?)\b", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t

def domain_from_url(url: str) -> str:
    if not url:
        return None
    m = re.search(r"https?://(?:www\.)?([^/]+)", url)
    return m.group(1).lower() if m else url.lower()

# ---------------- COMPANIES ----------------

def upsert_company(name, website=None, careers_url=None, description=None, location=None,
                    remote_policy=None, industry=None, company_size=None, funding_status=None,
                    funding_amount=None, latest_funding_date=None, funding_source=None,
                    yc_batch=None, founded_year=None, ai_relevance=None, target_priority=None,
                    source=None, source_url=None):
    domain = domain_from_url(website)
    c = conn()
    cur = c.cursor()
    row = cur.execute(
        "SELECT id FROM companies WHERE name=? AND (domain=? OR (domain IS NULL AND ? IS NULL))",
        (name, domain, domain)
    ).fetchone()
    if row:
        cid = row["id"]
        cur.execute("""UPDATE companies SET
            website=COALESCE(?,website), careers_url=COALESCE(?,careers_url),
            description=COALESCE(?,description), location=COALESCE(?,location),
            remote_policy=COALESCE(?,remote_policy), industry=COALESCE(?,industry),
            company_size=COALESCE(?,company_size), funding_status=COALESCE(?,funding_status),
            funding_amount=COALESCE(?,funding_amount), latest_funding_date=COALESCE(?,latest_funding_date),
            funding_source=COALESCE(?,funding_source), yc_batch=COALESCE(?,yc_batch),
            founded_year=COALESCE(?,founded_year), ai_relevance=COALESCE(?,ai_relevance),
            target_priority=COALESCE(?,target_priority), last_checked_at=?
            WHERE id=?""",
            (website, careers_url, description, location, remote_policy, industry, company_size,
             funding_status, funding_amount, latest_funding_date, funding_source, yc_batch,
             founded_year, ai_relevance, target_priority, now(), cid))
        event = "updated"
    else:
        cur.execute("""INSERT INTO companies
            (name, domain, website, careers_url, description, location, remote_policy, industry,
             company_size, funding_status, funding_amount, latest_funding_date, funding_source,
             yc_batch, founded_year, ai_relevance, target_priority, source, source_url, last_checked_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (name, domain, website, careers_url, description, location, remote_policy, industry,
             company_size, funding_status, funding_amount, latest_funding_date, funding_source,
             yc_batch, founded_year, ai_relevance, target_priority, source, source_url, now()))
        cid = cur.lastrowid
        event = "discovered"
    cur.execute("INSERT INTO discovery_events (entity_type, entity_id, event_type, detail) VALUES (?,?,?,?)",
                ("company", cid, event, name))
    c.commit()
    c.close()
    return cid, event

# ---------------- JOBS ----------------

def upsert_job(company_id, title, url=None, description=None, source=None, location=None,
               remote=None, employment_type=None, posted_at=None, deadline=None,
               technologies=None, match_score=None, relevance_reason=None):
    nt = normalize_title(title)
    c = conn()
    cur = c.cursor()
    row = cur.execute(
        "SELECT id, title, deadline, description FROM jobs WHERE company_id=? AND normalized_title=? AND (url=? OR url IS NULL OR ? IS NULL)",
        (company_id, nt, url, url)
    ).fetchone()
    if row:
        jid = row["id"]
        materially_changed = (row["deadline"] != deadline) or (row["description"] != description)
        cur.execute("""UPDATE jobs SET title=?, description=COALESCE(?,description), url=COALESCE(?,url),
            source=COALESCE(?,source), location=COALESCE(?,location), remote=COALESCE(?,remote),
            employment_type=COALESCE(?,employment_type), posted_at=COALESCE(?,posted_at),
            deadline=?, technologies=COALESCE(?,technologies), match_score=COALESCE(?,match_score),
            relevance_reason=COALESCE(?,relevance_reason), status='active', last_seen_at=?
            WHERE id=?""",
            (title, description, url, source, location, remote, employment_type, posted_at,
             deadline, technologies, match_score, relevance_reason, now(), jid))
        event = "updated" if materially_changed else "reseen"
    else:
        cur.execute("""INSERT INTO jobs
            (company_id, title, normalized_title, description, url, source, location, remote,
             employment_type, posted_at, deadline, technologies, match_score, relevance_reason, last_seen_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (company_id, title, nt, description, url, source, location, remote, employment_type,
             posted_at, deadline, technologies, match_score, relevance_reason, now()))
        jid = cur.lastrowid
        event = "discovered"
    cur.execute("INSERT INTO discovery_events (entity_type, entity_id, event_type, detail) VALUES (?,?,?,?)",
                ("job", jid, event, title))
    c.commit()
    c.close()
    return jid, event

# ---------------- PEOPLE ----------------

def upsert_person(company_id, name, role=None, linkedin_url=None, github_url=None, email=None,
                   email_source=None, email_confidence=None, contact_url=None, why_relevant=None):
    c = conn()
    cur = c.cursor()
    row = cur.execute(
        "SELECT id FROM people WHERE company_id=? AND name=? AND (linkedin_url=? OR (linkedin_url IS NULL AND ? IS NULL))",
        (company_id, name, linkedin_url, linkedin_url)
    ).fetchone()
    if row:
        pid = row["id"]
        cur.execute("""UPDATE people SET role=COALESCE(?,role), linkedin_url=COALESCE(?,linkedin_url),
            github_url=COALESCE(?,github_url), email=COALESCE(?,email), email_source=COALESCE(?,email_source),
            email_confidence=COALESCE(?,email_confidence), contact_url=COALESCE(?,contact_url),
            why_relevant=COALESCE(?,why_relevant), last_verified_at=? WHERE id=?""",
            (role, linkedin_url, github_url, email, email_source, email_confidence, contact_url,
             why_relevant, now(), pid))
        event = "updated"
    else:
        cur.execute("""INSERT INTO people
            (company_id, name, role, linkedin_url, github_url, email, email_source, email_confidence,
             contact_url, why_relevant, last_verified_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (company_id, name, role, linkedin_url, github_url, email, email_source, email_confidence,
             contact_url, why_relevant, now()))
        pid = cur.lastrowid
        event = "discovered"
    cur.execute("INSERT INTO discovery_events (entity_type, entity_id, event_type, detail) VALUES (?,?,?,?)",
                ("person", pid, event, name))
    c.commit()
    c.close()
    return pid, event

# ---------------- QUERIES ----------------

def new_since_last_report():
    """Jobs/companies/people not yet reported (last_reported_at IS NULL for jobs)."""
    c = conn()
    jobs = c.execute("""SELECT j.*, co.name as company_name FROM jobs j
                         JOIN companies co ON co.id = j.company_id
                         WHERE j.last_reported_at IS NULL AND j.status='active'
                         ORDER BY j.match_score DESC""").fetchall()
    c.close()
    return [dict(r) for r in jobs]

def mark_reported(job_ids):
    if not job_ids:
        return
    c = conn()
    c.executemany("UPDATE jobs SET last_reported_at=? WHERE id=?", [(now(), jid) for jid in job_ids])
    c.commit()
    c.close()

def record_report(items_included, summary_json):
    c = conn()
    c.execute("INSERT INTO reports (items_included, summary_json) VALUES (?,?)",
              (items_included, summary_json))
    c.commit()
    c.close()

def stats():
    c = conn()
    out = {}
    for t in ("companies", "jobs", "people", "reports"):
        out[t] = c.execute(f"SELECT COUNT(*) n FROM {t}").fetchone()["n"]
    c.close()
    return out

def get_company_by_name(name):
    c = conn()
    row = c.execute("SELECT * FROM companies WHERE name=?", (name,)).fetchone()
    c.close()
    return dict(row) if row else None

# ---------------- APPLICATIONS ----------------

RESUME_DIR = os.path.expanduser(os.environ.get("INTERNSHIP_HUNTER_RESUME_DIR", "~/resumes"))
# Map of resume "variants" -> file paths. Configure your own variants in profile.md and here —
# the agent will pick between them per-job via pick_resume_variant() below. At minimum you need
# a "default" entry; add more (e.g. "backend", "research") only if you maintain multiple
# resume versions tailored to different role types.
RESUME_MAP = {
    "default": os.path.join(RESUME_DIR, "resume.pdf"),
}
# Any resume files you've since corrected/retired — never auto-selected even if present in RESUME_DIR.
EXCLUDED_RESUMES = set()

def pick_resume_variant(job_title: str, job_description: str = "", technologies: str = "") -> str:
    """Heuristic resume-variant picker. Returns one of RESUME_MAP's keys."""
    text = f"{job_title} {job_description} {technologies}".lower()
    research_kw = ["research intern", "research scientist", "applied scientist", "phd", "publication",
                   "paper", "lab ", " lab,", "research engineer"]
    backend_kw = ["backend", "fastapi", "microservice", "infrastructure", "platform engineer",
                  "api engineer", "distributed systems", "database"]
    if any(k in text for k in research_kw):
        return "research"
    if any(k in text for k in backend_kw) and not any(k in text for k in ["ml research", "ai research"]):
        return "backend"
    return "default"

def upsert_application(job_id, resume_variant=None, resume_path=None, cover_letter=None,
                        short_answers=None, status=None):
    c = conn()
    cur = c.cursor()
    row = cur.execute("SELECT id FROM applications WHERE job_id=?", (job_id,)).fetchone()
    if row:
        aid = row["id"]
        cur.execute("""UPDATE applications SET
            resume_variant=COALESCE(?,resume_variant), resume_path=COALESCE(?,resume_path),
            cover_letter=COALESCE(?,cover_letter), short_answers=COALESCE(?,short_answers),
            status=COALESCE(?,status), updated_at=? WHERE id=?""",
            (resume_variant, resume_path, cover_letter, short_answers, status, now(), aid))
    else:
        cur.execute("""INSERT INTO applications
            (job_id, resume_variant, resume_path, cover_letter, short_answers, status)
            VALUES (?,?,?,?,?,?)""",
            (job_id, resume_variant, resume_path, cover_letter, short_answers, status or "drafted"))
        aid = cur.lastrowid
    c.commit()
    c.close()
    return aid

def set_application_status(job_id, status, **fields):
    """fields may include reviewed_at, submitted_at, submission_notes, screenshot_path, approval_message_id.
    NOTE: job_id here means jobs.id, NOT applications.id — these differ! Use get_application(job_id)
    first if unsure, or query `SELECT job_id FROM applications WHERE id=<app_id>` to convert.
    Raises if no row matched, so bad calls fail loudly instead of silently no-op'ing (bug found 2026-10-02:
    multiple real submissions were once passed applications.id and silently failed to persist)."""
    c = conn()
    cur = c.cursor()
    sets = ["status=?", "updated_at=?"]
    vals = [status, now()]
    for k, v in fields.items():
        sets.append(f"{k}=?")
        vals.append(v)
    vals.append(job_id)
    cur.execute(f"UPDATE applications SET {', '.join(sets)} WHERE job_id=?", vals)
    if cur.rowcount == 0:
        c.close()
        raise ValueError(f"set_application_status: no application row found with job_id={job_id} "
                          f"(did you pass applications.id instead of jobs.id by mistake?)")
    c.commit()
    c.close()

def get_application(job_id):
    c = conn()
    row = c.execute("SELECT * FROM applications WHERE job_id=?", (job_id,)).fetchone()
    c.close()
    return dict(row) if row else None

def jobs_needing_application_prep(min_match_score=60):
    """Jobs above threshold with no application row yet (or still 'drafted') that fall within
    the May-July 2027 internship window intent (window check done qualitatively by the agent
    using job.posted_at/deadline text since formats vary; this just filters by score+missing app)."""
    c = conn()
    rows = c.execute("""
        SELECT j.*, co.name as company_name, co.website, co.careers_url
        FROM jobs j
        JOIN companies co ON co.id = j.company_id
        LEFT JOIN applications a ON a.job_id = j.id
        WHERE j.status='active' AND j.match_score >= ?
          AND (a.id IS NULL OR a.status = 'drafted')
        ORDER BY j.match_score DESC
    """, (min_match_score,)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def applications_pending_review():
    c = conn()
    rows = c.execute("""
        SELECT a.*, j.title, j.url, co.name as company_name
        FROM applications a
        JOIN jobs j ON j.id = a.job_id
        JOIN companies co ON co.id = j.company_id
        WHERE a.status = 'pending_review'
        ORDER BY a.created_at DESC
    """).fetchall()
    c.close()
    return [dict(r) for r in rows]

def applications_approved_not_submitted():
    c = conn()
    rows = c.execute("""
        SELECT a.*, j.title, j.url, co.name as company_name
        FROM applications a
        JOIN jobs j ON j.id = a.job_id
        JOIN companies co ON co.id = j.company_id
        WHERE a.status = 'approved'
        ORDER BY a.created_at DESC
    """).fetchall()
    c.close()
    return [dict(r) for r in rows]

# ---------------- CONFIG ----------------

def get_config(key, default=None):
    c = conn()
    row = c.execute("SELECT value FROM config WHERE key=?", (key,)).fetchone()
    c.close()
    return row["value"] if row else default

def set_config(key, value):
    c = conn()
    c.execute("INSERT OR REPLACE INTO config (key, value) VALUES (?,?)", (key, value))
    c.commit()
    c.close()

# ---------------- OUTREACH (founder/team cold email) ----------------
# Only for companies/people discovered on or after config['outreach_cutoff_utc'].
# NEVER send without the user's explicit per-person approval. NEVER fabricate
# facts about the candidate, the company, or any claimed prior work/interaction.

def people_needing_outreach_prep(min_confidence="MEDIUM"):
    """People with a real (HIGH/MEDIUM confidence) email, discovered on/after the
    outreach cutoff, from a company with no outreach row yet (or still 'drafted')."""
    cutoff = get_config("outreach_cutoff_utc")
    if not cutoff:
        return []  # no cutoff configured -> outreach stays off, fail closed
    conf_levels = ["HIGH"] if min_confidence == "HIGH" else ["HIGH", "MEDIUM"]
    placeholders = ",".join("?" for _ in conf_levels)
    c = conn()
    rows = c.execute(f"""
        SELECT p.*, co.name as company_name, co.website, co.description as company_description,
               co.industry, co.yc_batch
        FROM people p
        JOIN companies co ON co.id = p.company_id
        LEFT JOIN outreach o ON o.person_id = p.id
        WHERE p.email IS NOT NULL AND p.email_confidence IN ({placeholders})
          AND p.discovered_at >= ?
          AND (o.id IS NULL OR o.status = 'drafted')
        ORDER BY p.discovered_at DESC
    """, (*conf_levels, cutoff)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def upsert_outreach(person_id, company_id=None, job_id=None, subject=None, body=None, status=None):
    c = conn()
    cur = c.cursor()
    row = cur.execute("SELECT id FROM outreach WHERE person_id=?", (person_id,)).fetchone()
    if row:
        oid = row["id"]
        cur.execute("""UPDATE outreach SET
            company_id=COALESCE(?,company_id), job_id=COALESCE(?,job_id),
            subject=COALESCE(?,subject), body=COALESCE(?,body),
            status=COALESCE(?,status), updated_at=? WHERE id=?""",
            (company_id, job_id, subject, body, status, now(), oid))
    else:
        cur.execute("""INSERT INTO outreach
            (person_id, company_id, job_id, subject, body, status)
            VALUES (?,?,?,?,?,?)""",
            (person_id, company_id, job_id, subject, body, status or "drafted"))
        oid = cur.lastrowid
    c.commit()
    c.close()
    return oid

def set_outreach_status(person_id, status, **fields):
    """fields may include reviewed_at, sent_at, send_notes, approval_message_id.
    NOTE: person_id here means people.id, NOT outreach.id. Raises if no row matched."""
    c = conn()
    cur = c.cursor()
    sets = ["status=?", "updated_at=?"]
    vals = [status, now()]
    for k, v in fields.items():
        sets.append(f"{k}=?")
        vals.append(v)
    vals.append(person_id)
    cur.execute(f"UPDATE outreach SET {', '.join(sets)} WHERE person_id=?", vals)
    if cur.rowcount == 0:
        c.close()
        raise ValueError(f"set_outreach_status: no outreach row found with person_id={person_id} "
                          f"(did you pass outreach.id instead of people.id by mistake?)")
    c.commit()
    c.close()

def get_outreach(person_id):
    c = conn()
    row = c.execute("SELECT * FROM outreach WHERE person_id=?", (person_id,)).fetchone()
    c.close()
    return dict(row) if row else None

def outreach_pending_review():
    c = conn()
    rows = c.execute("""
        SELECT o.*, p.name as person_name, p.role, p.email, p.linkedin_url, co.name as company_name
        FROM outreach o
        JOIN people p ON p.id = o.person_id
        JOIN companies co ON co.id = o.company_id
        WHERE o.status = 'pending_review'
        ORDER BY o.created_at DESC
    """).fetchall()
    c.close()
    return [dict(r) for r in rows]
