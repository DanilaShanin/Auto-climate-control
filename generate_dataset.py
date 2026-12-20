import csv
import math
import random

def generate(out_path="climate_dataset.csv", days=200, seed=42):
    random.seed(seed)
    rows = []
    k_natural, heater_gain, ac_loss, sun_gain, noise_std = 0.12, 4.0, 5.0, 0.6, 0.15

    indoor = 22.0
    for d in range(days):
        day_of_week = d % 7
        season_phase = 2 * math.pi * d / 365
        outdoor_base = 10 + 15 * math.sin(season_phase - math.pi / 2)

        for h in range(24):
            outdoor = outdoor_base + 5 * math.sin(math.pi * (h - 6) / 12) + random.gauss(0, 1.0)
            outdoor = round(max(-20.0, min(40.0, outdoor)), 1)

            if indoor < 20:
                heater, ac = 1, 0
            elif indoor > 24:
                heater, ac = 0, 1
            else:
                if random.random() < 0.1:
                    heater, ac = (1, 0) if random.random() < 0.5 else (0, 1)
                else:
                    heater, ac = 0, 0

            natural = k_natural * (outdoor - indoor)
            sun = sun_gain if 10 <= h <= 16 else 0.0
            heat = heater * heater_gain - ac * ac_loss
            next_indoor = indoor + natural + heat + sun + random.gauss(0, noise_std)
            next_indoor = round(max(5.0, min(35.0, next_indoor)), 2)

            measured = round(indoor + random.gauss(0, 0.1), 2)

            rows.append({
                "outdoor_temp": outdoor,
                "indoor_temp": measured,
                "hour": h,
                "day_of_week": day_of_week,
                "heater_on": heater,
                "ac_on": ac,
                "next_indoor_temp": next_indoor,
            })
            indoor = next_indoor

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"✓ Создан файл {out_path} ({len(rows)} строк)")

if __name__ == "__main__":
    generate()