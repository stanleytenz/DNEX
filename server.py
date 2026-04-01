from http.server import SimpleHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
import os
import sqlite3
import hashlib
import secrets

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "dnex.db")


def get_conn():
  conn = sqlite3.connect(DB_PATH)
  # Use in-memory journaling to avoid disk I/O issues in restricted environments.
  conn.execute("PRAGMA journal_mode=MEMORY;")
  conn.execute("PRAGMA synchronous=OFF;")
  return conn


def init_db():
  conn = get_conn()
  cur = conn.cursor()
  cur.execute(
    """
    CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      email TEXT NOT NULL UNIQUE,
      password_hash TEXT NOT NULL,
      salt TEXT NOT NULL,
      created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """
  )
  cur.execute(
    """
    CREATE TABLE IF NOT EXISTS sessions (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      session_id TEXT NOT NULL UNIQUE,
      user_id INTEGER NOT NULL,
      created_at TEXT DEFAULT CURRENT_TIMESTAMP,
      FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """
  )
  conn.commit()
  conn.close()


def hash_password(password, salt=None):
  if salt is None:
    salt = secrets.token_bytes(16)
  pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
  return salt.hex(), pwd_hash.hex()


def verify_password(password, salt_hex, hash_hex):
  salt = bytes.fromhex(salt_hex)
  pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
  return pwd_hash.hex() == hash_hex


class DNEXHandler(SimpleHTTPRequestHandler):
  def do_GET(self):
    path = self.path.split("?", 1)[0]
    if path == "/":
      path = "/index.html"
    if path == "/logout":
      self._clear_session()
      return self._redirect("/index.html", clear_cookie=True)

    if path.endswith(".html"):
      file_path = os.path.join(BASE_DIR, path.lstrip("/"))
      if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as file:
          html = file.read()
        first_name = self._get_first_name_from_session()
        if first_name:
          html = self._inject_greeting(html, first_name)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))
        return

    super().do_GET()

  def do_POST(self):
    length = int(self.headers.get("Content-Length", 0))
    data = self.rfile.read(length).decode("utf-8")
    params = parse_qs(data)

    if self.path == "/register":
      name = (params.get("name") or [""])[0].strip()
      email = (params.get("email") or [""])[0].strip().lower()
      password = (params.get("password") or [""])[0]
      confirm = (params.get("confirm_password") or [""])[0]

      if not name or not email or not password:
        return self._respond_message("Missing required fields.", "/register.html")
      if password != confirm:
        return self._respond_message("Passwords do not match.", "/register.html")

      salt_hex, hash_hex = hash_password(password)
      try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
          "INSERT INTO users (name, email, password_hash, salt) VALUES (?, ?, ?, ?)",
          (name, email, hash_hex, salt_hex),
        )
        conn.commit()
        conn.close()
      except sqlite3.IntegrityError:
        return self._respond_message("Email is already registered.", "/register.html")

      return self._redirect("/login.html")

    if self.path == "/login":
      email = (params.get("email") or [""])[0].strip().lower()
      password = (params.get("password") or [""])[0]
      if not email or not password:
        return self._respond_message("Please enter email and password.", "/login.html")

      conn = get_conn()
      cur = conn.cursor()
      cur.execute("SELECT id, name, password_hash, salt FROM users WHERE email = ?", (email,))
      row = cur.fetchone()
      if not row:
        conn.close()
        return self._respond_message("Account not found.", "/login.html")

      user_id, name, password_hash, salt = row
      if not verify_password(password, salt, password_hash):
        conn.close()
        return self._respond_message("Incorrect password.", "/login.html")

      session_id = secrets.token_urlsafe(32)
      cur.execute(
        "INSERT INTO sessions (session_id, user_id) VALUES (?, ?)",
        (session_id, user_id),
      )
      conn.commit()
      conn.close()
      return self._redirect("/index.html", session_id=session_id)

    self.send_error(404, "Not Found")

  def _redirect(self, location, session_id=None, clear_cookie=False):
    self.send_response(303)
    self.send_header("Location", location)
    if session_id:
      self.send_header(
        "Set-Cookie",
        f"session_id={session_id}; Path=/; HttpOnly; SameSite=Lax",
      )
    if clear_cookie:
      self.send_header(
        "Set-Cookie",
        "session_id=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT; HttpOnly; SameSite=Lax",
      )
    self.end_headers()

  def _respond_message(self, message, back_link):
    html = f"""
      <html><head><title>DNEX</title></head>
      <body style='font-family: Arial, sans-serif; padding: 30px;'>
        <h2>{message}</h2>
        <p><a href='{back_link}'>Go back</a></p>
      </body></html>
    """
    self.send_response(200)
    self.send_header("Content-Type", "text/html; charset=utf-8")
    self.end_headers()
    self.wfile.write(html.encode("utf-8"))

  def _get_first_name_from_session(self):
    cookie = self.headers.get("Cookie", "")
    session_id = None
    for part in cookie.split(";"):
      if "=" in part:
        key, value = part.strip().split("=", 1)
        if key == "session_id":
          session_id = value
          break
    if not session_id:
      return None

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
      """
      SELECT users.name
      FROM sessions
      JOIN users ON users.id = sessions.user_id
      WHERE sessions.session_id = ?
      """,
      (session_id,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
      return None
    name = row[0].strip()
    return name.split(" ")[0] if name else None

  def _inject_greeting(self, html, first_name):
    start = html.find('<div class="auth-actions">')
    if start == -1:
      return html
    end = html.find("</div>", start)
    if end == -1:
      return html
    greeting = (
      f'<div class="auth-actions">'
      f'<div class="greeting">Hi, {first_name}</div>'
      f'<a class="logout" href="/logout">Log out</a>'
      f"</div>"
    )
    return html[:start] + greeting + html[end + 6 :]

  def _clear_session(self):
    cookie = self.headers.get("Cookie", "")
    session_id = None
    for part in cookie.split(";"):
      if "=" in part:
        key, value = part.strip().split("=", 1)
        if key == "session_id":
          session_id = value
          break
    if not session_id:
      return
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()


if __name__ == "__main__":
  os.chdir(BASE_DIR)
  init_db()
  server = HTTPServer(("0.0.0.0", 8000), DNEXHandler)
  print("DNEX server running at http://localhost:8000")
  server.serve_forever()
