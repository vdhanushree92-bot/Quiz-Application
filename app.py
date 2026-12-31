from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db, init_db
from functools import wraps
import os
import random

app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY", "development-only-change-this-secret"
)

init_db()


# Login required
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


# Admin required
def admin_required(function):
    @wraps(function)
    @login_required
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access required.")
            return redirect(url_for("home"))
        return function(*args, **kwargs)
    return wrapper


# Index
@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("home"))
    return redirect(url_for("login"))


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not username or not email or len(password) < 8:
            flash("Enter valid details. Password must be at least 8 characters.")
            return redirect(url_for("register"))

        db = get_db()
        try:
            db.execute(
                "INSERT INTO users(username,email,password) VALUES(?,?,?)",
                (username, email, generate_password_hash(password))
            )
            db.commit()
            flash("Registration successful. Please log in.")
            return redirect(url_for("login"))
        except Exception:
            flash("Username or email already exists.")
        finally:
            db.close()

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()
        db.close()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.")

    return render_template("login.html")


# Logout
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# Home
@app.route("/home")
@login_required
def home():
    db = get_db()
    categories = db.execute(
        "SELECT * FROM categories ORDER BY name"
    ).fetchall()
    db.close()

    return render_template("home.html", categories=categories)


# User Dashboard - Vaishnavi's task
@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()

    categories = db.execute(
        "SELECT * FROM categories ORDER BY name"
    ).fetchall()

    db.close()

    return render_template(
        "dashboard.html",
        categories=categories
    )


# Quiz
@app.route("/quiz/<int:category_id>")
@login_required
def quiz(category_id):
    db = get_db()

    category = db.execute(
        "SELECT * FROM categories WHERE id=?",
        (category_id,)
    ).fetchone()

    questions = db.execute(
        "SELECT id,question,option_a,option_b,option_c,option_d "
        "FROM questions WHERE category_id=?",
        (category_id,)
    ).fetchall()

    db.close()

    if not category or not questions:
        flash("No questions available in this category.")
        return redirect(url_for("home"))

    questions = list(questions)
    random.shuffle(questions)

    return render_template(
        "quiz.html",
        category=category,
        questions=questions
    )


# Submit Quiz
@app.route("/submit/<int:category_id>", methods=["POST"])
@login_required
def submit(category_id):
    db = get_db()

    questions = db.execute(
        "SELECT id,correct_answer FROM questions WHERE category_id=?",
        (category_id,)
    ).fetchall()

    category = db.execute(
        "SELECT * FROM categories WHERE id=?",
        (category_id,)
    ).fetchone()

    if not category or not questions:
        db.close()
        flash("Quiz is unavailable.")
        return redirect(url_for("home"))

    score = 0

    for question in questions:
        answer = request.form.get(str(question["id"]), "")
        if answer == question["correct_answer"]:
            score += 1

    db.execute(
        "INSERT INTO results(user_id,category_id,score,total) "
        "VALUES(?,?,?,?)",
        (session["user_id"], category_id, score, len(questions))
    )

    db.commit()
    db.close()

    return render_template(
        "result.html",
        score=score,
        total=len(questions),
        category=category
    )


# Quiz History
@app.route("/history")
@login_required
def history():
    db = get_db()

    results = db.execute("""
        SELECT results.*, categories.name
        FROM results
        JOIN categories ON categories.id=results.category_id
        WHERE user_id=?
        ORDER BY date DESC
    """, (session["user_id"],)).fetchall()

    db.close()

    return render_template("history.html", results=results)


# Admin Dashboard
@app.route("/admin")
@admin_required
def admin():
    db = get_db()

    categories = db.execute(
        "SELECT * FROM categories ORDER BY name"
    ).fetchall()

    questions = db.execute("""
        SELECT questions.*, categories.name
        FROM questions
        JOIN categories ON categories.id=questions.category_id
        ORDER BY questions.id DESC
    """).fetchall()

    db.close()

    return render_template(
        "admin.html",
        categories=categories,
        questions=questions
    )


# Add Question
@app.route("/admin/add", methods=["POST"])
@admin_required
def add_question():
    db = get_db()

    try:
        db.execute("""
            INSERT INTO questions(
                category_id,question,option_a,option_b,
                option_c,option_d,correct_answer
            ) VALUES(?,?,?,?,?,?,?)
        """, (
            request.form["category_id"],
            request.form["question"],
            request.form["option_a"],
            request.form["option_b"],
            request.form["option_c"],
            request.form["option_d"],
            request.form["correct_answer"]
        ))

        db.commit()
        flash("Question added successfully.")

    except Exception:
        flash("Could not add question. Check the entered details.")

    finally:
        db.close()

    return redirect(url_for("admin"))


# Delete Question
@app.route("/admin/delete/<int:question_id>", methods=["POST"])
@admin_required
def delete_question(question_id):
    db = get_db()

    db.execute(
        "DELETE FROM questions WHERE id=?",
        (question_id,)
    )

    db.commit()
    db.close()

    flash("Question deleted.")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)