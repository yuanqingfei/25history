CREATE TABLE IF NOT EXISTS votes (
  pid TEXT NOT NULL,
  uid INTEGER NOT NULL,
  login TEXT NOT NULL,
  choice TEXT NOT NULL,
  ts TEXT NOT NULL,
  PRIMARY KEY (pid, uid)
);
CREATE INDEX IF NOT EXISTS votes_pid ON votes (pid);
