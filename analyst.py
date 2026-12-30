
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
from datetime import datetime

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    import matplotlib.pyplot as plt
    HAS_MPL = True
except ImportError:
    HAS_MPL = False


class AnalystApp(tk.Frame):
    def __init__(self, parent, db, username):
        super().__init__(parent)
        self.db = db
        self.username = username
        self._build()
        self._refresh()

    def _build(self):
        tb = tk.Frame(self, bg="#1A237E")
        tb.pack(fill="x")
        tk.Label(tb, text=f"👤 Аналитик: {self.username}",
                 bg="#1A237E", fg="white",
                 font=("Arial", 11, "bold")).pack(side="left", padx=10, pady=8)
        tk.Button(tb, text="Экспорт CSV", command=self._export_csv,
                  bg="#3949AB", fg="white", bd=0,
                  padx=10, pady=6).pack(side="right", padx=6, pady=5)
        tk.Button(tb, text="Справка", command=self._show_help,
                  bg="#3949AB", fg="white", bd=0,
                  padx=10, pady=6).pack(side="right", padx=6, pady=5)
        tk.Button(tb, text="Выход", command=self._logout,
                  bg="#B71C1C", fg="white", bd=0,
                  padx=10, pady=6).pack(side="right", padx=6, pady=5)

        cols = ("ID", "Название", "Сейчас (Вт)", "Состояние", "Норма (Вт)")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=15)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=150, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.summary_lbl = tk.Label(self, text="", font=("Arial", 10, "bold"),
                                    bg="#E8EAF6")
        self.summary_lbl.pack(fill="x", padx=10, pady=4)

    def _refresh(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for row in self.db.current_readings():
            dev_id, name, current, power, is_on, max_cons, cat = row
            self.tree.insert("", "end", values=(
                dev_id, name, f"{current:.2f}",
                "Вкл" if is_on else "Выкл",
                f"{max_cons:.0f}",
            ))
        total = self.db.total_current()
        self.summary_lbl.config(
            text=f"Общее потребление: {total:.2f} Вт  |  "
                 f"Устройств: {len(self.db.get_devices())}  |  "
                 f"Обновлено: {datetime.now().strftime('%H:%M:%S')}"
        )
        self.after(5000, self._refresh)

    def _export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile=f"analyst_report_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["ID", "Название", "Сейчас (Вт)",
                            "Состояние", "Норма (Вт)"])
                for row in self.db.current_readings():
                    dev_id, name, current, power, is_on, max_cons, cat = row
                    w.writerow([dev_id, name, f"{current:.2f}",
                                "Вкл" if is_on else "Выкл", f"{max_cons:.0f}"])
                w.writerow([])
                w.writerow(["Итого, Вт:", f"{self.db.total_current():.2f}"])
                w.writerow(["Дата экспорта:", datetime.now().isoformat()])
            messagebox.showinfo("Экспорт", f"Сохранено:\n{path}")
        except Exception as e:
            messagebox.showerror("Ошибка экспорта", str(e))

    def _show_help(self):
        messagebox.showinfo(
            "Справка",
            "Панель аналитика.\n\n"
            "Только просмотр: список устройств, суммарное потребление.\n"
            "Кнопка «Экспорт CSV» — сохраняет текущие показания в файл.\n"
            "Периодически обновляется каждые 5 секунд."
        )

    def _logout(self):
        self.db.log_user_action(getattr(self, "user_id", 0), "logout")
        self.winfo_toplevel().destroy()