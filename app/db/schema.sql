CREATE TABLE IF NOT EXISTS subjects(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK(trim(name)<>''),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS lessons(
  id INTEGER PRIMARY KEY,
  subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
  name TEXT NOT NULL CHECK(trim(name)<>''),
  marks REAL CHECK(marks>=0),
  status TEXT NOT NULL DEFAULT 'not_started' CHECK(status IN('not_started','in_progress','covered')),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS study_sessions(
  id INTEGER PRIMARY KEY,
  subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
  date TEXT NOT NULL CHECK(date IS date(date)), start_time TEXT NOT NULL, minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 1440),
  notes TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS study_session_lessons(
  session_id INTEGER NOT NULL REFERENCES study_sessions(id) ON DELETE CASCADE,
  lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
  PRIMARY KEY(session_id,lesson_id)
);
CREATE TABLE IF NOT EXISTS gym_exercises(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK(trim(name)<>''),
  archived INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS gym_sessions(
  id INTEGER PRIMARY KEY,
  date TEXT NOT NULL CHECK(date IS date(date)), start_time TEXT NOT NULL, minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 1440),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS gym_session_exercises(
  id INTEGER PRIMARY KEY,
  session_id INTEGER NOT NULL REFERENCES gym_sessions(id) ON DELETE CASCADE,
  exercise_id INTEGER NOT NULL REFERENCES gym_exercises(id) ON DELETE RESTRICT,
  sets INTEGER CHECK(sets>0),
  reps INTEGER CHECK(reps>0),
  weight REAL CHECK(weight>=0),
  minutes INTEGER CHECK(minutes>0),
  notes TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sports(
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE COLLATE NOCASE CHECK(trim(name)<>''),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS sport_sessions(
  id INTEGER PRIMARY KEY,
  sport_id INTEGER NOT NULL REFERENCES sports(id) ON DELETE CASCADE,
  date TEXT NOT NULL CHECK(date IS date(date)), start_time TEXT NOT NULL, minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 1440),
  notes TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS user_settings(
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reminder_config(
  weekday INTEGER PRIMARY KEY CHECK(weekday BETWEEN 0 AND 6),
  last_notified TEXT
);
CREATE INDEX IF NOT EXISTS ix0 ON lessons(subject_id);
CREATE INDEX IF NOT EXISTS ix1 ON study_sessions(subject_id,date);
CREATE INDEX IF NOT EXISTS ix2 ON study_sessions(date);
CREATE INDEX IF NOT EXISTS ix3 ON study_session_lessons(lesson_id);
CREATE INDEX IF NOT EXISTS ix4 ON gym_sessions(date);
CREATE INDEX IF NOT EXISTS ix5 ON gym_session_exercises(session_id);
CREATE INDEX IF NOT EXISTS ix6 ON gym_session_exercises(exercise_id);
CREATE INDEX IF NOT EXISTS ix7 ON sport_sessions(sport_id,date);
CREATE INDEX IF NOT EXISTS ix8 ON sport_sessions(date);
