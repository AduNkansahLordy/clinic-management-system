"""
app.py
Main Flask application for the Clinic Management System.

Research context: Design and implementation of a web-based clinic
management system for small healthcare facilities (patient registration,
appointment scheduling, electronic medical records and billing).
"""

from functools import wraps
from datetime import datetime

from flask import Flask, request, jsonify, session, render_template, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash

from database import get_db, init_db

app = Flask(__name__)
init_db()
app.secret_key = "clinic-management-system-secret-key-2026-change-in-production"
app.config["SESSION_COOKIE_HTTPONLY"] = True

init_db()


# --------------------------------------------------------------------------
# Helpers / decorators
# --------------------------------------------------------------------------

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"success": False, "message": "Authentication required. Please sign in."}), 401
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"success": False, "message": "Authentication required. Please sign in."}), 401
        if session.get("role") != "Administrator":
            return jsonify({"success": False, "message": "Administrator access required."}), 403
        return f(*args, **kwargs)
    return wrapper


def row_to_dict(row):
    return dict(row) if row is not None else None


def rows_to_list(rows):
    return [dict(r) for r in rows]


# --------------------------------------------------------------------------
# Page routes (server-rendered shells; data is loaded client-side via API)
# --------------------------------------------------------------------------

@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard_page"))
    return redirect(url_for("login_page"))


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/verify-admin")
def verify_admin_page():
    return render_template("verify_admin.html")


@app.route("/signup")
def signup_page():
    return render_template("signup.html")


@app.route("/dashboard")
def dashboard_page():
    return render_template("dashboard.html")


@app.route("/patients")
def patients_page():
    return render_template("patients.html")


@app.route("/appointments")
def appointments_page():
    return render_template("appointments.html")


@app.route("/records")
def records_page():
    return render_template("records.html")


@app.route("/billing")
def billing_page():
    return render_template("billing.html")


@app.route("/about")
def about_page():
    return render_template("about.html")


# --------------------------------------------------------------------------
# Auth API
# --------------------------------------------------------------------------

@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required."}), 400

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()

    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"success": False, "message": "Invalid username or password."}), 401

    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["full_name"] = user["full_name"]
    session["role"] = user["role"]

    return jsonify({
        "success": True,
        "message": "Signed in successfully.",
        "user": {
            "username": user["username"],
            "full_name": user["full_name"],
            "role": user["role"],
        },
    })


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"success": True, "message": "Signed out successfully."})


@app.route("/api/session", methods=["GET"])
def api_session():
    if "user_id" not in session:
        return jsonify({"authenticated": False})
    return jsonify({
        "authenticated": True,
        "user": {
            "username": session.get("username"),
            "full_name": session.get("full_name"),
            "role": session.get("role"),
        },
        "admin_verified": bool(session.get("admin_verified")),
    })


@app.route("/api/verify-admin", methods=["POST"])
def api_verify_admin():
    """
    Confirms that the person requesting to sign up a new member is the
    administrator. On success, a short-lived flag is placed in the
    session that unlocks the sign-up page.
    """
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"success": False, "message": "Username and password are required."}), 400

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()

    if user is None or not check_password_hash(user["password_hash"], password) or user["role"] != "Administrator":
        return jsonify({"success": False, "message": "These credentials do not belong to an administrator."}), 403

    session["admin_verified"] = True
    session["admin_username"] = user["username"]
    return jsonify({"success": True, "message": "Administrator confirmed."})


@app.route("/api/signup", methods=["POST"])
def api_signup():
    """
    Registers a new staff member. Only reachable when the current
    session has been flagged as admin-verified via /api/verify-admin.
    """
    if not session.get("admin_verified"):
        return jsonify({"success": False, "message": "Administrator verification is required before signing up a new member."}), 403

    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    full_name = (data.get("full_name") or "").strip()
    role = (data.get("role") or "").strip()
    email = (data.get("email") or "").strip()

    if not all([username, password, full_name, role]):
        return jsonify({"success": False, "message": "Full name, username, role and password are all required."}), 400

    if role not in ("Administrator", "Doctor", "Nurse", "Receptionist"):
        return jsonify({"success": False, "message": "Invalid role selected."}), 400

    if len(password) < 6:
        return jsonify({"success": False, "message": "Password must be at least 6 characters long."}), 400

    conn = get_db()
    existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
    if existing is not None:
        conn.close()
        return jsonify({"success": False, "message": "That username is already taken."}), 409

    conn.execute(
        """INSERT INTO users (username, password_hash, full_name, role, email)
           VALUES (?, ?, ?, ?, ?)""",
        (username, generate_password_hash(password), full_name, role, email),
    )
    conn.commit()
    conn.close()

    return jsonify({"success": True, "message": "New member account created successfully."})


# --------------------------------------------------------------------------
# Dashboard summary API
# --------------------------------------------------------------------------

@app.route("/api/dashboard-stats", methods=["GET"])
@login_required
def api_dashboard_stats():
    conn = get_db()
    total_patients = conn.execute("SELECT COUNT(*) c FROM patients").fetchone()["c"]
    today = datetime.now().strftime("%Y-%m-%d")
    today_appointments = conn.execute(
        "SELECT COUNT(*) c FROM appointments WHERE appointment_date = ?", (today,)
    ).fetchone()["c"]
    upcoming_appointments = conn.execute(
        "SELECT COUNT(*) c FROM appointments WHERE appointment_date >= ? AND status = 'Scheduled'", (today,)
    ).fetchone()["c"]
    unpaid_bills = conn.execute(
        "SELECT COUNT(*) c FROM billing WHERE status != 'Paid'"
    ).fetchone()["c"]
    revenue = conn.execute(
        "SELECT COALESCE(SUM(amount),0) s FROM billing WHERE status = 'Paid'"
    ).fetchone()["s"]
    outstanding = conn.execute(
        "SELECT COALESCE(SUM(amount),0) s FROM billing WHERE status != 'Paid'"
    ).fetchone()["s"]
    recent_patients = rows_to_list(
        conn.execute("SELECT * FROM patients ORDER BY id DESC LIMIT 5").fetchall()
    )
    upcoming = rows_to_list(
        conn.execute(
            """SELECT a.*, p.first_name, p.last_name FROM appointments a
               JOIN patients p ON p.id = a.patient_id
               WHERE a.appointment_date >= ? AND a.status = 'Scheduled'
               ORDER BY a.appointment_date ASC, a.appointment_time ASC LIMIT 5""",
            (today,),
        ).fetchall()
    )
    conn.close()

    return jsonify({
        "success": True,
        "stats": {
            "total_patients": total_patients,
            "today_appointments": today_appointments,
            "upcoming_appointments": upcoming_appointments,
            "unpaid_bills": unpaid_bills,
            "revenue": revenue,
            "outstanding": outstanding,
        },
        "recent_patients": recent_patients,
        "upcoming_appointments": upcoming,
    })


# --------------------------------------------------------------------------
# Patients API
# --------------------------------------------------------------------------

@app.route("/api/patients", methods=["GET"])
@login_required
def api_get_patients():
    search = request.args.get("search", "").strip()
    conn = get_db()
    if search:
        like = f"%{search}%"
        rows = conn.execute(
            """SELECT * FROM patients
               WHERE first_name LIKE ? OR last_name LIKE ? OR phone LIKE ? OR email LIKE ?
               ORDER BY id DESC""",
            (like, like, like, like),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM patients ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify({"success": True, "patients": rows_to_list(rows)})


@app.route("/api/patients/<int:patient_id>", methods=["GET"])
@login_required
def api_get_patient(patient_id):
    conn = get_db()
    patient = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    conn.close()
    if patient is None:
        return jsonify({"success": False, "message": "Patient not found."}), 404
    return jsonify({"success": True, "patient": row_to_dict(patient)})


@app.route("/api/patients", methods=["POST"])
@login_required
def api_create_patient():
    data = request.get_json(silent=True) or {}
    required = ["first_name", "last_name"]
    if not all(data.get(f, "").strip() for f in required):
        return jsonify({"success": False, "message": "First name and last name are required."}), 400

    conn = get_db()
    cur = conn.execute(
        """INSERT INTO patients
           (first_name, last_name, date_of_birth, gender, phone, email, address,
            blood_group, allergies, emergency_contact, registered_by)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            data.get("first_name", "").strip(),
            data.get("last_name", "").strip(),
            data.get("date_of_birth", ""),
            data.get("gender", ""),
            data.get("phone", ""),
            data.get("email", ""),
            data.get("address", ""),
            data.get("blood_group", ""),
            data.get("allergies", ""),
            data.get("emergency_contact", ""),
            session.get("full_name", ""),
        ),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"success": True, "message": "Patient registered successfully.", "id": new_id})


@app.route("/api/patients/<int:patient_id>", methods=["PUT"])
@login_required
def api_update_patient(patient_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    existing = conn.execute("SELECT id FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if existing is None:
        conn.close()
        return jsonify({"success": False, "message": "Patient not found."}), 404

    conn.execute(
        """UPDATE patients SET first_name=?, last_name=?, date_of_birth=?, gender=?, phone=?,
           email=?, address=?, blood_group=?, allergies=?, emergency_contact=? WHERE id=?""",
        (
            data.get("first_name", "").strip(),
            data.get("last_name", "").strip(),
            data.get("date_of_birth", ""),
            data.get("gender", ""),
            data.get("phone", ""),
            data.get("email", ""),
            data.get("address", ""),
            data.get("blood_group", ""),
            data.get("allergies", ""),
            data.get("emergency_contact", ""),
            patient_id,
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Patient record updated."})


@app.route("/api/patients/<int:patient_id>", methods=["DELETE"])
@login_required
def api_delete_patient(patient_id):
    conn = get_db()
    conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Patient record deleted."})


# --------------------------------------------------------------------------
# Appointments API
# --------------------------------------------------------------------------

@app.route("/api/appointments", methods=["GET"])
@login_required
def api_get_appointments():
    conn = get_db()
    rows = conn.execute(
        """SELECT a.*, p.first_name, p.last_name FROM appointments a
           JOIN patients p ON p.id = a.patient_id
           ORDER BY a.appointment_date DESC, a.appointment_time DESC"""
    ).fetchall()
    conn.close()
    return jsonify({"success": True, "appointments": rows_to_list(rows)})


@app.route("/api/appointments", methods=["POST"])
@login_required
def api_create_appointment():
    data = request.get_json(silent=True) or {}
    required = ["patient_id", "doctor_name", "appointment_date", "appointment_time"]
    if not all(str(data.get(f, "")).strip() for f in required):
        return jsonify({"success": False, "message": "Patient, doctor, date and time are all required."}), 400

    conn = get_db()
    cur = conn.execute(
        """INSERT INTO appointments (patient_id, doctor_name, appointment_date, appointment_time, reason, notes)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            data.get("patient_id"),
            data.get("doctor_name", "").strip(),
            data.get("appointment_date"),
            data.get("appointment_time"),
            data.get("reason", ""),
            data.get("notes", ""),
        ),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"success": True, "message": "Appointment scheduled successfully.", "id": new_id})


@app.route("/api/appointments/<int:appt_id>", methods=["PUT"])
@login_required
def api_update_appointment(appt_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    existing = conn.execute("SELECT id FROM appointments WHERE id = ?", (appt_id,)).fetchone()
    if existing is None:
        conn.close()
        return jsonify({"success": False, "message": "Appointment not found."}), 404

    conn.execute(
        """UPDATE appointments SET doctor_name=?, appointment_date=?, appointment_time=?,
           reason=?, status=?, notes=? WHERE id=?""",
        (
            data.get("doctor_name", "").strip(),
            data.get("appointment_date"),
            data.get("appointment_time"),
            data.get("reason", ""),
            data.get("status", "Scheduled"),
            data.get("notes", ""),
            appt_id,
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Appointment updated."})


@app.route("/api/appointments/<int:appt_id>", methods=["DELETE"])
@login_required
def api_delete_appointment(appt_id):
    conn = get_db()
    conn.execute("DELETE FROM appointments WHERE id = ?", (appt_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Appointment cancelled and removed."})


# --------------------------------------------------------------------------
# Medical Records API
# --------------------------------------------------------------------------

@app.route("/api/records", methods=["GET"])
@login_required
def api_get_records():
    patient_id = request.args.get("patient_id")
    conn = get_db()
    if patient_id:
        rows = conn.execute(
            """SELECT r.*, p.first_name, p.last_name FROM medical_records r
               JOIN patients p ON p.id = r.patient_id
               WHERE r.patient_id = ? ORDER BY r.visit_date DESC""",
            (patient_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT r.*, p.first_name, p.last_name FROM medical_records r
               JOIN patients p ON p.id = r.patient_id
               ORDER BY r.visit_date DESC"""
        ).fetchall()
    conn.close()
    return jsonify({"success": True, "records": rows_to_list(rows)})


@app.route("/api/records", methods=["POST"])
@login_required
def api_create_record():
    data = request.get_json(silent=True) or {}
    if not data.get("patient_id") or not data.get("visit_date"):
        return jsonify({"success": False, "message": "Patient and visit date are required."}), 400

    conn = get_db()
    cur = conn.execute(
        """INSERT INTO medical_records (patient_id, visit_date, diagnosis, treatment, prescription, doctor_name, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            data.get("patient_id"),
            data.get("visit_date"),
            data.get("diagnosis", ""),
            data.get("treatment", ""),
            data.get("prescription", ""),
            data.get("doctor_name", ""),
            data.get("notes", ""),
        ),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"success": True, "message": "Medical record added.", "id": new_id})


@app.route("/api/records/<int:record_id>", methods=["DELETE"])
@login_required
def api_delete_record(record_id):
    conn = get_db()
    conn.execute("DELETE FROM medical_records WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Medical record deleted."})


# --------------------------------------------------------------------------
# Billing API
# --------------------------------------------------------------------------

@app.route("/api/billing", methods=["GET"])
@login_required
def api_get_billing():
    conn = get_db()
    rows = conn.execute(
        """SELECT b.*, p.first_name, p.last_name FROM billing b
           JOIN patients p ON p.id = b.patient_id
           ORDER BY b.id DESC"""
    ).fetchall()
    conn.close()
    return jsonify({"success": True, "bills": rows_to_list(rows)})


@app.route("/api/billing", methods=["POST"])
@login_required
def api_create_bill():
    data = request.get_json(silent=True) or {}
    if not data.get("patient_id") or not data.get("description") or not data.get("amount"):
        return jsonify({"success": False, "message": "Patient, description and amount are required."}), 400

    conn = get_db()
    cur = conn.execute(
        """INSERT INTO billing (patient_id, description, amount, status, payment_method)
           VALUES (?, ?, ?, ?, ?)""",
        (
            data.get("patient_id"),
            data.get("description", "").strip(),
            float(data.get("amount")),
            data.get("status", "Unpaid"),
            data.get("payment_method", ""),
        ),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return jsonify({"success": True, "message": "Billing entry created.", "id": new_id})


@app.route("/api/billing/<int:bill_id>", methods=["PUT"])
@login_required
def api_update_bill(bill_id):
    data = request.get_json(silent=True) or {}
    conn = get_db()
    existing = conn.execute("SELECT id FROM billing WHERE id = ?", (bill_id,)).fetchone()
    if existing is None:
        conn.close()
        return jsonify({"success": False, "message": "Billing entry not found."}), 404

    conn.execute(
        "UPDATE billing SET description=?, amount=?, status=?, payment_method=? WHERE id=?",
        (
            data.get("description", "").strip(),
            float(data.get("amount")),
            data.get("status", "Unpaid"),
            data.get("payment_method", ""),
            bill_id,
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Billing entry updated."})


@app.route("/api/billing/<int:bill_id>", methods=["DELETE"])
@login_required
def api_delete_bill(bill_id):
    conn = get_db()
    conn.execute("DELETE FROM billing WHERE id = ?", (bill_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Billing entry deleted."})


# --------------------------------------------------------------------------
# Users API (admin only - view staff list)
# --------------------------------------------------------------------------

@app.route("/api/users", methods=["GET"])
@admin_required
def api_get_users():
    conn = get_db()
    rows = conn.execute("SELECT id, username, full_name, role, email, created_at FROM users ORDER BY id ASC").fetchall()
    conn.close()
    return jsonify({"success": True, "users": rows_to_list(rows)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
