import os
import tempfile
import unittest
import db
import auth


class TestLibraryDB(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db_name = os.path.join(self.folder.name, "test_lib.db")
        db.init_db(self.db_name)
        auth.create_users_table(self.db_name)
        db.add_book("Мастер и Маргарита", "М. А. Булгаков", 2, self.db_name)
        db.add_reader("Иванов Иван Иванович", self.db_name)

    def tearDown(self):
        self.folder.cleanup()

    def test_add_book_success(self):
        db.add_book("1984", "Джордж Оруэлл", 4, self.db_name)
        books = db.find_books("", self.db_name)
        self.assertEqual(len(books), 2)

    def test_add_book_invalid_inputs(self):
        invalid_cases = [
            ("", "Автор", 3),
            ("Название", "   ", 3),
            ("Название", "Автор", 0),
            ("Название", "Автор", -2),
            ("Название", "Автор", "abc"),
            ("Название", "Автор", "2.5"),
        ]
        for title, author, copies in invalid_cases:
            with self.subTest(title=title, author=author, copies=copies):
                with self.assertRaises(ValueError):
                    db.add_book(title, author, copies, self.db_name)

    def test_find_books_ignores_case_cyrillic(self):
        rows = db.find_books("МАСТЕР", self.db_name)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], "Мастер и Маргарита")

    def test_issue_book_reduces_available(self):
        db.issue_book(1, 1, self.db_name)
        self.assertEqual(db.get_available_copies(1, self.db_name), 1)

    def test_issue_book_no_copies_left(self):
        db.issue_book(1, 1, self.db_name)
        db.issue_book(1, 1, self.db_name)
        self.assertEqual(db.get_available_copies(1, self.db_name), 0)
        with self.assertRaises(ValueError):
            db.issue_book(1, 1, self.db_name)

    def test_issue_book_nonexistent_reader(self):
        with self.assertRaises(ValueError):
            db.issue_book(1, 999, self.db_name)

    def test_return_book_twice_raises(self):
        db.issue_book(1, 1, self.db_name)
        db.return_book(1, self.db_name)
        with self.assertRaises(ValueError):
            db.return_book(1, self.db_name)

    def test_auth_login_and_roles(self):
        self.assertEqual(auth.check_login("admin", "admin123", self.db_name), "администратор")
        self.assertEqual(auth.check_login("librarian", "lib12345", self.db_name), "библиотекарь")
        self.assertIsNone(auth.check_login("admin", "wrongpass", self.db_name))
