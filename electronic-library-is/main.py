import tkinter as tk
from tkinter import ttk, messagebox
import db
from auth import create_users_table, check_login
from backup import backup_db

db.init_db(fill_test_data=True)
create_users_table()

root = tk.Tk()
root.title("Информационная система: Электронная библиотека")
root.geometry("820x480")
root.withdraw()

attempts = 0
MAX_ATTEMPTS = 3

search_var = tk.StringVar()
title_var = tk.StringVar()
author_var = tk.StringVar()
copies_var = tk.StringVar()
reader_id_var = tk.StringVar(value="1")

frame_top = tk.Frame(root, pady=8)
frame_top.pack(fill="x", padx=10)
tk.Label(frame_top, text="Поиск книги:").pack(side="left")
tk.Entry(frame_top, textvariable=search_var, width=30).pack(side="left", padx=5)


def refresh_table(rows=None):
    if rows is None:
        rows = db.find_books("")
    table.delete(*table.get_children())
    for r in rows:
        table.insert("", "end", values=r)


def on_search():
    refresh_table(db.find_books(search_var.get()))


def on_add():
    try:
        db.add_book(title_var.get(), author_var.get(), copies_var.get())
        title_var.set("")
        author_var.set("")
        copies_var.set("")
        refresh_table()
        messagebox.showinfo("Готово", "Книга добавлена в фонд")
    except ValueError as err:
        messagebox.showerror("Ошибка", str(err))


def on_issue():
    selected = table.selection()
    if not selected:
        messagebox.showwarning("Внимание", "Выберите книгу в таблице")
        return
    book_id = int(table.item(selected[0])["values"][0])
    try:
        db.issue_book(book_id, reader_id_var.get())
        refresh_table()
        messagebox.showinfo("Готово", "Книга выдана читателю")
    except ValueError as err:
        messagebox.showerror("Ошибка", str(err))


def on_return():
    loans = [l for l in db.get_loans() if l[4] == "выдана"]
    if not loans:
        messagebox.showinfo("Информация", "Нет активных выдач для возврата")
        return
    try:
        db.return_book(loans[-1][0])
        refresh_table()
        messagebox.showinfo("Готово", f"Возвращена книга: {loans[-1][1]}")
    except ValueError as err:
        messagebox.showerror("Ошибка", str(err))


def on_delete_book():
    selected = table.selection()
    if not selected:
        messagebox.showwarning("Внимание", "Выберите книгу для удаления")
        return
    book_id = int(table.item(selected[0])["values"][0])
    if messagebox.askyesno("Подтверждение", "Удалить выбранную книгу из фонда?"):
        try:
            db.delete_book(book_id)
            refresh_table()
            messagebox.showinfo("Готово", "Книга удалена")
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))


def on_backup():
    try:
        path = backup_db()
        messagebox.showinfo("Резервное копирование", f"Копия сохранена:\n{path}")
    except FileNotFoundError as err:
        messagebox.showerror("Ошибка", str(err))


tk.Button(frame_top, text="Найти", command=on_search).pack(side="left", padx=3)
tk.Button(frame_top, text="Сбросить", command=lambda: [search_var.set(""), refresh_table()]).pack(side="left")

columns = ("id", "title", "author", "total", "avail")
table = ttk.Treeview(root, columns=columns, show="headings", height=10)
table.heading("id", text="ID")
table.heading("title", text="Название")
table.heading("author", text="Автор")
table.heading("total", text="Всего")
table.heading("avail", text="Доступно")
table.column("id", width=40, anchor="center")
table.column("title", width=260)
table.column("author", width=190)
table.column("total", width=80, anchor="center")
table.column("avail", width=80, anchor="center")
table.pack(fill="both", expand=True, padx=10, pady=5)

frame_bottom = tk.Frame(root, pady=6)
frame_bottom.pack(fill="x", padx=10)
tk.Label(frame_bottom, text="Название:").grid(row=0, column=0)
tk.Entry(frame_bottom, textvariable=title_var, width=18).grid(row=0, column=1, padx=3)
tk.Label(frame_bottom, text="Автор:").grid(row=0, column=2)
tk.Entry(frame_bottom, textvariable=author_var, width=15).grid(row=0, column=3, padx=3)
tk.Label(frame_bottom, text="Экз.:").grid(row=0, column=4)
tk.Entry(frame_bottom, textvariable=copies_var, width=6).grid(row=0, column=5, padx=3)
tk.Button(frame_bottom, text="Добавить книгу", command=on_add).grid(row=0, column=6, padx=6)

tk.Label(frame_bottom, text="ID читателя:").grid(row=1, column=0, pady=8)
tk.Entry(frame_bottom, textvariable=reader_id_var, width=6).grid(row=1, column=1, sticky="w", padx=3)
tk.Button(frame_bottom, text="Выдать выбранную", command=on_issue).grid(row=1, column=2, columnspan=2, padx=5)
tk.Button(frame_bottom, text="Принять последний возврат", command=on_return).grid(row=1, column=4, columnspan=3, padx=5)

frame_admin = tk.Frame(root, pady=4)
frame_admin.pack(fill="x", padx=10)


def open_main_window(role):
    root.title(f"Электронная библиотека — Роль: {role}")
    if role == "администратор":
        tk.Button(frame_admin, text="Удалить книгу", fg="darkred", command=on_delete_book).pack(side="left", padx=5)
        tk.Button(frame_admin, text="Резервная копия БД", command=on_backup).pack(side="left", padx=5)
    refresh_table()
    root.deiconify()


def on_login():
    global attempts
    role = check_login(login_var.get(), password_var.get())
    if role is None:
        attempts += 1
        left = MAX_ATTEMPTS - attempts
        if left <= 0:
            messagebox.showerror("Блокировка", "Превышено число попыток входа. Программа закрывается.", parent=login_win)
            root.destroy()
            return
        messagebox.showerror("Ошибка", f"Неверный логин или пароль. Осталось попыток: {left}", parent=login_win)
        return
    login_win.destroy()
    open_main_window(role)


login_win = tk.Toplevel(root)
login_win.title("Авторизация")
login_win.geometry("320x160")
login_win.protocol("WM_DELETE_WINDOW", root.destroy)

login_var = tk.StringVar()
password_var = tk.StringVar()

tk.Label(login_win, text="Логин:").grid(row=0, column=0, padx=12, pady=8, sticky="e")
tk.Entry(login_win, textvariable=login_var, width=22).grid(row=0, column=1, padx=8)
tk.Label(login_win, text="Пароль:").grid(row=1, column=0, padx=12, pady=8, sticky="e")
tk.Entry(login_win, textvariable=password_var, show="*", width=22).grid(row=1, column=1, padx=8)
tk.Button(login_win, text="Войти", width=15, command=on_login).grid(row=2, column=0, columnspan=2, pady=12)

root.mainloop()
