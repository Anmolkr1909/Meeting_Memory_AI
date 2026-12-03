
import sqlite3
from pathlib import Path

# Keep the database inside the project's data folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FOLDER = PROJECT_ROOT / "data"
DATA_FOLDER.mkdir(exist_ok=True)

DB_PATH = DATA_FOLDER / "meeting_memory.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_database():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS meetings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                meeting_date TEXT,
                transcript TEXT,
                analysis TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS action_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                meeting_id INTEGER,
                task TEXT NOT NULL,
                assigned_to TEXT,
                deadline TEXT,
                status TEXT DEFAULT 'Pending',
                FOREIGN KEY (meeting_id) REFERENCES meetings(id)
            )
        """)


def save_meeting(title, meeting_date, transcript, analysis):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO meetings
            (title, meeting_date, transcript, analysis)
            VALUES (?, ?, ?, ?)
        """, (title, meeting_date, transcript, analysis))

        return cursor.lastrowid


def get_all_meetings():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM meetings ORDER BY id DESC
        """)
        return cursor.fetchall()


def get_meeting(meeting_id):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT title, meeting_date, transcript, analysis
            FROM meetings WHERE id = ?
        """, (meeting_id,))
        return cursor.fetchone()


def save_action_item(meeting_id, task, assigned_to, deadline):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO action_items
            (meeting_id, task, assigned_to, deadline, status)
            VALUES (?, ?, ?, ?, 'Pending')
        """, (meeting_id, task, assigned_to, deadline))


def get_all_action_items():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, meeting_id, task, assigned_to, deadline, status
            FROM action_items
            ORDER BY id DESC
        """)
        return cursor.fetchall()


def update_action_status(item_id, new_status):
    allowed_statuses = ["Pending", "In Progress", "Completed"]

    if new_status not in allowed_statuses:
        raise ValueError("Invalid action item status")

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE action_items
            SET status = ?
            WHERE id = ?
        """, (new_status, item_id))


def get_searchable_meetings():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, meeting_date, transcript, analysis
            FROM meetings
            ORDER BY id DESC
        """)
        return cursor.fetchall()
