import sqlite3

DB_NAME = "library.db"


def get_connection(db_name=DB_NAME):
    conn = sqlite3.connect(db_name)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_name=DB_NAME, fill_test_data=False):
    conn = get_connection(db_name)
    try:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS books (
                    book_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    total_copies INTEGER NOT NULL CHECK (total_copies >= 0),
                    available_copies INTEGER NOT NULL CHECK (available_copies >= 0)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS readers (
                    reader_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS loans (
                    loan_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    reader_id INTEGER NOT NULL,
                    loan_date TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'выдана',
                    FOREIGN KEY (book_id) REFERENCES books (book_id),
                    FOREIGN KEY (reader_id) REFERENCES readers (reader_id)
                )
            """)
            if fill_test_data:
                count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
                if count == 0:
                    books = [
                        ("Мастер и Маргарита", "М. А. Булгаков", 5, 5),
                        ("Преступление и наказание", "Ф. М. Достоевский", 3, 3),
                        ("Изучаем Python", "Марк Лутц", 4, 4),
                        ("Алгоритмы. Построение и анализ", "Т. Кормен", 2, 2),
                        ("1984", "Джордж Оруэлл", 6, 6),
                    ]
                    conn.executemany(
                        "INSERT INTO books (title, author, total_copies, available_copies) VALUES (?, ?, ?, ?)",
                        books,
                    )
                    conn.executemany(
                        "INSERT INTO readers (full_name) VALUES (?)",
                        [("Иванов Иван Иванович",), ("Петрова Анна Сергеевна",)],
                    )
    finally:
        conn.close()


def add_book(title, author, copies, db_name=DB_NAME):
    title = str(title).strip()
    author = str(author).strip()
    if not title or not author:
        raise ValueError("Введите название книги и автора")
    try:
        copies = int(copies)
    except (ValueError, TypeError):
        raise ValueError("Количество экземпляров должно быть целым числом")
    if copies <= 0:
        raise ValueError("Количество экземпляров должно быть больше нуля")

    conn = get_connection(db_name)
    try:
        with conn:
            conn.execute(
                "INSERT INTO books (title, author, total_copies, available_copies) VALUES (?, ?, ?, ?)",
                (title, author, copies, copies),
            )
    finally:
        conn.close()


def add_reader(full_name, db_name=DB_NAME):
    full_name = str(full_name).strip()
    if not full_name:
        raise ValueError("Введите ФИО читателя")
    conn = get_connection(db_name)
    try:
        with conn:
            conn.execute("INSERT INTO readers (full_name) VALUES (?)", (full_name,))
    finally:
        conn.close()


def find_books(query="", db_name=DB_NAME):
    conn = get_connection(db_name)
    try:
        rows = conn.execute(
            "SELECT book_id, title, author, total_copies, available_copies FROM books ORDER BY book_id"
        ).fetchall()
    finally:
        conn.close()
    q = str(query).strip().lower()
    return [r for r in rows if q in r[1].lower() or q in r[2].lower()]


def get_available_copies(book_id, db_name=DB_NAME):
    conn = get_connection(db_name)
    try:
        row = conn.execute(
            "SELECT available_copies FROM books WHERE book_id = ?", (book_id,)
        ).fetchone()
    finally:
        conn.close()
    return row[0] if row else None


def issue_book(book_id, reader_id, db_name=DB_NAME):
    try:
        book_id = int(book_id)
        reader_id = int(reader_id)
    except (ValueError, TypeError):
        raise ValueError("Некорректный идентификатор книги или читателя")

    conn = get_connection(db_name)
    try:
        with conn:
            book = conn.execute(
                "SELECT available_copies FROM books WHERE book_id = ?", (book_id,)
            ).fetchone()
            if book is None:
                raise ValueError("Книга с таким номером не найдена")
            if book[0] <= 0:
                raise ValueError("Нет доступных экземпляров для выдачи")

            reader = conn.execute(
                "SELECT reader_id FROM readers WHERE reader_id = ?", (reader_id,)
            ).fetchone()
            if reader is None:
                raise ValueError("Читатель с таким номером не найден")

            conn.execute(
                "UPDATE books SET available_copies = available_copies - 1 WHERE book_id = ?",
                (book_id,),
            )
            conn.execute(
                "INSERT INTO loans (book_id, reader_id, loan_date, status) VALUES (?, ?, date('now'), 'выдана')",
                (book_id, reader_id),
            )
    finally:
        conn.close()


def return_book(loan_id, db_name=DB_NAME):
    try:
        loan_id = int(loan_id)
    except (ValueError, TypeError):
        raise ValueError("Некорректный номер выдачи")

    conn = get_connection(db_name)
    try:
        with conn:
            loan = conn.execute(
                "SELECT book_id, status FROM loans WHERE loan_id = ?", (loan_id,)
            ).fetchone()
            if loan is None:
                raise ValueError("Запись о выдаче не найдена")
            if loan[1] == "возвращена":
                raise ValueError("Книга по этой записи уже возвращена")

            conn.execute(
                "UPDATE loans SET status = 'возвращена' WHERE loan_id = ?", (loan_id,)
            )
            conn.execute(
                "UPDATE books SET available_copies = available_copies + 1 WHERE book_id = ?",
                (loan[0],),
            )
    finally:
        conn.close()


def delete_book(book_id, db_name=DB_NAME):
    try:
        book_id = int(book_id)
    except (ValueError, TypeError):
        raise ValueError("Некорректный идентификатор книги")

    conn = get_connection(db_name)
    try:
        with conn:
            active_loans = conn.execute(
                "SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'выдана'",
                (book_id,),
            ).fetchone()[0]
            if active_loans > 0:
                raise ValueError("Нельзя удалить книгу: есть невозвращённые экземпляры")
            conn.execute("DELETE FROM loans WHERE book_id = ?", (book_id,))
            cur = conn.execute("DELETE FROM books WHERE book_id = ?", (book_id,))
            if cur.rowcount == 0:
                raise ValueError("Книга с таким номером не найдена")
    finally:
        conn.close()


def get_loans(db_name=DB_NAME):
    conn = get_connection(db_name)
    try:
        return conn.execute("""
            SELECT loans.loan_id, books.title, readers.full_name, loans.loan_date, loans.status
            FROM loans
            JOIN books ON loans.book_id = books.book_id
            JOIN readers ON loans.reader_id = readers.reader_id
            ORDER BY loans.loan_id
        """).fetchall()
    finally:
        conn.close()
