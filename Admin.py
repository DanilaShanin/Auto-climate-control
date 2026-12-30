
import tkinter as tk
from tkinter import ttk, messagebox



class UserDialog(tk.Toplevel):
    ROLE_MAP = {"user": 1, "admin": 2, "analyst": 3}
    ROLE_REVERSE = {1: "user", 2: "admin", 3: "analyst"}

    def __init__(self, parent, db, user=None):
        super().__init__(parent)
        self.db = db
        self.user = user
        self.title("Пользователь")
        self.geometry("380x320")
        self.resizable(False, False)
        self.configure(bg="#E8EAF6")
        self.transient(parent)
        self.grab_set()
        self._build()
        self._fill()

    def _build(self):
        tk.Label(self, text="Имя пользователя:", bg="#E8EAF6",
                 font=("Arial", 10)).pack(pady=(15, 2))
        self.name_entry = tk.Entry(self, font=("Arial", 10))
        self.name_entry.pack(padx=20, fill="x")

        # Пароль
        tk.Label(self, text="Пароль:", bg="#E8EAF6",
                 font=("Arial", 10)).pack(pady=(10, 2))
        self.pwd_entry = tk.Entry(self, show="*", font=("Arial", 10))
        self.pwd_entry.pack(padx=20, fill="x")

        if self.user is not None:
            tk.Label(self, text="(оставьте пустым — не менять)",
                     bg="#E8EAF6", fg="#808080",
                     font=("Arial", 8)).pack()

        tk.Label(self, text="Роль:", bg="#E8EAF6",
                 font=("Arial", 10)).pack(pady=(10, 2))
        self.role_var = tk.StringVar(value="user")
        self.role_combo = ttk.Combobox(
            self, textvariable=self.role_var,
            values=["user", "admin", "analyst"],
            state="readonly", width=20, font=("Arial", 10),
        )
        self.role_combo.pack(padx=20)

        btn_frame = tk.Frame(self, bg="#E8EAF6")
        btn_frame.pack(pady=15)
        tk.Button(btn_frame, text="Сохранить", command=self._save,
                  bg="#3949AB", fg="white", bd=0,
                  padx=15, pady=6, font=("Arial", 9)).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Отмена", command=self.destroy,
                  bg="#B71C1C", fg="white", bd=0,
                  padx=15, pady=6, font=("Arial", 9)).pack(side="left", padx=5)

    def _fill(self):
        if self.user is None:
            return
        _, username, is_admin, role_id = self.user
        self.name_entry.insert(0, username)
        self.role_var.set(self.ROLE_REVERSE.get(role_id, "user"))

        if is_admin:
            self.name_entry.config(state="disabled")
            self.role_combo.config(state="disabled")

    def _save(self):
        n = self.name_entry.get().strip()
        p = self.pwd_entry.get().strip()

        if not n:
            messagebox.showwarning("Ошибка", "Введите имя пользователя")
            return

        role_code = self.role_var.get()
        role_id = self.ROLE_MAP.get(role_code, 1)
        is_admin = 1 if role_id == 2 else 0

        if self.user is None:
            if not p:
                messagebox.showwarning("Ошибка", "Введите пароль")
                return
            ok = self.db.register_user(n, p, is_admin=is_admin, role_id=role_id)
            if ok:
                messagebox.showinfo("Готово", f"Пользователь «{n}» создан")
                self.destroy()
            else:
                messagebox.showerror("Ошибка", "Такой пользователь уже существует")
        else:
            uid = self.user[0]
            ok = self.db.update_user(uid, n, p or None)
            if not ok:
                messagebox.showerror("Ошибка", "Не удалось обновить пользователя")
                return
            if not self.user[2]:
                self.db.set_user_role(uid, role_id)
            messagebox.showinfo("Готово", "Пользователь обновлён")
            self.destroy()



class Adminapp(tk.Frame):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.parent = parent
        self.db = db
        self._build()
        self._refresh()

    def _build(self):
        tb = tk.Frame(self, bg="#1A237E")
        tb.pack(fill="x")

        tk.Label(tb, text="⚙ Администрирование",
                 bg="#1A237E", fg="white",
                 font=("Arial", 11, "bold")).pack(side="left", padx=10, pady=8)

        tk.Button(tb, text="Выход", command=self._logout,
                  bg="#B71C1C", fg="white", bd=0,
                  padx=10, pady=6, font=("Arial", 9)).pack(side="right", padx=6, pady=5)
        tk.Button(tb, text="Справка", command=self._show_help,
                  bg="#3949AB", fg="white", bd=0,
                  padx=10, pady=6, font=("Arial", 9)).pack(side="right", padx=6, pady=5)
        tk.Button(tb, text="Обновить", command=self._refresh,
                  bg="#3949AB", fg="white", bd=0,
                  padx=10, pady=6, font=("Arial", 9)).pack(side="right", padx=6, pady=5)

        main = tk.Frame(self, bg="#E8EAF6")
        main.pack(fill="both", expand=True, padx=10, pady=10)

        cols = ("ID", "Пользователь", "Роль")
        self.tree = ttk.Treeview(main, columns=cols, show="headings", height=20)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=200, anchor="center")
        self.tree.pack(side="left", fill="both", expand=True)

        sb = ttk.Scrollbar(main, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="left", fill="y")

        btns = tk.Frame(main, bg="#E8EAF6")
        btns.pack(side="left", fill="y", padx=10)

        tk.Button(btns, text="Добавить", command=self._add,
                  bg="#3949AB", fg="white", bd=0,
                  width=15, pady=8, font=("Arial", 9)).pack(pady=4)
        tk.Button(btns, text="Изменить", command=self._edit,
                  bg="#3949AB", fg="white", bd=0,
                  width=15, pady=8, font=("Arial", 9)).pack(pady=4)
        tk.Button(btns, text="Удалить", command=self._delete,
                  bg="#D32F2F", fg="white", bd=0,
                  width=15, pady=8, font=("Arial", 9)).pack(pady=4)

        self.status = tk.Label(self, text="", bg="#E8EAF6",
                               fg="#000000", anchor="w",
                               font=("Arial", 9))
        self.status.pack(fill="x", padx=10, pady=(0, 6))

    def _refresh(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        try:
            self.db.c.execute(
                "SELECT id, username, is_admin, role_id FROM users ORDER BY id"
            )
            rows = self.db.c.fetchall()
            for uid, name, adm, role_id in rows:
                if adm:
                    role_code = "admin"
                else:
                    role_code = {1: "user", 2: "admin", 3: "analyst"}.get(
                        role_id, "user"
                    )
                self.tree.insert("", "end", values=(uid, name, role_code))
            self.status.config(text=f"Пользователей: {len(rows)}")
        except Exception as e:
            self.status.config(text=f"Ошибка обновления: {e}")

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите пользователя в таблице")
            return None
        return self.tree.item(sel[0], "values")  # (id, username, role)

    def _add(self):
        dlg = UserDialog(self, self.db, user=None)
        self.wait_window(dlg)
        self._refresh()

    def _edit(self):
        vals = self._selected()
        if vals is None:
            return
        uid = int(vals[0])
        row = self.db.get_user_by_id(uid)
        if row is None:
            messagebox.showerror("Ошибка", "Пользователь не найден")
            return
        dlg = UserDialog(self, self.db, user=row)
        self.wait_window(dlg)
        self._refresh()

    def _delete(self):
        vals = self._selected()
        if vals is None:
            return
        uid = int(vals[0])
        row = self.db.get_user_by_id(uid)
        if row and row[2]:
            messagebox.showwarning(
                "Запрещено",
                "Учётную запись администратора нельзя удалить."
            )
            return
        if not messagebox.askyesno(
            "Подтверждение", f"Удалить пользователя «{vals[1]}»?"
        ):
            return
        self.db.delete_user(uid)
        self._refresh()

    def _logout(self):
        try:
            self.parent.show_login()
        except AttributeError:
            try:
                self.winfo_toplevel().show_login()
            except AttributeError:
                self.winfo_toplevel().destroy()

    def _show_help(self):
        messagebox.showinfo(
            "Справка — Администрирование",
            "Панель администратора.\n\n"
            "• Таблица пользователей — список учётных записей.\n"
            "• «Добавить» — создать нового пользователя с выбором роли "
            "(user / admin / analyst).\n"
            "• «Изменить» — изменить имя или пароль (для администратора "
            "имя и роль заблокированы).\n"
            "• «Удалить» — удалить пользователя (администратора удалить нельзя).\n"
            "• Роль «analyst» даёт доступ к панели аналитика без права "
            "редактирования.\n"
            "• «Обновить» — перечитать список.\n"
            "• «Выход» — вернуться к экрану входа."
        )