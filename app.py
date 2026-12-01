import os, re, secrets
from datetime import date
from functools import wraps

import click
import pymysql
from dotenv import load_dotenv
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from logic import LEVELS, STATES, TYPES, check_eligibility, recommend

load_dotenv()
app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
                  SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")


# ---------- database helpers ----------
def db():
    if "db" not in g:
        g.db = pymysql.connect(host=os.environ.get("DB_HOST", "localhost"),
                               port=int(os.environ.get("DB_PORT", "3306")),
                               user=os.environ.get("DB_USER", "gconnect"),
                               password=os.environ.get("DB_PASSWORD", ""), database=os.environ.get("DB_NAME", "gconnect"),
                               cursorclass=pymysql.cursors.DictCursor, autocommit=True, charset="utf8mb4")
    return g.db

def q(sql, args=(), one=False):
    with db().cursor() as c:
        c.execute(sql, args)
        return c.fetchone() if one else c.fetchall()

def run(sql, args=()):
    with db().cursor() as c:
        c.execute(sql, args)
        return c.lastrowid

@app.teardown_appcontext
def close_db(_):
    conn = g.pop("db", None)
    if conn:
        conn.close()


# ---------- auth, CSRF ----------
def csrf_token():
    session.setdefault("_csrf", secrets.token_hex(16))
    return session["_csrf"]

app.jinja_env.globals.update(csrf_token=csrf_token, STATES=STATES, LEVELS=LEVELS, TYPES=TYPES)

@app.before_request
def before():
    if request.method == "POST" and not secrets.compare_digest(request.form.get("_csrf", ""), session.get("_csrf", "x")):
        abort(400)
    g.user = q("SELECT id,name,email,is_admin FROM users WHERE id=%s", (session["uid"],), one=True) if "uid" in session else None

def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if not g.user:
            flash("Please log in to continue.", "info")
            return redirect(url_for("login"))
        return f(*a, **k)
    return w

def admin_required(f):
    @wraps(f)
    @login_required
    def w(*a, **k):
        if not g.user["is_admin"]:
            abort(403)
        return f(*a, **k)
    return w

def get_profile():
    return q("SELECT * FROM student_profiles WHERE user_id=%s", (g.user["id"],), one=True) if g.user else None

def attach(opps):
    """Add criteria and days_left to opportunity rows."""
    crit = {}
    if opps:
        ids = [o["id"] for o in opps]
        for r in q(f"SELECT opportunity_id,criterion,value FROM eligibility_criteria WHERE opportunity_id IN ({','.join(['%s'] * len(ids))})", ids):
            crit.setdefault(r["opportunity_id"], []).append(r)
    for o in opps:
        o["criteria"] = crit.get(o["id"], [])
        o["days_left"] = (o["deadline"] - date.today()).days if o["deadline"] else None
    return opps

def elig_map(opps, profile):
    return {o["id"]: check_eligibility(profile, o["criteria"]) for o in opps} if profile else {}


# ---------- public pages ----------
@app.route("/")
def index():
    term, typ, hide = request.args.get("q", "").strip(), request.args.get("type", ""), request.args.get("hide_closed")
    sql, args = "SELECT * FROM opportunities WHERE 1=1", []
    if term:
        sql += " AND (title LIKE %s OR description LIKE %s OR organization LIKE %s)"
        args += [f"%{term}%"] * 3
    if typ in TYPES:
        sql += " AND type=%s"; args.append(typ)
    if hide:
        sql += " AND (deadline IS NULL OR deadline >= CURDATE())"
    opps = attach(q(sql + " ORDER BY deadline IS NULL, deadline, title", args))
    profile = get_profile()
    return render_template("index.html", opps=opps, elig=elig_map(opps, profile), has_profile=bool(profile))

@app.route("/opportunity/<int:oid>")
def detail(oid):
    row = q("SELECT * FROM opportunities WHERE id=%s", (oid,), one=True) or abort(404)
    o = attach([row])[0]
    profile = get_profile()
    status = q("SELECT status FROM applications WHERE user_id=%s AND opportunity_id=%s", (g.user["id"], oid), one=True) if g.user else None
    return render_template("detail.html", o=o, e=check_eligibility(profile, o["criteria"]), has_profile=bool(profile),
                           tracked=status["status"] if status else None)


# ---------- accounts ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, email, pw = request.form["name"].strip(), request.form["email"].strip().lower(), request.form["password"]
        err = ("Enter your name." if not name else "Enter a valid email." if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
               else "Password must be at least 8 characters." if len(pw) < 8
               else "That email is already registered." if q("SELECT id FROM users WHERE email=%s", (email,), one=True) else None)
        if err:
            flash(err, "error")
        else:
            session.clear()
            session["uid"] = run("INSERT INTO users (name,email,password_hash) VALUES (%s,%s,%s)", (name, email, generate_password_hash(pw)))
            flash("Welcome to G Connect! Complete your profile to see eligibility and recommendations.", "success")
            return redirect(url_for("profile"))
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = q("SELECT * FROM users WHERE email=%s", (request.form["email"].strip().lower(),), one=True)
        if u and check_password_hash(u["password_hash"], request.form["password"]):
            session.clear(); session["uid"] = u["id"]
            return redirect(url_for("index"))
        flash("Incorrect email or password.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        f = request.form
        try:
            income = float(f["family_income"]); assert income >= 0
        except (ValueError, AssertionError):
            income = None
        vals = [f.get("state", ""), f.get("education_level", ""), f.get("course", "").strip(), f.get("institution", "").strip()]
        if f.get("state") not in STATES or f.get("education_level") not in LEVELS or not all(vals) or income is None:
            flash("Please fill in every required field with valid values.", "error")
        else:
            run("""INSERT INTO student_profiles (user_id,state,education_level,course,institution,family_income,interests)
                   VALUES (%s,%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE state=VALUES(state), education_level=VALUES(education_level),
                   course=VALUES(course), institution=VALUES(institution), family_income=VALUES(family_income), interests=VALUES(interests)""",
                (g.user["id"], *vals, income, f.get("interests", "").strip()[:1000]))
            flash("Profile saved.", "success")
            return redirect(url_for("recommendations"))
    return render_template("profile.html", p=get_profile() or {})


# ---------- recommendations & tracking ----------
@app.route("/recommendations")
@login_required
def recommendations():
    profile = get_profile()
    if not profile:
        flash("Save your profile first so we can compare it with opportunities.", "info")
        return redirect(url_for("profile"))
    opps = attach(q("SELECT * FROM opportunities"))
    scores = recommend(profile, opps)
    ranked = sorted((o for o in opps if o["id"] in scores), key=lambda o: -scores[o["id"]])[:12]
    return render_template("recommendations.html", opps=ranked, scores=scores, elig=elig_map(ranked, profile))

@app.route("/opportunity/<int:oid>/track", methods=["POST"])
@login_required
def track(oid):
    q("SELECT id FROM opportunities WHERE id=%s", (oid,), one=True) or abort(404)
    status = request.form.get("status")
    if status == "remove":
        run("DELETE FROM applications WHERE user_id=%s AND opportunity_id=%s", (g.user["id"], oid))
    elif status in ("saved", "applied"):
        run("""INSERT INTO applications (user_id,opportunity_id,status) VALUES (%s,%s,%s)
               ON DUPLICATE KEY UPDATE status=VALUES(status)""", (g.user["id"], oid, status))
    return redirect(request.referrer or url_for("detail", oid=oid))

@app.route("/my-applications")
@login_required
def my_applications():
    rows = q("""SELECT o.*, a.status FROM applications a JOIN opportunities o ON o.id=a.opportunity_id
                WHERE a.user_id=%s ORDER BY a.status, o.deadline IS NULL, o.deadline""", (g.user["id"],))
    return render_template("applications.html", rows=attach(rows))


# ---------- admin ----------
def criteria_view(oid):
    rows = q("SELECT criterion,value FROM eligibility_criteria WHERE opportunity_id=%s", (oid,))
    pick = lambda k: [r["value"] for r in rows if r["criterion"] == k]
    return {"states": pick("state"), "levels": pick("education_level"), "courses": ", ".join(pick("course")),
            "income": (pick("max_income") or [""])[0]}

def save_opportunity(oid=None):
    f = request.form
    o = {k: f.get(k, "").strip() for k in ("title", "organization", "description", "official_url", "deadline")}
    o["type"] = f.get("type", "")
    errs = []
    if not (o["title"] and o["organization"] and o["description"]): errs.append("Title, organisation and description are required.")
    if o["type"] not in TYPES: errs.append("Choose a valid type.")
    if not re.match(r"https?://", o["official_url"]): errs.append("Official link must start with http:// or https://.")
    try: dl = date.fromisoformat(o["deadline"]) if o["deadline"] else None
    except ValueError: dl = None; errs.append("Invalid deadline.")
    income = f.get("max_income", "").strip()
    try:
        if income: assert float(income) >= 0
    except (ValueError, AssertionError): errs.append("Maximum income must be a positive number.")
    if errs:
        return None, errs
    args = (o["title"], o["type"], o["organization"], o["description"], dl, o["official_url"])
    if oid:
        run("UPDATE opportunities SET title=%s,type=%s,organization=%s,description=%s,deadline=%s,official_url=%s WHERE id=" + str(int(oid)), args)
    else:
        oid = run("INSERT INTO opportunities (title,type,organization,description,deadline,official_url) VALUES (%s,%s,%s,%s,%s,%s)", args)
    run("DELETE FROM eligibility_criteria WHERE opportunity_id=%s", (oid,))
    rows = [("state", s) for s in f.getlist("states") if s in STATES] + [("education_level", l) for l in f.getlist("levels") if l in LEVELS]
    rows += [("course", c.strip()) for c in f.get("courses", "").split(",") if c.strip()]
    if income: rows.append(("max_income", income))
    for crit, val in rows:
        run("INSERT INTO eligibility_criteria (opportunity_id,criterion,value) VALUES (%s,%s,%s)", (oid, crit, val[:120]))
    return oid, []

@app.route("/admin")
@admin_required
def admin_list():
    return render_template("admin_list.html", opps=q("SELECT * FROM opportunities ORDER BY id DESC"))

@app.route("/admin/new", methods=["GET", "POST"])
@app.route("/admin/<int:oid>/edit", methods=["GET", "POST"])
@admin_required
def admin_form(oid=None):
    if request.method == "POST":
        saved, errs = save_opportunity(oid)
        if saved:
            flash("Opportunity saved.", "success"); return redirect(url_for("admin_list"))
        for e in errs: flash(e, "error")
    o = q("SELECT * FROM opportunities WHERE id=%s", (oid,), one=True) if oid else {}
    if oid and not o: abort(404)
    return render_template("admin_form.html", o=o, c=criteria_view(oid) if oid else criteria_view(0))

@app.route("/admin/<int:oid>/delete", methods=["POST"])
@admin_required
def admin_delete(oid):
    run("DELETE FROM opportunities WHERE id=%s", (oid,))
    flash("Opportunity deleted.", "success")
    return redirect(url_for("admin_list"))


# ---------- CLI ----------
@app.cli.command("create-admin")
@click.option("--name", prompt=True)
@click.option("--email", prompt=True)
@click.password_option()
def create_admin(name, email, password):
    """Create an administrator (or promote an existing user)."""
    email = email.strip().lower()
    if q("SELECT id FROM users WHERE email=%s", (email,), one=True):
        run("UPDATE users SET is_admin=1, password_hash=%s WHERE email=%s", (generate_password_hash(password), email))
    else:
        run("INSERT INTO users (name,email,password_hash,is_admin) VALUES (%s,%s,%s,1)", (name, email, generate_password_hash(password)))
    click.echo(f"Admin ready: {email}")

@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(400)
def err(e):
    return render_template("error.html", e=e), e.code

if __name__ == "__main__":
    app.run(debug=True)
