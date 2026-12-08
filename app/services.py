"""Business rules. Every function validates the JWT and checks ownership."""
from datetime import date, time
from app.auth import user_id

TRANSITIONS = {"planned": ["ongoing", "cancelled"], "ongoing": ["completed", "cancelled"], "completed": [], "cancelled": []}

def rows(con, sql, *args):
    return [dict(r) for r in con.execute(sql, args)]

def own(con, uid, table, row_id):
    found = rows(con, f"SELECT * FROM {table} WHERE id=? AND user_id=?", row_id, uid)
    if not found:
        raise PermissionError("Record not found")
    return found[0]

def listing(con, token, table):
    if table not in ("venues", "resources", "events"):
        raise ValueError("Invalid table")
    return rows(con, f"SELECT * FROM {table} WHERE user_id=? ORDER BY id", user_id(token))

def interval(day, start, end):
    day = date.fromisoformat(str(day)).isoformat()
    start, end = (time.fromisoformat(str(t)).strftime("%H:%M") for t in (start, end))
    if end <= start:
        raise ValueError("End time must be after start time")
    return day, start, end

def overlaps(start_a, end_a, start_b, end_b):
    return start_a < end_b and start_b < end_a

def add_venue(con, token, name, capacity, opens="08:00", closes="20:00"):
    uid = user_id(token)
    _, opens, closes = interval(date.today(), opens, closes)
    if not name.strip() or int(capacity) <= 0:
        raise ValueError("Name and positive capacity are required")
    if rows(con, "SELECT 1 FROM venues WHERE user_id=? AND name=?", uid, name.strip()):
        raise ValueError("Venue already exists")
    with con:
        return con.execute("INSERT INTO venues(user_id,name,capacity,open,close) VALUES(?,?,?,?,?)",
                           (uid, name.strip(), int(capacity), opens, closes)).lastrowid

def add_resource(con, token, name, quantity):
    uid = user_id(token)
    if not name.strip() or int(quantity) <= 0:
        raise ValueError("Name and positive quantity are required")
    if rows(con, "SELECT 1 FROM resources WHERE user_id=? AND name=?", uid, name.strip()):
        raise ValueError("Resource already exists")
    with con:
        return con.execute("INSERT INTO resources(user_id,name,quantity) VALUES(?,?,?)", (uid, name.strip(), int(quantity))).lastrowid

def clashes(con, venue_id, day, start, end, skip=0):
    booked = rows(con, "SELECT * FROM events WHERE venue_id=? AND date=? AND status!='cancelled' AND id!=?", venue_id, day, skip)
    return [e for e in booked if overlaps(start, end, e["start"], e["end"])]

def free_quantity(con, resource, day, start, end, skip=0):
    """Total quantity minus the peak usage inside the requested interval."""
    used = rows(con, """SELECT e.start,e.end,a.quantity FROM allocations a JOIN events e ON e.id=a.event_id
        WHERE a.resource_id=? AND e.date=? AND e.status!='cancelled' AND e.id!=?""", resource["id"], day, skip)
    used = [u for u in used if overlaps(start, end, u["start"], u["end"])]
    points = [start] + [u["start"] for u in used if u["start"] > start]
    peak = max(sum(u["quantity"] for u in used if u["start"] <= p < u["end"]) for p in points)
    return resource["quantity"] - peak

def reject(con, uid, message):
    with con:
        con.execute("INSERT INTO conflicts(user_id,message) VALUES(?,?)", (uid, message))
    raise ValueError(message)

def save_event(con, token, venue_id, title, day, start, end, attendance, description="", event_id=None):
    uid = user_id(token)
    venue = own(con, uid, "venues", venue_id)
    day, start, end = interval(day, start, end)
    skip = event_id or 0
    if event_id and own(con, uid, "events", event_id)["status"] != "planned":
        raise ValueError("Only planned events can be edited")
    if not title.strip() or int(attendance) <= 0:
        raise ValueError("Title and positive attendance are required")
    if int(attendance) > venue["capacity"]:
        raise ValueError(f"{venue['name']} holds only {venue['capacity']} people")
    if start < venue["open"] or end > venue["close"]:
        raise ValueError(f"Venue is open {venue['open']} to {venue['close']}")
    found = clashes(con, venue_id, day, start, end, skip)
    if found:
        c = found[0]
        reject(con, uid, f"{venue['name']} is booked by '{c['title']}' from {c['start']} to {c['end']} on {day}")
    for a in rows(con, "SELECT * FROM allocations WHERE event_id=?", skip):
        r = own(con, uid, "resources", a["resource_id"])
        if a["quantity"] > free_quantity(con, r, day, start, end, skip):
            reject(con, uid, f"Not enough {r['name']} at the new time")
    values = (venue_id, title.strip(), description, day, start, end, int(attendance))
    with con:
        if event_id:
            con.execute("UPDATE events SET venue_id=?,title=?,description=?,date=?,start=?,end=?,attendance=? WHERE id=? AND user_id=?", values + (event_id, uid))
            return event_id
        return con.execute("INSERT INTO events(venue_id,title,description,date,start,end,attendance,user_id) VALUES(?,?,?,?,?,?,?,?)", values + (uid,)).lastrowid

def allocate(con, token, event_id, resource_id, quantity):
    uid = user_id(token)
    e, r = own(con, uid, "events", event_id), own(con, uid, "resources", resource_id)
    if e["status"] in ("completed", "cancelled") or int(quantity) <= 0:
        raise ValueError("Needs an active event and a positive quantity")
    free = free_quantity(con, r, e["date"], e["start"], e["end"], event_id)
    if int(quantity) > free:
        reject(con, uid, f"Only {free} {r['name']} free for '{e['title']}'")
    with con:
        con.execute("INSERT OR REPLACE INTO allocations VALUES(?,?,?)", (event_id, resource_id, int(quantity)))

def set_status(con, token, event_id, status):
    current = own(con, user_id(token), "events", event_id)["status"]
    if status not in TRANSITIONS[current]:
        raise ValueError(f"Cannot change {current} to {status}")
    with con:
        con.execute("UPDATE events SET status=? WHERE id=?", (status, event_id))

def recommend(con, token, day, minutes, attendance, resource_id=None, quantity=0):
    """Hourly slots. Best = fewest spare seats, then earliest start. Returns top 3."""
    uid = user_id(token)
    resource = own(con, uid, "resources", resource_id) if resource_id else None
    if minutes <= 0 or attendance <= 0:
        raise ValueError("Duration and attendance must be positive")
    clock = lambda m: f"{m // 60:02d}:{m % 60:02d}"
    mins = lambda t: int(t[:2]) * 60 + int(t[3:])
    options = []
    for v in listing(con, token, "venues"):
        if v["capacity"] < attendance:
            continue
        for m in range(mins(v["open"]), mins(v["close"]) - minutes + 1, 60):
            start, end = clock(m), clock(m + minutes)
            if clashes(con, v["id"], str(day), start, end):
                continue
            if resource and free_quantity(con, resource, str(day), start, end) < quantity:
                continue
            options.append({"venue": v["name"], "start": start, "end": end, "spare_seats": v["capacity"] - attendance})
    return sorted(options, key=lambda o: (o["spare_seats"], o["start"]))[:3]

def register_participant(con, token, event_id, name, email):
    e = own(con, user_id(token), "events", event_id)
    email = email.strip().lower()
    if e["status"] in ("completed", "cancelled") or not name.strip() or "@" not in email:
        raise ValueError("Needs an active event, a name and a valid email")
    people = participants(con, token, event_id)
    if any(p["email"] == email for p in people):
        raise ValueError("Already registered")
    if len(people) >= own(con, user_id(token), "venues", e["venue_id"])["capacity"]:
        raise ValueError("Venue is full")
    with con:
        con.execute("INSERT INTO participants(event_id,name,email) VALUES(?,?,?)", (event_id, name.strip(), email))

def participants(con, token, event_id):
    own(con, user_id(token), "events", event_id)
    return rows(con, "SELECT name,email FROM participants WHERE event_id=?", event_id)

def analytics(con, token):
    uid = user_id(token)
    return {
        "status": rows(con, "SELECT status,COUNT(*) events FROM events WHERE user_id=? GROUP BY status", uid),
        "venues": rows(con, """SELECT v.name venue, ROUND(COALESCE(SUM((strftime('%s',e.end)-strftime('%s',e.start))/3600.0),0),1) hours
            FROM venues v LEFT JOIN events e ON e.venue_id=v.id AND e.status!='cancelled' WHERE v.user_id=? GROUP BY v.id""", uid),
        "resources": rows(con, """SELECT r.name resource, COALESCE(SUM(a.quantity),0) used FROM resources r
            LEFT JOIN allocations a ON a.resource_id=r.id AND a.event_id IN (SELECT id FROM events WHERE status!='cancelled')
            WHERE r.user_id=? GROUP BY r.id""", uid),
        "conflicts": rows(con, "SELECT message FROM conflicts WHERE user_id=? ORDER BY id DESC LIMIT 10", uid)}
