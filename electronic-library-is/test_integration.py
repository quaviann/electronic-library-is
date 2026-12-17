import os
import tempfile
import unittest
import db


class TestLibraryScenarios(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db_name = os.path.join(self.folder.name, "test_int.db")
        db.init_db(self.db_name)

    def tearDown(self):
        self.folder.cleanup()

    def test_full_book_lifecycle(self):
        db.add_book("Преступление и наказание", "Ф. М. Достоевский", 3, self.db_name)
        db.add_reader("Петрова Анна Сергеевна", self.db_name)
        found = db.find_books("преступление", self.db_name)
        book_id = found[0][0]

        db.issue_book(book_id, 1, self.db_name)
        self.assertEqual(db.get_available_copies(book_id, self.db_name), 2)
        loans = db.get_loans(self.db_name)
        self.assertEqual(len(loans), 1)
        self.assertEqual(loans[0][4], "выдана")

        db.return_book(loans[0][0], self.db_name)
        self.assertEqual(db.get_available_copies(book_id, self.db_name), 3)
        loans_after = db.get_loans(self.db_name)
        self.assertEqual(loans_after[0][4], "возвращена")

    def test_failed_issue_leaves_no_trace(self):
        db.add_book("Изучаем Python", "Марк Лутц", 2, self.db_name)
        with self.assertRaises(ValueError):
            db.issue_book(1, 777, self.db_name)
        self.assertEqual(db.get_available_copies(1, self.db_name), 2)
        self.assertEqual(db.get_loans(self.db_name), [])

    def test_issue_until_zero_stock(self):
        db.add_book("Алгоритмы", "Т. Кормен", 2, self.db_name)
        db.add_reader("Сидоров П. П.", self.db_name)
        db.issue_book(1, 1, self.db_name)
        db.issue_book(1, 1, self.db_name)
        self.assertEqual(db.get_available_copies(1, self.db_name), 0)
        with self.assertRaises(ValueError):
            db.issue_book(1, 1, self.db_name)
        self.assertEqual(db.get_available_copies(1, self.db_name), 0)
        self.assertEqual(len(db.get_loans(self.db_name)), 2)
