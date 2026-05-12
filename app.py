import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, g, flash
from werkzeug.security import generate_password_hash
from functools import wraps

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

app = Flask(__name__)
app.secret_key = "change_this_secret"

def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        is_admin INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        level TEXT NOT NULL,
        duration TEXT NOT NULL,
        rating REAL NOT NULL,
        price TEXT NOT NULL,
        description TEXT NOT NULL,
        what_learn TEXT NOT NULL,
        requirements TEXT NOT NULL,
        instructor TEXT NOT NULL,
        banner TEXT NOT NULL,
        video_url TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS modules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        position INTEGER NOT NULL,
        FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS lessons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        module_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        duration TEXT NOT NULL,
        video_url TEXT NOT NULL,
        content TEXT NOT NULL,
        position INTEGER NOT NULL,
        FOREIGN KEY(module_id) REFERENCES modules(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS progress (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        course_id INTEGER NOT NULL,
        lesson_id INTEGER,
        completed INTEGER DEFAULT 0,
        FOREIGN KEY(user_id) REFERENCES users(id),
        FOREIGN KEY(course_id) REFERENCES courses(id),
        FOREIGN KEY(lesson_id) REFERENCES lessons(id)
    );
    """)
    db.commit()
    seed_data(db)

def seed_data(db):
    admin = db.execute("SELECT id FROM users WHERE email = ?", ("admin@englishpro.test",)).fetchone()
    if admin:
        return

    db.execute(
        "INSERT INTO users (name, email, password, is_admin) VALUES (?, ?, ?, ?)",
        ("Admin EnglishPro", "admin@englishpro.test", generate_password_hash("admin123"), 1),
    )
    db.execute(
        "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
        ("Alumno Demo", "alumno@englishpro.test", generate_password_hash("demo123")),
    )

    courses = [
        (
            "Ingles basico",
            "Beginner",
            "4 semanas",
            4.8,
            "$59",
            "Inicia tu camino con clases estructuradas y progresivas para dominar lo esencial del ingles.",
            "Pronunciacion, vocabulario esencial, gramatica inicial y conversaciones simples.",
            "No necesitas experiencia previa, solo ganas de practicar.",
            "Laura Fernandez",
            "https://images.unsplash.com/photo-1522202176988-66273c2fd55f?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80",
            "https://www.youtube.com/embed/5MgBikgcWnY",
        ),
        (
            "Ingles para negocios",
            "Intermediate",
            "6 semanas",
            4.9,
            "$89",
            "Aprende a comunicarte con confianza en reuniones, presentaciones y correo corporativo.",
            "Reuniones, negociacion, presentaciones, entrevistas y comunicacion corporativa.",
            "Conocimientos basicos de ingles o haber completado el curso inicial.",
            "Carlos Mendoza",
            "https://images.unsplash.com/photo-1551836022-d5d88e9218df?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80",
            "https://www.youtube.com/embed/5MgBikgcWnY",
        ),
        (
            "Ingles conversacional",
            "Intermediate",
            "5 semanas",
            4.7,
            "$79",
            "Domina el ingles hablado con practicas reales y situaciones cotidianas.",
            "Fluidez oral, escucha activa, expresiones comunes y seguridad al conversar.",
            "Nivel basico de ingles y disposicion para practicar en voz alta.",
            "Sofia Ramirez",
            "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80",
            "https://www.youtube.com/embed/5MgBikgcWnY",
        ),
    ]

    for course in courses:
        db.execute(
            "INSERT INTO courses (title, level, duration, rating, price, description, what_learn, requirements, instructor, banner, video_url) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            course,
        )

    db.commit()

    course_rows = db.execute("SELECT id FROM courses ORDER BY id").fetchall()
    for row in course_rows:
        course_id = row["id"]
        module_titles = [
            "Fundamentos",
            "PrÃ¡ctica guiada",
            "Estrategias avanzadas"
        ]
        for pos, title in enumerate(module_titles, start=1):
            db.execute(
                "INSERT INTO modules (course_id, title, position) VALUES (?, ?, ?)",
                (course_id, title, pos),
            )
    db.commit()

    module_rows = db.execute("SELECT id FROM modules ORDER BY id").fetchall()
    for module in module_rows:
        module_id = module["id"]
        for pos in range(1, 4):
            db.execute(
                "INSERT INTO lessons (module_id, title, duration, video_url, content, position) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    module_id,
                    f"Clase {pos}: tÃ³pico clave",
                    "10 min",
                    "https://www.youtube.com/embed/5MgBikgcWnY",
                    "Contenido del curso con enfoque prÃ¡ctico y ejemplos reales.",
                    pos,
                ),
            )
    db.commit()

def ensure_database():
    if not os.path.exists(DB_PATH):
        init_db()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("user_name") and not session.get("user_email"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

def current_user():
    if session.get("user_name") and session.get("user_email"):
        return {
            "id": session.get("user_id"),
            "name": session["user_name"],
            "email": session["user_email"],
            "role": session.get("user_role", "student"),
        }
    return None

def ensure_session_user(name, email, password="demo123"):
    db = get_db()
    user = db.execute("SELECT id, name, email FROM users WHERE email = ?", (email,)).fetchone()
    if not user:
        db.execute(
            "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        db.commit()
        user = db.execute("SELECT id, name, email FROM users WHERE email = ?", (email,)).fetchone()
    return user

@app.route("/")
def home():
    db = get_db()
    featured = db.execute("SELECT * FROM courses ORDER BY rating DESC LIMIT 4").fetchall()
    return render_template("home.html", featured=featured, user=current_user())

@app.route("/courses")
def courses():
    db = get_db()
    courses = db.execute("SELECT * FROM courses ORDER BY id").fetchall()
    return render_template("courses.html", courses=courses, user=current_user())

@app.route("/course/<int:course_id>")
def course_detail(course_id):
    db = get_db()
    course = db.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
    if not course:
        return redirect(url_for("courses"))
    modules = db.execute("SELECT * FROM modules WHERE course_id = ? ORDER BY position", (course_id,)).fetchall()
    return render_template("course_detail.html", course=course, modules=modules, user=current_user())

@app.route("/enroll/<int:course_id>")
def enroll(course_id):
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    db = get_db()
    exists = db.execute(
        "SELECT 1 FROM progress WHERE user_id = ? AND course_id = ?",
        (user["id"], course_id),
    ).fetchone()
    if not exists:
        db.execute(
            "INSERT INTO progress (user_id, course_id, completed) VALUES (?, ?, 0)",
            (user["id"], course_id),
        )
        db.commit()
    return redirect(url_for("dashboard"))

@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    if not user:
        return redirect(url_for("login"))

    db = get_db()
    enrolled = db.execute(
        "SELECT c.*, p.completed FROM courses c JOIN progress p ON c.id = p.course_id WHERE p.user_id = ?",
        (user["id"],),
    ).fetchall()
    courses = db.execute("SELECT * FROM courses ORDER BY rating DESC LIMIT 3").fetchall()
    return render_template("dashboard.html", user=user, enrolled=enrolled, courses=courses)

@app.route("/teacher")
@login_required
def teacher_dashboard():
    user = current_user()
    db = get_db()
    my_courses = db.execute("SELECT * FROM courses ORDER BY id DESC LIMIT 3").fetchall()
    total_courses = db.execute("SELECT COUNT(*) AS total FROM courses").fetchone()["total"]
    return render_template(
        "teacher_dashboard.html",
        user=user,
        my_courses=my_courses,
        total_courses=total_courses,
        total_students=128,
    )

@app.route("/teacher/courses")
@login_required
def my_courses():
    user = current_user()
    db = get_db()
    courses = db.execute("SELECT * FROM courses ORDER BY id DESC").fetchall()
    return render_template("my_courses.html", user=user, courses=courses)

@app.route("/teacher/course/new", methods=["GET", "POST"])
@login_required
def create_course():
    user = current_user()
    if request.method == "POST":
        db = get_db()
        title = request.form.get("title", "Curso nuevo")
        description = request.form.get("description", "")
        level = request.form.get("level", "Principiante")
        price = request.form.get("price", "$49")
        banner = request.form.get("thumbnail") or "https://images.unsplash.com/photo-1523240795612-9a054b0db644?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80"
        category = request.form.get("category", "General").title()
        db.execute(
            """INSERT INTO courses (title, level, duration, rating, price, description, what_learn, requirements, instructor, banner, video_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                title,
                level,
                "4 semanas",
                4.8,
                price,
                description,
                f"Fundamentos de {category}, ejercicios practicos y proyecto final.",
                "Ganas de aprender y acceso a internet.",
                user["name"],
                banner,
                "https://www.youtube.com/embed/5MgBikgcWnY",
            ),
        )
        db.commit()
        flash("Curso creado correctamente para la demo.", "success")
        return redirect(url_for("teacher_dashboard"))
    return render_template("create_course.html", user=user)

@app.route("/player/<int:course_id>/<int:lesson_id>")
def player(course_id, lesson_id):
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    db = get_db()
    lesson = db.execute(
        "SELECT l.*, m.title as module_title FROM lessons l JOIN modules m ON l.module_id = m.id WHERE l.id = ? AND m.course_id = ?",
        (lesson_id, course_id),
    ).fetchone()
    if not lesson:
        return redirect(url_for("dashboard"))
    modules = db.execute(
        "SELECT m.*, COUNT(l.id) as lessons_count FROM modules m LEFT JOIN lessons l ON l.module_id = m.id WHERE m.course_id = ? GROUP BY m.id ORDER BY m.position",
        (course_id,),
    ).fetchall()
    lessons = db.execute(
        "SELECT l.* FROM lessons l JOIN modules m ON l.module_id = m.id WHERE m.course_id = ? ORDER BY m.position, l.position",
        (course_id,),
    ).fetchall()
    return render_template("player.html", lesson=lesson, modules=modules, lessons=lessons, user=user, course_id=course_id)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        session.clear()
        name = request.form.get("name", "Usuario")
        email = request.form.get("email", "")
        user = ensure_session_user(name, email, request.form.get("password", "demo123"))
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["user_email"] = user["email"]
        session["user_role"] = "student"
        return redirect(url_for("dashboard"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        session.clear()
        email = request.form.get("email", "")
        user = ensure_session_user(email or "Usuario", email)
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["user_email"] = user["email"]
        session["user_role"] = "student"
        return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("home"))

def admin_required():
    user = current_user()
    if not user or user["is_admin"] == 0:
        return redirect(url_for("login"))
    return user

@app.route("/admin")
def admin_panel():
    user = admin_required()
    db = get_db()
    courses = db.execute("SELECT * FROM courses ORDER BY id DESC").fetchall()
    return render_template("admin_courses.html", user=user, courses=courses)

@app.route("/admin/course/new", methods=["GET", "POST"])
@app.route("/admin/course/<int:course_id>/edit", methods=["GET", "POST"])
def admin_course_form(course_id=None):
    user = admin_required()
    db = get_db()
    course = None
    if course_id:
        course = db.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
        if not course:
            return redirect(url_for("admin_panel"))

    if request.method == "POST":
        payload = {
            "title": request.form["title"],
            "level": request.form["level"],
            "duration": request.form["duration"],
            "rating": float(request.form["rating"]),
            "price": request.form["price"],
            "description": request.form["description"],
            "what_learn": request.form["what_learn"],
            "requirements": request.form["requirements"],
            "instructor": request.form["instructor"],
            "banner": request.form["banner"],
            "video_url": request.form["video_url"],
        }
        if course:
            db.execute(
                """UPDATE courses SET title=?, level=?, duration=?, rating=?, price=?, description=?, what_learn=?, requirements=?, instructor=?, banner=?, video_url=? WHERE id=?""",
                (*payload.values(), course_id),
            )
        else:
            db.execute(
                """INSERT INTO courses (title, level, duration, rating, price, description, what_learn, requirements, instructor, banner, video_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                tuple(payload.values()),
            )
        db.commit()
        return redirect(url_for("admin_panel"))

    return render_template("admin_course_form.html", user=user, course=course)

@app.route("/admin/course/<int:course_id>/delete", methods=["POST"])
def admin_course_delete(course_id):
    user = admin_required()
    db = get_db()
    db.execute("DELETE FROM courses WHERE id = ?", (course_id,))
    db.commit()
    return redirect(url_for("admin_panel"))

if __name__ == "__main__":
    with app.app_context():
        ensure_database()
    app.run(debug=True)
