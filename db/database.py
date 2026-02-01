import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path


DB_PATH = Path("/workspace/test/db/bot.sqlite3")


@dataclass(frozen=True)
class UserProfile:
    user_id: int
    language: str
    balance: int
    premium_until: str | None
    referrals: int
    last_bonus_at: str | None


class Database:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self._db_path = db_path
        self._conn = sqlite3.connect(db_path)
        self._conn.row_factory = sqlite3.Row

    def close(self) -> None:
        self._conn.close()

    def init(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                language TEXT DEFAULT 'ru',
                created_at TEXT NOT NULL
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS balances (
                user_id INTEGER PRIMARY KEY,
                amount INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS referrals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                referrer_id INTEGER NOT NULL,
                referred_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(referrer_id, referred_id)
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bonuses (
                user_id INTEGER PRIMARY KEY,
                last_claim_at TEXT
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS premium (
                user_id INTEGER PRIMARY KEY,
                until_at TEXT
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS content (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                unique_id TEXT NOT NULL,
                file_id TEXT NOT NULL,
                content_type TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                UNIQUE(unique_id)
            )
            """
        )
        self._conn.commit()

    def ensure_user(self, user_id: int, language: str = "ru") -> None:
        now = datetime.utcnow().isoformat()
        self._conn.execute(
            "INSERT OR IGNORE INTO users (user_id, language, created_at) VALUES (?, ?, ?)",
            (user_id, language, now),
        )
        self._conn.execute(
            "INSERT OR IGNORE INTO balances (user_id, amount, updated_at) VALUES (?, 0, ?)",
            (user_id, now),
        )
        self._conn.execute(
            "INSERT OR IGNORE INTO bonuses (user_id, last_claim_at) VALUES (?, NULL)",
            (user_id,),
        )
        self._conn.execute(
            "INSERT OR IGNORE INTO premium (user_id, until_at) VALUES (?, NULL)",
            (user_id,),
        )
        self._conn.commit()

    def set_language(self, user_id: int, language: str) -> None:
        self._conn.execute("UPDATE users SET language = ? WHERE user_id = ?", (language, user_id))
        self._conn.commit()

    def add_referral(self, referrer_id: int, referred_id: int) -> bool:
        now = datetime.utcnow().isoformat()
        cursor = self._conn.execute(
            "INSERT OR IGNORE INTO referrals (referrer_id, referred_id, created_at) VALUES (?, ?, ?)",
            (referrer_id, referred_id, now),
        )
        self._conn.commit()
        return cursor.rowcount > 0

    def count_referrals(self, user_id: int) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) AS total FROM referrals WHERE referrer_id = ?",
            (user_id,),
        ).fetchone()
        return int(row["total"]) if row else 0

    def get_balance(self, user_id: int) -> int:
        row = self._conn.execute(
            "SELECT amount FROM balances WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return int(row["amount"]) if row else 0

    def update_balance(self, user_id: int, delta: int) -> int:
        now = datetime.utcnow().isoformat()
        self._conn.execute(
            "UPDATE balances SET amount = amount + ?, updated_at = ? WHERE user_id = ?",
            (delta, now, user_id),
        )
        self._conn.commit()
        return self.get_balance(user_id)

    def has_premium(self, user_id: int) -> bool:
        row = self._conn.execute(
            "SELECT until_at FROM premium WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row or row["until_at"] is None:
            return False
        return datetime.fromisoformat(row["until_at"]) > datetime.utcnow()

    def extend_premium(self, user_id: int, days: int) -> str:
        now = datetime.utcnow()
        row = self._conn.execute(
            "SELECT until_at FROM premium WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        current_until = None
        if row and row["until_at"]:
            current_until = datetime.fromisoformat(row["until_at"])
        base = current_until if current_until and current_until > now else now
        new_until = base + timedelta(days=days)
        self._conn.execute(
            "UPDATE premium SET until_at = ? WHERE user_id = ?",
            (new_until.isoformat(), user_id),
        )
        self._conn.commit()
        return new_until.isoformat()

    def can_claim_bonus(self, user_id: int) -> bool:
        row = self._conn.execute(
            "SELECT last_claim_at FROM bonuses WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if not row or row["last_claim_at"] is None:
            return True
        last_claim = datetime.fromisoformat(row["last_claim_at"])
        return datetime.utcnow() - last_claim >= timedelta(days=1)

    def claim_bonus(self, user_id: int, amount: int) -> int:
        now = datetime.utcnow().isoformat()
        self._conn.execute(
            "UPDATE bonuses SET last_claim_at = ? WHERE user_id = ?",
            (now, user_id),
        )
        self._conn.commit()
        return self.update_balance(user_id, amount)

    def add_content(self, user_id: int, unique_id: str, file_id: str, content_type: str) -> int | None:
        now = datetime.utcnow().isoformat()
        cursor = self._conn.execute(
            "INSERT OR IGNORE INTO content (user_id, unique_id, file_id, content_type, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, unique_id, file_id, content_type, now),
        )
        self._conn.commit()
        if cursor.rowcount == 0:
            return None
        return int(cursor.lastrowid)

    def set_content_status(self, content_id: int, status: str) -> None:
        self._conn.execute("UPDATE content SET status = ? WHERE id = ?", (status, content_id))
        self._conn.commit()

    def get_profile(self, user_id: int) -> UserProfile:
        user = self._conn.execute(
            "SELECT language FROM users WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        balance = self.get_balance(user_id)
        premium = self._conn.execute(
            "SELECT until_at FROM premium WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        bonus = self._conn.execute(
            "SELECT last_claim_at FROM bonuses WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        referrals = self.count_referrals(user_id)
        return UserProfile(
            user_id=user_id,
            language=user["language"] if user else "ru",
            balance=balance,
            premium_until=premium["until_at"] if premium else None,
            referrals=referrals,
            last_bonus_at=bonus["last_claim_at"] if bonus else None,
        )

    def list_admin_content(self, status: str = "pending") -> Iterable[sqlite3.Row]:
        return self._conn.execute(
            "SELECT id, user_id, file_id, content_type FROM content WHERE status = ?",
            (status,),
        )
