"""SQLite bağlantısı ve tablolar."""
import sqlite3

from flask import current_app, g

SEMA = """
CREATE TABLE IF NOT EXISTS kullanicilar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad TEXT NOT NULL UNIQUE,
    sifre TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notlar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id),
    baslik TEXT NOT NULL,
    icerik TEXT NOT NULL
);
"""


def db_al():
    """İstek boyunca kullanılacak bağlantıyı döndürür."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def db_kapat(hata=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def tablolari_olustur():
    db_al().executescript(SEMA)
