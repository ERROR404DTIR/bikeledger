#!/usr/bin/env python3
"""Local bicycle maintenance tracker backed by SQLite."""
from __future__ import annotations
import argparse, datetime as dt, json, sqlite3, sys
from pathlib import Path

def connect(db_path):
    path = Path(db_path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS bikes (
      id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE,
      odometer_km REAL NOT NULL CHECK(odometer_km >= 0), created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS services (
      id INTEGER PRIMARY KEY, bike_id INTEGER NOT NULL REFERENCES bikes(id) ON DELETE CASCADE,
      service TEXT NOT NULL, performed_km REAL NOT NULL CHECK(performed_km >= 0),
      performed_on TEXT NOT NULL, interval_km REAL, interval_days INTEGER,
      CHECK(interval_km IS NULL OR interval_km > 0),
      CHECK(interval_days IS NULL OR interval_days > 0)
    );
    """)
    return conn

def add_bike(conn, name, odometer_km=0):
    name = name.strip()
    if not name or odometer_km < 0: raise ValueError("Enter a bike name and a non-negative odometer.")
    cur = conn.execute("INSERT INTO bikes(name,odometer_km,created_at) VALUES(?,?,?)",
                       (name, odometer_km, dt.date.today().isoformat()))
    conn.commit()
    return cur.lastrowid

def update_odometer(conn, bike_id, kilometres):
    if kilometres < 0: raise ValueError("Odometer cannot be negative.")
    row = conn.execute("SELECT odometer_km FROM bikes WHERE id=?", (bike_id,)).fetchone()
    if row is None: raise ValueError(f"Bike {bike_id} was not found.")
    if kilometres < row["odometer_km"]: raise ValueError("Odometer readings cannot move backwards.")
    conn.execute("UPDATE bikes SET odometer_km=? WHERE id=?", (kilometres, bike_id))
    conn.commit()

def record_service(conn, bike_id, service, performed_km, performed_on,
                   interval_km=None, interval_days=None):
    service = service.strip()
    date = dt.date.fromisoformat(performed_on)
    if not service or performed_km < 0: raise ValueError("Service name and non-negative distance are required.")
    if interval_km is not None and interval_km <= 0: raise ValueError("Distance interval must be positive.")
    if interval_days is not None and interval_days <= 0: raise ValueError("Day interval must be positive.")
    if interval_km is None and interval_days is None: raise ValueError("Set at least one service interval.")
    bike = conn.execute("SELECT odometer_km FROM bikes WHERE id=?", (bike_id,)).fetchone()
    if bike is None: raise ValueError(f"Bike {bike_id} was not found.")
    if performed_km > bike["odometer_km"]: raise ValueError("Service distance exceeds the current odometer.")
    cur = conn.execute("""INSERT INTO services
      (bike_id,service,performed_km,performed_on,interval_km,interval_days)
      VALUES(?,?,?,?,?,?)""",
      (bike_id, service, performed_km, date.isoformat(), interval_km, interval_days))
    conn.commit()
    return cur.lastrowid

def list_bikes(conn):
    return [dict(r) for r in conn.execute(
        "SELECT id,name,odometer_km,created_at FROM bikes ORDER BY name COLLATE NOCASE")]

def due_services(conn, today=None):
    today = today or dt.date.today()
    rows = conn.execute("""SELECT s.*,b.name AS bike_name,b.odometer_km
      FROM services s JOIN bikes b ON b.id=s.bike_id
      ORDER BY s.bike_id,s.service COLLATE NOCASE,s.performed_km DESC,s.id DESC""")
    latest = {}
    for row in rows: latest.setdefault((row["bike_id"], row["service"].casefold()), row)
    result = []
    for row in latest.values():
        reasons, km_left, days_left = [], None, None
        if row["interval_km"] is not None:
            km_left = row["performed_km"] + row["interval_km"] - row["odometer_km"]
            if km_left <= 0: reasons.append("distance")
        if row["interval_days"] is not None:
            due_date = dt.date.fromisoformat(row["performed_on"]) + dt.timedelta(days=row["interval_days"])
            days_left = (due_date - today).days
            if days_left <= 0: reasons.append("date")
        if reasons:
            result.append({"bike_id": row["bike_id"], "bike": row["bike_name"],
                           "service": row["service"], "reasons": reasons,
                           "km_left": km_left, "days_left": days_left})
    return sorted(result, key=lambda x: (x["bike"].casefold(), x["service"].casefold()))

def parser():
    p = argparse.ArgumentParser(description="Track bicycle maintenance locally.")
    p.add_argument("--db", default="bikeledger.db", help="SQLite database file")
    s = p.add_subparsers(dest="command", required=True)
    q = s.add_parser("add-bike"); q.add_argument("name"); q.add_argument("--odometer", type=float, default=0)
    q = s.add_parser("set-odometer"); q.add_argument("bike_id", type=int); q.add_argument("kilometres", type=float)
    q = s.add_parser("record"); q.add_argument("bike_id", type=int); q.add_argument("service")
    q.add_argument("--km", type=float, required=True); q.add_argument("--date", default=dt.date.today().isoformat())
    q.add_argument("--every-km", type=float); q.add_argument("--every-days", type=int)
    s.add_parser("list")
    q = s.add_parser("due"); q.add_argument("--today"); q.add_argument("--json", action="store_true")
    return p

def main(argv=None):
    a = parser().parse_args(argv)
    try:
        conn = connect(a.db)
        try:
            if a.command == "add-bike":
                print(f"Added bike #{add_bike(conn,a.name,a.odometer)}: {a.name}")
            elif a.command == "set-odometer":
                update_odometer(conn,a.bike_id,a.kilometres); print("Odometer updated.")
            elif a.command == "record":
                n = record_service(conn,a.bike_id,a.service,a.km,a.date,a.every_km,a.every_days)
                print(f"Recorded service #{n}.")
            elif a.command == "list":
                for b in list_bikes(conn): print(f"#{b['id']}  {b['name']}  {b['odometer_km']:g} km")
            elif a.command == "due":
                today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
                items = due_services(conn,today)
                if a.json: print(json.dumps(items,indent=2))
                elif not items: print("No services are due.")
                else:
                    for x in items: print(f"{x['bike']} — {x['service']} (due: {', '.join(x['reasons'])})")
        finally: conn.close()
        return 0
    except (ValueError, sqlite3.Error) as exc:
        print(f"error: {exc}", file=sys.stderr); return 2

if __name__ == "__main__": raise SystemExit(main())
