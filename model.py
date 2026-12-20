import matplotlib
matplotlib.use("TkAgg")
import sqlite3
import hashlib
import random
from datetime import datetime, timedelta


CATEGORIES = {
    "appliance":           "Обычный прибор",
    "heater":              "Обогреватель",
    "ac":                  "Кондиционер",
    "temp_sensor_indoor":  "Датчик t° (в помещении)",
    "temp_sensor_outdoor": "Датчик t° (на улице)",
}

SENSOR_CATEGORIES = ("temp_sensor_indoor", "temp_sensor_outdoor")


class DB:
    def __init__(self, path="energy.db"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.c = self.conn.cursor()
        self._create()
        self._migrate()
        self._seed()

    def _create(self):
        self.c.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                is_admin INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                power REAL NOT NULL,
                status INTEGER DEFAULT 0,
                max_consumption REAL NOT NULL,
                category TEXT DEFAULT 'appliance'
            );
            CREATE TABLE IF NOT EXISTS consumption (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL,
                value REAL NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY(device_id) REFERENCES devices(id)
            );
            CREATE TABLE IF NOT EXISTS home_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                indoor_temperature REAL DEFAULT 22.0,
                outdoor_temperature REAL DEFAULT 10.0,
                updated_at TEXT
            );
        """)
        self.conn.commit()

    def _migrate(self):
        self.c.execute("PRAGMA table_info(devices)")
        cols = [row[1] for row in self.c.fetchall()]
        if "category" not in cols:
            self.c.execute("ALTER TABLE devices ADD COLUMN category TEXT DEFAULT 'appliance'")

        self.c.execute("PRAGMA table_info(home_settings)")
        hs_cols = [row[1] for row in self.c.fetchall()]
        if "city" not in hs_cols:
            self.c.execute("ALTER TABLE home_settings ADD COLUMN city TEXT DEFAULT 'Москва'")
        self.conn.commit()

    def _seed(self):
        self.c.execute("SELECT COUNT(*) FROM users WHERE username='admin'")
        if self.c.fetchone()[0] == 0:
            h = hashlib.sha256("admin".encode()).hexdigest()
            self.c.execute(
                "INSERT INTO users (username, password, is_admin) VALUES (?,?,1)",
                ("admin", h),
            )

        self.c.execute("SELECT COUNT(*) FROM devices")
        if self.c.fetchone()[0] == 0:
            devices = [
                ("Холодильник",             150.0, 1, 200.0,  "appliance"),
                ("Кондиционер",            2000.0, 0, 2200.0, "ac"),
                ("Стиральная машина",       500.0, 0, 600.0,  "appliance"),
                ("Телевизор",               100.0, 1, 120.0,  "appliance"),
                ("Освещение",                60.0, 1, 80.0,   "appliance"),
                ("Компьютер",               300.0, 1, 350.0,  "appliance"),
                ("Обогреватель",           1500.0, 0, 1700.0, "heater"),
                ("Датчик t° (в помещении)",   0.0, 1, 0.0,    "temp_sensor_indoor"),
                ("Датчик t° (на улице)",      0.0, 1, 0.0,    "temp_sensor_outdoor"),
            ]
            self.c.executemany(
                "INSERT INTO devices "
                "(name,power,status,max_consumption,category) "
                "VALUES (?,?,?,?,?)",
                devices,
            )
            now = datetime.now()
            for idx, (_, p, s, _mx, cat) in enumerate(devices, start=1):
                if cat in SENSOR_CATEGORIES:
                    continue
                for h in range(48, 0, -1):
                    ts = (now - timedelta(hours=h)).isoformat(timespec="minutes")
                    val = round(p * random.uniform(0.85, 1.05), 2) if s else 0.0
                    self.c.execute(
                        "INSERT INTO consumption (device_id,value,timestamp) "
                        "VALUES (?,?,?)",
                        (idx, val, ts),
                    )

        for name, power, maxc, cat in [
            ("Обогреватель",            1500.0, 1700.0, "heater"),
            ("Кондиционер",             2000.0, 2200.0, "ac"),
            ("Датчик t° (в помещении)",    0.0,    0.0, "temp_sensor_indoor"),
            ("Датчик t° (на улице)",       0.0,    0.0, "temp_sensor_outdoor"),
        ]:
            self.c.execute("SELECT COUNT(*) FROM devices WHERE name=?", (name,))
            if self.c.fetchone()[0] == 0:
                self.c.execute(
                    "INSERT INTO devices "
                    "(name,power,status,max_consumption,category) "
                    "VALUES (?,?,1,?,?)",
                    (name, power, maxc, cat),
                )
            else:
                self.c.execute(
                    "UPDATE devices SET category=? WHERE name=? AND "
                    "(category IS NULL OR category='appliance')",
                    (cat, name),
                )

        self.c.execute("SELECT COUNT(*) FROM home_settings")
        if self.c.fetchone()[0] == 0:
            self.c.execute(
                "INSERT INTO home_settings "
                "(id, indoor_temperature, outdoor_temperature, updated_at) "
                "VALUES (1, 22.0, 10.0, ?)",
                (datetime.now().isoformat(timespec="minutes"),),
            )
        self.conn.commit()

    @staticmethod
    def _hash(p):
        return hashlib.sha256(p.encode()).hexdigest()

    def check_user(self, u, p):
        self.c.execute(
            "SELECT id, username, is_admin FROM users "
            "WHERE username=? AND password=?",
            (u, self._hash(p)),
        )
        return self.c.fetchone()

    def register_user(self, u, p):
        try:
            self.c.execute(
                "INSERT INTO users (username,password) VALUES (?,?)",
                (u, self._hash(p)),
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def all_users(self):
        self.c.execute("SELECT id, username, is_admin FROM users")
        return self.c.fetchall()

    def update_user(self, uid, name=None, pwd=None):
        try:
            if name and pwd:
                self.c.execute(
                    "UPDATE users SET username=?, password=? WHERE id=?",
                    (name, self._hash(pwd), uid),
                )
            elif name:
                self.c.execute("UPDATE users SET username=? WHERE id=?", (name, uid))
            elif pwd:
                self.c.execute(
                    "UPDATE users SET password=? WHERE id=?",
                    (self._hash(pwd), uid),
                )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def delete_user(self, uid):
        self.c.execute("DELETE FROM users WHERE id=? AND is_admin=0", (uid,))
        self.conn.commit()

    # ---------- devices ----------
    def get_devices(self):
        self.c.execute(
            "SELECT id,name,power,status,max_consumption,category FROM devices"
        )
        return self.c.fetchall()

    def get_device(self, did):
        self.c.execute(
            "SELECT id,name,power,status,max_consumption,category "
            "FROM devices WHERE id=?",
            (did,),
        )
        return self.c.fetchone()

    def add_device(self, name, power, max_c, category="appliance"):
        try:
            self.c.execute(
                "INSERT INTO devices "
                "(name,power,status,max_consumption,category) "
                "VALUES (?,?,0,?,?)",
                (name, power, max_c, category),
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def update_device(self, did, name, power, max_c, category="appliance"):
        try:
            self.c.execute(
                "UPDATE devices SET name=?,power=?,max_consumption=?,category=? "
                "WHERE id=?",
                (name, power, max_c, category, did),
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def delete_device(self, did):
        self.c.execute("DELETE FROM consumption WHERE device_id=?", (did,))
        self.c.execute("DELETE FROM devices WHERE id=?", (did,))
        self.conn.commit()

    def set_status(self, did, status):
        self.c.execute("UPDATE devices SET status=? WHERE id=?", (status, did))
        self.conn.commit()

    def search_devices(self, q):
        q = f"%{q}%"
        self.c.execute(
            "SELECT id,name,power,status,max_consumption,category "
            "FROM devices WHERE name LIKE ? ORDER BY name",
            (q,),
        )
        return self.c.fetchall()

    def find_device_by_name(self, name):
        self.c.execute(
            "SELECT id,name,power,status,max_consumption,category "
            "FROM devices WHERE name=?",
            (name,),
        )
        return self.c.fetchone()

    # ---------- temperatures ----------
    def get_indoor_temperature(self):
        self.c.execute("SELECT indoor_temperature FROM home_settings WHERE id=1")
        r = self.c.fetchone()
        return float(r[0]) if r else 22.0

    def set_indoor_temperature(self, value):
        self.c.execute(
            "UPDATE home_settings SET indoor_temperature=?, updated_at=? WHERE id=1",
            (float(value), datetime.now().isoformat(timespec="minutes")),
        )
        self.conn.commit()

    def get_outdoor_temperature(self):
        self.c.execute("SELECT outdoor_temperature FROM home_settings WHERE id=1")
        r = self.c.fetchone()
        return float(r[0]) if r else 10.0

    def set_outdoor_temperature(self, value):
        self.c.execute(
            "UPDATE home_settings SET outdoor_temperature=?, updated_at=? WHERE id=1",
            (float(value), datetime.now().isoformat(timespec="minutes")),
        )
        self.conn.commit()

    # ---------- consumption ----------
    def latest_reading(self, did):
        self.c.execute(
            "SELECT value FROM consumption WHERE device_id=? "
            "ORDER BY timestamp DESC LIMIT 1",
            (did,),
        )
        r = self.c.fetchone()
        return r[0] if r else 0.0

    def current_readings(self):
        indoor = self.get_indoor_temperature()
        outdoor = self.get_outdoor_temperature()
        out = []
        for did, name, power, status, max_c, cat in self.get_devices():
            if cat == "temp_sensor_indoor":
                val = indoor
            elif cat == "temp_sensor_outdoor":
                val = outdoor
            else:
                val = self.latest_reading(did) if status else 0.0
            out.append((did, name, val, power, status, max_c, cat))
        return out

    def total_current(self):
        return round(
            sum(r[2] for r in self.current_readings()
                if r[6] not in SENSOR_CATEGORIES),
            2,
        )

    def abnormal_devices(self):
        return [
            r for r in self.current_readings()
            if r[6] not in SENSOR_CATEGORIES
            and r[4] and r[2] > r[5]
        ]

    def simulate_readings(self):
        now = datetime.now().isoformat(timespec="minutes")
        devices = self.get_devices()

        indoor = self.get_indoor_temperature()
        outdoor = self.get_outdoor_temperature()

        heater_count = sum(1 for d in devices if d[5] == "heater" and d[3])
        ac_count     = sum(1 for d in devices if d[5] == "ac"     and d[3])

        drift = 0.12 * (outdoor - indoor)
        heat  = heater_count * 4.0
        cool  = ac_count     * -5.0
        sun   = 0.6 if 10 <= datetime.now().hour <= 16 else 0.0

        new_indoor = indoor + drift + heat + cool + sun + random.uniform(-0.2, 0.2)
        new_indoor = round(max(5.0, min(35.0, new_indoor)), 1)
        self.set_indoor_temperature(new_indoor)

        outdoor = outdoor + random.uniform(-0.5, 0.5)
        outdoor = round(max(-30.0, min(40.0, outdoor)), 1)
        self.set_outdoor_temperature(outdoor)

        for did, _, power, status, _, cat in devices:
            if cat in SENSOR_CATEGORIES:
                continue
            val = round(power * random.uniform(0.85, 1.15), 2) if status else 0.0
            self.c.execute(
                "INSERT INTO consumption (device_id,value,timestamp) VALUES (?,?,?)",
                (did, val, now),
            )
        self.conn.commit()

    def get_history(self, did=None, hours=24):
        since = (datetime.now() - timedelta(hours=hours)).isoformat(timespec="minutes")
        if did:
            self.c.execute(
                """
                SELECT strftime('%Y-%m-%d %H:00', timestamp), AVG(value)
                FROM consumption
                WHERE device_id=? AND timestamp>=?
                GROUP BY 1 ORDER BY 1
                """,
                (did, since),
            )
        else:
            self.c.execute(
                """
                SELECT hour, SUM(avg_val) FROM (
                    SELECT strftime('%Y-%m-%d %H:00', timestamp) AS hour,
                           device_id, AVG(value) AS avg_val
                    FROM consumption WHERE timestamp>=?
                    GROUP BY hour, device_id
                ) GROUP BY hour ORDER BY hour
                """,
                (since,),
            )
        return [(h, round(v or 0, 2)) for h, v in self.c.fetchall()]
    # ---------- target & climate mode ----------
    def get_target_temperature(self):
        self.c.execute("SELECT target_temperature FROM home_settings WHERE id=1")
        r = self.c.fetchone()
        return float(r[0]) if r else 22.0

    def set_target_temperature(self, value):
        self.c.execute("UPDATE home_settings SET target_temperature=? WHERE id=1", (float(value),))
        self.conn.commit()

    def auto_climate(self):
        self.c.execute("SELECT auto_climate FROM home_settings WHERE id=1")
        r = self.c.fetchone()
        return bool(r[0]) if r else False

    def set_auto_climate(self, on):
        self.c.execute("UPDATE home_settings SET auto_climate=? WHERE id=1", (1 if on else 0,))
        self.conn.commit()
    def get_city(self):
        self.c.execute("SELECT city FROM home_settings WHERE id=1")
        r = self.c.fetchone()
        return r[0] if r else "Москва"

    def set_city(self, city):
        self.c.execute("UPDATE home_settings SET city=? WHERE id=1", (city,))
        self.conn.commit()