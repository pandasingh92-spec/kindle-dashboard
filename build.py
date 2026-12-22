#!/usr/bin/env python3
"""Builds the Kindle dashboard: site/index.html, site/png.html and data.json.

Runs on GitHub Actions every 30 minutes. Needs only the Python standard
library; the calendar part also uses `icalendar` and `recurring_ical_events`
when the CALENDAR_ICS_URL secret is set.
"""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "site")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
UA = "Mozilla/5.0 (compatible; kindle-dashboard/1.0; +https://github.com)"

WEATHER_TEXT = {
    0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Cloudy",
    45: "Fog", 48: "Fog", 51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain", 66: "Freezing rain", 67: "Freezing rain",
    71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Showers", 81: "Showers", 82: "Heavy showers", 85: "Snow showers", 86: "Snow showers",
    95: "Thunderstorm", 96: "Thunderstorm, hail", 99: "Thunderstorm, hail",
}


def get(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def esc(s):
    return html.escape(s or "", quote=True)


def pm25_band(v):
    # India's National AQI bands for PM2.5 (24-hour basis), used here as a guide.
    if v is None:
        return ""
    for limit, name in ((30, "Good"), (60, "Satisfactory"), (90, "Moderate"),
                        (120, "Poor"), (250, "Very poor")):
        if v <= limit:
            return name
    return "Severe"


def weather(cfg):
    lat, lon = cfg["latitude"], cfg["longitude"]
    out = {}
    try:
        w = json.loads(get(
            "https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
            "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m"
            "&daily=temperature_2m_max,temperature_2m_min,sunrise,sunset,precipitation_probability_max"
            "&timezone=Asia%%2FKolkata&forecast_days=2" % (lat, lon)))
        c, d = w["current"], w["daily"]
        out.update({
            "temp": round(c["temperature_2m"]),
            "feels": round(c["apparent_temperature"]),
            "humidity": c["relative_humidity_2m"],
            "wind": round(c["wind_speed_10m"]),
            "text": WEATHER_TEXT.get(c["weather_code"], ""),
            "max": round(d["temperature_2m_max"][0]),
            "min": round(d["temperature_2m_min"][0]),
            "rain": d["precipitation_probability_max"][0],
            "sunrise": d["sunrise"][0][-5:],
            "sunset": d["sunset"][0][-5:],
            "tomorrow": "%s° / %s°, %s%% rain" % (
                round(d["temperature_2m_max"][1]), round(d["temperature_2m_min"][1]),
                d["precipitation_probability_max"][1]),
        })
    except Exception as e:  # keep building even if weather fails
        print("weather failed:", e, file=sys.stderr)
    try:
        a = json.loads(get(
            "https://air-quality-api.open-meteo.com/v1/air-quality?latitude=%s&longitude=%s"
            "&current=pm2_5,pm10&timezone=Asia%%2FKolkata" % (lat, lon)))
        pm = a["current"]["pm2_5"]
        out["pm25"] = round(pm) if pm is not None else None
        out["pm25_band"] = pm25_band(pm)
    except Exception as e:
        print("air quality failed:", e, file=sys.stderr)
    return out


def clean(text):
    text = re.sub(r"<[^>]+>", "", text or "")
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def headlines(feed):
    items = read_feed(feed)
    if not items and feed.get("fallback_url"):
        items = read_feed({"label": feed["label"], "url": feed["fallback_url"],
                           "count": feed.get("count", 3)})
        if items:
            feed["label"] = feed.get("fallback_label", feed["label"])
    return items


def read_feed(feed):
    try:
        root = ET.fromstring(get(feed["url"]))
        items = []
        for item in root.iter("item"):
            t = clean(item.findtext("title"))
            if t and t not in items:
                items.append(t)
            if len(items) >= feed.get("count", 3):
                break
        return items
    except Exception as e:
        print("feed failed:", feed["label"], e, file=sys.stderr)
        return []


def calendar_today(now):
    url = os.environ.get("CALENDAR_ICS_URL", "").strip()
    if not url:
        return None
    try:
        import icalendar
        import recurring_ical_events
        cal = icalendar.Calendar.from_ical(get(url))
        day = now.date()
        events = []
        for ev in recurring_ical_events.of(cal).at(day):
            start = ev.get("DTSTART").dt
            title = clean(str(ev.get("SUMMARY", "")))
            if isinstance(start, dt.datetime):
                if start.tzinfo is None:
                    start = start.replace(tzinfo=IST)
                s = start.astimezone(IST)
                end = ev.get("DTEND")
                e = end.dt.astimezone(IST) if end and isinstance(end.dt, dt.datetime) else None
                when = fmt_time(s) + (" to " + fmt_time(e) if e else "")
                events.append((s.strftime("%H%M"), when, title))
            else:
                events.append(("0000", "All day", title))
        events.sort()
        return [{"when": w, "title": t} for _, w, t in events]
    except Exception as e:
        print("calendar failed:", type(e).__name__, file=sys.stderr)
        return []


def fmt_time(t):
    h = t.hour % 12 or 12
    return "%d:%02d %s" % (h, t.minute, "AM" if t.hour < 12 else "PM")


def section(title, inner, cls=""):
    return '<div class="box %s"><div class="h">%s</div>%s</div>' % (cls, esc(title), inner)


def render(cfg, upsc, data, calendar, png=False):
    now = data["now"]
    w = data["weather"]
    # Weather block
    if w.get("temp") is not None:
        wx = ('<div class="temp">%s°</div><div class="wtext">%s<br>%s° / %s° &middot; rain %s%%</div>'
              % (w["temp"], esc(w.get("text")), w["max"], w["min"], w["rain"]))
        extra = "Feels %s° &middot; humidity %s%%" % (w["feels"], w["humidity"])
        if w.get("pm25") is not None:
            extra += "<br>PM2.5 %s &middot; <b>%s</b>" % (w["pm25"], esc(w["pm25_band"]))
        wx += '<div class="wsmall">%s</div>' % extra
    else:
        wx = '<div class="wsmall">Weather unavailable</div>'

    # Today: calendar + plan
    plan = cfg["weekly_plan"].get(now.strftime("%A"), [])
    today = ""
    if calendar:
        today += "".join('<div class="ev"><span class="t">%s</span> %s</div>'
                         % (esc(e["when"]), esc(e["title"])) for e in calendar)
    elif calendar is not None:
        today += '<div class="ev">Nothing on your calendar today.</div>'
    today += '<div class="sub">Study plan</div><p class="plan">%s</p>' % " &middot; ".join(
        esc(p) for p in plan)

    # UPSC card
    doy = now.timetuple().tm_yday + now.year * 366
    fact = upsc["facts"][doy % len(upsc["facts"])]
    prompt = upsc["prompts"][(doy * 7) % len(upsc["prompts"])]
    card = ('<div class="sub">Fact of the day &middot; %s</div><p>%s</p>'
            '<div class="sub">Write today</div><p>%s</p>'
            % (esc(fact["topic"]), esc(fact["text"]), esc(prompt)))

    # News
    news = ""
    for label, items in data["news"]:
        if items:
            news += '<div class="sub">%s</div><ul>%s</ul>' % (
                esc(label), "".join("<li>%s</li>" % esc(i) for i in items))
    if not news:
        news = "<p>Headlines unavailable right now.</p>"

    tmpl = open(os.path.join(ROOT, "template.html"), encoding="utf-8").read()
    repl = {
        "{{REFRESH}}": str(cfg["refresh_minutes"] * 60),
        "{{BODYCLASS}}": "png" if png else "web",
        "{{CITY}}": esc(cfg["city"]),
        "{{CLOCK}}": ("Updated " + fmt_time(now)) if png else
                     fmt_time(now).replace(" AM", " <small>AM</small>").replace(" PM", " <small>PM</small>"),
        "{{DATE}}": now.strftime("%A, ") + str(now.day) + now.strftime(" %B %Y"),
        "{{WEATHER}}": wx,
        "{{TODAY}}": section("Today", today),
        "{{UPSC}}": section("UPSC card", card, "card"),
        "{{NEWS}}": section("Headlines", news, "news"),
        "{{UPDATED}}": fmt_time(now),
        "{{BUILT}}": str(int(now.timestamp())),
        "{{TOMORROW}}": esc(w.get("tomorrow", "")),
        "{{SUN}}": ("Sunrise %s &middot; sunset %s" % (w["sunrise"], w["sunset"])) if w.get("sunrise") else "",
    }
    for k, v in repl.items():
        tmpl = tmpl.replace(k, v)
    return tmpl


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    cfg = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
    upsc = json.load(open(os.path.join(ROOT, "upsc.json"), encoding="utf-8"))
    now = dt.datetime.now(IST)
    data = {
        "now": now,
        "weather": weather(cfg),
        "news": [],
    }
    for f in cfg["news"]:
        items = headlines(f)  # may switch f["label"] to its fallback label
        data["news"].append((f["label"], items))
    key = re.sub(r"[^A-Za-z0-9_-]", "", os.environ.get("DASHBOARD_KEY", ""))
    calendar = calendar_today(now)
    if calendar is not None and len(key) < 8:
        print("Calendar is set but DASHBOARD_KEY is missing or shorter than 8 letters; "
              "leaving the calendar out so it never shows on the public page.", file=sys.stderr)
    # Public page: never includes the calendar.
    write(os.path.join(OUT, "index.html"), render(cfg, upsc, data, None))
    write(os.path.join(OUT, "png.html"), render(cfg, upsc, data, None, png=True))
    # Private page with the calendar, at /k/<key>/
    if calendar is not None and len(key) >= 8:
        write(os.path.join(OUT, "k", key, "index.html"), render(cfg, upsc, data, calendar))
        write(os.path.join(OUT, "k", key, "png.html"), render(cfg, upsc, data, calendar, png=True))
    public = {k: v for k, v in data.items() if k != "now"}
    public["updated"] = now.isoformat()
    write(os.path.join(OUT, "data.json"), json.dumps(public, ensure_ascii=False, indent=1))
    write(os.path.join(OUT, ".nojekyll"), "")
    print("Built at", now.isoformat())


if __name__ == "__main__":
    main()
