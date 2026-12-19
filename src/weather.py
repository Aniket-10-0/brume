import json
import urllib.parse
import urllib.request

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_VARS = "temperature_2m,apparent_temperature,relative_humidity_2m,visibility,weather_code,wind_speed_10m"
AIR_VARS = "pm2_5,pm10,us_aqi"


def _get(url, params, timeout=8):
    full = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(full, headers={"User-Agent": "kohra/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def fetch(lat, lon):
    base = {"latitude": lat, "longitude": lon, "timezone": "Asia/Kolkata", "forecast_days": 2}
    weather = _get(WEATHER_URL, {**base, "hourly": WEATHER_VARS})
    try:
        air = _get(AIR_URL, {**base, "hourly": AIR_VARS})
    except Exception:
        air = None
    return weather, air
