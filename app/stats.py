import csv
from datetime import date, datetime, time, timedelta
from pathlib import Path

PERIODS = {"Last Week": 7, "Last Month": 30, "Last Year": 365, "Whole Time": None}
SQL = {"Study": "SELECT date,minutes FROM study_sessions", "Gym": "SELECT date,minutes FROM gym_sessions",
       "Sports": "SELECT date,minutes FROM sport_sessions"}

def series(rows, period, today=None):
    """Bin (date, minutes) rows by day, week or month; return bins and the rows in range."""
    today = today or date.today()
    n = PERIODS[period]
    dates = [date.fromisoformat(r[0]) for r in rows]
    start = today - timedelta(n - 1) if n else min(dates, default=today)
    used = [(d, r[1]) for d, r in zip(dates, rows) if start <= d <= today]
    span = (today - start).days + 1
    fmt = "%d %b" if span <= 182 else "%b %y"
    def key(d):
        if span <= 31:
            return d
        if span <= 182:
            return start + timedelta((d - start).days // 7 * 7)
        return d.replace(day=1)
    bins = {}
    for i in range(span):
        bins[key(start + timedelta(i))] = 0
    for d, m in used:
        bins[key(d)] += m
    return [(k.strftime(fmt), v) for k, v in bins.items()], used

def reminder_due(repo, now=None):
    now = now or datetime.now()
    if not time(9) <= now.time() <= time(21):
        return False
    day = now.date().isoformat()
    row = repo.one("SELECT last_notified FROM reminder_config WHERE weekday=?", now.weekday())
    return bool(row) and row[0] != day and not repo.one("SELECT 1 FROM gym_sessions WHERE date=?", day)

def export_csv(repo, folder):
    tables = [r[0] for r in repo.rows("SELECT name FROM sqlite_master WHERE type='table'")]
    for t in tables:
        cur = repo.db.conn.execute(f"SELECT * FROM {t}")
        with open(Path(folder) / f"{t}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow([c[0] for c in cur.description])
            for row in cur:  # neutralise spreadsheet formulas in typed text
                w.writerow(["'" + v if isinstance(v, str) and v[:1] in "=+-@" else v for v in row])
    return len(tables)
