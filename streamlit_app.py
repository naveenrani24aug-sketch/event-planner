"""Presentation layer."""
from datetime import date, time
from html import escape
import pandas as pd
import streamlit as st
from app import auth, db, services as sv

st.set_page_config(page_title="Event Planner", page_icon="📅", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
.stApp,.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,.stApp input,.stApp button{font-family:'Poppins',sans-serif}
.hero{background:linear-gradient(120deg,#1e1b4b,#5b21b6 60%,#9d174d);padding:30px 34px;border-radius:22px;margin-bottom:22px;box-shadow:0 12px 30px rgba(91,33,182,.28)}
.hero h1{color:#fff !important;margin:0;padding:0}.hero p{color:#fff;margin:8px 0 0}
[data-testid="stSidebar"]{background:#1e1b4b}
[data-testid="stSidebar"] h2,[data-testid="stSidebar"] p,[data-testid="stSidebar"] label{color:#fff !important}
[data-testid="stSidebar"] .stButton button p{color:#1e1b4b !important}
[data-testid="stSidebar"] .stButton button{background:#fff}
section.main .stButton button,[data-testid="stMain"] .stButton button{background:#5b21b6;border:0;border-radius:999px;padding:8px 24px}
[data-testid="stMain"] .stButton button p{color:#fff !important;font-weight:600}
[data-testid="stMetric"]{background:#f5f3ff;border:1px solid #ddd6fe;border-top:6px solid #7c3aed;border-radius:18px;padding:18px}
[data-testid="stMetric"] *{color:#1e1b4b !important}
.stApp{background:linear-gradient(160deg,#f5f3ff,#fdf2f8 55%,#eef2ff);color:#1e1b4b}
[data-testid="stMain"] h2,[data-testid="stMain"] h3,[data-testid="stMain"] label p{color:#1e1b4b !important}
[data-testid="stMain"] [data-baseweb="input"],[data-testid="stMain"] [data-baseweb="select"]>div{background:#fff;border:1.5px solid #c4b5fd;border-radius:12px}
[data-testid="stMain"] input{background:#fff;color:#1e1b4b}
[data-testid="stDataFrame"]{border:2px solid #c4b5fd;border-radius:14px;overflow:hidden}
.brand{display:flex;align-items:center;gap:14px;margin-bottom:6px}
.promo{background:linear-gradient(145deg,#1e1b4b,#5b21b6 60%,#9d174d);border-radius:26px;padding:42px;color:#fff;min-height:430px}
.promo h1{color:#fff !important;font-size:2.4rem}.promo p{color:#fff;font-size:1.1rem}
.feat{background:rgba(0,0,0,.22);border-radius:14px;padding:13px 16px;margin-top:12px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:24px}
.kpi{border-radius:22px;padding:22px;color:#fff;box-shadow:0 14px 28px rgba(30,27,75,.22)}
.kpi i{font-style:normal;font-size:2rem}.kpi b{display:block;font-size:2.4rem;line-height:1.3}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px;margin-bottom:24px}
.ev{background:#fff;color:#1e1b4b;border-radius:20px;padding:20px;border-top:7px solid #7c3aed;box-shadow:0 10px 24px rgba(30,27,75,.12);transition:transform .2s}
.ev:hover{transform:translateY(-5px)}.ev h4{color:#1e1b4b;margin:10px 0 4px;padding:0}
.tag{display:inline-block;border-radius:99px;padding:3px 13px;font-size:.8rem;font-weight:600}
.planned{background:#ede9fe;color:#4c1d95}.ongoing{background:#fef3c7;color:#78350f}.completed{background:#dcfce7;color:#14532d}.cancelled{background:#fee2e2;color:#7f1d1d}
.bar{background:#ede9fe;border-radius:9px;height:9px;margin-top:12px}.bar div{background:linear-gradient(90deg,#7c3aed,#db2777);height:9px;border-radius:9px}
[data-testid="stSidebar"] [role="radiogroup"] label{background:rgba(255,255,255,.09);border-radius:12px;padding:11px 14px;width:100%;margin-bottom:6px}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:linear-gradient(90deg,#7c3aed,#be185d)}
@media(max-width:800px){.kpis{grid-template-columns:1fr 1fr}}
.stApp [class*="st-key-card"]{background:#fff;border-radius:22px;padding:24px;border-top:7px solid #7c3aed;box-shadow:0 12px 28px rgba(30,27,75,.12)}
</style>""", unsafe_allow_html=True)
LOGO = """<svg width="62" height="62" viewBox="0 0 64 64"><rect x="4" y="10" width="56" height="50" rx="12" fill="#fff"/>
<rect x="4" y="10" width="56" height="16" rx="8" fill="#f59e0b"/><rect x="16" y="3" width="6" height="14" rx="3" fill="#c4b5fd"/>
<rect x="42" y="3" width="6" height="14" rx="3" fill="#c4b5fd"/><path d="M20 42l8 8 17-18" stroke="#5b21b6" stroke-width="7" fill="none" stroke-linecap="round"/></svg>"""
LOGO = LOGO.replace("\n", "")
if "con" not in st.session_state:
    st.session_state.con = db.connect()
con = st.session_state.con
TAGLINES = {"Dashboard": "Your schedule at a glance", "Events": "Plan, book and track events",
            "Venues and resources": "Everything you can book", "Smart suggestions": "Find the best free slot",
            "Participants": "See who is attending"}
hero = lambda t: st.markdown(f'<div class="hero"><h1>{t}</h1><p>{TAGLINES.get(t, "Book venues without clashes")}</p></div>', unsafe_allow_html=True)

def attempt(fn, *args):
    try:
        fn(*args)
    except (ValueError, PermissionError) as e:
        st.error(str(e))
    else:
        st.success("Saved")

if "token" not in st.session_state:
    left, right = st.columns([1.2, 1], gap="large")
    left.markdown(f'''<div class="promo"><div class="brand">{LOGO}<h1>EventFlow</h1></div>
<p>Plan events without double bookings.</p>
<div class="feat">🛡️ Clash detection with a clear reason</div>
<div class="feat">💡 Smart venue and time suggestions</div>
<div class="feat">📊 Venue timeline and usage reports</div></div>''', unsafe_allow_html=True)
    with right:
        st.subheader("👋 Welcome")
        u, p = st.text_input("👤 Username"), st.text_input("🔒 Password", type="password")
        c1, c2 = st.columns(2)
        a, b = c1.button("Log in", width="stretch"), c2.button("Create account", width="stretch")
    if a or b:
        try:
            if b:
                auth.register(con, u, p)
            st.session_state.token = auth.login(con, u, p)
            st.rerun()
        except (ValueError, PermissionError) as e:
            st.error(str(e))
    st.stop()

def card(key, title):
    box = st.container(key="card_" + key)
    box.subheader(title)
    return box

def gallery(items):
    """items: (heading, detail) pairs shown as cards."""
    html_cards = "".join(f'<div class="ev"><h4>{escape(h)}</h4>{escape(d)}</div>' for h, d in items)
    st.markdown(f'<div class="grid">{html_cards}</div>', unsafe_allow_html=True)

token = st.session_state.token
try:
    auth.user_id(token)
except PermissionError:
    del st.session_state.token
    st.rerun()
st.sidebar.markdown(f'<div class="brand">{LOGO}</div>', unsafe_allow_html=True)
st.sidebar.markdown("## EventFlow")
page = st.sidebar.radio("Menu", ["Dashboard", "Events", "Venues and resources", "Smart suggestions", "Participants"])
if st.sidebar.button("Log out"):
    del st.session_state.token
    st.rerun()
hero(page)
venues = {v["name"]: v["id"] for v in sv.listing(con, token, "venues")}
res = {r["name"]: r["id"] for r in sv.listing(con, token, "resources")}
events = sv.listing(con, token, "events")
label = lambda e: "New event" if e is None else f"#{e['id']} {e['title']} ({e['date']})"

if page == "Dashboard":
    data = sv.analytics(con, token)
    cards = [("🎤", "Events", len(events), "#5b21b6,#7c3aed"), ("🏛️", "Venues", len(venues), "#9d174d,#be185d"),
             ("🎛️", "Resource types", len(res), "#075985,#0369a1"), ("🛡️", "Recent clashes blocked", len(data["conflicts"]), "#9a3412,#c2410c")]
    st.markdown('<div class="kpis">' + "".join(f'<div class="kpi" style="background:linear-gradient(135deg,{c})"><i>{i}</i><b>{v}</b>{n}</div>'
                for i, n, v, c in cards) + "</div>", unsafe_allow_html=True)
    active = sorted((e for e in events if e["status"] in ("planned", "ongoing")), key=lambda e: (e["date"], e["start"]))[:6]
    if active:
        st.subheader("✨ Active events")
        info = {v["id"]: v for v in sv.listing(con, token, "venues")}
        html_cards = ""
        for e in active:
            v = info[e["venue_id"]]
            fill = round(e["attendance"] * 100 / v["capacity"])
            html_cards += (f'<div class="ev"><span class="tag {e["status"]}">{e["status"].title()}</span><h4>{escape(e["title"])}</h4>'
                           f'📍 {escape(v["name"])}<br>🗓️ {e["date"]}<br>⏰ {e["start"]} to {e["end"]}'
                           f'<div class="bar"><div style="width:{min(fill, 100)}%"></div></div>{e["attendance"]} of {v["capacity"]} seats</div>')
        st.markdown(f'<div class="grid">{html_cards}</div>', unsafe_allow_html=True)
    if events:
        names = {v: k for k, v in venues.items()}
        st.subheader("Venue timeline")
        day = st.selectbox("Date", sorted({e["date"] for e in events}))
        st.vega_lite_chart(pd.DataFrame([{"venue": names[e["venue_id"]], "event": e["title"], "start": f"{day}T{e['start']}", "end": f"{day}T{e['end']}"}
            for e in events if e["date"] == day and e["status"] != "cancelled"], columns=["venue", "event", "start", "end"]),
            {"mark": {"type": "bar", "cornerRadius": 8}, "encoding": {"y": {"field": "venue", "type": "nominal"},
             "x": {"field": "start", "type": "temporal"}, "x2": {"field": "end"}, "color": {"field": "event", "type": "nominal"}}})
    for key, title in [("status", "Events by status"), ("venues", "Venue hours booked"), ("resources", "Resource usage"), ("conflicts", "Blocked conflicts")]:
        st.subheader(title)
        st.dataframe(pd.DataFrame(data[key]), hide_index=True)

elif page == "Events":
    if not venues:
        st.info("Add a venue first.")
        st.stop()
    e = st.selectbox("Create or edit", [None] + events, format_func=label)
    k = str(e["id"] if e else 0)
    main, side = st.columns([2, 1], gap="large")
    with main, card("event", "📝 Event details"):
        title = st.text_input("Title", e["title"] if e else "", key="t" + k)
        desc = st.text_input("Description", e["description"] if e else "", key="x" + k)
        c1, c2 = st.columns(2)
        ids = list(venues.values())
        venue = c1.selectbox("📍 Venue", list(venues), index=ids.index(e["venue_id"]) if e else 0, key="v" + k)
        day = c2.date_input("🗓️ Date", date.fromisoformat(e["date"]) if e else date.today(), key="d" + k)
        start = c1.time_input("⏰ Start", time.fromisoformat(e["start"]) if e else time(10), key="s" + k)
        end = c2.time_input("🏁 End", time.fromisoformat(e["end"]) if e else time(12), key="e" + k)
        people = st.number_input("👥 Expected attendance", 1, value=e["attendance"] if e else 20, key="n" + k)
        if st.button("💾 Save event"):
            attempt(sv.save_event, con, token, venues[venue], title, day, start, end, people, desc, e and e["id"])
    with side, card("manage", "⚙️ Manage"):
        if e:
            current = next(x for x in sv.listing(con, token, "events") if x["id"] == e["id"])["status"]
            st.markdown(f'<span class="tag {current}">{current.title()}</span>', unsafe_allow_html=True)
            for status in sv.TRANSITIONS[current]:
                if st.button(f"Mark {status}"):
                    attempt(sv.set_status, con, token, e["id"], status)
            if res:
                r = st.selectbox("🎛️ Resource", list(res))
                q = st.number_input("Quantity", 1)
                if st.button("Allocate"):
                    attempt(sv.allocate, con, token, e["id"], res[r], q)
        else:
            st.info("Select a saved event above to change its status or add resources.")
    st.subheader("📚 All events")
    names = {v: n for n, v in venues.items()}
    gallery([(x["title"], f"{names[x['venue_id']]} | {x['date']} | {x['start']} to {x['end']} | {x['status'].title()}")
             for x in sv.listing(con, token, "events")])

elif page == "Venues and resources":
    left, right = st.columns(2, gap="large")
    with left, card("venue", "🏛️ New venue"):
        name, cap = st.text_input("Venue name"), st.number_input("Capacity", 1, value=50)
        opens, closes = st.time_input("Opens", time(8)), st.time_input("Closes", time(20))
        if st.button("➕ Add venue"):
            attempt(sv.add_venue, con, token, name, cap, opens, closes)
    with right, card("resource", "🎛️ New resource"):
        rname, qty = st.text_input("Resource name"), st.number_input("Available quantity", 1)
        if st.button("➕ Add resource"):
            attempt(sv.add_resource, con, token, rname, qty)
    st.subheader("Your venues")
    gallery([("🏛️ " + v["name"], f"{v['capacity']} seats | open {v['open']} to {v['close']}") for v in sv.listing(con, token, "venues")])
    st.subheader("Your resources")
    gallery([("🎛️ " + r["name"], f"{r['quantity']} available") for r in sv.listing(con, token, "resources")])

elif page == "Smart suggestions":
    with card("suggest", "💡 What do you need?"):
        c1, c2 = st.columns(2)
        day = c1.date_input("Date")
        mins = c2.number_input("Duration (minutes)", 30, value=120, step=30)
        people = c1.number_input("Attendance", 1, value=30)
        r = c2.selectbox("Required resource", ["None"] + list(res))
        q = st.number_input("Quantity needed", 1)
    if st.button("Find best slots"):
        found = sv.recommend(con, token, day, mins, people, res.get(r), q)
        if not found:
            st.error("This event cannot be scheduled on that date with these requirements.")
        for i, o in enumerate(found, 1):
            st.success(f"Option {i}: {o['venue']}, {o['start']} to {o['end']} ({o['spare_seats']} spare seats)")

else:
    if events:
        with card("people", "🙋 Register a participant"):
            e = st.selectbox("Event", events, format_func=label)
            c1, c2 = st.columns(2)
            name, email = c1.text_input("Name"), c2.text_input("Email")
            if st.button("Register participant"):
                attempt(sv.register_participant, con, token, e["id"], name, email)
        people = sv.participants(con, token, e["id"])
        st.metric("Registered", len(people))
        gallery([("👤 " + x["name"], x["email"]) for x in people])
    else:
        st.info("Create an event first.")
