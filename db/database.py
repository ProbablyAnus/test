import os
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path


DB_PATH = Path(
    os.environ.get(
        "BOT_DB_PATH",
        Path(__file__).resolve().parents[1] / "db" / "bot.sqlite3",
    )
)


@dataclass(frozen=True)
class UserProfile:
    user_id: int
    first_name: str
    language: str
    balance: int
    is_premium: bool
    premium_until: str | None
    ref_count: int
    ref_earned: int
    ref_notify: bool
    daily_bonus_last: str | None


@dataclass(frozen=True)
class BonusStatus:
    can_claim: bool
    remaining_seconds: int


class Database:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._db_path))
        self._conn.row_factory = sqlite3.Row

    def close(self) -> None:
        self._conn.close()

    def _ensure_column(self, table: str, column: str, definition: str) -> None:
        columns = {
            row[1]
            for row in self._conn.execute(f"PRAGMA table_info({table})").fetchall()
        }
        if column not in columns:
            self._conn.execute(f"ALTER TABLE {table} ADD COLUMN {definition}")

    def init(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                first_name TEXT,
                language TEXT DEFAULT 'ru',
                balance INTEGER NOT NULL DEFAULT 0,
                is_premium INTEGER NOT NULL DEFAULT 0,
                premium_until TEXT,
                referrer_id INTEGER,
                ref_count INTEGER NOT NULL DEFAULT 0,
                ref_earned INTEGER NOT NULL DEFAULT 0,
                ref_notify INTEGER NOT NULL DEFAULT 0,
                daily_bonus_last TEXT
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS content (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                file_id TEXT NOT NULL,
                message_id INTEGER,
                unique_hash TEXT UNIQUE,
                category_id INTEGER,
                group_id INTEGER
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                file_id TEXT NOT NULL,
                unique_hash TEXT UNIQUE,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS content_views (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                content_id INTEGER NOT NULL,
                content_type TEXT NOT NULL,
                category_id INTEGER,
                created_at TEXT NOT NULL,
                UNIQUE(user_id, content_id)
            )
            """
        )
        self._ensure_column("users", "first_name", "first_name TEXT")
        self._ensure_column("users", "balance", "balance INTEGER NOT NULL DEFAULT 0")
        self._ensure_column("users", "is_premium", "is_premium INTEGER NOT NULL DEFAULT 0")
        self._ensure_column("users", "premium_until", "premium_until TEXT")
        self._ensure_column("users", "referrer_id", "referrer_id INTEGER")
        self._ensure_column("users", "ref_count", "ref_count INTEGER NOT NULL DEFAULT 0")
        self._ensure_column("users", "ref_earned", "ref_earned INTEGER NOT NULL DEFAULT 0")
        self._ensure_column("users", "ref_notify", "ref_notify INTEGER NOT NULL DEFAULT 0")
        self._ensure_column("users", "daily_bonus_last", "daily_bonus_last TEXT")
        self._ensure_column("content", "type", "type TEXT")
        self._ensure_column("content", "file_id", "file_id TEXT")
        self._ensure_column("content", "message_id", "message_id INTEGER")
        self._ensure_column("content", "unique_hash", "unique_hash TEXT")
        self._ensure_column("content", "category_id", "category_id INTEGER")
        self._ensure_column("content", "group_id", "group_id INTEGER")
        self._conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS content_unique_hash ON content(unique_hash)"
        )
        self._conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS submissions_unique_hash ON submissions(unique_hash)"
        )
        self._conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS content_views_user_content "
            "ON content_views(user_id, content_id)"
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS content_views_user_type "
            "ON content_views(user_id, content_type, category_id)"
        )
        self._conn.commit()

    def ensure_user(self, user_id: int, first_name: str | None, language: str = "ru") -> None:
        self._conn.execute(
            "INSERT OR IGNORE INTO users (user_id, first_name, language) VALUES (?, ?, ?)",
            (user_id, first_name, language),
        )
        if first_name:
            self._conn.execute(
                "UPDATE users SET first_name = ? WHERE user_id = ?",
                (first_name, user_id),
            )
        self._conn.commit()

    def set_language(self, user_id: int, language: str) -> None:
        self._conn.execute("UPDATE users SET language = ? WHERE user_id = ?", (language, user_id))
        self._conn.commit()

    def get_language(self, user_id: int) -> str:
        row = self._conn.execute(
            "SELECT language FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return row["language"] if row else "ru"

    def get_balance(self, user_id: int) -> int:
        row = self._conn.execute(
            "SELECT balance FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return int(row["balance"]) if row else 0

    def update_balance(self, user_id: int, delta: int) -> int:
        self._conn.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id = ?",
            (delta, user_id),
        )
        self._conn.commit()
        return self.get_balance(user_id)

    def has_premium(self, user_id: int) -> bool:
        row = self._conn.execute(
            "SELECT is_premium, premium_until FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            return False
        if not row["premium_until"]:
            return bool(row["is_premium"])
        until = datetime.fromisoformat(row["premium_until"])
        if until <= datetime.utcnow():
            self._conn.execute(
                "UPDATE users SET is_premium = 0, premium_until = NULL WHERE user_id = ?",
                (user_id,),
            )
            self._conn.commit()
            return False
        return True

    def set_premium(self, user_id: int, days: int) -> str:
        now = datetime.utcnow()
        row = self._conn.execute(
            "SELECT premium_until FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        current_until = None
        if row and row["premium_until"]:
            current_until = datetime.fromisoformat(row["premium_until"])
        base = current_until if current_until and current_until > now else now
        new_until = base + timedelta(days=days)
        self._conn.execute(
            "UPDATE users SET is_premium = 1, premium_until = ? WHERE user_id = ?",
            (new_until.isoformat(), user_id),
        )
        self._conn.commit()
        return new_until.isoformat()

    def add_referral(self, referrer_id: int, referred_id: int, reward: int) -> bool:
        row = self._conn.execute(
            "SELECT referrer_id FROM users WHERE user_id = ?",
            (referred_id,),
        ).fetchone()
        if row and row["referrer_id"]:
            return False
        self._conn.execute(
            "UPDATE users SET referrer_id = ? WHERE user_id = ?",
            (referrer_id, referred_id),
        )
        self._conn.execute(
            "UPDATE users SET ref_count = ref_count + 1, ref_earned = ref_earned + ?, "
            "balance = balance + ? WHERE user_id = ?",
            (reward, reward, referrer_id),
        )
        self._conn.commit()
        return True

    def toggle_ref_notify(self, user_id: int) -> bool:
        row = self._conn.execute(
            "SELECT ref_notify FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        current = int(row["ref_notify"]) if row else 0
        new_value = 0 if current == 1 else 1
        self._conn.execute(
            "UPDATE users SET ref_notify = ? WHERE user_id = ?",
            (new_value, user_id),
        )
        self._conn.commit()
        return bool(new_value)

    def get_bonus_status(self, user_id: int) -> BonusStatus:
        row = self._conn.execute(
            "SELECT daily_bonus_last FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row or not row["daily_bonus_last"]:
            return BonusStatus(can_claim=True, remaining_seconds=0)
        last_claim = datetime.fromisoformat(row["daily_bonus_last"])
        next_claim = last_claim + timedelta(days=1)
        remaining = int((next_claim - datetime.utcnow()).total_seconds())
        if remaining <= 0:
            return BonusStatus(can_claim=True, remaining_seconds=0)
        return BonusStatus(can_claim=False, remaining_seconds=remaining)

    def claim_bonus(self, user_id: int, amount: int) -> int:
        now = datetime.utcnow().isoformat()
        self._conn.execute(
            "UPDATE users SET daily_bonus_last = ? WHERE user_id = ?",
            (now, user_id),
        )
        self._conn.commit()
        return self.update_balance(user_id, amount)

    def add_submission(
        self, user_id: int, content_type: str, file_id: str, unique_hash: str
    ) -> int | None:
        now = datetime.utcnow().isoformat()
        cursor = self._conn.execute(
            "INSERT OR IGNORE INTO submissions (user_id, type, file_id, unique_hash, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, content_type, file_id, unique_hash, now),
        )
        self._conn.commit()
        if cursor.rowcount == 0:
            return None
        return int(cursor.lastrowid)

    def count_user_submissions(self, user_id: int) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) AS total FROM submissions WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return int(row["total"]) if row else 0

    def set_submission_status(self, submission_id: int, status: str) -> None:
        self._conn.execute(
            "UPDATE submissions SET status = ? WHERE id = ?",
            (status, submission_id),
        )
        self._conn.commit()

    def add_content(
        self,
        content_type: str,
        message_id: int,
        unique_hash: str,
        group_id: int | None,
    ) -> None:
        self._conn.execute(
            "INSERT OR IGNORE INTO content (type, file_id, message_id, unique_hash, group_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (content_type, "", message_id, unique_hash, group_id),
        )
        self._conn.commit()

    def add_content_view(
        self,
        user_id: int,
        content_id: int,
        content_type: str,
        category_id: int | None,
    ) -> None:
        now = datetime.utcnow().isoformat()
        self._conn.execute(
            "INSERT OR IGNORE INTO content_views (user_id, content_id, content_type, category_id, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, content_id, content_type, category_id, now),
        )
        self._conn.commit()

    def clear_content_views(
        self,
        user_id: int,
        content_type: str,
        category_id: int | None,
    ) -> None:
        if category_id is None:
            self._conn.execute(
                "DELETE FROM content_views WHERE user_id = ? AND content_type = ?",
                (user_id, content_type),
            )
        else:
            self._conn.execute(
                "DELETE FROM content_views WHERE user_id = ? AND content_type = ? AND category_id = ?",
                (user_id, content_type, category_id),
            )
        self._conn.commit()

    def get_random_content_for_user(
        self,
        user_id: int,
        content_type: str,
        category_id: int | None,
        group_id: int | None,
    ) -> sqlite3.Row | None:
        row = self._conn.execute(
            """
            SELECT content.id, content.message_id
            FROM content
            LEFT JOIN content_views
                ON content_views.content_id = content.id
                AND content_views.user_id = ?
            WHERE content.type = ?
                AND content.message_id IS NOT NULL
                AND (? IS NULL OR content.category_id = ?)
                AND (? IS NULL OR content.group_id IS NULL OR content.group_id = ?)
                AND content_views.content_id IS NULL
            ORDER BY RANDOM()
            LIMIT 1
            """,
            (user_id, content_type, category_id, category_id, group_id, group_id),
        ).fetchone()
        if row:
            return row
        self.clear_content_views(user_id, content_type, category_id)
        return self._conn.execute(
            """
            SELECT content.id, content.message_id
            FROM content
            LEFT JOIN content_views
                ON content_views.content_id = content.id
                AND content_views.user_id = ?
            WHERE content.type = ?
                AND content.message_id IS NOT NULL
                AND (? IS NULL OR content.category_id = ?)
                AND (? IS NULL OR content.group_id IS NULL OR content.group_id = ?)
                AND content_views.content_id IS NULL
            ORDER BY RANDOM()
            LIMIT 1
            """,
            (user_id, content_type, category_id, category_id, group_id, group_id),
        ).fetchone()

    def get_random_content(
        self,
        content_type: str,
        category_id: int | None,
        exclude_message_id: int | None = None,
    ) -> sqlite3.Row | None:
        conditions = ["type = ?", "message_id IS NOT NULL"]
        params: list[object] = [content_type]
        if category_id is not None:
            conditions.append("category_id = ?")
            params.append(category_id)
        if exclude_message_id is not None:
            conditions.append("message_id != ?")
            params.append(exclude_message_id)
        where = " AND ".join(conditions)
        if category_id is None:
            row = self._conn.execute(
                f"SELECT id, message_id FROM content WHERE {where} ORDER BY RANDOM() LIMIT 1",
                params,
            ).fetchone()
        else:
            row = self._conn.execute(
                f"SELECT id, message_id FROM content WHERE {where} ORDER BY RANDOM() LIMIT 1",
                params,
            ).fetchone()
        return row

    def has_content_hash(self, unique_hash: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM content WHERE unique_hash = ? LIMIT 1",
            (unique_hash,),
        ).fetchone()
        return row is not None

    def get_profile(self, user_id: int) -> UserProfile:
        row = self._conn.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            return UserProfile(
                user_id=user_id,
                first_name="",
                language="ru",
                balance=0,
                is_premium=False,
                premium_until=None,
                ref_count=0,
                ref_earned=0,
                ref_notify=False,
                daily_bonus_last=None,
            )
        is_premium = bool(row["is_premium"])
        if row["premium_until"]:
            until = datetime.fromisoformat(row["premium_until"])
            if until <= datetime.utcnow():
                self._conn.execute(
                    "UPDATE users SET is_premium = 0, premium_until = NULL WHERE user_id = ?",
                    (user_id,),
                )
                self._conn.commit()
                is_premium = False
        return UserProfile(
            user_id=user_id,
            first_name=row["first_name"] or "",
            language=row["language"] or "ru",
            balance=int(row["balance"]),
            is_premium=is_premium,
            premium_until=row["premium_until"],
            ref_count=int(row["ref_count"]),
            ref_earned=int(row["ref_earned"]),
            ref_notify=bool(row["ref_notify"]),
            daily_bonus_last=row["daily_bonus_last"],
        )

    def count_users(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()
        return int(row["total"]) if row else 0

    def count_premium_users(self) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) AS total FROM users WHERE is_premium = 1"
        ).fetchone()
        return int(row["total"]) if row else 0

    def count_content(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) AS total FROM content").fetchone()
        return int(row["total"]) if row else 0

    def list_users(self) -> Iterable[int]:
        return (row["user_id"] for row in self._conn.execute("SELECT user_id FROM users"))

    def list_pending_submissions(self) -> Iterable[sqlite3.Row]:
        return self._conn.execute(
            "SELECT id, user_id, type, file_id, unique_hash FROM submissions WHERE status = 'pending'"
        )
