from flask import Blueprint, request, jsonify
from db import get_connection

receptionist_dashboard_bp = Blueprint("receptionist_dashboard_bp", __name__)


# ─────────────────────────────────────────────────────────────────────────────
# HOME  GET /api/reception/home-data
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/home-data", methods=["GET"])
def reception_home_data():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT COUNT(*) AS total FROM Appointment
            WHERE Appointment_Date = CURDATE()
        """)
        today_appointments = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM Patient")
        total_patients = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Billing
            WHERE Payment_Status = 'Pending'
        """)
        pending_billing = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Appointment
            WHERE Appointment_Date = CURDATE()
              AND Appointment_Status IN ('Confirmed', 'Waiting', 'Scheduled')
        """)
        waiting_patients = cursor.fetchone()["total"]

        # Today's check-in list
        cursor.execute("""
            SELECT
                p.Full_Name                                 AS patient,
                TIME_FORMAT(a.Appointment_Time, '%H:%i')    AS time,
                d.Full_Name                                 AS doctor,
                a.Appointment_Status                        AS status
            FROM Appointment a
            JOIN Patient p ON a.Patient_ID = p.Patient_ID
            JOIN Doctor  d ON a.Doctor_ID  = d.Doctor_ID
            WHERE a.Appointment_Date = CURDATE()
            ORDER BY a.Appointment_Time
            LIMIT 10
        """)
        checkins = cursor.fetchall()

        return jsonify({
            "kpis": [
                {"label": "Today Appointments", "value": today_appointments, "note": "Scheduled today"},
                {"label": "Total Patients",     "value": total_patients,     "note": "Registered"},
                {"label": "Pending Billing",    "value": pending_billing,    "note": "Awaiting payment"},
                {"label": "Waiting Patients",   "value": waiting_patients,   "note": "In queue now"},
            ],
            "checkins": checkins
        })
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATIENTS  GET /api/reception/patients   |   POST /api/reception/patients
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/patients", methods=["GET"])
def reception_patients():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                p.Patient_ID                                        AS id,
                p.Full_Name                                         AS name,
                TIMESTAMPDIFF(YEAR, p.Date_of_Birth, CURDATE())     AS age,
                p.Gender                                            AS gender,
                p.Phone_Number                                      AS phone,
                p.Registration_Date                                 AS registered
            FROM Patient p
            ORDER BY p.Registration_Date DESC
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("registered"):
                row["registered"] = str(row["registered"])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


@receptionist_dashboard_bp.route("/api/reception/patients", methods=["POST"])
def register_patient():
    body = request.get_json(silent=True) or {}
    name     = body.get("name", "").strip()
    gender   = body.get("gender", "").strip()
    dob      = body.get("dob", "").strip()
    blood    = body.get("blood_group", "").strip()
    phone    = body.get("phone", "").strip()
    address  = body.get("address", "").strip()

    if not name or not phone:
        return jsonify({"success": False, "message": "name and phone are required"}), 400

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT COALESCE(MAX(Patient_ID), 0) + 1 AS next_id FROM Patient")
        new_id = cursor.fetchone()[0]

        cursor.execute("""
            INSERT INTO Patient
                (Patient_ID, Full_Name, Gender, Date_of_Birth,
                 Blood_Group, Phone_Number, Address, Registration_Date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, CURDATE())
        """, (new_id, name, gender, dob or None, blood, phone, address))
        connection.commit()
        return jsonify({"success": True, "patientId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# APPOINTMENTS  GET /api/reception/appointments   |   POST
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/appointments", methods=["GET"])
def reception_appointments():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                a.Appointment_ID                                    AS id,
                p.Full_Name                                         AS patient,
                CONCAT(a.Appointment_Date, ' ', 
                       TIME_FORMAT(a.Appointment_Time,'%H:%i'))     AS time,
                d.Full_Name                                         AS doctor,
                a.Appointment_Status                                AS status,
                a.Reason_For_Visit                                  AS reason
            FROM Appointment a
            JOIN Patient p ON a.Patient_ID = p.Patient_ID
            JOIN Doctor  d ON a.Doctor_ID  = d.Doctor_ID
            ORDER BY a.Appointment_Date DESC, a.Appointment_Time DESC
        """)
        rows = cursor.fetchall()
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


@receptionist_dashboard_bp.route("/api/reception/appointments", methods=["POST"])
def book_appointment():
    body = request.get_json(silent=True) or {}
    patient_id  = body.get("patient_id")
    doctor_id   = body.get("doctor_id")
    appt_date   = body.get("date", "").strip()
    appt_time   = body.get("time", "").strip()
    reason      = body.get("reason", "").strip()

    if not patient_id or not doctor_id or not appt_date or not appt_time:
        return jsonify({"success": False,
                        "message": "patient_id, doctor_id, date, and time are required"}), 400

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT COALESCE(MAX(Appointment_ID), 0) + 1 AS next_id FROM Appointment")
        new_id = cursor.fetchone()[0]

        cursor.execute("""
            INSERT INTO Appointment
                (Appointment_ID, Patient_ID, Doctor_ID,
                 Appointment_Date, Appointment_Time,
                 Appointment_Status, Reason_For_Visit)
            VALUES (%s, %s, %s, %s, %s, 'Scheduled', %s)
        """, (new_id, patient_id, doctor_id, appt_date, appt_time, reason))
        connection.commit()
        return jsonify({"success": True, "appointmentId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# BILLING  GET /api/reception/billing
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/billing", methods=["GET"])
def reception_billing():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                b.Bill_ID           AS id,
                p.Full_Name         AS patient,
                b.Total_Amount      AS amount,
                b.Payment_Status    AS status,
                b.Billing_Date      AS date
            FROM Billing b
            JOIN Patient p ON b.Patient_ID = p.Patient_ID
            ORDER BY b.Billing_Date DESC
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("date"):
                row["date"] = str(row["date"])
            if row.get("amount") is not None:
                row["amount"] = float(row["amount"])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# Generic lookup endpoints used by the New Appointment form
# GET /api/patients   GET /api/doctors
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/patients", methods=["GET"])
def list_patients():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT Patient_ID AS id, Full_Name AS name FROM Patient ORDER BY Full_Name")
        return jsonify(cursor.fetchall())
    finally:
        cursor.close()
        connection.close()


@receptionist_dashboard_bp.route("/api/doctors", methods=["GET"])
def list_doctors():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT Doctor_ID AS id, Full_Name AS name, Specialization FROM Doctor ORDER BY Full_Name")
        return jsonify(cursor.fetchall())
    finally:
        cursor.close()
        connection.close()

# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Update patient demographics
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/patients/<int:patient_id>/demographics", methods=["PATCH"])
def update_demographics(patient_id):
    body    = request.get_json(silent=True) or {}
    name    = body.get("name", "").strip()
    gender  = body.get("gender", "").strip()
    dob     = body.get("dob", "").strip()
    blood   = body.get("blood_group", "").strip()
    connection = get_connection()
    cursor = connection.cursor()
    try:
        fields, values = [], []
        if name:   fields.append("Full_Name = %s");    values.append(name)
        if gender: fields.append("Gender = %s");       values.append(gender)
        if dob:    fields.append("Date_of_Birth = %s");values.append(dob)
        if blood:  fields.append("Blood_Group = %s");  values.append(blood)
        if not fields:
            return jsonify({"success": False, "message": "Nothing to update"}), 400
        values.append(patient_id)
        cursor.execute(f"UPDATE Patient SET {', '.join(fields)} WHERE Patient_ID = %s", values)
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Patient not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Update patient contact info
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/patients/<int:patient_id>/contact", methods=["PATCH"])
def update_contact(patient_id):
    body    = request.get_json(silent=True) or {}
    phone   = body.get("phone", "").strip()
    address = body.get("address", "").strip()
    connection = get_connection()
    cursor = connection.cursor()
    try:
        fields, values = [], []
        if phone:   fields.append("Phone_Number = %s"); values.append(phone)
        if address: fields.append("Address = %s");      values.append(address)
        if not fields:
            return jsonify({"success": False, "message": "Nothing to update"}), 400
        values.append(patient_id)
        cursor.execute(f"UPDATE Patient SET {', '.join(fields)} WHERE Patient_ID = %s", values)
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Patient not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Reschedule appointment
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/appointments/<int:appt_id>/reschedule", methods=["PATCH"])
def reschedule_appointment(appt_id):
    body      = request.get_json(silent=True) or {}
    new_date  = body.get("date", "").strip()
    new_time  = body.get("time", "").strip()
    connection = get_connection()
    cursor = connection.cursor()
    try:
        fields, values = [], []
        if new_date: fields.append("Appointment_Date = %s"); values.append(new_date)
        if new_time: fields.append("Appointment_Time = %s"); values.append(new_time)
        if not fields:
            return jsonify({"success": False, "message": "date or time required"}), 400
        values.append(appt_id)
        cursor.execute(f"UPDATE Appointment SET {', '.join(fields)} WHERE Appointment_ID = %s", values)
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Appointment not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Cancel appointment
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/appointments/<int:appt_id>/cancel", methods=["PATCH"])
def cancel_appointment(appt_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE Appointment SET Appointment_Status = 'Cancelled' WHERE Appointment_ID = %s",
            (appt_id,)
        )
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Appointment not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Appointment status update (Arrived / Confirmed / In-Progress)
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/appointments/<int:appt_id>/status", methods=["PATCH"])
def update_appointment_status(appt_id):
    body   = request.get_json(silent=True) or {}
    status = body.get("status", "").strip()
    if not status:
        return jsonify({"success": False, "message": "status is required"}), 400
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE Appointment SET Appointment_Status = %s WHERE Appointment_ID = %s",
            (status, appt_id)
        )
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Appointment not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# GET: Billing record status
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/billing/<int:bill_id>", methods=["GET"])
def get_billing_detail(bill_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT b.Bill_ID AS id, p.Full_Name AS patient,
                   b.Total_Amount AS amount, b.Payment_Status AS status,
                   b.Billing_Date AS date
            FROM Billing b
            JOIN Patient p ON b.Patient_ID = p.Patient_ID
            WHERE b.Bill_ID = %s
        """, (bill_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({"success": False, "message": "Bill not found"}), 404
        if row.get("date"):   row["date"]   = str(row["date"])
        if row.get("amount"): row["amount"] = float(row["amount"])
        return jsonify({"success": True, "bill": row})
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# GET: Reception search  ?q=<term>
# ─────────────────────────────────────────────────────────────────────────────
@receptionist_dashboard_bp.route("/api/reception/search", methods=["GET"])
def reception_search():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify([])
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT Patient_ID AS id, Full_Name AS name, 'Patient' AS type FROM Patient WHERE Full_Name LIKE %s
            UNION
            SELECT Doctor_ID, Full_Name, 'Doctor' FROM Doctor WHERE Full_Name LIKE %s
            LIMIT 10
        """, (f"%{q}%", f"%{q}%"))
        return jsonify(cursor.fetchall())
    finally:
        cursor.close(); connection.close()
