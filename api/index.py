import os
import secrets
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
from functools import wraps

import psycopg
from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from psycopg.rows import dict_row
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "local-development-key-change-me")


def db_connection():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL belum diatur. Salin .env.example menjadi .env dan isi koneksi Supabase.")
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=10)


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def check_csrf():
    if request.method == "POST":
        expected = session.get("csrf_token", "")
        submitted = request.form.get("csrf_token", "")
        if not expected or not secrets.compare_digest(expected, submitted):
            abort(400, "Form kedaluwarsa. Muat ulang halaman lalu coba lagi.")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Silakan masuk terlebih dahulu.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.get("/")
def home():
    return redirect(url_for("dashboard" if "user_id" in session else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with db_connection() as conn:
            user = conn.execute(
                "SELECT id, username, full_name, password_hash FROM users WHERE username = %s",
                (username,),
            ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            csrf_token()
            return redirect(url_for("dashboard"))
        flash("Username atau password tidak sesuai.", "danger")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        full_name = request.form.get("full_name", "").strip()
        password = request.form.get("password", "")
        confirmation = request.form.get("password_confirmation", "")
        if len(username) < 3 or len(username) > 40:
            flash("Username harus terdiri dari 3-40 karakter.", "danger")
        elif not full_name or len(full_name) > 120:
            flash("Nama lengkap wajib diisi (maksimal 120 karakter).", "danger")
        elif len(password) < 8:
            flash("Password harus minimal 8 karakter.", "danger")
        elif password != confirmation:
            flash("Konfirmasi password tidak sama.", "danger")
        else:
            try:
                with db_connection() as conn:
                    conn.execute(
                        "INSERT INTO users (username, password_hash, full_name) VALUES (%s, %s, %s)",
                        (username, generate_password_hash(password), full_name),
                    )
                flash("Akun berhasil dibuat. Silakan masuk.", "success")
                return redirect(url_for("login"))
            except psycopg.errors.UniqueViolation:
                flash("Username sudah digunakan. Silakan pilih username lain.", "danger")
    return render_template("register.html")


@app.post("/logout")
@login_required
def logout():
    session.clear()
    flash("Anda sudah keluar.", "success")
    return redirect(url_for("login"))


@app.get("/dashboard")
@login_required
def dashboard():
    jakarta = ZoneInfo("Asia/Jakarta")
    today = datetime.now(jakarta).date()
    first_day = today - timedelta(days=6)
    first_moment = datetime.combine(first_day, time.min, tzinfo=jakarta)

    with db_connection() as conn:
        students = conn.execute("SELECT * FROM mahasiswa ORDER BY id DESC").fetchall()
        total_students = conn.execute("SELECT COUNT(*) AS total FROM mahasiswa").fetchone()["total"]
        total_users = conn.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"]
        new_today = conn.execute(
            "SELECT COUNT(*) AS total FROM users WHERE (created_at AT TIME ZONE 'Asia/Jakarta')::date = %s",
            (today,),
        ).fetchone()["total"]
        new_last_7_days = conn.execute(
            "SELECT COUNT(*) AS total FROM users WHERE created_at >= %s",
            (first_moment,),
        ).fetchone()["total"]
        daily_rows = conn.execute(
            """SELECT (created_at AT TIME ZONE 'Asia/Jakarta')::date AS day, COUNT(*) AS total
               FROM users WHERE created_at >= %s
               GROUP BY day ORDER BY day""",
            (first_moment,),
        ).fetchall()
        recent_users = conn.execute(
            "SELECT full_name, username, created_at FROM users ORDER BY created_at DESC LIMIT 5"
        ).fetchall()

    for user in recent_users:
        created_at = user["created_at"]
        user["created_at_wib"] = created_at.astimezone(jakarta).strftime("%d %b %Y, %H:%M") if created_at else "—"

    counts_by_day = {row["day"]: row["total"] for row in daily_rows}
    chart_labels = [(first_day + timedelta(days=offset)).strftime("%d %b") for offset in range(7)]
    chart_values = [counts_by_day.get(first_day + timedelta(days=offset), 0) for offset in range(7)]
    return render_template(
        "dashboard.html",
        students=students,
        total=total_students,
        total_users=total_users,
        new_today=new_today,
        new_last_7_days=new_last_7_days,
        old_users=max(total_users - new_last_7_days, 0),
        chart_labels=chart_labels,
        chart_values=chart_values,
        recent_users=recent_users,
        today_label=f"{['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu'][today.weekday()]}, {today.day} {['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'][today.month - 1]} {today.year}",
    )


def student_values():
    return tuple(request.form.get(key, "").strip() for key in ("nim", "nama", "program_studi", "email"))


def validate_student(values):
    nim, nama, program_studi, email = values
    if not nim or len(nim) > 30:
        return "NIM wajib diisi (maksimal 30 karakter)."
    if not nama or len(nama) > 120:
        return "Nama wajib diisi (maksimal 120 karakter)."
    if not program_studi or len(program_studi) > 120:
        return "Program studi wajib diisi (maksimal 120 karakter)."
    if len(email) > 254 or (email and ("@" not in email or " " in email)):
        return "Format email tidak valid."
    return None


@app.post("/mahasiswa/tambah")
@login_required
def add_student():
    values = student_values()
    error = validate_student(values)
    if error:
        flash(error, "danger")
    else:
        try:
            with db_connection() as conn:
                conn.execute("INSERT INTO mahasiswa (nim, nama, program_studi, email) VALUES (%s, %s, %s, %s)", values)
            flash("Data mahasiswa berhasil ditambahkan.", "success")
        except psycopg.errors.UniqueViolation:
            flash("NIM tersebut sudah terdaftar.", "danger")
    return redirect(url_for("dashboard"))


@app.post("/mahasiswa/<int:student_id>/ubah")
@login_required
def edit_student(student_id):
    values = student_values()
    error = validate_student(values)
    if error:
        flash(error, "danger")
    else:
        try:
            with db_connection() as conn:
                result = conn.execute(
                    "UPDATE mahasiswa SET nim=%s, nama=%s, program_studi=%s, email=%s WHERE id=%s",
                    (*values, student_id),
                )
            flash("Data mahasiswa berhasil diperbarui." if result.rowcount else "Data tidak ditemukan.", "success" if result.rowcount else "warning")
        except psycopg.errors.UniqueViolation:
            flash("NIM tersebut sudah dipakai mahasiswa lain.", "danger")
    return redirect(url_for("dashboard"))


@app.post("/mahasiswa/<int:student_id>/hapus")
@login_required
def delete_student(student_id):
    with db_connection() as conn:
        result = conn.execute("DELETE FROM mahasiswa WHERE id=%s", (student_id,))
    flash("Data mahasiswa berhasil dihapus." if result.rowcount else "Data tidak ditemukan.", "success" if result.rowcount else "warning")
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    app.run(debug=True)
