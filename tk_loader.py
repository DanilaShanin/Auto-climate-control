

import tkinter as tk
from tkinter import ttk
from random import randint


class Screensaver(tk.Frame):
    def __init__(self, parent, on_complete):
        super().__init__(parent, bg="#1a237e")
        self.on_complete = on_complete
        self.progress = 0
        self.build()
        self.after(50, self._tick)

    def build(self):
        try:
            self.img = tk.PhotoImage(
                file=f"loading_gifs/{randint(1, 5)}.gif"
            )
            tk.Label(self, image=self.img, bg="#1a237e").pack(pady=20)
        except Exception:
            tk.Label(
                self, text="⚡ ЭНЕРГОПОТРЕБЛЕНИЕ",
                font=("Arial", 22, "bold"),
                bg="#1a237e", fg="white",
            ).pack(pady=50)

        tk.Label(
            self, text="Загрузка системы…",
            font=("Arial", 12), bg="#1a237e", fg="white",
        ).pack()

        self.bar = ttk.Progressbar(self, length=400, mode="determinate")
        self.bar.pack(pady=20)

    def _tick(self):
        if self.progress >= 100:
            self.after(200, self.on_complete)
            return
        self.progress += 4
        self.bar["value"] = self.progress
        self.after(40, self._tick)