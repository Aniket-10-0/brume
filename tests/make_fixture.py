import json
import math
from datetime import datetime, timedelta
from pathlib import Path

OUT = Path(__file__).parent / "fixtures"


def delhi_december(start="2026-12-19T00:00"):
    t0 = datetime.fromisoformat(start)
    times, temp, feels, hum, vis, code, wind = [], [], [], [], [], [], []
    pm25, pm10, aqi = [], [], []
    for i in range(48):
        t = t0 + timedelta(hours=i)
        h = t.hour
        day = 14 + 7 * math.sin((h - 9) / 24 * 2 * math.pi)
        tt = round(day, 1)
        times.append(t.strftime("%Y-%m-%dT%H:00"))
        temp.append(tt)
        feels.append(round(tt - (2.5 if h < 9 or h > 19 else 1.0), 1))
        hum.append(95 if h < 9 else 60 if h < 17 else 85)
        if 2 <= h < 6:
            v, c = 120.0, 45
        elif 6 <= h < 10:
            v, c = 400.0 + (h - 6) * 400, 45
        elif h >= 22:
            v, c = 2500.0, 3
        else:
            v, c = 6000.0 + h * 200, 2 if h < 16 else 3
        vis.append(v)
        code.append(c)
        wind.append(3.0 if h < 10 else 8.0)
        base = 330 if (h >= 20 or h < 8) else 230 if h < 12 else 160
        a = base + (i % 5) * 4
        aqi.append(a)
        pm25.append(round(a * 0.6, 1))
        pm10.append(round(a * 0.95, 1))
    weather = {"latitude": 28.6, "longitude": 77.2, "timezone": "Asia/Kolkata", "hourly": {
        "time": times, "temperature_2m": temp, "apparent_temperature": feels,
        "relative_humidity_2m": hum, "visibility": vis, "weather_code": code, "wind_speed_10m": wind}}
    air = {"latitude": 28.6, "longitude": 77.2, "timezone": "Asia/Kolkata", "hourly": {
        "time": times, "pm2_5": pm25, "pm10": pm10, "us_aqi": aqi}}
    return weather, air


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    w, a = delhi_december()
    (OUT / "delhi_weather.json").write_text(json.dumps(w, indent=1))
    (OUT / "delhi_air.json").write_text(json.dumps(a, indent=1))
    print("fixtures written")
