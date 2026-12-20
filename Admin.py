global Main_Window
import matplotlib
matplotlib.use("TkAgg")
import tkinter as tk
from tkinter import ttk, messagebox


class UserDialog(tk.Toplevel):
    def __init__(self, parent, db, user=None):
        super().__init__(parent)
        self.db = db
        self.user = user
        self.title("Изменить" if user else "Добавить пользователя")
        self.geometry("400x260")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.build()

    def build(self):
        tk.Label(self, text="Имя пользователя").pack(pady=6)
        self.name = ttk.Entry(self, width=30)
        self.name.pack()
        self.name.focus_set()

        hint = " (пусто — без изменений)" if self.user else ""
        tk.Label(self, text="Пароль" + hint).pack(pady=6)
        self.pwd = ttk.Entry(self, width=30, show="*")
        self.pwd.pack()

        if self.user:
            self.name.insert(0, self.user[1])

        frame = tk.Frame(self)
        frame.pack(pady=16)
        ttk.Button(frame, text="Сохранить",
                   command=self.save).pack(side=tk.LEFT, padx=6)
        ttk.Button(frame, text="Отмена",
                   command=self.destroy).pack(side=tk.LEFT, padx=6)

    def save(self):
        n = self.name.get().strip()
        p = self.pwd.get()
        if not n:
            messagebox.showwarning("Внимание", "Введите имя")
            return
        if self.user:
            ok = self.db.update_user(self.user[0], n, p or None)
        else:
            if not p:
                messagebox.showwarning("Внимание", "Введите пароль")
                return
            ok = self.db.register_user(n, p)
        if ok:
            self.destroy()
        else:
            messagebox.showerror("Ошибка", "Имя уже занято")


class Adminapp(tk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.window = parent
        self.db = db
        self.build()
        self.refresh()

    def build(self):
        tb = tk.Frame(self, bg="#b71c1c")
        tb.pack(side=tk.TOP, fill=tk.X)

        for text, cmd in [
            ("Добавить", self.add),
            ("Изменить", self.edit),
            ("Удалить", self.delete),
            ("Обновить", self.refresh),
        ]:
            tk.Button(
                tb, text=text, command=cmd,
                bg="#d32f2f", fg="white", bd=0,
                padx=15, pady=8, font=("Arial", 9),
            ).pack(side=tk.LEFT, padx=3, pady=5)

        tk.Button(
            tb, text="Выйти", command=self.window.show_login,
            bg="#000", fg="white", bd=0, padx=15, pady=8,
            font=("Arial", 9),
        ).pack(side=tk.RIGHT, padx=6, pady=5)

        tk.Label(
            self, text="Управление пользователями",
            font=("Arial", 14, "bold"), fg="#b71c1c",
        ).pack(pady=8)

        self.tree = ttk.Treeview(
            self, columns=("ID", "Name", "Admin"),
            show="headings", height=20,
        )
        for c, h, w in (("ID", "ID", 80),
                        ("Name", "Пользователь", 300),
                        ("Admin", "Админ", 100)):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor=tk.CENTER)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        scroll = tk.Scrollbar(self, command=self.tree.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.configure(yscrollcommand=scroll.set)

    def refresh(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for uid, name, adm in self.db.all_users():
            self.tree.insert("", "end",
                             values=(uid, name, "Да" if adm else "Нет"))

    def sel(self):
        s = self.tree.selection()
        if not s:
            messagebox.showinfo("Инфо", "Выберите пользователя")
            return None
        return self.tree.item(s[0])["values"]

    def add(self):
        dlg = UserDialog(self, self.db)
        self.wait_window(dlg)
        self.refresh()

    def edit(self):
        v = self.sel()
        if not v:
            return
        if v[2] == "Да":
            messagebox.showwarning(
                "Внимание", "Администратора нельзя редактировать"
            )
            return
        dlg = UserDialog(self, self.db, user=(v[0], v[1]))
        self.wait_window(dlg)
        self.refresh()

    def delete(self):
        v = self.sel()
        if not v:
            return
        if v[2] == "Да":
            messagebox.showwarning(
                "Внимание", "Администратора нельзя удалить"
            )
            return
        if messagebox.askyesno("Подтверждение", f"Удалить «{v[1]}»?"):
            self.db.delete_user(v[0])
            self.refresh()
