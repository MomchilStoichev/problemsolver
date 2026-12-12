-- The shape of our database. Run it with `flask --app flask_template init-db`.
DROP TABLE IF EXISTS votes;
DROP TABLE IF EXISTS reports;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS messages;

-- People who use the app: residents (role 'resident') and staff of a service (role 'staff').
-- They register with name, phone, email and password, and log in with their
-- email or phone and the password.
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'resident',
    service TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Signals (kind 'urgent') and inquiries (kind 'inquiry') about problems in the city.
CREATE TABLE reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users (id),
    kind TEXT NOT NULL,
    category TEXT NOT NULL,
    service TEXT NOT NULL,
    description TEXT NOT NULL,
    address TEXT NOT NULL,
    neighborhood TEXT,
    lat REAL,
    lng REAL,
    photo TEXT,
    status TEXT NOT NULL DEFAULT 'waiting',
    staff_note TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- "This affects me too": one vote per person per report.
CREATE TABLE votes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_id INTEGER NOT NULL REFERENCES reports (id),
    user_id INTEGER NOT NULL REFERENCES users (id),
    UNIQUE (report_id, user_id)
);
