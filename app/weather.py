FORECAST = ("https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}&current=temperature_2m,apparent_temperature,"
            "relative_humidity_2m,wind_speed_10m,precipitation,weather_code&hourly=temperature_2m,weather_code,"
            "precipitation_probability&forecast_hours=24&timezone=auto")
SEARCH = "https://geocoding-api.open-meteo.com/v1/search?count=1&name={}"

def describe(code):
    for codes, icon, text in (((0,), "☀", "Clear"), ((1, 2, 3), "⛅", "Cloudy"), ((45, 48), "🌫", "Fog"),
                              ((71, 73, 75, 77, 85, 86), "❄", "Snow"), ((95, 96, 99), "⛈", "Thunderstorm")):
        if code in codes:
            return icon, text
    return "🌧", "Rain"

def advice(data):
    now = data["current"]
    feels, code = now["apparent_temperature"], now["weather_code"]
    chance = max([p or 0 for p in data["hourly"]["precipitation_probability"][:6]], default=0)
    if code >= 95:
        sport = "Thunderstorms: move sports indoors."
    elif (now["precipitation"] or 0) > 0 or chance >= 60:
        sport = "Rain expected: consider indoor activities."
    elif feels >= 35:
        sport = "Very hot: avoid hard outdoor exercise."
    elif now["wind_speed_10m"] >= 40:
        sport = "Very windy: take care outdoors."
    else:
        sport = "Great for outdoor sports."
    water = " Warm day, so drink extra water." if feels >= 32 else ""
    return f"Outdoor sports: {sport}\nGym (indoors): not limited by weather.{water}\nStudying (indoors): not limited by weather."
