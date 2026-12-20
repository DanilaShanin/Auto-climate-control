global app

import tkinter as tk
from tkinter import ttk, messagebox

from model import DB


class RegisterDialog(tk.Toplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.parent = parent
        self.title("Регистрация")
        self.geometry("380x300")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.build()

    def build(self):
        pad = dict(pady=4, padx=20, fill=tk.X)
        tk.Label(self, text="Имя пользователя:").pack(**pad)
        self.u = ttk.Entry(self)
        self.u.pack(**pad)
        self.u.focus_set()

        tk.Label(self, text="Пароль:").pack(**pad)
        self.p = ttk.Entry(self, show="*")
        self.p.pack(**pad)

        tk.Label(self, text="Подтверждение пароля:").pack(**pad)
        self.c = ttk.Entry(self, show="*")
        self.c.pack(**pad)

        ttk.Button(
            self, text="Зарегистрироваться",
            command=self._do_register,
        ).pack(pady=12)

    def _do_register(self):
        u, p, c = self.u.get().strip(), self.p.get(), self.c.get()
        if not (u and p and c):
            messagebox.showwarning("Внимание", "Заполните все поля")
            return
        if p != c:
            messagebox.showwarning("Внимание", "Пароли не совпадают")
            return

        if self.db.register_user(u, p):
            messagebox.showinfo("Успех", f"Пользователь «{u}» создан")

            self.parent.user.delete(0, tk.END)
            self.parent.user.insert(0, u)
            self.parent.pwd.delete(0, tk.END)
            self.parent.pwd.insert(0, p)
            self.destroy()
        else:
            messagebox.showerror("Ошибка", "Пользователь уже существует")
class LoginForm(tk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent, bg="#e8eaf6")
        self.db = db
        self.parent = parent
        self.build()

    def build(self):
        tk.Label(
            self,
            text="Система автоматизации\nэнергопотребления",
            font=("Arial", 14, "bold"),
            bg="#e8eaf6", fg="#1a237e", justify=tk.CENTER,
        ).pack(pady=20)

        tk.Label(self, text="Имя пользователя", bg="#e8eaf6").pack()
        self.user = ttk.Entry(self, width=30)
        self.user.pack(pady=4)

        tk.Label(self, text="Пароль", bg="#e8eaf6").pack()
        self.pwd = ttk.Entry(self, width=30, show="*")
        self.pwd.pack(pady=4)

        ttk.Button(self, text="Войти", width=25,
                   command=self.login).pack(pady=10)
        ttk.Button(
            self, text="Зарегистрироваться", width=25,
            command=lambda: RegisterDialog(self, self.db),
        ).pack()

        self.user.bind("<Return>", lambda e: self.login())
        self.pwd.bind("<Return>", lambda e: self.login())

    def login(self):
        u, p = self.user.get().strip(), self.pwd.get()
        res = self.db.check_user(u, p)
        if not res:
            messagebox.showerror(
                "Ошибка", "Неверное имя пользователя или пароль"
            )
            return
        _, username, is_admin = res
        if is_admin:
            self.parent.show_admin()
        else:
            self.parent.show_main_user(username)


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.db = DB()
        self.current_frame = None
        self.title("Система автоматизации энергопотребления")
        self.show_login()

    def show_frame(self, frame, geometry=None, title=None):
        if self.current_frame is not None:
            self.current_frame.destroy()
        self.current_frame = frame
        frame.pack(fill=tk.BOTH, expand=True)
        if geometry:
            self.geometry(geometry)
        if title:
            self.title(title)

    def show_login(self):
        form = LoginForm(self, self.db)
        self.show_frame(
            form, geometry="400x360", title="Вход в систему"
        )

    def show_main_user(self, username):
        from loading import login
        login(self, username)

    def show_admin(self):
        from Admin import Adminapp
        admin_app = Adminapp(self, self.db)
        self.show_frame(
            admin_app, geometry="900x600",
            title="Панель администратора",
        )


if __name__ == "__main__":
    app = MainWindow()
    app.mainloop()