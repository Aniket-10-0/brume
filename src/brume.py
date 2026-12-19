from datetime import datetime

CITIES = {
    "delhi": {"name": "Delhi", "name_hi": "दिल्ली", "lat": 28.6139, "lon": 77.2090},
    "noida": {"name": "Noida", "name_hi": "नोएडा", "lat": 28.5355, "lon": 77.3910},
    "gurugram": {"name": "Gurugram", "name_hi": "गुरुग्राम", "lat": 28.4595, "lon": 77.0266},
    "chandigarh": {"name": "Chandigarh", "name_hi": "चंडीगढ़", "lat": 30.7333, "lon": 76.7794},
    "amritsar": {"name": "Amritsar", "name_hi": "अमृतसर", "lat": 31.6340, "lon": 74.8723},
    "jaipur": {"name": "Jaipur", "name_hi": "जयपुर", "lat": 26.9124, "lon": 75.7873},
    "lucknow": {"name": "Lucknow", "name_hi": "लखनऊ", "lat": 26.8467, "lon": 80.9462},
    "kanpur": {"name": "Kanpur", "name_hi": "कानपुर", "lat": 26.4499, "lon": 80.3319},
    "varanasi": {"name": "Varanasi", "name_hi": "वाराणसी", "lat": 25.3176, "lon": 82.9739},
    "patna": {"name": "Patna", "name_hi": "पटना", "lat": 25.5941, "lon": 85.1376},
}

ACTIVITIES = [
    {"id": "exercise", "en": "Walk or run", "hi": "सैर या दौड़", "hours": 2, "start": 6, "end": 19},
    {"id": "morning", "en": "Morning commute", "hi": "सुबह का आना-जाना", "hours": 1, "start": 7, "end": 11},
    {"id": "evening", "en": "Evening outing", "hi": "शाम को बाहर जाना", "hours": 1, "start": 16, "end": 22},
]

FOG_CODES = {45, 48}

PROFILES = {
    "normal": {"en": "Everyone", "hi": "सभी", "aqi_scale": 1.0, "cold_shift": 0, "fog_scale": 1.0},
    "asthma": {"en": "Asthma or lungs", "hi": "अस्थमा या फेफड़े", "aqi_scale": 1.6, "cold_shift": 3, "fog_scale": 1.0},
    "kids": {"en": "Kids", "hi": "बच्चे", "aqi_scale": 1.35, "cold_shift": 3, "fog_scale": 1.0},
    "elders": {"en": "Elders", "hi": "बुज़ुर्ग", "aqi_scale": 1.35, "cold_shift": 5, "fog_scale": 1.25},
}

PROFILE_TIPS = {
    "asthma": {"en": "For asthma or lung conditions: keep your inhaler with you and avoid any outdoor exertion when AQI is above 150.",
               "hi": "अस्थमा या फेफड़ों की समस्या में: इनहेलर साथ रखें और AQI 150 से ऊपर हो तो बाहर मेहनत वाला काम न करें।"},
    "kids": {"en": "For kids: keep outdoor play to the best window, use a well-fitting mask for the school run, and dress them in layers.",
             "hi": "बच्चों के लिए: बाहर खेलना सबसे अच्छे समय तक रखें, स्कूल जाते समय सही नाप का मास्क पहनाएँ और कई परतों में कपड़े पहनाएँ।"},
    "elders": {"en": "For elders: skip early-morning walks in fog and cold. Midday is safer for the heart and joints, and roads are easier to see.",
               "hi": "बुज़ुर्गों के लिए: कोहरे और ठंड में सुबह-सुबह की सैर न करें। दोपहर का समय दिल और जोड़ों के लिए सुरक्षित है और रास्ता भी साफ़ दिखता है।"},
}


def air_penalty(aqi):
    if aqi is None:
        return 0
    if aqi <= 50:
        return 0
    if aqi <= 100:
        return 10
    if aqi <= 150:
        return 25
    if aqi <= 200:
        return 40
    if aqi <= 300:
        return 55
    return 70


def cold_penalty(feels):
    if feels is None or feels >= 15:
        return 0
    if feels >= 10:
        return round((15 - feels) * 2)
    return min(35, round(10 + (10 - feels) * 3))


def fog_penalty(visibility, code):
    p = 0
    if visibility is not None:
        if visibility < 200:
            p = 40
        elif visibility < 1000:
            p = 25
        elif visibility < 5000:
            p = 10
    if code in FOG_CODES:
        p = max(p, 25)
    return p


def label_for(score):
    if score >= 70:
        return "good"
    if score >= 45:
        return "okay"
    return "avoid"


def aqi_band(aqi):
    if aqi is None:
        return "unknown"
    if aqi <= 50:
        return "good"
    if aqi <= 100:
        return "moderate"
    if aqi <= 150:
        return "sensitive"
    if aqi <= 200:
        return "unhealthy"
    if aqi <= 300:
        return "very_unhealthy"
    return "hazardous"


def score_hour(h, profile="normal"):
    p = PROFILES.get(profile, PROFILES["normal"])
    aqi = h.get("aqi")
    feels = h.get("feels")
    air = air_penalty(aqi * p["aqi_scale"] if aqi is not None else None)
    cold = cold_penalty(feels - p["cold_shift"] if feels is not None else None)
    fog = min(40, round(fog_penalty(h.get("visibility"), h.get("code")) * p["fog_scale"]))
    score = max(0, 100 - air - cold - fog)
    return {**h, "score": score, "label": label_for(score), "penalties": {"air": air, "cold": cold, "fog": fog}}


def merge_sources(weather, air):
    w = weather["hourly"]
    a = air.get("hourly", {}) if air else {}
    air_index = {t: i for i, t in enumerate(a.get("time", []))}
    hours = []
    for i, t in enumerate(w["time"]):
        j = air_index.get(t)
        hours.append({
            "time": t,
            "temp": w["temperature_2m"][i],
            "feels": w["apparent_temperature"][i],
            "humidity": w["relative_humidity_2m"][i],
            "visibility": w["visibility"][i],
            "code": w["weather_code"][i],
            "wind": w["wind_speed_10m"][i],
            "pm25": a["pm2_5"][j] if j is not None else None,
            "pm10": a["pm10"][j] if j is not None else None,
            "aqi": a["us_aqi"][j] if j is not None else None,
        })
    return hours


def next_24(hours, now):
    key = now.strftime("%Y-%m-%dT%H:00")
    start = next((i for i, h in enumerate(hours) if h["time"] >= key), 0)
    return hours[start:start + 24]


def hour_of(t):
    return int(t[11:13])


def best_window(hours, activity):
    n = activity["hours"]
    best = None
    for i in range(len(hours) - n + 1):
        block = hours[i:i + n]
        if not all(activity["start"] <= hour_of(h["time"]) < activity["end"] for h in block):
            continue
        avg = sum(h["score"] for h in block) / n
        if best is None or avg > best["score"]:
            best = {"start": block[0]["time"], "end_hour": (hour_of(block[-1]["time"]) + 1) % 24, "score": round(avg)}
    if best is None:
        return None
    return {
        "activity": activity["id"],
        "en": activity["en"],
        "hi": activity["hi"],
        "start": best["start"],
        "start_hour": hour_of(best["start"]),
        "end_hour": best["end_hour"],
        "score": best["score"],
        "label": label_for(best["score"]),
    }


def dense_fog_span(hours, limit=200):
    idx = [i for i, h in enumerate(hours) if h["visibility"] is not None and h["visibility"] < limit]
    first = idx[0]
    last = first
    while last + 1 < len(hours) and hours[last + 1]["visibility"] is not None and hours[last + 1]["visibility"] < limit:
        last += 1
    return hour_of(hours[first]["time"]), (hour_of(hours[last]["time"]) + 1) % 24


def advice(hours, profile="normal"):
    tips = []
    worst_aqi = max((h["aqi"] for h in hours if h["aqi"] is not None), default=None)
    min_vis = min((h["visibility"] for h in hours if h["visibility"] is not None), default=None)
    min_feels = min((h["feels"] for h in hours if h["feels"] is not None), default=None)
    min_temp = min((h["temp"] for h in hours if h["temp"] is not None), default=None)

    if worst_aqi is not None and worst_aqi > 200:
        tips.append({"type": "air", "level": "high",
                     "en": f"Air quality will reach AQI {worst_aqi}. Wear an N95 mask outdoors and avoid exercising outside at the worst hours.",
                     "hi": f"हवा का AQI {worst_aqi} तक जाएगा। बाहर N95 मास्क पहनें और सबसे खराब समय पर बाहर व्यायाम न करें।"})
    elif worst_aqi is not None and worst_aqi > 100:
        tips.append({"type": "air", "level": "medium",
                     "en": f"Air quality will reach AQI {worst_aqi}, unhealthy for children, elders and people with asthma. Keep outdoor time short.",
                     "hi": f"हवा का AQI {worst_aqi} तक जाएगा, जो बच्चों, बुज़ुर्गों और अस्थमा वालों के लिए हानिकारक है। बाहर कम समय बिताएँ।"})

    if min_vis is not None and min_vis < 200:
        start, end = dense_fog_span(hours)
        tips.append({"type": "fog", "level": "high",
                     "en": f"Dense fog between {start:02d}:00 and {end:02d}:00, visibility down to {int(min_vis)} m. Drive slowly with low beams and expect train and flight delays.",
                     "hi": f"{start:02d}:00 से {end:02d}:00 के बीच घना कोहरा, दृश्यता {int(min_vis)} मीटर तक। धीरे चलाएँ, लो बीम जलाएँ और ट्रेन व फ्लाइट में देरी की उम्मीद रखें।"})
    elif min_vis is not None and min_vis < 1000:
        tips.append({"type": "fog", "level": "medium",
                     "en": f"Fog will cut visibility to {int(min_vis)} m. Leave a little early and drive carefully.",
                     "hi": f"कोहरे से दृश्यता {int(min_vis)} मीटर तक रहेगी। थोड़ा जल्दी निकलें और सावधानी से चलाएँ।"})

    if min_feels is not None and min_feels < 5:
        tips.append({"type": "cold", "level": "high",
                     "en": f"It will feel as cold as {round(min_feels)}°C. Wear layers and cover your head, ears and hands.",
                     "hi": f"ठंड {round(min_feels)}°C जैसी महसूस होगी। कई परतों में कपड़े पहनें और सिर, कान व हाथ ढकें।"})
    elif min_feels is not None and min_feels < 10:
        tips.append({"type": "cold", "level": "medium",
                     "en": f"Cold morning and night, down to {round(min_temp)}°C. Carry a warm jacket.",
                     "hi": f"सुबह और रात ठंडी रहेगी, तापमान {round(min_temp)}°C तक। गर्म जैकेट साथ रखें।"})

    if profile in PROFILE_TIPS and tips:
        tips.append({"type": "profile", "level": "medium", **PROFILE_TIPS[profile]})

    if not tips:
        tips.append({"type": "clear", "level": "low",
                     "en": "Conditions look pleasant. A good day to spend time outside.",
                     "hi": "मौसम सुहावना है। बाहर समय बिताने के लिए अच्छा दिन है।"})
    return tips


def build_report(city_id, weather, air, now=None, profile="normal"):
    if city_id not in CITIES:
        raise ValueError(f"unknown city: {city_id}")
    if profile not in PROFILES:
        raise ValueError(f"unknown profile: {profile}")
    now = now or datetime.now()
    hours = [score_hour(h, profile) for h in next_24(merge_sources(weather, air), now)]
    if not hours:
        raise ValueError("no forecast data")
    current = hours[0]
    city = CITIES[city_id]
    return {
        "city": {"id": city_id, **city},
        "profile": {"id": profile, "en": PROFILES[profile]["en"], "hi": PROFILES[profile]["hi"]},
        "generated_for": now.strftime("%Y-%m-%dT%H:%M"),
        "now": {**current, "aqi_band": aqi_band(current["aqi"])},
        "windows": [w for w in (best_window(hours, a) for a in ACTIVITIES) if w],
        "advice": advice(hours, profile),
        "hours": hours,
    }


def email_summary(report):
    c = report["city"]
    now = report["now"]
    prof = report.get("profile", {"id": "normal", "en": "Everyone"})
    title = f"Brume daily brief for {c['name']}"
    if prof["id"] != "normal":
        title += f" ({prof['en']})"
    lines = [
        title,
        "",
        f"Right now: {round(now['temp'])}°C (feels {round(now['feels'])}°C), AQI {now['aqi']}, visibility {int(now['visibility'])} m.",
        "",
        "Best times today:",
    ]
    for w in report["windows"]:
        lines.append(f"  - {w['en']}: {w['start_hour']:02d}:00 to {w['end_hour']:02d}:00 (score {w['score']}/100)")
    lines.append("")
    lines.append("Heads up:")
    for t in report["advice"]:
        lines.append(f"  - {t['en']}")
    lines.append("")
    lines.append(f"{c['name_hi']} के लिए:")
    for t in report["advice"]:
        lines.append(f"  - {t['hi']}")
    return "\n".join(lines)
