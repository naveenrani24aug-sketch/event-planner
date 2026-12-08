"""Data layer. Times are local (Asia/Karachi), stored as YYYY-MM-DD and HH:MM."""
import sqlite3
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS venues(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), name TEXT NOT NULL,
 capacity INTEGER NOT NULL CHECK(capacity>0), open TEXT NOT NULL, close TEXT NOT NULL, UNIQUE(user_id,name));
CREATE TABLE IF NOT EXISTS resources(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), name TEXT NOT NULL,
 quantity INTEGER NOT NULL CHECK(quantity>0), UNIQUE(user_id,name));
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
 venue_id INTEGER NOT NULL REFERENCES venues(id), title TEXT NOT NULL, description TEXT, date TEXT NOT NULL,
 start TEXT NOT NULL, end TEXT NOT NULL, attendance INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'planned');
CREATE TABLE IF NOT EXISTS allocations(event_id INTEGER NOT NULL REFERENCES events(id),
 resource_id INTEGER NOT NULL REFERENCES resources(id), quantity INTEGER NOT NULL, PRIMARY KEY(event_id,resource_id));
CREATE TABLE IF NOT EXISTS participants(id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id),
 name TEXT NOT NULL, email TEXT NOT NULL, UNIQUE(event_id,email));
CREATE TABLE IF NOT EXISTS conflicts(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, message TEXT NOT NULL);
"""
def connect(path="events.db"):
    con = sqlite3.connect(path, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript(SCHEMA)
    return con
