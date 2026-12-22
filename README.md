# Kindle dashboard

An e-ink page for an old Kindle: clock, date, Noida weather and air quality,
today's study plan, a UPSC card (fact of the day and a question to write) and
headlines from The Hindu and PIB. GitHub rebuilds it about every 30 minutes.

- Web page (open in the Kindle's browser): `https://pandasingh92-spec.github.io/kindle-dashboard/`
- Images for an always-on Kindle: `dashboard-600x800.png`, `dashboard-758x1024.png`,
  `dashboard-1072x1448.png`, `dashboard-1236x1648.png` at the same address.

## Files
- `config.json`: city, news feeds, weekly study plan, image sizes.
- `upsc.json`: facts of the day and writing questions (one picked each day).
- `template.html`: the page layout.
- `build.py`: fetches the data and writes the page; `render.py` makes the images.

## Adding your Google Calendar (optional, private)
1. In Google Calendar on a computer: Settings, click your calendar, then copy
   **Secret address in iCal format**.
2. In this repository on GitHub: Settings > Secrets and variables > Actions >
   New repository secret. Name `CALENDAR_ICS_URL`, value the address you copied.
3. Add a second secret named `DASHBOARD_KEY`, value a private word of at least
   8 letters or numbers, for example `shubh2027notes`.
4. Your calendar page is then at `.../kindle-dashboard/k/<your word>/`.
   The main page never shows your calendar.
