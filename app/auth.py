"""Authentication: bcrypt hashing and JWT (claims: sub, iat, exp)."""
import os, sqlite3, time
import bcrypt, jwt

def _secret():
    s = os.getenv("JWT_SECRET")
    if not s:
        raise RuntimeError("JWT_SECRET is not set")
    return s

def register(con, username, password):
    username = username.strip().lower()
    if len(username) < 3 or not 8 <= len(password.encode()) <= 72:
        raise ValueError("Username needs 3+ characters, password 8 to 72")
    try:
        with con:
            cur = con.execute("INSERT INTO users(username,password_hash) VALUES(?,?)",
                              (username, bcrypt.hashpw(password.encode(), bcrypt.gensalt())))
    except sqlite3.IntegrityError:
        raise ValueError("Username already exists")
    return cur.lastrowid

def login(con, username, password, minutes=60):
    row = con.execute("SELECT * FROM users WHERE username=?", (username.strip().lower(),)).fetchone()
    pw = password.encode()
    if not row or len(pw) > 72 or not bcrypt.checkpw(pw, row["password_hash"]):
        raise PermissionError("Invalid username or password")
    now = int(time.time())
    return jwt.encode({"sub": str(row["id"]), "iat": now, "exp": now + minutes * 60}, _secret(), "HS256")

def user_id(token):
    try:
        claims = jwt.decode(token, _secret(), algorithms=["HS256"], options={"require": ["sub", "iat", "exp"]})
    except jwt.PyJWTError:
        raise PermissionError("Please log in again")
    return int(claims["sub"])
