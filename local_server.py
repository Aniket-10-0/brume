import json
import os
import sys
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

import brume
import weather

IST = timezone(timedelta(hours=5, minutes=30))
FIX = ROOT / "tests" / "fixtures"
USE_FIXTURE = "1" in (os.environ.get("BRUME_FIXTURE"), os.environ.get("KOHRA_FIXTURE"))


def report_for(city_id, profile="normal"):
    if USE_FIXTURE:
        w = json.loads((FIX / "delhi_weather.json").read_text())
        a = json.loads((FIX / "delhi_air.json").read_text())
        now = datetime.fromisoformat(w["hourly"]["time"][7])
    else:
        c = brume.CITIES[city_id]
        w, a = weather.fetch(c["lat"], c["lon"])
        now = datetime.now(IST).replace(tzinfo=None)
    return brume.build_report(city_id, w, a, now, profile)


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, ctype="application/json"):
        data = (json.dumps(body, ensure_ascii=False) if ctype == "application/json" else body).encode()
        self.send_response(status)
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            return self.send(200, (ROOT / "src" / "static" / "index.html").read_text(encoding="utf-8"), "text/html")
        if u.path == "/api/cities":
            return self.send(200, [{"id": k, "name": v["name"], "name_hi": v["name_hi"], "lat": v["lat"], "lon": v["lon"]} for k, v in brume.CITIES.items()])
        if u.path == "/api/profiles":
            return self.send(200, [{"id": k, "en": v["en"], "hi": v["hi"]} for k, v in brume.PROFILES.items()])
        if u.path == "/api/forecast":
            q = parse_qs(u.query)
            city = q.get("city", ["delhi"])[0]
            profile = q.get("profile", ["normal"])[0]
            if city not in brume.CITIES or profile not in brume.PROFILES:
                return self.send(400, {"error": "Unknown city or profile."})
            try:
                return self.send(200, report_for(city, profile))
            except Exception as exc:
                return self.send(502, {"error": str(exc)})
        self.send(404, {"error": "Not found."})

    def do_POST(self):
        if urlparse(self.path).path == "/api/subscribe":
            return self.send(200, {"ok": True, "message": "Local preview: subscriptions work after you deploy to AWS."})
        self.send(404, {"error": "Not found."})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"Brume running at http://localhost:{port}  (fixture data: {USE_FIXTURE})")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
