import sqlite3
import json
import os
from datetime import date
from typing import List, Optional
from models.data_model import SchoolContent, TeacherProfile

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "digischool.db")

def _configured_db_path():
    database_url = os.getenv("DATABASE_URL", "").strip()
    if database_url.startswith("sqlite:///"):
        sqlite_path = database_url[len("sqlite:///"):].replace("/", os.sep)
        return sqlite_path if os.path.isabs(sqlite_path) else os.path.abspath(sqlite_path)
    return os.getenv("DIGISCHOOL_DB_PATH", "").strip() or DEFAULT_DB_PATH

class SQLiteDB:
    """Simple synchronous SQLite helper for DigiSchoolAgent with auto-increment ID and column auto-migrations."""

    def __init__(self, db_path: Optional[str] = None):
        if not db_path or db_path == "digischool.db":
            self.db_path = _configured_db_path()
        else:
            self.db_path = db_path
        self._init_tables()
        self._migrate_tables()

    def connect(self):
        """Create a SQLite connection with row access by column names."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_tables(self):
        """Initialize the school_content and teacher_profile tables."""
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS school_content (
                    content_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    teacher_id TEXT NOT NULL,
                    class_name TEXT NOT NULL,
                    subject TEXT,
                    date_uploaded TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    attachment_urls TEXT,
                    status TEXT DEFAULT 'published',
                    priority TEXT DEFAULT 'medium',
                    due_date TEXT,
                    tags TEXT,
                    version INTEGER DEFAULT 1,
                    parent_notified INTEGER DEFAULT 0,
                    views INTEGER DEFAULT 0
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS teacher_profile (
                    teacher_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    subject_specialization TEXT NOT NULL,
                    department TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    is_active INTEGER DEFAULT 1,
                    joined_date TEXT
                );
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_school_content_type ON school_content(content_type);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_school_content_class ON school_content(class_name);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_school_content_status ON school_content(status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_school_content_due_date ON school_content(due_date);")
            conn.commit()

    def _migrate_tables(self):
        """Safely add missing columns to existing SQLite database tables."""
        with self.connect() as conn:
            cursor = conn.cursor()
            
            # Migrate school_content columns
            cursor.execute("PRAGMA table_info(school_content);")
            content_cols = {col["name"] for col in cursor.fetchall()}
            content_migrations = [
                ("status", "TEXT DEFAULT 'published'"),
                ("priority", "TEXT DEFAULT 'medium'"),
                ("due_date", "TEXT"),
                ("tags", "TEXT"),
                ("version", "INTEGER DEFAULT 1"),
                ("parent_notified", "INTEGER DEFAULT 0"),
                ("views", "INTEGER DEFAULT 0"),
            ]
            for col_name, col_def in content_migrations:
                if col_name not in content_cols:
                    cursor.execute(f"ALTER TABLE school_content ADD COLUMN {col_name} {col_def};")

            # Migrate teacher_profile columns
            cursor.execute("PRAGMA table_info(teacher_profile);")
            teacher_cols = {col["name"] for col in cursor.fetchall()}
            teacher_migrations = [
                ("email", "TEXT"),
                ("phone", "TEXT"),
                ("is_active", "INTEGER DEFAULT 1"),
                ("joined_date", "TEXT"),
            ]
            for col_name, col_def in teacher_migrations:
                if col_name not in teacher_cols:
                    cursor.execute(f"ALTER TABLE teacher_profile ADD COLUMN {col_name} {col_def};")
            
            conn.commit()

    def execute(self, query: str, params: tuple = ()):
        """Run insert, update, or delete SQL commands."""
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            return cursor.lastrowid

    def fetch_all(self, query: str, params: tuple = ()) -> List[dict]:
        """Fetch multiple rows as list of dicts."""
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def fetch_one(self, query: str, params: tuple = ()) -> Optional[dict]:
        """Fetch single row as dict."""
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            row = cursor.fetchone()
            return dict(row) if row else None

    # ----------------- Convenience methods for SchoolContent -----------------

    def insert_content(self, content: SchoolContent) -> int:
        """Insert a new content record. Returns the auto-generated ID."""
        due_date_str = content.due_date.isoformat() if content.due_date else None
        return self.execute("""
            INSERT INTO school_content (
                teacher_id, class_name, subject,
                date_uploaded, content_type, title, description, attachment_urls,
                status, priority, due_date, tags, version, parent_notified, views
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            content.teacher_id,
            content.class_name,
            content.subject,
            content.date_uploaded.isoformat() if hasattr(content.date_uploaded, 'isoformat') else str(content.date_uploaded),
            content.content_type,
            content.title,
            content.description,
            json.dumps(content.attachment_urls) if content.attachment_urls else None,
            content.status,
            content.priority,
            due_date_str,
            json.dumps(content.tags) if content.tags else None,
            content.version,
            1 if content.parent_notified else 0,
            content.views
        ))

    def _row_to_content(self, row: dict) -> SchoolContent:
        row_date = row["date_uploaded"]
        if isinstance(row_date, str):
            row_date = date.fromisoformat(row_date)
            
        due_date_val = row.get("due_date")
        if isinstance(due_date_val, str) and due_date_val:
            due_date_val = date.fromisoformat(due_date_val)
        else:
            due_date_val = None

        tags_raw = row.get("tags")
        tags_list = json.loads(tags_raw) if tags_raw else []

        attachments_raw = row.get("attachment_urls")
        attachments_list = json.loads(attachments_raw) if attachments_raw else []

        return SchoolContent(
            content_id=row["content_id"],
            teacher_id=row["teacher_id"],
            class_name=row["class_name"],
            subject=row["subject"],
            date_uploaded=row_date,
            content_type=row["content_type"],
            title=row["title"],
            description=row["description"],
            attachment_urls=attachments_list,
            status=row.get("status") or "published",
            priority=row.get("priority") or "medium",
            due_date=due_date_val,
            tags=tags_list,
            version=row.get("version") or 1,
            parent_notified=bool(row.get("parent_notified", 0)),
            views=row.get("views") or 0
        )

    def get_all_contents(self) -> List[SchoolContent]:
        rows = self.fetch_all("SELECT * FROM school_content")
        return [self._row_to_content(row) for row in rows]

    def get_contents_paginated(
        self,
        skip: int,
        limit: int,
        class_name: Optional[str] = None,
        subject: Optional[str] = None,
        content_type: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[SchoolContent]:
        clauses = []
        params = []
        filters = (
            ("class_name", class_name),
            ("subject", subject),
            ("content_type", content_type),
            ("status", status),
        )
        for column, value in filters:
            if value:
                clauses.append(f"LOWER({column}) = LOWER(?)")
                params.append(value)

        query = "SELECT * FROM school_content"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY content_id DESC LIMIT ? OFFSET ?"
        params.extend((limit, skip))
        rows = self.fetch_all(query, tuple(params))
        return [self._row_to_content(row) for row in rows]

    def insert_contents(self, contents: List[SchoolContent]) -> List[SchoolContent]:
        if not contents:
            return []

        values = []
        for content in contents:
            values.append((
                content.teacher_id,
                content.class_name,
                content.subject,
                content.date_uploaded.isoformat(),
                content.content_type,
                content.title,
                content.description,
                json.dumps(content.attachment_urls) if content.attachment_urls else None,
                content.status,
                content.priority,
                content.due_date.isoformat() if content.due_date else None,
                json.dumps(content.tags) if content.tags else None,
                content.version,
                1 if content.parent_notified else 0,
                content.views,
            ))

        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.executemany("""
                INSERT INTO school_content (
                    teacher_id, class_name, subject, date_uploaded, content_type,
                    title, description, attachment_urls, status, priority, due_date,
                    tags, version, parent_notified, views
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, values)
            first_id = cursor.lastrowid - len(values) + 1
            conn.commit()

        for offset, content in enumerate(contents):
            content.content_id = first_id + offset
        return contents

    def get_content_by_id(self, content_id: int) -> Optional[SchoolContent]:
        row = self.fetch_one("SELECT * FROM school_content WHERE content_id=?", (content_id,))
        return self._row_to_content(row) if row else None

    def update_content(self, content_id: int, update_data: dict) -> Optional[SchoolContent]:
        existing = self.get_content_by_id(content_id)
        if not existing:
            return None
        
        # Handle dict or model updates safely
        updated_dict = existing.dict()
        for k, v in update_data.items():
            if k in updated_dict and v is not None:
                updated_dict[k] = v
                
        updated = SchoolContent(**updated_dict)
        
        due_date_str = updated.due_date.isoformat() if updated.due_date else None
        date_uploaded_str = updated.date_uploaded.isoformat() if hasattr(updated.date_uploaded, 'isoformat') else str(updated.date_uploaded)

        self.execute("""
            UPDATE school_content SET
                teacher_id=?, class_name=?, subject=?,
                date_uploaded=?, content_type=?, title=?, description=?, attachment_urls=?,
                status=?, priority=?, due_date=?, tags=?, version=?, parent_notified=?, views=?
            WHERE content_id=?
        """, (
            updated.teacher_id,
            updated.class_name,
            updated.subject,
            date_uploaded_str,
            updated.content_type,
            updated.title,
            updated.description,
            json.dumps(updated.attachment_urls) if updated.attachment_urls else None,
            updated.status,
            updated.priority,
            due_date_str,
            json.dumps(updated.tags) if updated.tags else None,
            updated.version,
            1 if updated.parent_notified else 0,
            updated.views,
            content_id
        ))
        return updated

    def delete_content(self, content_id: int) -> bool:
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM school_content WHERE content_id=?", (content_id,))
            conn.commit()
            return cursor.rowcount > 0

    # ----------------- TeacherProfile methods -----------------

    def insert_teacher(self, teacher: TeacherProfile) -> str:
        """Insert a new teacher profile."""
        joined_str = teacher.joined_date.isoformat() if hasattr(teacher.joined_date, 'isoformat') else str(teacher.joined_date)
        self.execute("""
            INSERT OR REPLACE INTO teacher_profile (teacher_id, name, subject_specialization, department, email, phone, is_active, joined_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            teacher.teacher_id,
            teacher.name,
            teacher.subject_specialization,
            teacher.department,
            teacher.email,
            teacher.phone,
            1 if teacher.is_active else 0,
            joined_str
        ))
        return teacher.teacher_id

    def get_all_teachers(self) -> List[TeacherProfile]:
        rows = self.fetch_all("SELECT * FROM teacher_profile")
        teachers = []
        for row in rows:
            jd = row.get("joined_date")
            if isinstance(jd, str) and jd:
                jd = date.fromisoformat(jd)
            else:
                jd = date.today()
            teachers.append(TeacherProfile(
                teacher_id=row["teacher_id"],
                name=row["name"],
                subject_specialization=row["subject_specialization"],
                department=row["department"],
                email=row.get("email"),
                phone=row.get("phone"),
                is_active=bool(row.get("is_active", 1)),
                joined_date=jd
            ))
        return teachers

    def get_teacher_by_id(self, teacher_id: str) -> Optional[TeacherProfile]:
        row = self.fetch_one("SELECT * FROM teacher_profile WHERE teacher_id=?", (teacher_id,))
        if not row:
            return None
        jd = row.get("joined_date")
        if isinstance(jd, str) and jd:
            jd = date.fromisoformat(jd)
        else:
            jd = date.today()
        return TeacherProfile(
            teacher_id=row["teacher_id"],
            name=row["name"],
            subject_specialization=row["subject_specialization"],
            department=row["department"],
            email=row.get("email"),
            phone=row.get("phone"),
            is_active=bool(row.get("is_active", 1)),
            joined_date=jd
        )

# ----------------- Initialize database -----------------
db = SQLiteDB()

