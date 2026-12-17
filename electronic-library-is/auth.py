import hashlib
import sqlite3

DB_NAME = "library.db"


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def create_users_table(db_name=DB_NAME):
    conn = sqlite3.connect(db_name)
    try:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    login TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('библиотекарь', 'администратор'))
                )
            """)
            count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            if count == 0:
                conn.executemany(
                    "INSERT INTO users (login, password_hash, role) VALUES (?, ?, ?)",
                    [
                        ("admin", hash_password("admin123"), "администратор"),
                        ("librarian", hash_password("lib12345"), "библиотекарь"),
                    ],
                )
    finally:
        conn.close()


def add_user(login, password, role, db_name=DB_NAME):
    login = str(login).strip()
    if not login or len(password) < 6:
        raise ValueError("Логин не может быть пустым, а пароль должен быть не короче 6 символов")
    if role not in ("библиотекарь", "администратор"):
        raise ValueError("Недопустимая роль пользователя")

    conn = sqlite3.connect(db_name)
    try:
        with conn:
            conn.execute(
                "INSERT INTO users (login, password_hash, role) VALUES (?, ?, ?)",
                (login, hash_password(password), role),
            )
    except sqlite3.IntegrityError:
        raise ValueError("Пользователь с таким логином уже существует")
    finally:
        conn.close()


def check_login(login, password, db_name=DB_NAME):
    conn = sqlite3.connect(db_name)
    try:
        row = conn.execute(
            "SELECT role FROM users WHERE login = ? AND password_hash = ?",
            (str(login).strip(), hash_password(password)),
        ).fetchone()
    finally:
        conn.close()
    return row[0] if row else None
