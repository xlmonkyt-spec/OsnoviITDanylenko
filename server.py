import hashlib, hmac, json, os, sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(BASE, "public")
DB = os.path.join(BASE, "app.db")

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with db() as c, open(os.path.join(BASE, "schema.sql"), encoding="utf-8") as f:
        c.executescript(f.read())   # CREATE TABLE

def hash_pw(pw, salt=None):
    salt = salt or os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 100_000).hex()
    return f"{salt}${h}"

def check_pw(pw, stored):
    salt, _ = stored.split("$")
    return hmac.compare_digest(hash_pw(pw, salt), stored)

TYPES = {".html": "text/html", ".css": "text/css", ".js": "text/javascript",
         ".jpg": "image/jpeg", ".png": "image/png", ".svg": "image/svg+xml"}

class H(BaseHTTPRequestHandler):
    def send_json(self, code, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/users":                       # SELECT
            with db() as c:
                rows = c.execute("SELECT id, full_name, email, created_at, last_login FROM users").fetchall()
            return self.send_json(200, [dict(r) for r in rows])
        if path == "/": path = "/index.html"
        f = os.path.normpath(os.path.join(PUBLIC, path.lstrip("/")))
        if not f.startswith(PUBLIC) or not os.path.isfile(f):
            self.send_response(404); self.end_headers(); return
        with open(f, "rb") as fh: data = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", TYPES.get(os.path.splitext(f)[1], "application/octet-stream"))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        try: d = json.loads(self.rfile.read(n) or b"{}")
        except ValueError: return self.send_json(400, {"error": "Невірний JSON"})
        path = urlparse(self.path).path

        if path == "/api/register":
            name, email, pw = d.get("full_name", "").strip(), d.get("email", "").strip().lower(), d.get("password", "")
            if not name or "@" not in email or len(pw) < 8:
                return self.send_json(400, {"error": "Перевірте дані (пароль мінімум 8 символів)"})
            try:
                with db() as c:                        # INSERT
                    c.execute("INSERT INTO users (full_name, email, password_hash) VALUES (?,?,?)",
                              (name, email, hash_pw(pw)))
            except sqlite3.IntegrityError:
                return self.send_json(409, {"error": "Такий email вже зареєстрований"})
            return self.send_json(201, {"message": "Акаунт створено, запис додано в таблицю users"})

        if path == "/api/login":
            email, pw = d.get("email", "").strip().lower(), d.get("password", "")
            with db() as c:
                u = c.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()   # SELECT
                if not u or not check_pw(pw, u["password_hash"]):
                    return self.send_json(401, {"error": "Невірний логін або пароль"})
                c.execute("UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?", (u["id"],))  # UPDATE
            return self.send_json(200, {"message": f"Вітаю, {u['full_name']}!"})

        self.send_json(404, {"error": "Not found"})

    def do_DELETE(self):                               # DELETE /api/users/<id>
        parts = urlparse(self.path).path.strip("/").split("/")
        if len(parts) == 3 and parts[:2] == ["api", "users"] and parts[2].isdigit():
            with db() as c:
                c.execute("DELETE FROM users WHERE id = ?", (int(parts[2]),))
            return self.send_json(200, {"message": "Видалено"})
        self.send_json(404, {"error": "Not found"})

if __name__ == "__main__":
    init_db()
    print("Відкрий http://localhost:8000")
    HTTPServer(("", 8000), H).serve_forever()
