CREATE TABLE companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    domain TEXT,
    website TEXT,
    careers_url TEXT,
    description TEXT,
    location TEXT,
    remote_policy TEXT,
    industry TEXT,
    company_size TEXT,
    funding_status TEXT,
    funding_amount TEXT,
    latest_funding_date TEXT,
    funding_source TEXT,
    yc_batch TEXT,
    founded_year TEXT,
    ai_relevance TEXT,
    target_priority INTEGER,
    source TEXT,
    source_url TEXT,
    discovered_at TEXT DEFAULT (datetime('now')),
    last_checked_at TEXT,
    UNIQUE(name, domain)
);
CREATE TABLE sqlite_sequence(name,seq);
CREATE TABLE people (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER REFERENCES companies(id),
    name TEXT NOT NULL,
    role TEXT,
    linkedin_url TEXT,
    github_url TEXT,
    email TEXT,
    email_source TEXT,
    email_confidence TEXT CHECK(email_confidence IN ('HIGH','MEDIUM','LOW',NULL)),
    contact_url TEXT,
    why_relevant TEXT,
    discovered_at TEXT DEFAULT (datetime('now')),
    last_verified_at TEXT,
    UNIQUE(name, company_id, linkedin_url)
);
CREATE TABLE jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER REFERENCES companies(id),
    title TEXT NOT NULL,
    normalized_title TEXT,
    description TEXT,
    url TEXT,
    source TEXT,
    location TEXT,
    remote TEXT,
    employment_type TEXT,
    posted_at TEXT,
    deadline TEXT,
    technologies TEXT,
    match_score INTEGER,
    relevance_reason TEXT,
    status TEXT DEFAULT 'active',
    discovered_at TEXT DEFAULT (datetime('now')),
    last_seen_at TEXT,
    last_reported_at TEXT,
    UNIQUE(company_id, normalized_title, url)
);
CREATE TABLE reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    generated_at TEXT DEFAULT (datetime('now')),
    items_included TEXT,
    summary_json TEXT
);
CREATE TABLE discovery_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT,
    entity_id INTEGER,
    event_type TEXT,
    detail TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER REFERENCES jobs(id),
    resume_variant TEXT,
    resume_path TEXT,
    cover_letter TEXT,
    short_answers TEXT,
    status TEXT DEFAULT 'drafted',
    approval_message_id TEXT,
    reviewed_at TEXT,
    submitted_at TEXT,
    submission_notes TEXT,
    screenshot_path TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(job_id)
);
CREATE TABLE outreach (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id INTEGER REFERENCES people(id),
    company_id INTEGER REFERENCES companies(id),
    job_id INTEGER REFERENCES jobs(id),
    subject TEXT,
    body TEXT,
    status TEXT DEFAULT 'drafted',
    approval_message_id TEXT,
    reviewed_at TEXT,
    sent_at TEXT,
    send_notes TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(person_id)
);
CREATE TABLE config (key TEXT PRIMARY KEY, value TEXT);
