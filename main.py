import tkinter as tk
from tkinter import ttk, messagebox
from climate_controller import get_controller
from datetime import datetime
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from weather_service import get_weather
from model import CATEGORIES, SENSOR_CATEGORIES



class DeviceDialog(tk.Toplevel):
    def __init__(self, parent, db, device=None):
        super().__init__(parent)
        self.db = db
        self.device = device
        self.title("Изменить устройство" if device else "Добавить устройство")
        self.geometry("460x440")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.build()

    def build(self):
        p = dict(padx=15, pady=6, fill=tk.X)

        tk.Label(self, text="Название").pack(**p)
        self.name = ttk.Entry(self)
        self.name.pack(**p)
        self.name.focus_set()

        tk.Label(self, text="Тип устройства").pack(**p)
        self.cat_combo = ttk.Combobox(
            self, state="readonly",
            values=list(CATEGORIES.values()),
        )
        self.cat_combo.pack(**p)
        self.cat_combo.set(CATEGORIES["appliance"])

        tk.Label(self, text="Мощность (Вт) — не нужно для датчиков").pack(**p)
        self.power = ttk.Entry(self)
        self.power.pack(**p)

        tk.Label(self, text="Макс. норма (Вт) — не нужно для датчиков").pack(**p)
        self.maxc = ttk.Entry(self)
        self.maxc.pack(**p)

        if self.device:
            self.name.insert(0, self.device[1])
            self.power.insert(0, str(self.device[2]))
            self.maxc.insert(0, str(self.device[4]))
            self.cat_combo.set(
                CATEGORIES.get(self.device[5], CATEGORIES["appliance"])
            )

        frame = tk.Frame(self)
        frame.pack(pady=14)
        ttk.Button(frame, text="Сохранить",
                   command=self.save).pack(side=tk.LEFT, padx=6)
        ttk.Button(frame, text="Отмена",
                   command=self.destroy).pack(side=tk.LEFT, padx=6)

    def save(self):
        n = self.name.get().strip()
        if not n:
            messagebox.showerror("Ошибка", "Введите название")
            return

        label_to_code = {v: k for k, v in CATEGORIES.items()}
        cat = label_to_code.get(self.cat_combo.get(), "appliance")

        if cat in SENSOR_CATEGORIES:
            pw, mx = 0.0, 0.0
        else:
            try:
                pw = float(self.power.get())
                mx = float(self.maxc.get())
            except ValueError:
                messagebox.showerror(
                    "Ошибка", "Мощность и норма должны быть числами"
                )
                return

        ok = (
            self.db.update_device(self.device[0], n, pw, mx, cat)
            if self.device
            else self.db.add_device(n, pw, mx, cat)
        )
        if ok:
            self.destroy()
        else:
            messagebox.showerror("Ошибка",
                                 "Устройство с таким именем уже есть")


class SearchDialog(tk.Toplevel):
    def __init__(self, parent, db, on_found):
        super().__init__(parent)
        self.title("Поиск устройств")
        self.geometry("380x150")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.db = db
        self.on_found = on_found

        tk.Label(self, text="Введите название:").pack(pady=8)
        self.q = ttk.Entry(self, width=32)
        self.q.pack()
        self.q.focus_set()

        frame = tk.Frame(self)
        frame.pack(pady=10)
        ttk.Button(frame, text="Найти",
                   command=self._go).pack(side=tk.LEFT, padx=6)
        ttk.Button(frame, text="Отмена",
                   command=self.destroy).pack(side=tk.LEFT, padx=6)
        self.q.bind("<Return>", lambda e: self._go())

    def _go(self):
        self.on_found(self.db.search_devices(self.q.get().strip()))
        self.destroy()


class CompareDialog(tk.Toplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.title("Сравнение устройств")
        self.geometry("900x560")
        self.transient(parent)
        self.grab_set()
        self.db = db
        self.d1 = self.d2 = None
        self.build()

    def build(self):
        left = tk.Frame(self)
        left.pack(side=tk.LEFT, fill=tk.BOTH, padx=8, pady=8)

        self.tree = ttk.Treeview(
            left, columns=("ID", "Name"), show="headings", height=18
        )
        self.tree.heading("ID", text="ID")
        self.tree.heading("Name", text="Устройство")
        self.tree.column("ID", width=40, anchor=tk.CENTER)
        self.tree.column("Name", width=180)
        self.tree.pack(fill=tk.BOTH, expand=True)

        for d in self.db.get_devices():
            if d[5] in SENSOR_CATEGORIES:
                continue
            self.tree.insert("", "end", values=(d[0], d[1]))

        mid = tk.Frame(self)
        mid.pack(side=tk.LEFT, padx=6, pady=8)
        ttk.Button(mid, text="← Первое", width=15,
                   command=lambda: self.sel(1)).pack(pady=4)
        ttk.Button(mid, text="← Второе", width=15,
                   command=lambda: self.sel(2)).pack(pady=4)
        ttk.Button(mid, text="Сравнить", width=15,
                   command=self._draw).pack(pady=20)

        self.right = tk.Frame(self)
        self.right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True,
                        padx=8, pady=8)

    def sel(self, n):
        s = self.tree.selection()
        if not s:
            return
        did = int(self.tree.item(s[0])["values"][0])
        if n == 1:
            self.d1 = did
        else:
            self.d2 = did
        messagebox.showinfo("OK", f"Устройство {n} выбрано")

    def _draw(self):
        if not self.d1 or not self.d2:
            messagebox.showwarning("Внимание", "Выберите оба устройства")
            return
        for w in self.right.winfo_children():
            w.destroy()
        fig = Figure(figsize=(5, 4), dpi=80)
        ax = fig.add_subplot(111)
        for did in (self.d1, self.d2):
            data = self.db.get_history(did, 24)
            if data:
                ax.plot([x[0][-5:] for x in data],
                        [x[1] for x in data],
                        marker="o", label=self.db.get_device(did)[1])
        ax.legend(); ax.grid(alpha=0.3)
        ax.set_ylabel("Вт"); ax.set_title("Сравнение за 24 ч")
        fig.autofmt_xdate(rotation=45)
        c = FigureCanvasTkAgg(fig, self.right)
        c.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        c.draw()


class ClimateDialog(tk.Toplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.db = db
        self.title("Климат-контроль (ML)")
        self.geometry("500x420")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.build()
        self.compute()
    def build(self):
        tk.Label(self, text="Управление климатом", font=("Arial", 14, "bold"), fg="black").pack(pady=10)
        f_city = tk.Frame(self)
        f_city.pack(pady=5)
        tk.Label(f_city, text="Город:", font=("Arial", 11)).pack(side=tk.LEFT)
        self.city_var = tk.StringVar(value=self.db.get_city())
        ttk.Entry(f_city, textvariable=self.city_var, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(f_city, text="Узнать погоду", command=self.update_weather).pack(side=tk.LEFT)

        f1 = tk.Frame(self);
        f1.pack(pady=5)
        tk.Label(f1, text="Целевая t°:", font=("Arial", 11)).pack(side=tk.LEFT)
        self.target_var = tk.StringVar(value=str(self.db.get_target_temperature()))
        tk.Spinbox(f1, from_=15, to=30, increment=0.5, width=5, textvariable=self.target_var).pack(side=tk.LEFT, padx=5)
        ttk.Button(f1, text="Сохранить", command=self.save_target).pack(side=tk.LEFT)

        self.info_lbl = tk.Label(self, text="", font=("Arial", 11), justify=tk.LEFT, bg="#e8eaf6")
        self.info_lbl.pack(fill=tk.X, padx=20, pady=10)

        self.result_lbl = tk.Label(self, text="", font=("Arial", 12, "bold"), fg="black", bg="#fff3e0",
                                   justify=tk.LEFT)
        self.result_lbl.pack(fill=tk.X, padx=20, pady=10)

        self.auto_var = tk.BooleanVar(value=self.db.auto_climate())
        tk.Checkbutton(self, text="Автоматический режим", variable=self.auto_var, command=self.toggle_auto).pack(
            pady=5)

        f5 = tk.Frame(self);
        f5.pack(pady=10)
        ttk.Button(f5, text="Пересчитать", command=self.compute).pack(side=tk.LEFT, padx=5)
        ttk.Button(f5, text="Применить действие", command=self.apply).pack(side=tk.LEFT, padx=5)

        self.decision = None

    def save_target(self):
        try:
            self.db.set_target_temperature(float(self.target_var.get()))
            self.compute()
        except ValueError:
            messagebox.showerror("Ошибка", "Введите число")

    def toggle_auto(self):
        self.db.set_auto_climate(self.auto_var.get())

    def update_weather(self):
        city = self.city_var.get().strip()
        self.db.set_city(city)

        self.info_lbl.config(text=f"⏳ Загрузка погоды для города {city}...")
        self.update()

        temp = get_weather(city)
        if temp is not None:
            self.db.set_outdoor_temperature(temp)
            messagebox.showinfo("Погода", f"Температура на улице в г. {city}: {temp} °C")
        else:
            messagebox.showerror("Ошибка", f"Не удалось найти город «{city}» или нет интернета.")

        self.compute()
    def compute(self):
        ctrl = get_controller()
        if not ctrl.available:
            self.info_lbl.config(text="⚠ Модель не найдена. Запустите train_model.py")
            return

        outdoor = self.db.get_outdoor_temperature()
        indoor = self.db.get_indoor_temperature()
        target = self.db.get_target_temperature()

        hour = datetime.now().hour

        heater = self.db.find_device_by_name("Обогреватель")
        ac = self.db.find_device_by_name("Кондиционер")
        heater_on = bool(heater[3]) if heater else False
        ac_on = bool(ac[3]) if ac else False

        self.info_lbl.config(
            text=f"🏙 {self.db.get_city()} | 🌡 На улице: {outdoor:+.1f}°C | 🏠 В доме: {indoor:.1f}°C\n"
                 f"🎯 Цель: {target:.1f}°C"
        )

        self.decision = ctrl.decide(target, outdoor, indoor, hour, heater_on, ac_on)

        act = {"off": "Ничего не делать", "heater": "🔥 ВКЛЮЧИТЬ ОБОГРЕВ", "ac": "❄ ВКЛЮЧИТЬ КОНДИЦИОНЕР"}[
            self.decision["action"]]
        self.result_lbl.config(
            text=f"Рекомендация: {act}\nПрогноз через час: {self.decision['predicted']:.1f}°C\n({self.decision['reason']})")
    def apply(self):
        if not self.decision: return
        heater = self.db.find_device_by_name("Обогреватель")
        ac = self.db.find_device_by_name("Кондиционер")
        if not heater or not ac: return

        action = self.decision["action"]
        self.db.set_status(heater[0], 1 if action == "heater" else 0)
        self.db.set_status(ac[0], 1 if action == "ac" else 0)

        self.master.refresh()

        if action == "heater":
            msg = f"🔥 Обогреватель включен!\n\n{self.decision['reason']}"
        elif action == "ac":
            msg = f"❄ Кондиционер включен!\n\n{self.decision['reason']}"
        else:
            msg = "Приборы выключены. Температура в норме."

        messagebox.showinfo("Климат-контроль", msg)
        self.compute()

class Main(tk.Frame):
    def __init__(self, parent, db, username):
        super().__init__(parent)
        self.window = parent
        self.db = db
        self.username = username
        self.selected_device = None
        self._tick = 0
        self.last_climate_action = "off"
        self.build()
        self.refresh()
        self.auto_refresh()

    def build(self):
        tb = tk.Frame(self, bg="#1a237e")
        tb.pack(side=tk.TOP, fill=tk.X)

        for text, cmd in [
            ("Добавить", self.add),
            ("Изменить", self.edit),
            ("Удалить", self.delete),
            ("Поиск", self.search),
            ("Сравнить", self.compare),
            ("Обновить", self.refresh),
            ("История", self.history_all),
        ]:
            tk.Button(
                tb, text=text, command=cmd,
                bg="#3949ab", fg="black", bd=0,
                padx=10, pady=8, font=("Arial", 9),
            ).pack(side=tk.LEFT, padx=2, pady=5)

        self.equip_btn = tk.Button(
            tb, text="Оборудование ▾", command=self.equip_menu,
            bg="#3949ab", fg="black", bd=0,
            padx=10, pady=8, font=("Arial", 9),
        )
        self.equip_btn.pack(side=tk.LEFT, padx=2, pady=5)

        tk.Button(
            tb, text="Климат-контроль", command=self.open_climate,
            bg="#3949ab", fg="black", bd=0, padx=10, pady=8, font=("Arial", 9),
        ).pack(side=tk.LEFT, padx=2, pady=5)

        tk.Button(
            tb, text="Выход", command=self.window.show_login,
            bg="#b71c1c", fg="black", bd=0,
            padx=10, pady=8, font=("Arial", 9),
        ).pack(side=tk.RIGHT, padx=6, pady=5)

        self.notif = tk.Label(
            tb, text="", bg="#1a237e", fg="yellow",
            font=("Arial", 10, "bold"),
        )
        self.notif.pack(side=tk.RIGHT, padx=8)

        self.equip_menu = tk.Menu(self, tearoff=0)

        body = tk.Frame(self)
        body.pack(fill=tk.BOTH, expand=True)

        left = tk.Frame(body, width=760)
        left.pack(side=tk.LEFT, fill=tk.BOTH, padx=8, pady=8)
        left.pack_propagate(False)

        tk.Label(left, text="Подключённые устройства",
                 font=("Arial", 12, "bold")).pack(anchor="w")

        cols = ("ID", "Name", "Type", "Value", "Status", "MaxC")
        self.tree = ttk.Treeview(left, columns=cols,
                                 show="headings", height=18)
        for c, w, h in zip(
            cols,
            (40, 180, 180, 100, 80, 80),
            ("ID", "Название", "Тип", "Сейчас", "Состояние", "Норма"),
        ):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor=tk.CENTER)
        self.tree.pack(fill=tk.BOTH, expand=True, pady=6)
        self.tree.bind("<Double-1>", lambda e: self.toggle())

        self.total_lbl = tk.Label(
            left, text="", font=("Arial", 12, "bold"), fg="black",
        )
        self.total_lbl.pack(anchor="w", pady=4)

        right = tk.Frame(body)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True,
                   padx=8, pady=8)

        self.title = tk.Label(
            right, text="Энергопотребление: все устройства",
            font=("Arial", 12, "bold"),
        )
        self.title.pack(pady=4)

        temp_frame = tk.Frame(right, bg="#e8eaf6")
        temp_frame.pack(fill=tk.X, pady=4)

        self.outdoor_lbl = tk.Label(
            temp_frame, text="🌡 На улице: —",
            font=("Arial", 10), bg="#e8eaf6", fg="black",
        )
        self.outdoor_lbl.pack(side=tk.LEFT, padx=8, pady=6)

        self.indoor_lbl = tk.Label(
            temp_frame, text="🏠 В помещении: —",
            font=("Arial", 10), bg="#e8eaf6", fg="black",
        )
        self.indoor_lbl.pack(side=tk.LEFT, padx=8, pady=6)

        tk.Button(
            temp_frame, text="Изменить t°", command=self.change_indoor_temp,
            bg="#3949ab", fg="black", bd=0, padx=10, pady=2, font=("Arial", 9)
        ).pack(side=tk.RIGHT, padx=8)


        self.fig = Figure(figsize=(7, 4.5), dpi=80)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, right)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        ctrl = tk.Frame(right)
        ctrl.pack(fill=tk.X, pady=4)
        tk.Label(ctrl, text="Интервал (часы):").pack(side=tk.LEFT)
        self.hours = tk.StringVar(value="24")
        tk.Spinbox(
            ctrl, from_=1, to=168, width=6,
            textvariable=self.hours, command=self.draw_chart,
        ).pack(side=tk.LEFT, padx=4)
        tk.Button(ctrl, text="Применить",
                  command=self.draw_chart).pack(side=tk.LEFT)

    def refresh(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        for row in self.db.current_readings():
            did, name, val, power, status, maxc, cat = row
            cat_label = CATEGORIES.get(cat, cat)

            if cat in SENSOR_CATEGORIES:
                value_str = f"{val:.1f} °C"
                status_str, max_str = "—", "—"
            else:
                value_str = f"{val:.1f} Вт"
                status_str = "Вкл" if status else "Выкл"
                max_str = f"{maxc:.0f} Вт"

            self.tree.insert(
                "", "end",
                values=(did, name, cat_label, value_str, status_str, max_str),
                tags=("on" if status else "off",),
            )

        self.tree.tag_configure("off", foreground="gray")
        self.total_lbl.config(
            text=f"Общее потребление: {self.db.total_current()} Вт"
        )

        ab = self.db.abnormal_devices()
        self.notif.config(
            text=("⚠ " + ", ".join(a[1] for a in ab)) if ab else ""
        )

        self.outdoor_lbl.config(
            text=f"🌡 На улице: {self.db.get_outdoor_temperature():+.1f} °C"
        )
        self.indoor_lbl.config(
            text=f"🏠 В помещении: {self.db.get_indoor_temperature():.1f} °C"
        )

        self.draw_chart()

    def auto_refresh(self):
        self._tick += 1
        if self._tick % 6 == 0:
            if self.db.auto_climate():
                ctrl = get_controller()
                if ctrl.available:
                    heater = self.db.find_device_by_name("Обогреватель")
                    ac = self.db.find_device_by_name("Кондиционер")
                    if heater and ac:
                        d = ctrl.decide(
                            target=self.db.get_target_temperature(),
                            outdoor=self.db.get_outdoor_temperature(),
                            indoor=self.db.get_indoor_temperature(),
                            hour=datetime.now().hour,
                            heater_on=bool(heater[3]),
                            ac_on=bool(ac[3])
                        )

                        # Если решение изменилось (например, было off, а стало heater)
                        if d["action"] != self.last_climate_action:
                            self.last_climate_action = d["action"]

                            # Обновляем желтый текст в шапке
                            if d["action"] == "heater":
                                self.notif.config(text="🔥 АВТО: Включен обогрев")
                            elif d["action"] == "ac":
                                self.notif.config(text="❄ АВТО: Включен кондиционер")
                            else:
                                self.notif.config(text="")

                            # Показываем всплывающее окно
                            if d["action"] != "off":
                                msg = f"Климат-контроль:\n\n{d['reason']}\n\nПрогноз через час: {d['predicted']:.1f}°C"
                                self.after(100, lambda m=msg: messagebox.showinfo("Автоматическое действие", m))

                        # Применяем решение
                        self.db.set_status(heater[0], 1 if d["action"] == "heater" else 0)
                        self.db.set_status(ac[0], 1 if d["action"] == "ac" else 0)

            self.db.simulate_readings()

        self.refresh()
        self.after(5000, self.auto_refresh)
    def selected(self):
        s = self.tree.selection()
        if not s:
            return None
        did = int(self.tree.item(s[0])["values"][0])
        return self.db.get_device(did)

    def toggle(self):
        d = self.selected()
        if not d:
            return
        if d[5] in SENSOR_CATEGORIES:
            messagebox.showinfo("Инфо", "Датчик нельзя включить/выключить")
            return
        self.db.set_status(d[0], 0 if d[3] else 1)
        self.refresh()

    def add(self):
        dlg = DeviceDialog(self, self.db)
        self.wait_window(dlg)
        self.refresh()

    def edit(self):
        d = self.selected()
        if not d:
            messagebox.showinfo("Инфо", "Выберите устройство")
            return
        dlg = DeviceDialog(self, self.db, d)
        self.wait_window(dlg)
        self.refresh()

    def delete(self):
        d = self.selected()
        if not d:
            return
        if messagebox.askyesno("Подтверждение", f"Удалить «{d[1]}»?"):
            self.db.delete_device(d[0])
            self.refresh()

    def search(self):
        def apply(rows):
            for i in self.tree.get_children():
                self.tree.delete(i)
            for did, name, power, status, maxc, cat in rows:
                cat_label = CATEGORIES.get(cat, cat)
                if cat in SENSOR_CATEGORIES:
                    val = (self.db.get_indoor_temperature()
                           if cat == "temp_sensor_indoor"
                           else self.db.get_outdoor_temperature())
                    value_str = f"{val:.1f} °C"
                    status_str, max_str = "—", "—"
                else:
                    val = self.db.latest_reading(did) if status else 0.0
                    value_str = f"{val:.1f} Вт"
                    status_str = "Вкл" if status else "Выкл"
                    max_str = f"{maxc:.0f} Вт"
                self.tree.insert(
                    "", "end",
                    values=(did, name, cat_label, value_str,
                            status_str, max_str),
                )

        SearchDialog(self, self.db, apply)

    def compare(self):
        CompareDialog(self, self.db)

    def equip_menu(self):
        m = self.equip_menu
        m.delete(0, tk.END)
        m.add_command(label="Все устройства",
                      command=lambda: self.select(None))
        m.add_separator()
        for d in self.db.get_devices():
            label = f"{d[1]} ({'вкл' if d[3] else 'выкл'})"
            if d[5] in SENSOR_CATEGORIES:
                label = f"{d[1]} (датчик)"
            m.add_command(
                label=label,
                command=lambda did=d[0]: self.select(did),
            )
        m.post(self.equip_btn.winfo_rootx(),
               self.equip_btn.winfo_rooty() +
               self.equip_btn.winfo_height())

    def select(self, did):
        self.selected_device = did
        name = "все устройства" if did is None else self.db.get_device(did)[1]
        self.title.config(text=f"Энергопотребление: {name}")
        self.draw_chart()

    def history_all(self):
        self.select(None)

    def open_climate(self):
        dlg = ClimateDialog(self, self.db)
        self.wait_window(dlg)
        self.refresh()

    def change_indoor_temp(self):
        from tkinter import simpledialog
        current = self.db.get_indoor_temperature()

        new_t = simpledialog.askfloat(
            "Температура в комнате",
            "Введите новую температуру в помещении (°C):",
            initialvalue=current,
            minvalue=5.0,
            maxvalue=40.0
        )

        if new_t is not None:
            self.db.set_indoor_temperature(new_t)
            self.refresh()

    def draw_chart(self):
        try:
            h = int(self.hours.get())
        except ValueError:
            h = 24
        self.ax.clear()
        data = self.db.get_history(self.selected_device, h)
        if not data:
            self.ax.text(0.5, 0.5, "Нет данных",
                         ha="center", va="center",
                         transform=self.ax.transAxes)
        else:
            x = list(range(len(data)))
            y = [v for _, v in data]
            self.ax.plot(x, y, marker="o", color="#1a237e", lw=2, ms=4)
            self.ax.fill_between(x, y, alpha=0.2, color="#3949ab")
            step = max(1, len(data) // 7)
            self.ax.set_xticks(x[::step])
            self.ax.set_xticklabels(
                [data[i][0][-5:] for i in range(0, len(data), step)],
                rotation=30, ha="right", fontsize=8,
            )
            self.ax.set_ylabel("Потребление, Вт")
            self.ax.grid(alpha=0.3)
            self.ax.set_title(f"История за последние {h} ч", fontsize=10)
        self.fig.tight_layout()
        self.canvas.draw()


if __name__ == "__main__":
    from model import DB

    class TestRoot(tk.Tk):
        def show_login(self):
            self.destroy()

    root = TestRoot()
    root.title("Энергопотребление")
    root.geometry("1500x820")

    db = DB()
    app = Main(root, db, "test_user")
    app.pack(fill=tk.BOTH, expand=True)
    root.mainloop()
