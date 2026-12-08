import jwt, pytest
from app import auth, db, services as sv
DAY = "2026-12-10"

@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("JWT_SECRET", "test-only-secret-0123456789abcdef0123")
    con = db.connect(tmp_path / "test.db")
    def user(name):
        auth.register(con, name, "Password1!")
        return auth.login(con, name, "Password1!")
    a, b = user("alice"), user("bobby")
    return con, a, b, sv.add_venue(con, a, "Hall", 100), sv.add_resource(con, a, "Projector", 2)

def book(env, start="10:00", end="12:00", people=50):
    return sv.save_event(env[0], env[1], env[3], "Talk", DAY, start, end, people)

def test_password_and_tokens(env):
    assert b"Password1!" not in env[0].execute("SELECT password_hash FROM users").fetchone()[0]
    forged = jwt.encode({"sub": "1", "iat": 1, "exp": 9999999999}, "x" * 40, "HS256")
    expired = auth.login(env[0], "alice", "Password1!", minutes=-1)
    for bad in [None, "abc", forged, expired]:
        with pytest.raises(PermissionError):
            auth.user_id(bad)

@pytest.mark.parametrize("start,end,people", [("10:00", "10:00", 5), ("12:00", "10:00", 5), ("10:00", "12:00", 101)])
def test_invalid_event(env, start, end, people):
    with pytest.raises(ValueError):
        book(env, start, end, people)

def test_capacity_adjacent_and_overlap(env):
    book(env, people=100)
    book(env, "12:00", "13:00")
    with pytest.raises(ValueError):
        book(env, "11:00", "12:30")
    assert env[0].execute("SELECT COUNT(*) FROM events").fetchone()[0] == 2

def test_resource_limit(env):
    con, a, _, _, proj = env
    first = book(env)
    other = sv.add_venue(con, a, "Lab", 30)
    second = sv.save_event(con, a, other, "Lab class", DAY, "11:00", "13:00", 10)
    sv.allocate(con, a, first, proj, 2)
    with pytest.raises(ValueError):
        sv.allocate(con, a, second, proj, 1)
    assert con.execute("SELECT COUNT(*) FROM allocations").fetchone()[0] == 1

def test_recommendation(env):
    con, a = env[0], env[1]
    book(env, "08:00", "10:00")
    assert sv.recommend(con, a, DAY, 120, 50)[0]["start"] == "10:00"
    assert sv.recommend(con, a, DAY, 120, 500) == []

def test_status_transitions(env):
    con, a = env[0], env[1]
    e = book(env)
    with pytest.raises(ValueError):
        sv.set_status(con, a, e, "completed")
    sv.set_status(con, a, e, "ongoing")
    sv.set_status(con, a, e, "completed")

def test_user_isolation(env):
    con, a, b, hall, proj = env
    e = book(env)
    assert sv.listing(con, b, "events") == []
    for call in [lambda: sv.set_status(con, b, e, "cancelled"), lambda: sv.allocate(con, b, e, proj, 1),
                 lambda: sv.participants(con, b, e), lambda: sv.save_event(con, b, hall, "X", DAY, "14:00", "15:00", 5)]:
        with pytest.raises(PermissionError):
            call()
