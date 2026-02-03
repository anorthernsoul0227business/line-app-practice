"""SQLiteデータベースモジュール"""
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional
from contextlib import contextmanager

DB_PATH = Path(__file__).parent.parent / 'data' / 'app.db'


def init_db() -> None:
    """データベースを初期化"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with get_connection() as conn:
        cursor = conn.cursor()

        # ユーザーテーブル
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                line_user_id TEXT UNIQUE NOT NULL,
                stripe_customer_id TEXT,
                language TEXT DEFAULT 'ja',
                is_premium INTEGER DEFAULT 0,
                subscription_status TEXT,
                subscription_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        ''')

        # クーポンテーブル
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS coupons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                coupon_type TEXT NOT NULL,
                value REAL NOT NULL,
                description TEXT,
                max_uses INTEGER,
                used_count INTEGER DEFAULT 0,
                expires_at TEXT,
                is_active INTEGER DEFAULT 1,
                created_at TEXT NOT NULL
            )
        ''')

        # ユーザークーポン利用履歴テーブル
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_coupons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                coupon_id INTEGER NOT NULL,
                issued_at TEXT NOT NULL,
                used_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (coupon_id) REFERENCES coupons (id)
            )
        ''')

        conn.commit()


@contextmanager
def get_connection():
    """データベース接続のコンテキストマネージャー"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


# ========== ユーザー関連 ==========

def get_user_by_line_id(line_user_id: str) -> Optional[dict]:
    """LINE IDでユーザーを取得"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM users WHERE line_user_id = ?',
            (line_user_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None


def create_user(line_user_id: str, language: str = 'ja') -> dict:
    """新規ユーザーを作成"""
    now = datetime.now().isoformat()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO users (line_user_id, language, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        ''', (line_user_id, language, now, now))
        conn.commit()
        return get_user_by_line_id(line_user_id)


def get_or_create_user(line_user_id: str) -> dict:
    """ユーザーを取得、なければ作成"""
    user = get_user_by_line_id(line_user_id)
    if not user:
        user = create_user(line_user_id)
    return user


def update_user(line_user_id: str, **kwargs) -> None:
    """ユーザー情報を更新"""
    allowed_fields = [
        'stripe_customer_id', 'language', 'is_premium',
        'subscription_status', 'subscription_id'
    ]
    updates = {k: v for k, v in kwargs.items() if k in allowed_fields}

    if not updates:
        return

    updates['updated_at'] = datetime.now().isoformat()

    set_clause = ', '.join(f'{k} = ?' for k in updates.keys())
    values = list(updates.values()) + [line_user_id]

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            f'UPDATE users SET {set_clause} WHERE line_user_id = ?',
            values
        )
        conn.commit()


def is_premium_user(line_user_id: str) -> bool:
    """ユーザーがプレミアム会員かどうか"""
    user = get_user_by_line_id(line_user_id)
    return bool(user and user['is_premium'])


# ========== クーポン関連 ==========

def create_coupon(
    code: str,
    coupon_type: str,
    value: float,
    description: str = None,
    max_uses: int = None,
    expires_at: str = None
) -> dict:
    """クーポンを作成

    Args:
        code: クーポンコード
        coupon_type: 'percent' (割引率) または 'fixed' (固定金額)
        value: 割引値（percentなら0-100、fixedなら金額）
        description: 説明
        max_uses: 最大使用回数
        expires_at: 有効期限（ISO形式）
    """
    now = datetime.now().isoformat()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO coupons (code, coupon_type, value, description, max_uses, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (code, coupon_type, value, description, max_uses, expires_at, now))
        conn.commit()

        cursor.execute('SELECT * FROM coupons WHERE code = ?', (code,))
        return dict(cursor.fetchone())


def get_coupon_by_code(code: str) -> Optional[dict]:
    """クーポンコードでクーポンを取得"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM coupons WHERE code = ?', (code,))
        row = cursor.fetchone()
        return dict(row) if row else None


def issue_coupon_to_user(user_id: int, coupon_id: int) -> None:
    """ユーザーにクーポンを発行"""
    now = datetime.now().isoformat()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO user_coupons (user_id, coupon_id, issued_at)
            VALUES (?, ?, ?)
        ''', (user_id, coupon_id, now))
        conn.commit()


def get_user_coupons(line_user_id: str) -> list[dict]:
    """ユーザーのクーポン一覧を取得"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT c.*, uc.issued_at, uc.used_at
            FROM user_coupons uc
            JOIN coupons c ON uc.coupon_id = c.id
            JOIN users u ON uc.user_id = u.id
            WHERE u.line_user_id = ?
            AND uc.used_at IS NULL
            AND c.is_active = 1
            AND (c.expires_at IS NULL OR c.expires_at > ?)
        ''', (line_user_id, datetime.now().isoformat()))
        return [dict(row) for row in cursor.fetchall()]
