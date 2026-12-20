import requests


def get_weather(city_name):

    try:
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city_name}&count=1&language=ru&format=json"
        geo_res = requests.get(geo_url, timeout=5).json()

        if "results" not in geo_res or not geo_res["results"]:
            return None

        lat = geo_res["results"][0]["latitude"]
        lon = geo_res["results"][0]["longitude"]

        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m"
        weather_res = requests.get(weather_url, timeout=5).json()

        temp = weather_res["current"]["temperature_2m"]
        return round(temp, 1)

    except Exception as e:
        print(f"Ошибка получения погоды: {e}")
        return None