"""Fictional demo data. Users: demo_ali, demo_sara. Password: Demo@1234"""
import os
from datetime import date
from app import auth, db, services as sv

os.environ.setdefault("JWT_SECRET", "local-seed-only-secret-0123456789abcdef")
con = db.connect()
for user in ["demo_ali", "demo_sara"]:
    try:
        auth.register(con, user, "Demo@1234")
    except ValueError:
        continue
    t = auth.login(con, user, "Demo@1234")
    hall, lab = sv.add_venue(con, t, "Main Hall", 200), sv.add_venue(con, t, "Computer Lab", 40)
    proj, mic = sv.add_resource(con, t, "Projector", 3), sv.add_resource(con, t, "Microphone", 5)
    today = date.today()
    for title, v, s, e, n in [("AI Seminar", hall, "09:00", "11:00", 150), ("Python Workshop", lab, "10:00", "13:00", 35), ("Tech Conference", hall, "13:00", "17:00", 180)]:
        event = sv.save_event(con, t, v, title, today, s, e, n)
        sv.allocate(con, t, event, proj, 1)
        sv.allocate(con, t, event, mic, 1)
print("Demo data ready")
