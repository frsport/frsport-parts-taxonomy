-- D1 schema for the contribution gateway. Apply with:
--   npx wrangler d1 execute <db> --remote --file=schema.sql
CREATE TABLE IF NOT EXISTS verified_emails (
  email_hash TEXT PRIMARY KEY,      -- HMAC-SHA256(pepper, lower(email)), hex
  email      TEXT NOT NULL,         -- private, never shown publicly, never put in GitHub
  verified_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS email_codes (
  email_hash TEXT PRIMARY KEY,
  code_hash  TEXT NOT NULL,
  expires_at INTEGER NOT NULL,
  attempts   INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sessions (
  token_hash TEXT PRIMARY KEY,      -- SHA-256 of the cookie value
  email_hash TEXT NOT NULL,
  expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS rate (
  k TEXT NOT NULL,                  -- e.g. "prop:email:<hash>" or "code:ip:<hash>"
  bucket TEXT NOT NULL,             -- day "2026-12-02" or hour "2026-12-02T09"
  n INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (k, bucket)
);
CREATE TABLE IF NOT EXISTS proposals (
  id TEXT PRIMARY KEY,              -- random id
  ref TEXT NOT NULL,                -- hashed submitter reference shown on GitHub, "u_" + 10 hex
  type TEXT NOT NULL,
  term_id TEXT,
  proposal TEXT NOT NULL,
  evidence_url TEXT,
  status TEXT NOT NULL,             -- queued | filed | error
  issue_number INTEGER,
  issue_url TEXT,
  created_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS proposals_status ON proposals(status, created_at);
