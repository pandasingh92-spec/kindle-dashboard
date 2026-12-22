#!/usr/bin/env python3
"""Builds the Kindle dashboard (sideways layout): site/index.html, site/png.html, data.json.

Runs on GitHub Actions every 30 minutes. Standard library only; the calendar
also uses `icalendar` and `recurring_ical_events` when CALENDAR_ICS_URL is set.
"""
import calendar as cal_mod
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
MEDIA_NS = "{http://search.yahoo.com/mrss/}"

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


def fmt_time(t):
    h = t.hour % 12 or 12
    return "%d:%02d %s" % (h, t.minute, "AM" if t.hour < 12 else "PM")


def short_hour(h):
    return "%d%s" % (h % 12 or 12, "a" if h < 12 else "p")


# ---------- weather ----------

def icon(code, size):
    """Simple black-and-white weather drawing as inline SVG."""
    sun = ('<circle cx="32" cy="32" r="12" fill="#000"/>' +
           "".join('<line x1="32" y1="6" x2="32" y2="14" stroke="#000" stroke-width="4" '
                   'transform="rotate(%d 32 32)"/>' % a for a in range(0, 360, 45)))
    cloud = ('<path d="M18 46 h30 a10 10 0 0 0 0-20 a14 14 0 0 0-26-4 a10 10 0 0 0-4 24z" '
             'fill="#fff" stroke="#000" stroke-width="4"/>')
    if code in (0, 1):
        body = sun
    elif code == 2:
        body = '<g transform="translate(-8,-8) scale(.8)">%s</g>%s' % (sun, cloud)
    elif code in (45, 48):
        body = "".join('<line x1="10" y1="%d" x2="54" y2="%d" stroke="#000" stroke-width="4"/>'
                       % (y, y) for y in (22, 32, 42, 52))
    elif code >= 95:
        body = cloud + '<path d="M34 46 l-8 10 h8 l-6 8" fill="none" stroke="#000" stroke-width="4"/>'
    elif code >= 51:
        body = cloud + "".join('<line x1="%d" y1="52" x2="%d" y2="60" stroke="#000" stroke-width="4"/>'
                               % (x, x - 4) for x in (24, 34, 44))
    else:
        body = cloud
    return '<svg width="%d" height="%d" viewBox="0 0 64 64">%s</svg>' % (size, size, body)


def pm25_band(v):
    # India's National AQI bands for PM2.5 (24-hour basis), used here as a guide.
    if v is None:
        return ""
    for limit, name in ((30, "Good"), (60, "Satisfactory"), (90, "Moderate"),
                        (120, "Poor"), (250, "Very poor")):
        if v <= limit:
            return name
    return "Severe"


def weather(cfg, now):
    lat, lon = cfg["latitude"], cfg["longitude"]
    out = {}
    try:
        w = json.loads(get(
            "https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
            "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m"
            "&hourly=temperature_2m,weather_code"
            "&daily=weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,precipitation_probability_max"
            "&timezone=Asia%%2FKolkata&forecast_days=5" % (lat, lon)))
        c, d, h = w["current"], w["daily"], w["hourly"]
        hours = []
        start = now.strftime("%Y-%m-%dT%H:00")
        for t, temp, code in zip(h["time"], h["temperature_2m"], h["weather_code"]):
            if t >= start and len(hours) < 12:
                hours.append({"hour": int(t[11:13]), "temp": round(temp), "code": code})
        out.update({
            "temp": round(c["temperature_2m"]), "feels": round(c["apparent_temperature"]),
            "humidity": c["relative_humidity_2m"], "wind": round(c["wind_speed_10m"]),
            "code": c["weather_code"], "text": WEATHER_TEXT.get(c["weather_code"], ""),
            "max": round(d["temperature_2m_max"][0]), "min": round(d["temperature_2m_min"][0]),
            "rain": d["precipitation_probability_max"][0],
            "sunrise": d["sunrise"][0][-5:], "sunset": d["sunset"][0][-5:],
            "hours": hours,
            "days": [{"day": dt.date.fromisoformat(d["time"][i]).strftime("%a"),
                      "code": d["weather_code"][i], "max": round(d["temperature_2m_max"][i]),
                      "min": round(d["temperature_2m_min"][i]),
                      "rain": d["precipitation_probability_max"][i]}
                     for i in range(1, min(5, len(d["time"])))],
        })
    except Exception as e:
        print("weather failed:", e, file=sys.stderr)
    try:
        a = json.loads(get(
            "https://air-quality-api.open-meteo.com/v1/air-quality?latitude=%s&longitude=%s"
            "&current=pm2_5&timezone=Asia%%2FKolkata" % (lat, lon)))
        pm = a["current"]["pm2_5"]
        out["pm25"] = round(pm) if pm is not None else None
        out["pm25_band"] = pm25_band(pm)
    except Exception as e:
        print("air quality failed:", e, file=sys.stderr)
    return out


def temp_chart(hours):
    """Next 12 hours as a small line chart (SVG)."""
    if len(hours) < 2:
        return ""
    W, H, top, bottom = 600, 150, 34, 30
    temps = [x["temp"] for x in hours]
    lo, hi = min(temps), max(temps)
    span = max(hi - lo, 1)
    step = W / (len(hours) - 1)
    pts = [(i * step, top + (hi - t) * (H - top - bottom) / span) for i, t in enumerate(temps)]
    line = " ".join("%.0f,%.0f" % p for p in pts)
    labels = ""
    for i, (x, y) in enumerate(pts):
        if i % 2 == 0 or i == len(pts) - 1:
            anchor = "start" if i == 0 else ("end" if i == len(pts) - 1 else "middle")
            labels += ('<circle cx="%.0f" cy="%.0f" r="5" fill="#000"/>'
                       '<text x="%.0f" y="%.0f" text-anchor="%s" font-size="22" font-weight="bold">%d°</text>'
                       '<text x="%.0f" y="%d" text-anchor="%s" font-size="20">%s</text>'
                       % (x, y, x, y - 10, anchor, temps[i], x, H - 4, anchor,
                          short_hour(hours[i]["hour"])))
    return ('<svg class="chart" viewBox="-8 0 %d %d" preserveAspectRatio="none">'
            '<polyline points="%s" fill="none" stroke="#000" stroke-width="4"/>%s</svg>'
            % (W + 16, H, line, labels))


def pm_bar(v):
    """PM2.5 on India's scale as a bar with marks at each band."""
    if v is None:
        return ""
    pos = min(v, 300) / 300.0 * 100
    ticks = "".join('<span class="tick" style="left:%.1f%%"></span>' % (t / 3.0)
                    for t in (30, 60, 90, 120, 250))
    return ('<div class="pmbar"><div class="pmfill" style="width:%.1f%%"></div>%s</div>'
            % (pos, ticks))


# ---------- news ----------

def clean(text):
    text = re.sub(r"<[^>]+>", "", text or "")
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def read_feed(feed):
    try:
        root = ET.fromstring(get(feed["url"]))
    except Exception as e:
        print("feed failed:", feed["label"], e, file=sys.stderr)
        return []
    items, seen = [], set()
    for item in root.iter("item"):
        title = clean(item.findtext("title"))
        if not title or title in seen:
            continue
        seen.add(title)
        img = ""
        for tag in (MEDIA_NS + "content", MEDIA_NS + "thumbnail", "enclosure"):
            el = item.find(tag)
            if el is not None and el.get("url", "").startswith("https://"):
                img = el.get("url")
                break
        items.append({"title": title, "summary": clean(item.findtext("description"))[:220],
                      "image": img})
        if len(items) >= feed.get("count", 3):
            break
    return items


# ---------- calendar ----------

def calendar_events(now):
    url = os.environ.get("CALENDAR_ICS_URL", "").strip()
    if not url:
        return None
    try:
        import icalendar
        import recurring_ical_events
        cal = icalendar.Calendar.from_ical(get(url))
        events = []
        for day in (now.date(), now.date() + dt.timedelta(days=1)):
            label = "Today" if day == now.date() else "Tomorrow"
            for ev in recurring_ical_events.of(cal).at(day):
                start = ev.get("DTSTART").dt
                title = clean(str(ev.get("SUMMARY", "")))
                if isinstance(start, dt.datetime):
                    if start.tzinfo is None:
                        start = start.replace(tzinfo=IST)
                    s = start.astimezone(IST)
                    if s.date() != day:
                        continue
                    events.append((day, s.strftime("%H%M"), label + " " + fmt_time(s), title))
                else:
                    events.append((day, "0000", label + ", all day", title))
        events.sort()
        return [{"when": w, "title": t} for _, _, w, t in events][:5]
    except Exception as e:
        print("calendar failed:", type(e).__name__, file=sys.stderr)
        return []


def month_grid(now):
    weeks = cal_mod.Calendar(firstweekday=0).monthdayscalendar(now.year, now.month)
    head = "".join("<th>%s</th>" % d for d in ("M", "T", "W", "T", "F", "S", "S"))
    rows = ""
    for wk in weeks:
        rows += "<tr>" + "".join(
            '<td class="%s">%s</td>' % ("today" if d == now.day else ("we" if i >= 5 else ""),
                                        d if d else "")
            for i, d in enumerate(wk)) + "</tr>"
    return ('<div class="month">%s</div><table class="cal"><tr>%s</tr>%s</table>'
            % (now.strftime("%B %Y"), head, rows))


# ---------- page ----------

def render(cfg, data, events, png=False):
    now = data["now"]
    w = data["weather"]

    if w.get("temp") is not None:
        weather_html = (
            '<table class="wx"><tr><td class="wicon">%s</td>'
            '<td><div class="temp">%s°</div><div class="wtext">%s</div></td>'
            '<td class="wside">High %s° &middot; Low %s°<br>Rain %s%% &middot; Feels %s°<br>'
            'Sunrise %s &middot; Sunset %s</td></tr></table>'
            % (icon(w["code"], 92), w["temp"], esc(w["text"]), w["max"], w["min"], w["rain"],
               w["feels"], w["sunrise"], w["sunset"]))
        weather_html += temp_chart(w.get("hours", []))
        if w.get("pm25") is not None:
            weather_html += ('<div class="pm">Air: PM2.5 <b>%s</b> &middot; <b>%s</b>%s</div>'
                             % (w["pm25"], esc(w["pm25_band"]), pm_bar(w["pm25"])))
    else:
        weather_html = "<p>Weather unavailable right now.</p>"

    if w.get("days"):
        weather_html += '<table class="days"><tr>%s</tr></table>' % "".join(
            '<td><div class="dn">%s</div>%s<div class="dt"><b>%s°</b> %s°</div>'
            '<div class="dr">rain %s%%</div></td>'
            % (esc(x["day"]), icon(x["code"], 48), x["max"], x["min"], x["rain"]) for x in w["days"])

    cal_html = month_grid(now)
    if events:
        cal_html += '<div class="events">%s</div>' % "".join(
            '<div><b>%s</b> %s</div>' % (esc(e["when"]), esc(e["title"])) for e in events)
    elif events is not None:
        cal_html += '<div class="events">Nothing on your calendar today or tomorrow.</div>'

    news_html = ""
    lead_done = False
    for label, items in data["news"]:
        if not items:
            continue
        news_html += '<div class="sec">%s</div>' % esc(label)
        for it in items:
            if not lead_done and it["image"]:
                news_html += ('<div class="lead"><img src="%s" alt=""><div class="lt">%s</div>'
                              '<div class="ls">%s</div></div>'
                              % (esc(it["image"]), esc(it["title"]), esc(it["summary"])))
                lead_done = True
            else:
                news_html += '<div class="item">%s</div>' % esc(it["title"])
    if not news_html:
        news_html = "<p>Headlines unavailable right now.</p>"

    clock = ("Updated " + fmt_time(now)) if png else fmt_time(now).replace(
        " AM", " <small>AM</small>").replace(" PM", " <small>PM</small>")
    tmpl = open(os.path.join(ROOT, "template.html"), encoding="utf-8").read()
    repl = {
        "{{REFRESH}}": str(cfg["refresh_minutes"] * 60),
        "{{BODYCLASS}}": "png" if png else "web",
        "{{CITY}}": esc(cfg["city"]),
        "{{CLOCK}}": clock,
        "{{DATE}}": now.strftime("%A, ") + str(now.day) + now.strftime(" %B %Y"),
        "{{WEATHER}}": weather_html,
        "{{CALENDAR}}": cal_html,
        "{{NEWS}}": news_html,
        "{{UPDATED}}": fmt_time(now),
        "{{BUILT}}": str(int(now.timestamp())),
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
    now = dt.datetime.now(IST)
    data = {"now": now, "weather": weather(cfg, now), "news": []}
    for f in cfg["news"]:
        items = read_feed(f)
        if not items and f.get("fallback_url"):
            items = read_feed({"label": f["label"], "url": f["fallback_url"], "count": f.get("count", 3)})
            if items:
                f["label"] = f.get("fallback_label", f["label"])
        data["news"].append((f["label"], items))

    key = re.sub(r"[^A-Za-z0-9_-]", "", os.environ.get("DASHBOARD_KEY", ""))
    events = calendar_events(now)
    if events is not None and len(key) < 8:
        print("Calendar is set but DASHBOARD_KEY is missing or shorter than 8 letters; "
              "leaving the calendar events out so they never show on the public page.", file=sys.stderr)
    # Public page: month calendar only, never your events.
    write(os.path.join(OUT, "index.html"), render(cfg, data, None))
    write(os.path.join(OUT, "png.html"), render(cfg, data, None, png=True))
    if events is not None and len(key) >= 8:
        write(os.path.join(OUT, "k", key, "index.html"), render(cfg, data, events))
        write(os.path.join(OUT, "k", key, "png.html"), render(cfg, data, events, png=True))
    public = {k: v for k, v in data.items() if k != "now"}
    public["updated"] = now.isoformat()
    write(os.path.join(OUT, "data.json"), json.dumps(public, ensure_ascii=False, indent=1))
    write(os.path.join(OUT, ".nojekyll"), "")
    print("Built at", now.isoformat())


if __name__ == "__main__":
    main()
