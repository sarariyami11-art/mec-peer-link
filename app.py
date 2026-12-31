import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "mec_peer_link.db")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

app = Flask(__name__, template_folder=TEMPLATES_DIR)
app.secret_key = "mec-peer-link-secret-key-2026"


def connect_db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def create_tables_and_seed():
    con = connect_db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        course TEXT DEFAULT '',
        phone TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS skills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        description TEXT NOT NULL,
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        skill_id INTEGER NOT NULL,
        learner_id INTEGER NOT NULL,
        session_date TEXT NOT NULL,
        message TEXT DEFAULT '',
        status TEXT DEFAULT 'Pending',
        rating INTEGER DEFAULT 0,
        review TEXT DEFAULT '',
        FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE,
        FOREIGN KEY (learner_id) REFERENCES students(id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    );
    """)

    student_cols = [r[1] for r in con.execute("PRAGMA table_info(students)").fetchall()]
    if "phone" not in student_cols:
        con.execute("ALTER TABLE students ADD COLUMN phone TEXT DEFAULT ''")

    booking_cols = [r[1] for r in con.execute("PRAGMA table_info(bookings)").fetchall()]
    if "rating" not in booking_cols:
        con.execute("ALTER TABLE bookings ADD COLUMN rating INTEGER DEFAULT 0")
    if "review" not in booking_cols:
        con.execute("ALTER TABLE bookings ADD COLUMN review TEXT DEFAULT ''")

    con.execute("UPDATE students SET phone='91234567' WHERE email='renad@mec.edu.om' AND (phone IS NULL OR phone='')")
    con.execute("UPDATE students SET phone='98765432' WHERE email='sara@mec.edu.om' AND (phone IS NULL OR phone='')")

    admin = con.execute("SELECT id FROM admins LIMIT 1").fetchone()
    if admin is None:
        con.execute(
            "INSERT INTO admins(email, password) VALUES(?, ?)",
            ("admin@mec.edu.om", generate_password_hash("admin123"))
        )

    students_count = con.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    if students_count == 0:
        con.execute(
            "INSERT INTO students(name, email, password, course, phone) VALUES(?, ?, ?, ?, ?)",
            ("Renad Al Abri", "renad@mec.edu.om", generate_password_hash("123456"), "Information Technology", "91234567")
        )
        con.execute(
            "INSERT INTO students(name, email, password, course, phone) VALUES(?, ?, ?, ?, ?)",
            ("Sara Ahmed", "sara@mec.edu.om", generate_password_hash("123456"), "Business", "98765432")
        )

        renad = con.execute("SELECT id FROM students WHERE email=?", ("renad@mec.edu.om",)).fetchone()
        sara = con.execute("SELECT id FROM students WHERE email=?", ("sara@mec.edu.om",)).fetchone()

        con.execute(
            "INSERT INTO skills(student_id, title, category, description) VALUES(?, ?, ?, ?)",
            (renad["id"], "Basic Python Help", "Programming", "I can teach basic Python, loops, and simple programming exercises.")
        )
        con.execute(
            "INSERT INTO skills(student_id, title, category, description) VALUES(?, ?, ?, ?)",
            (sara["id"], "Canva Poster Design", "Graphic Design", "Learn how to design nice posters for school projects using Canva.")
        )
        con.execute(
            "INSERT INTO skills(student_id, title, category, description) VALUES(?, ?, ?, ?)",
            (renad["id"], "English Conversation", "Languages", "Practice simple daily English conversation and learn new words.")
        )

    con.commit()
    con.close()


def write_templates():
    os.makedirs(TEMPLATES_DIR, exist_ok=True)

    files = {}

    files["base.html"] = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MEC Peer Link</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: Arial, sans-serif; margin: 0; background: #f1f5f9; color: #1e293b; }
  nav { background: linear-gradient(90deg, #1e3a8a, #2563eb, #0891b2); padding: 12px 20px; color: #fff; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; box-shadow: 0 3px 10px rgba(0,0,0,0.15); }
  .brand { display: flex; align-items: center; gap: 8px; font-weight: bold; font-size: 18px; color: #fff; text-decoration: none; margin-right: 10px; }
  nav a { color: #fff; text-decoration: none; font-weight: bold; padding: 6px 9px; border-radius: 7px; }
  nav a:hover { background: rgba(255,255,255,0.18); }
  .nav-right { margin-left: auto; display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .admin-link { background: #6b21a8 !important; color: #fff !important; padding: 7px 13px !important; border-radius: 8px !important; }
  .admin-link:hover { background: #581c87 !important; }
  .container { max-width: 980px; margin: 25px auto; padding: 0 15px; }
  .panel { background: #fff; padding: 22px; border-radius: 14px; box-shadow: 0 4px 14px rgba(0,0,0,0.08); margin-bottom: 18px; }
  .flash { background: #fef3c7; border-left: 5px solid #f59e0b; padding: 11px 14px; margin-bottom: 14px; border-radius: 8px; font-weight: bold; }
  label { font-weight: bold; font-size: 14px; }
  input, select, textarea { width: 100%; padding: 10px; margin: 6px 0 14px; border: 1px solid #cbd5e1; border-radius: 9px; font-size: 14px; }
  button, .btn { background: #1d4ed8; color: #fff; border: none; padding: 10px 18px; border-radius: 9px; cursor: pointer; font-weight: bold; text-decoration: none; display: inline-block; font-size: 14px; }
  button:hover, .btn:hover { opacity: 0.92; }
  .btn-purple { background: #7e22ce; }
  .btn-white { background: #fff; color: #1e3a8a; border: 2px solid #93c5fd; }
  .btn-green { background: #16a34a; }
  .btn-red { background: #dc2626; }
  .btn-orange { background: #d97706; }
  .btn-gray { background: #64748b; }
  .card { border: 1px solid #e2e8f0; padding: 15px; border-radius: 12px; margin-bottom: 12px; background: #fff; }
  .badge { display: inline-block; background: #dbeafe; color: #1d4ed8; padding: 3px 10px; border-radius: 20px; font-size: 12px; font-weight: bold; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; }
  table { width: 100%; border-collapse: collapse; margin-top: 10px; }
  th, td { border: 1px solid #cbd5e1; padding: 8px; text-align: left; font-size: 13px; }
  th { background: #e0e7ff; color: #1e3a8a; }
  .stars { color: #f59e0b; font-size: 16px; letter-spacing: 1px; }
  .cancel-alert { background: #fee2e2; border-left: 5px solid #dc2626; color: #991b1b; padding: 12px; border-radius: 8px; font-weight: bold; margin: 10px 0; }
</style>
</head>
<body>
<nav>
  <a class="brand" href="/">
    <svg width="34" height="34" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
      <rect width="64" height="64" rx="14" fill="#ffffff" opacity="0.2"/>
      <circle cx="22" cy="24" r="7" fill="#fde047"/>
      <circle cx="42" cy="24" r="7" fill="#ffffff"/>
      <path d="M12 48c2-9 9-14 10-14s8 5 10 14z" fill="#ffffff"/>
      <path d="M32 48c2-9 9-14 10-14s8 5 10 14z" fill="#fde047"/>
    </svg>
    MEC Peer Link
  </a>
  <a href="/">Home</a>
  <a href="/skills">Explore Skills</a>
  <a href="/add-skill">Add Skill</a>
  <a href="/dashboard">Dashboard</a>
  <a href="/about">About</a>
  <span class="nav-right">
    {% if session.get('student_id') %}
      <a href="/logout">Logout</a>
    {% elif session.get('admin_id') %}
      <a class="admin-link" href="/admin/dashboard">Admin Panel</a>
      <a href="/admin/database">Database (PK)</a>
      <a href="/admin/logout">Admin Logout</a>
    {% else %}
      <a href="/login">Login</a>
      <a href="/register">Register</a>
      <a class="admin-link" href="/admin/login">Admin</a>
    {% endif %}
  </span>
</nav>
<div class="container">
  {% with messages = get_flashed_messages() %}
    {% if messages %}
      {% for m in messages %}<div class="flash">{{ m }}</div>{% endfor %}
    {% endif %}
  {% endwith %}
  {% block content %}{% endblock %}
</div>
</body>
</html>"""

    files["home.html"] = """{% extends "base.html" %}
{% block content %}
<div class="panel" style="background: linear-gradient(90deg, #1e3a8a, #0891b2); color: #fff; display: flex; gap: 20px; align-items: center; flex-wrap: wrap;">
  <div style="flex: 1; min-width: 240px;">
    <h1 style="margin: 0 0 10px; color: #fff;">Welcome to MEC Peer Link</h1>
    <p style="margin: 0 0 16px; color: #e0f2fe;">Share your skills and learn from fellow students.</p>
    <div style="display: flex; gap: 12px; flex-wrap: wrap;">
      <a class="btn btn-white" href="/skills">Explore Skills</a>
      <a class="btn btn-purple" href="/register">Join Now</a>
    </div>
  </div>
  <svg width="230" height="150" viewBox="0 0 260 170" xmlns="http://www.w3.org/2000/svg">
    <rect width="260" height="170" rx="16" fill="#ffffff" opacity="0.15"/>
    <circle cx="60" cy="55" r="24" fill="#fde047"/>
    <circle cx="130" cy="55" r="24" fill="#93c5fd"/>
    <circle cx="200" cy="55" r="24" fill="#f9a8d4"/>
    <rect x="30" y="95" width="200" height="45" rx="12" fill="#ffffff" opacity="0.92"/>
    <text x="130" y="123" font-family="Arial" font-size="16" fill="#1e3a8a" text-anchor="middle" font-weight="bold">Learn &amp; Share</text>
  </svg>
</div>

<div class="grid" style="margin-bottom: 18px;">
  <div class="panel" style="text-align: center; margin: 0;">
    <h3>🎓 Share Skills</h3>
    <p>Publish what you know best.</p>
  </div>
  <div class="panel" style="text-align: center; margin: 0;">
    <h3>📅 Book Sessions</h3>
    <p>Request a learning session easily.</p>
  </div>
  <div class="panel" style="text-align: center; margin: 0;">
    <h3>🔍 Search Skills</h3>
    <p>Find skills by keyword and category.</p>
  </div>
</div>

<div class="panel">
  <h2 style="margin-top: 0; color: #1e3a8a;">Latest Skills</h2>
  {% for s in skills %}
    <div class="card">
      <span class="badge">{{ s['category'] }}</span>
      <h4 style="margin: 8px 0;">{{ s['title'] }}</h4>
      <p>{{ s['description'] }}</p>
      <small>By {{ s['student_name'] }}</small>
      {% if s['student_phone'] %}
        | <small>📞 {{ s['student_phone'] }}</small>
      {% endif %}
      <div style="margin: 6px 0;">
        {% set r = s['avg_rating']|float if s['avg_rating'] else 0 %}
        <span class="stars">{% for i in range(1,6) %}{% if i <= r %}★{% else %}☆{% endif %}{% endfor %}</span>
        <small style="color: #64748b;">
          {% if s['rating_count'] and s['rating_count'] > 0 %}
            {{ s['avg_rating'] }} / 5 ({{ s['rating_count'] }} ratings)
          {% else %}
            No ratings yet
          {% endif %}
        </small>
      </div>
      <a class="btn" style="margin-top: 8px;" href="/skill/{{ s['id'] }}">View Details</a>
    </div>
  {% else %}
    <p>No skills listed yet.</p>
  {% endfor %}
</div>
{% endblock %}"""

    files["login.html"] = """{% extends "base.html" %}
{% block content %}
<div class="panel" style="max-width: 430px; margin: 30px auto;">
  <div style="text-align: center; margin-bottom: 10px;">
    <svg width="54" height="54" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
      <rect width="64" height="64" rx="14" fill="#1d4ed8"/>
      <circle cx="22" cy="24" r="7" fill="#fde047"/>
      <circle cx="42" cy="24" r="7" fill="#fff"/>
      <path d="M12 48c2-9 9-14 10-14s8 5 10 14z" fill="#fff"/>
      <path d="M32 48c2-9 9-14 10-14s8 5 10 14z" fill="#fde047"/>
    </svg>
    <h2 style="margin: 8px 0; color: #1e3a8a;">Student Login</h2>
    <p style="color: #64748b; font-size: 13px;">Login to access your dashboard and book sessions</p>
  </div>
  <form method="POST">
    <label>Email</label>
    <input type="email" name="email" placeholder="example@mec.edu.om" required>
    <label>Password</label>
    <input type="password" name="password" placeholder="Enter your password" required>
    <button type="submit" style="width: 100%;">Login</button>
  </form>
  <p style="text-align: center; margin-top: 14px; font-size: 13px;">
    Don't have an account? <a href="/register" style="color: #1d4ed8; font-weight: bold;">Register here</a>
  </p>
  <p style="text-align: center; font-size: 12px; color: #64748b;">
    Demo student: renad@mec.edu.om / 123456
  </p>
</div>
{% endblock %}"""

    files["register.html"] = """{% extends "base.html" %}
{% block content %}
<div class="panel" style="max-width: 430px; margin: 30px auto;">
  <h2 style="text-align: center; color: #1e3a8a; margin-top: 0;">Student Registration</h2>
  <form method="POST">
    <label>Name</label><input name="name" placeholder="Full Name" required>
    <label>Email</label><input type="email" name="email" placeholder="example@mec.edu.om" required>
    <label>Password</label><input type="password" name="password" placeholder="At least 6 characters" required>
    <label>Phone Number</label><input name="phone" placeholder="e.g. 9xxxxxxx (for contact)">
    <label>Course</label><input name="course" placeholder="e.g. Information Technology">
    <button type="submit" style="width: 100%;">Register</button>
  </form>
  <p style="text-align: center; margin-top: 14px; font-size: 13px;">
    Already have an account? <a href="/login" style="color: #1d4ed8; font-weight: bold;">Login</a>
  </p>
</div>
{% endblock %}"""

    files["skills.html"] = """{% extends "base.html" %}
{% block content %}
<div class="panel">
  <h2 style="margin-top: 0; color: #1e3a8a;">Explore Skills</h2>
  <form method="GET" style="display: grid; grid-template-columns: 2fr 1fr auto; gap: 10px; align-items: end;">
    <div><label>Search</label><input name="search" placeholder="Search keyword..." value="{{ search }}"></div>
    <div><label>Category</label>
      <select name="category">
        <option value="">All Categories</option>
        {% for c in categories %}
          <option value="{{ c }}" {% if c == selected %}selected{% endif %}>{{ c }}</option>
        {% endfor %}
      </select>
    </div>
    <div><button type="submit">Search</button></div>
  </form>
</div>

<div class="grid">
{% for s in skills %}
  <div class="card">
    <span class="badge">{{ s['category'] }}</span>
    <h4 style="margin: 8px 0;">{{ s['title'] }}</h4>
    <p>{{ s['description'] }}</p>
    <small>By {{ s['student_name'] }}</small>
    {% if s['student_phone'] %}
      | <small>📞 {{ s['student_phone'] }}</small>
    {% endif %}
    <div style="margin: 6px 0;">
      {% set r = s['avg_rating']|float if s['avg_rating'] else 0 %}
      <span class="stars">{% for i in range(1,6) %}{% if i <= r %}★{% else %}☆{% endif %}{% endfor %}</span>
      <small style="color: #64748b;">
        {% if s['rating_count'] and s['rating_count'] > 0 %}
          {{ s['avg_rating'] }} / 5 ({{ s['rating_count'] }} ratings)
        {% else %}
          No ratings yet
        {% endif %}
      </small>
    </div>
    <a class="btn" style="margin-top: 8px;" href="/skill/{{ s['id'] }}">View Details</a>
  </div>
{% else %}
  <div class="panel"><p>No skills found.</p></div>
{% endfor %}
</div>
{% endblock %}"""

    files["add_skill.html"] = """{% extends "base.html" %}
{% block content %}
<div class="panel" style="max-width: 520px; margin: auto;">
  <h2 style="margin-top: 0; color: #1e3a8a;">Add a Skill</h2>
  <form method="POST">
    <label>Title</label><input name="title" required>
    <label>Category</label>
    <select name="category" required>
      <option>Programming</option>
      <option>Graphic Design</option>
      <option>Languages</option>
      <option>Mathematics</option>
      <option>Business</option>
      <option>Other</option>
    </select>
    <label>Description</label><textarea name="description" rows="4" required></textarea>
    <button type="submit">Publish</button>
  </form>
</div>
{% endblock %}"""

    files["skill_details.html"] = """{% extends "base.html" %}
{% block content %}
<div class="panel">
  <span class="badge">{{ skill['category'] }}</span>
  <h2>{{ skill['title'] }}</h2>
  <p><strong>Shared by:</strong> {{ skill['student_name'] }}</p>
  <p><strong>Contact Phone:</strong> {{ skill['owner_phone'] if skill['owner_phone'] else 'Not provided' }}</p>
  <p><strong>Contact Email:</strong> {{ skill['owner_email'] }}</p>
  <p>{{ skill['description'] }}</p>
  <hr>
  <h3>Ratings &amp; Reviews</h3>
  <p>
    {% set r = skill['avg_rating']|float if skill['avg_rating'] else 0 %}
    <span class="stars">{% for i in range(1,6) %}{% if i <= r %}★{% else %}☆{% endif %}{% endfor %}</span>
    <strong>
      {% if skill['rating_count'] and skill['rating_count'] > 0 %}
        {{ skill['avg_rating'] }} / 5 ({{ skill['rating_count'] }} ratings)
      {% else %}
        No ratings yet
      {% endif %}
    </strong>
  </p>
  {% for rev in reviews %}
    <div class="card" style="background: #f8fafc;">
      <strong>{{ rev['learner_name'] }}</strong>
      <span class="stars">{% for i in range(1,6) %}{% if i <= rev['rating'] %}★{% else %}☆{% endif %}{% endfor %}</span>
      <small style="color: #64748b;">({{ rev['session_date'] }})</small>
      <p style="margin: 6px 0 0;">{{ rev['review'] }}</p>
    </div>
  {% else %}
    <p style="color: #64748b;">No reviews yet.</p>
  {% endfor %}
</div>

<div class="panel" style="max-width: 520px; margin: auto;">
  <h3 style="margin-top: 0;">Request a Learning Session</h3>
  <form method="POST">
    <label>Session Date</label><input type="date" name="session_date" required>
    <label>Message</label><textarea name="message" rows="3"></textarea>
    <button type="submit">Send Request</button>
  </form>
</div>
{% endblock %}"""

    files["dashboard.html"] = """{% extends "base.html" %}
{% block content %}
<div class="panel" style="background: linear-gradient(90deg, #1e3a8a, #0891b2); color: #fff;">
  <h2 style="margin: 0;">Dashboard - {{ student['name'] }}</h2>
  <p style="margin: 6px 0 0;">Your skills and bookings are listed below.</p>
  {% if student['phone'] %}
    <p style="margin: 4px 0 0;">📞 Your Phone: {{ student['phone'] }}</p>
  {% endif %}
</div>

<div class="panel">
  <h3 style="margin-top: 0; color: #1e3a8a;">My Contact Phone Number</h3>
  <p style="margin-top: 0; color: #64748b; font-size: 13px;">This number will appear to students who want to contact you about your skills.</p>
  <form method="POST" action="/update-phone" style="display: flex; gap: 12px; align-items: end; flex-wrap: wrap;">
    <div style="flex: 1; min-width: 220px;">
      <label>Phone Number</label>
      <input name="phone" value="{{ student['phone'] }}" placeholder="e.g. 91234567" required>
    </div>
    <div style="margin-bottom: 14px;">
      <button type="submit" style="background: #16a34a;">Save Phone</button>
    </div>
  </form>
</div>

<div class="panel">
  <h3 style="margin-top: 0; color: #1e3a8a;">My Skills</h3>
  {% for s in skills %}
    <div class="card">
      <strong>{{ s['title'] }}</strong> <span class="badge">{{ s['category'] }}</span>
      <p>{{ s['description'] }}</p>
    </div>
  {% else %}
    <p>You have not added any skills yet.</p>
  {% endfor %}
</div>

<div class="panel">
  <h3 style="margin-top: 0; color: #1e3a8a;">Bookings</h3>
  {% for b in bookings %}
    <div class="card" style="{% if b['status'] == 'Cancelled' %}border: 2px solid #dc2626; background: #fff5f5;{% endif %}">
      <strong>{{ b['title'] }}</strong> — Learner: {{ b['learner_name'] }} | Owner: {{ b['owner_name'] }}<br>
      Date: {{ b['session_date'] }} | Status: <strong>{{ b['status'] }}</strong><br>
      Message: {{ b['message'] }}<br>

      {% if b['status'] == 'Cancelled' %}
        <div class="cancel-alert">
          ❌ Your booking has been cancelled by Admin.
        </div>
      {% endif %}

      {% if session.get('student_id') == b['learner_id'] %}
        <small>📞 Owner Contact: <strong>{{ b['owner_phone'] if b['owner_phone'] else 'Not provided' }}</strong></small><br>
      {% else %}
        <small>📞 Learner Contact: <strong>{{ b['learner_phone'] if b['learner_phone'] else 'Not provided' }}</strong></small><br>
      {% endif %}

      {% if b['rating'] and b['rating'] > 0 %}
        <div style="margin-top: 8px;">
          <strong>Your Rating:</strong>
          <span class="stars">{% for i in range(1,6) %}{% if i <= b['rating'] %}★{% else %}☆{% endif %}{% endfor %}</span>
          {% if b['review'] %}<p style="margin: 4px 0 0;">Review: {{ b['review'] }}</p>{% endif %}
        </div>
      {% endif %}

      {% if session.get('student_id') == b['learner_id'] and b['status'] != 'Cancelled' %}
        <hr style="border: 0; border-top: 1px solid #e2e8f0; margin: 12px 0;">
        <form method="POST" action="/booking/{{ b['id'] }}/rate">
          <label>Rate this session (after attending)</label>
          <select name="rating" required>
            <option value="5">★★★★★ (5 - Excellent)</option>
            <option value="4">★★★★☆ (4 - Very Good)</option>
            <option value="3">★★★☆☆ (3 - Good)</option>
            <option value="2">★★☆☆☆ (2 - Fair)</option>
            <option value="1">★☆☆☆☆ (1 - Poor)</option>
          </select>
          <label>Short Comment (optional)</label>
          <input name="review" placeholder="Was the explanation helpful?" value="{{ b['review'] }}">
          <button type="submit" style="background: #16a34a;">Submit Rating</button>
        </form>
      {% endif %}
    </div>
  {% else %}
    <p>No bookings yet.</p>
  {% endfor %}
</div>
{% endblock %}"""

    files["about.html"] = """{% extends "base.html" %}
{% block content %}
<div class="panel">
  <h2 style="margin-top: 0; color: #1e3a8a;">About MEC Peer Link</h2>
  <p>MEC Peer Link is a student-to-student skill sharing platform with SQLite database and a separate Admin portal.</p>
</div>
{% endblock %}"""

    files["admin_login.html"] = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Admin Login - MEC Peer Link</title>
  <style>
    body { font-family: Arial, sans-serif; background: #ede9fe; margin: 0; padding: 40px 15px; }
    .box { max-width: 400px; margin: auto; background: #fff; padding: 28px; border-radius: 12px; border-top: 6px solid #6b21a8; box-shadow: 0 8px 20px rgba(107,33,168,0.15); }
    h2 { color: #6b21a8; text-align: center; margin-top: 0; }
    label { font-weight: bold; font-size: 14px; }
    input { width: 100%; padding: 10px; margin: 6px 0 14px; box-sizing: border-box; border: 1px solid #cbd5e1; border-radius: 8px; }
    button { width: 100%; background: #6b21a8; color: #fff; border: none; padding: 11px; border-radius: 8px; font-weight: bold; cursor: pointer; }
    .flash { color: #b91c1c; background: #fee2e2; padding: 8px; border-radius: 6px; }
    a { color: #6b21a8; display: block; text-align: center; margin-top: 14px; text-decoration: none; }
  </style>
</head>
<body>
<div class="box">
  <h2>Admin Portal Login</h2>
  {% with messages = get_flashed_messages() %}
    {% if messages %}
      {% for m in messages %}<p class="flash">{{ m }}</p>{% endfor %}
    {% endif %}
  {% endwith %}
  <form method="POST">
    <label>Admin Email</label>
    <input type="email" name="email" required>
    <label>Password</label>
    <input type="password" name="password" required>
    <button type="submit">Login as Admin</button>
  </form>
  <a href="/">Back to Student Site</a>
</div>
</body>
</html>"""

    files["admin_dashboard.html"] = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Admin Dashboard - MEC Peer Link</title>
  <style>
    body { font-family: Arial, sans-serif; background: #f3f4f6; margin: 0; }
    .topbar { background: linear-gradient(90deg,#4c1d95,#7e22ce); color: #fff; padding: 14px 20px; display: flex; gap: 14px; align-items: center; flex-wrap: wrap; }
    .topbar a { color: #fff; text-decoration: none; font-weight: bold; padding: 6px 10px; border-radius: 6px; }
    .topbar a:hover { background: rgba(255,255,255,0.2); }
    .wrap { max-width: 1000px; margin: 20px auto; padding: 0 14px; }
    .panel { background: #fff; padding: 18px; border-radius: 12px; margin-bottom: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
    .stat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 16px; }
    .stat { background: #fff; padding: 16px; border-radius: 12px; text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
    .stat h2 { margin: 0; color: #6b21a8; }
    .card { border: 1px solid #e5e7eb; padding: 12px; margin-bottom: 10px; border-radius: 10px; }
    .btn-green { color: #16a34a; font-weight: bold; }
    .btn-red { color: #dc2626; font-weight: bold; }
    .btn-orange { color: #d97706; font-weight: bold; }
    .btn-cancel { background: #dc2626; color: #fff; padding: 4px 8px; border-radius: 5px; text-decoration: none; font-size: 12px; font-weight: bold; }
    .stars { color: #f59e0b; }
  </style>
</head>
<body>
<div class="topbar">
  <strong>MEC PEER LINK - ADMIN PANEL</strong>
  <a href="/admin/dashboard">Dashboard</a>
  <a href="/admin/database">Database Tables &amp; PK</a>
  <a href="/">Student Site</a>
  <span style="margin-left: auto;"><a href="/admin/logout">Logout</a></span>
</div>
<div class="wrap">
  {% with messages = get_flashed_messages() %}
    {% if messages %}
      {% for m in messages %}<p style="background: #fef3c7; padding: 10px; border-radius: 8px;">{{ m }}</p>{% endfor %}
    {% endif %}
  {% endwith %}

  <div class="stat-grid">
    <div class="stat"><h2>{{ students|length }}</h2>Students</div>
    <div class="stat"><h2>{{ skills|length }}</h2>Skills</div>
    <div class="stat"><h2>{{ bookings|length }}</h2>Bookings</div>
  </div>

  <div class="panel">
    <h2 style="margin-top: 0; color: #4c1d95;">Manage Bookings</h2>
    {% for b in bookings %}
      <div class="card">
        <strong>{{ b['title'] }}</strong> — Learner: {{ b['learner_name'] }}<br>
        Date: {{ b['session_date'] }} | Status: <b>{{ b['status'] }}</b><br>
        Message: {{ b['message'] }}<br>
        {% if b['rating'] and b['rating'] > 0 %}
          Rating: <span class="stars">{% for i in range(1,6) %}{% if i <= b['rating'] %}★{% else %}☆{% endif %}{% endfor %}</span> ({{ b['review'] }})
        {% endif %}
        <br><br>
        <a class="btn-green" href="/admin/booking/{{ b['id'] }}/Approved">Approve</a> |
        <a class="btn-red" href="/admin/booking/{{ b['id'] }}/Rejected">Reject</a> |
        <a class="btn-orange" href="/admin/booking/{{ b['id'] }}/Pending">Pending</a> |
        <a class="btn-cancel" href="/admin/booking/{{ b['id'] }}/Cancelled">Cancel Booking</a>
      </div>
    {% else %}
      <p>No bookings yet.</p>
    {% endfor %}
  </div>

  <div class="panel">
    <h2 style="margin-top: 0; color: #4c1d95;">Manage Skills</h2>
    {% for s in skills %}
      <div class="card">
        <strong>{{ s['title'] }}</strong> ({{ s['category'] }}) — By {{ s['student_name'] }}<br>
        {{ s['description'] }}<br><br>
        <a class="btn-red" href="/admin/delete-skill/{{ s['id'] }}">Delete Skill</a>
      </div>
    {% else %}
      <p>No skills yet.</p>
    {% endfor %}
  </div>

  <div class="panel">
    <h2 style="margin-top: 0; color: #4c1d95;">Manage Students</h2>
    {% for st in students %}
      <div class="card">
        <strong>{{ st['name'] }}</strong> — {{ st['email'] }} — {{ st['course'] }}
        {% if st['phone'] %} — 📞 {{ st['phone'] }}{% endif %}<br><br>
        <a class="btn-red" href="/admin/delete-student/{{ st['id'] }}">Delete Student</a>
      </div>
    {% else %}
      <p>No students yet.</p>
    {% endfor %}
  </div>
</div>
</body>
</html>"""

    files["admin_database.html"] = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Database Tables &amp; PK - MEC Peer Link</title>
  <style>
    body { font-family: Arial, sans-serif; background: #f3f4f6; margin: 0; }
    .topbar { background: linear-gradient(90deg,#4c1d95,#7e22ce); color: #fff; padding: 14px 20px; display: flex; gap: 14px; align-items: center; flex-wrap: wrap; }
    .topbar a { color: #fff; text-decoration: none; font-weight: bold; }
    .wrap { max-width: 1050px; margin: 20px auto; padding: 0 14px; }
    .panel { background: #fff; padding: 18px; border-radius: 12px; margin-bottom: 18px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
    table { width: 100%; border-collapse: collapse; margin-top: 10px; }
    th, td { border: 1px solid #cbd5e1; padding: 8px; text-align: left; font-size: 13px; }
    th { background: #ede9fe; color: #4c1d95; }
    .pk { background: #dcfce7; color: #166534; font-weight: bold; padding: 2px 7px; border-radius: 6px; }
  </style>
</head>
<body>
<div class="topbar">
  <strong>MEC PEER LINK - DATABASE VIEWER</strong>
  <a href="/admin/dashboard">Admin Dashboard</a>
  <a href="/">Student Site</a>
  <span style="margin-left: auto;"><a href="/admin/logout">Logout</a></span>
</div>
<div class="wrap">
  <div class="panel">
    <h2 style="margin-top: 0; color: #4c1d95;">SQLite Database: <code>mec_peer_link.db</code></h2>
    <p>Each table has a Primary Key (<span class="pk">id PK</span>) using <code>INTEGER PRIMARY KEY AUTOINCREMENT</code>.</p>
  </div>

  {% for tbl in db_info %}
  <div class="panel">
    <h3 style="margin-top: 0; color: #4c1d95;">Table: <code>{{ tbl['name'] }}</code> ({{ tbl['rows']|length }} rows)</h3>
    <p style="font-size: 13px; color: #475569;">
      Columns:
      {% for col in tbl['columns'] %}
        <strong>{{ col['name'] }}</strong>{% if col['pk'] == 1 %} <span class="pk">PK</span>{% endif %}{% if not loop.last %}, {% endif %}
      {% endfor %}
    </p>
    <table>
      <tr>
        {% for col in tbl['columns'] %}
          <th>{{ col['name'] }}{% if col['pk'] == 1 %} (PK){% endif %}</th>
        {% endfor %}
      </tr>
      {% for row in tbl['rows'] %}
        <tr>
          {% for col in tbl['columns'] %}
            <td>{{ row[col['name']] }}</td>
          {% endfor %}
        </tr>
      {% endfor %}
    </table>
  </div>
  {% endfor %}
</div>
</body>
</html>"""

    for name, content in files.items():
        with open(os.path.join(TEMPLATES_DIR, name), "w", encoding="utf-8") as f:
            f.write(content)


def is_logged_in():
    return "student_id" in session


def is_admin():
    return "admin_id" in session


@app.route("/")
def home():
    if not is_logged_in() and not is_admin():
        return redirect(url_for("login"))
    con = connect_db()
    skills = con.execute("""
        SELECT skills.*, students.name AS student_name, students.phone AS student_phone,
               ROUND(AVG(CASE WHEN bookings.rating > 0 THEN bookings.rating END), 1) AS avg_rating,
               COUNT(CASE WHEN bookings.rating > 0 THEN 1 END) AS rating_count
        FROM skills
        JOIN students ON skills.student_id = students.id
        LEFT JOIN bookings ON bookings.skill_id = skills.id
        GROUP BY skills.id
        ORDER BY skills.id DESC LIMIT 6
    """).fetchall()
    con.close()
    return render_template("home.html", skills=skills)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        phone = request.form.get("phone", "").strip()
        course = request.form["course"].strip()
        if len(password) < 6:
            flash("Password must have at least 6 characters.")
            return redirect(url_for("register"))
        con = connect_db()
        try:
            con.execute(
                "INSERT INTO students(name, email, password, course, phone) VALUES(?, ?, ?, ?, ?)",
                (name, email, generate_password_hash(password), course, phone)
            )
            con.commit()
            student = con.execute("SELECT id FROM students WHERE email=?", (email,)).fetchone()
            session.pop("admin_id", None)
            session["student_id"] = student["id"]
            flash("Registration successful! Welcome to MEC Peer Link.")
            return redirect(url_for("home"))
        except sqlite3.IntegrityError:
            flash("This email is already registered.")
        finally:
            con.close()
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        con = connect_db()
        student = con.execute("SELECT * FROM students WHERE email=?", (email,)).fetchone()
        con.close()
        if student and check_password_hash(student["password"], password):
            session.pop("admin_id", None)
            session["student_id"] = student["id"]
            flash("Login successful!")
            return redirect(url_for("home"))
        flash("Email or password is incorrect.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/skills")
def explore_skills():
    if not is_logged_in() and not is_admin():
        return redirect(url_for("login"))
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    sql = """
        SELECT skills.*, students.name AS student_name, students.phone AS student_phone,
               ROUND(AVG(CASE WHEN bookings.rating > 0 THEN bookings.rating END), 1) AS avg_rating,
               COUNT(CASE WHEN bookings.rating > 0 THEN 1 END) AS rating_count
        FROM skills
        JOIN students ON skills.student_id = students.id
        LEFT JOIN bookings ON bookings.skill_id = skills.id
        WHERE 1=1
    """
    values = []
    if search:
        sql += " AND (skills.title LIKE ? OR skills.description LIKE ?)"
        values += ["%" + search + "%", "%" + search + "%"]
    if category:
        sql += " AND skills.category = ?"
        values.append(category)
    sql += " GROUP BY skills.id ORDER BY skills.id DESC"
    con = connect_db()
    skills = con.execute(sql, values).fetchall()
    con.close()
    categories = ["Programming", "Graphic Design", "Languages", "Mathematics", "Business", "Other"]
    return render_template("skills.html", skills=skills, categories=categories, search=search, selected=category)


@app.route("/add-skill", methods=["GET", "POST"])
def add_skill():
    if not is_logged_in():
        flash("Please log in before sharing a skill.")
        return redirect(url_for("login"))
    if request.method == "POST":
        con = connect_db()
        con.execute(
            "INSERT INTO skills(student_id, title, category, description) VALUES(?, ?, ?, ?)",
            (session["student_id"], request.form["title"].strip(),
             request.form["category"], request.form["description"].strip())
        )
        con.commit()
        con.close()
        flash("Your skill has been published.")
        return redirect(url_for("explore_skills"))
    return render_template("add_skill.html")


@app.route("/skill/<int:skill_id>", methods=["GET", "POST"])
def skill_details(skill_id):
    if not is_logged_in() and not is_admin():
        return redirect(url_for("login"))
    con = connect_db()
    skill = con.execute("""
        SELECT skills.*, students.name AS student_name, students.id AS owner_id,
               students.phone AS owner_phone, students.email AS owner_email,
               ROUND(AVG(CASE WHEN bookings.rating > 0 THEN bookings.rating END), 1) AS avg_rating,
               COUNT(CASE WHEN bookings.rating > 0 THEN 1 END) AS rating_count
        FROM skills
        JOIN students ON skills.student_id = students.id
        LEFT JOIN bookings ON bookings.skill_id = skills.id
        WHERE skills.id = ?
        GROUP BY skills.id
    """, (skill_id,)).fetchone()
    if skill is None:
        con.close()
        flash("Skill listing not found.")
        return redirect(url_for("explore_skills"))
    if request.method == "POST":
        if not is_logged_in():
            con.close()
            return redirect(url_for("login"))
        if session["student_id"] == skill["owner_id"]:
            con.close()
            flash("You cannot book your own skill.")
            return redirect(url_for("skill_details", skill_id=skill_id))
        con.execute(
            "INSERT INTO bookings(skill_id, learner_id, session_date, message) VALUES(?, ?, ?, ?)",
            (skill_id, session["student_id"], request.form["session_date"], request.form["message"].strip())
        )
        con.commit()
        con.close()
        flash("Your booking request has been sent.")
        return redirect(url_for("dashboard"))
    reviews = con.execute("""
        SELECT bookings.rating, bookings.review, bookings.session_date, students.name AS learner_name
        FROM bookings
        JOIN students ON bookings.learner_id = students.id
        WHERE bookings.skill_id = ? AND bookings.rating > 0
        ORDER BY bookings.id DESC
    """, (skill_id,)).fetchall()
    con.close()
    return render_template("skill_details.html", skill=skill, reviews=reviews)


@app.route("/booking/<int:booking_id>/rate", methods=["POST"])
def rate_booking(booking_id):
    if not is_logged_in():
        return redirect(url_for("login"))
    rating = int(request.form.get("rating", 5))
    if rating < 1 or rating > 5:
        rating = 5
    review = request.form.get("review", "").strip()
    con = connect_db()
    booking = con.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
    if booking and booking["learner_id"] == session["student_id"]:
        con.execute("UPDATE bookings SET rating=?, review=? WHERE id=?", (rating, review, booking_id))
        con.commit()
        flash("Thank you for rating this session!")
    else:
        flash("You can only rate your own learning sessions.")
    con.close()
    return redirect(url_for("dashboard"))


@app.route("/update-phone", methods=["POST"])
def update_phone():
    if not is_logged_in():
        return redirect(url_for("login"))
    phone = request.form.get("phone", "").strip()
    con = connect_db()
    con.execute("UPDATE students SET phone=? WHERE id=?", (phone, session["student_id"]))
    con.commit()
    con.close()
    flash("Your phone number has been updated!")
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    if not is_logged_in():
        return redirect(url_for("login"))
    con = connect_db()
    sid = session["student_id"]
    student = con.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    my_skills = con.execute("SELECT * FROM skills WHERE student_id=?", (sid,)).fetchall()
    bookings = con.execute("""
        SELECT bookings.*, skills.title, skills.student_id AS owner_id,
               learner.name AS learner_name, learner.phone AS learner_phone,
               owner.name AS owner_name, owner.phone AS owner_phone
        FROM bookings
        JOIN skills ON bookings.skill_id = skills.id
        JOIN students AS learner ON bookings.learner_id = learner.id
        JOIN students AS owner ON skills.student_id = owner.id
        WHERE bookings.learner_id = ? OR skills.student_id = ?
        ORDER BY bookings.id DESC
    """, (sid, sid)).fetchall()
    con.close()
    return render_template("dashboard.html", student=student, skills=my_skills, bookings=bookings)


@app.route("/about")
def about():
    if not is_logged_in() and not is_admin():
        return redirect(url_for("login"))
    return render_template("about.html")


# ================= ADMIN ROUTES =================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        con = connect_db()
        admin = con.execute("SELECT * FROM admins WHERE email=?", (email,)).fetchone()
        con.close()
        if admin and check_password_hash(admin["password"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            flash("Welcome Admin!")
            return redirect(url_for("admin_dashboard"))
        flash("Admin email or password is incorrect.")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))


@app.route("/admin/dashboard")
def admin_dashboard():
    if not is_admin():
        return redirect(url_for("admin_login"))
    con = connect_db()
    students = con.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
    skills = con.execute("""SELECT skills.*, students.name AS student_name
                            FROM skills JOIN students ON skills.student_id = students.id
                            ORDER BY skills.id DESC""").fetchall()
    bookings = con.execute("""SELECT bookings.*, skills.title, students.name AS learner_name
                              FROM bookings
                              JOIN skills ON bookings.skill_id = skills.id
                              JOIN students ON bookings.learner_id = students.id
                              ORDER BY bookings.id DESC""").fetchall()
    con.close()
    return render_template("admin_dashboard.html", students=students, skills=skills, bookings=bookings)


@app.route("/admin/database")
def admin_database():
    if not is_admin():
        return redirect(url_for("admin_login"))
    con = connect_db()
    tables = ["students", "skills", "bookings", "admins"]
    db_info = []
    for t in tables:
        cols = con.execute(f"PRAGMA table_info({t})").fetchall()
        rows = con.execute(f"SELECT * FROM {t}").fetchall()
        db_info.append({"name": t, "columns": cols, "rows": rows})
    con.close()
    return render_template("admin_database.html", db_info=db_info)


@app.route("/admin/booking/<int:booking_id>/<status>")
def admin_booking_status(booking_id, status):
    if not is_admin():
        return redirect(url_for("admin_login"))
    if status in ["Approved", "Rejected", "Pending", "Cancelled"]:
        con = connect_db()
        con.execute("UPDATE bookings SET status = ? WHERE id = ?", (status, booking_id))
        con.commit()
        con.close()
        if status == "Cancelled":
            flash("Booking cancelled. The student will see a cancellation alert on their dashboard.")
        else:
            flash("Booking status updated.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/delete-booking/<int:booking_id>")
def admin_delete_booking(booking_id):
    if not is_admin():
        return redirect(url_for("admin_login"))
    con = connect_db()
    con.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    con.commit()
    con.close()
    flash("Booking permanently deleted.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/delete-skill/<int:skill_id>")
def admin_delete_skill(skill_id):
    if not is_admin():
        return redirect(url_for("admin_login"))
    con = connect_db()
    con.execute("DELETE FROM bookings WHERE skill_id = ?", (skill_id,))
    con.execute("DELETE FROM skills WHERE id = ?", (skill_id,))
    con.commit()
    con.close()
    flash("Skill deleted.")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/delete-student/<int:student_id>")
def admin_delete_student(student_id):
    if not is_admin():
        return redirect(url_for("admin_login"))
    con = connect_db()
    con.execute("DELETE FROM bookings WHERE learner_id = ?", (student_id,))
    con.execute("DELETE FROM bookings WHERE skill_id IN (SELECT id FROM skills WHERE student_id = ?)", (student_id,))
    con.execute("DELETE FROM skills WHERE student_id = ?", (student_id,))
    con.execute("DELETE FROM students WHERE id = ?", (student_id,))
    con.commit()
    con.close()
    flash("Student deleted.")
    return redirect(url_for("admin_dashboard"))


write_templates()
create_tables_and_seed()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)