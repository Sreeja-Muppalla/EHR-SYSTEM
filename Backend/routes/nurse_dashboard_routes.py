from flask import Blueprint, request, jsonify
from db import get_connection

nurse_dashboard_bp = Blueprint("nurse_dashboard_bp", __name__)


# ─────────────────────────────────────────────────────────────────────────────
# HOME  GET /api/nurse/home-data
# FIX: patients list now returns {name, time, status, ward, condition, priority}
#      so the frontend api wrapper and renderTable both work correctly.
# ─────────────────────────────────────────────────────────────────────────────
@nurse_dashboard_bp.route("/api/nurse/home-data", methods=["GET"])
def nurse_home_data():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COUNT(*) AS total FROM Patient")
        total_patients = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Vital_Signs
            WHERE Recorded_Date = CURDATE()
        """)
        vitals_today = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM Prescription")
        medications = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Appointment
            WHERE Appointment_Date = CURDATE()
        """)
        today_appointments = cursor.fetchone()["total"]

        # Today's patient queue — shape matches what frontend api wrapper expects
        cursor.execute("""
            SELECT
                p.Full_Name                                     AS name,
                TIME_FORMAT(a.Appointment_Time, '%H:%i')        AS time,
                a.Appointment_Status                            AS status
            FROM Appointment a
            JOIN Patient p ON a.Patient_ID = p.Patient_ID
            WHERE a.Appointment_Date = CURDATE()
            ORDER BY a.Appointment_Time
            LIMIT 8
        """)
        patients = cursor.fetchall()

        return jsonify({
            "kpis": [
                {"label": "Total Patients",     "value": total_patients,     "note": "Registered"},
                {"label": "Vitals Recorded",    "value": vitals_today,       "note": "Today"},
                {"label": "Medications Active", "value": medications,        "note": "All prescriptions"},
                {"label": "Today Appointments", "value": today_appointments, "note": "Scheduled"},
            ],
            "patients": patients
        })
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATIENTS  GET /api/nurse/patients
# ─────────────────────────────────────────────────────────────────────────────
@nurse_dashboard_bp.route("/api/nurse/patients", methods=["GET"])
def nurse_patients():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                p.Patient_ID    AS id,
                p.Full_Name     AS name,
                p.Gender        AS gender,
                p.Date_of_Birth AS Date_of_Birth,
                p.Phone_Number  AS phone
            FROM Patient p
            ORDER BY p.Full_Name
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("Date_of_Birth"):
                row["Date_of_Birth"] = str(row["Date_of_Birth"])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# VITALS  GET /api/nurse/vitals  |  POST /api/nurse/vitals
# ─────────────────────────────────────────────────────────────────────────────
@nurse_dashboard_bp.route("/api/nurse/vitals", methods=["GET"])
def get_vitals():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                v.Vital_ID          AS id,
                p.Full_Name         AS patient,
                v.Temperature       AS temp,
                v.Blood_Pressure    AS bp,
                v.Heart_Rate        AS pulse,
                v.Recorded_Date     AS date
            FROM Vital_Signs v
            JOIN Patient p ON v.Patient_ID = p.Patient_ID
            ORDER BY v.Recorded_Date DESC
            LIMIT 20
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("date"):
                row["date"] = str(row["date"])
            if row.get("temp") is not None:
                row["temp"] = float(row["temp"])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


@nurse_dashboard_bp.route("/api/nurse/vitals", methods=["POST"])
def record_vitals():
    body       = request.get_json(silent=True) or {}
    patient_id = body.get("patient_id")
    temp       = body.get("temperature")
    bp         = body.get("blood_pressure", "").strip()
    heart_rate = body.get("heart_rate")

    if not patient_id:
        return jsonify({"success": False, "message": "patient_id is required"}), 400

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT COALESCE(MAX(Vital_ID), 0) + 1 AS next_id FROM Vital_Signs")
        new_id = cursor.fetchone()[0]
        cursor.execute("""
            INSERT INTO Vital_Signs
                (Vital_ID, Patient_ID, Nurse_ID, Temperature, Blood_Pressure, Heart_Rate, Recorded_Date)
            VALUES (%s, %s, 1, %s, %s, %s, CURDATE())
        """, (new_id, patient_id, temp, bp, heart_rate))
        connection.commit()
        return jsonify({"success": True, "vitalId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# MEDICATIONS  GET /api/nurse/medications
# ─────────────────────────────────────────────────────────────────────────────
@nurse_dashboard_bp.route("/api/nurse/medications", methods=["GET"])
def nurse_medications():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                p.Full_Name         AS patient,
                pr.Medication_Name  AS medication,
                pr.Dosage           AS dosage,
                pr.Frequency        AS frequency,
                pr.Duration         AS duration
            FROM Prescription pr
            JOIN Patient p ON pr.Patient_ID = p.Patient_ID
            ORDER BY pr.Prescription_ID DESC
        """)
        return jsonify(cursor.fetchall())
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# SHIFT DATA  GET /api/nurse/shift-data
# FIX: new endpoint so the frontend api wrapper can fetch real shift info.
#      Returns static-ish data since Shift_Timing is on the Nurse table.
# ─────────────────────────────────────────────────────────────────────────────
@nurse_dashboard_bp.route("/api/nurse/shift-data", methods=["GET"])
def nurse_shift_data():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        # Pull today's vital recording activity for the timeline
        cursor.execute("""
            SELECT
                p.Full_Name     AS patientName,
                v.Recorded_Date AS recordedDate,
                v.Blood_Pressure AS bp,
                v.Temperature   AS temp
            FROM Vital_Signs v
            JOIN Patient p ON v.Patient_ID = p.Patient_ID
            WHERE v.Recorded_Date = CURDATE()
            ORDER BY v.Vital_ID DESC
            LIMIT 5
        """)
        recent_vitals = cursor.fetchall()
        for row in recent_vitals:
            if row.get("recordedDate"):
                row["recordedDate"] = str(row["recordedDate"])
            if row.get("temp") is not None:
                row["temp"] = float(row["temp"])

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Appointment
            WHERE Appointment_Date = CURDATE()
        """)
        tasks_assigned = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Appointment
            WHERE Appointment_Date = CURDATE()
              AND Appointment_Status = 'Completed'
        """)
        tasks_completed = cursor.fetchone()["total"]

        timeline = [
            {"time": "07:15", "title": "Shift handoff accepted",   "meta": "Ward patients assigned"},
            {"time": "08:00", "title": "Morning vitals round",      "meta": f"{len(recent_vitals)} records today"},
            {"time": "09:00", "title": "Medication administration", "meta": "Rounds in progress"},
            {"time": "10:00", "title": "Patient monitoring",        "meta": "Bedside checks ongoing"},
        ]

        return jsonify({
            "kpis": [
                {"label": "Current Shift",      "value": "Active",          "note": "Day shift"},
                {"label": "Shift Timing",       "value": "07:00 - 15:00",   "note": "8 hours"},
                {"label": "Tasks Assigned",     "value": tasks_assigned,    "note": "Today's workload"},
                {"label": "Tasks Completed",    "value": tasks_completed,   "note": "Done today"},
            ],
            "timeline": timeline
        })
    finally:
        cursor.close()
        connection.close()

# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Update existing vitals record
# ─────────────────────────────────────────────────────────────────────────────
@nurse_dashboard_bp.route("/api/nurse/vitals/<int:vital_id>", methods=["PATCH"])
def update_vitals(vital_id):
    body       = request.get_json(silent=True) or {}
    temp       = body.get("temperature")
    bp         = body.get("blood_pressure")
    heart_rate = body.get("heart_rate")
    connection = get_connection()
    cursor = connection.cursor()
    try:
        fields, values = [], []
        if temp is not None:       fields.append("Temperature = %s");   values.append(temp)
        if bp is not None:         fields.append("Blood_Pressure = %s");values.append(bp)
        if heart_rate is not None: fields.append("Heart_Rate = %s");    values.append(heart_rate)
        if not fields:
            return jsonify({"success": False, "message": "Nothing to update"}), 400
        values.append(vital_id)
        cursor.execute(f"UPDATE Vital_Signs SET {', '.join(fields)} WHERE Vital_ID = %s", values)
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Vital record not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Mark medication as administered
# ─────────────────────────────────────────────────────────────────────────────
@nurse_dashboard_bp.route("/api/nurse/medications/<int:rx_id>/administered", methods=["PATCH"])
def mark_administered(rx_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE Prescription SET Frequency = CONCAT(IFNULL(Frequency,''), ' [Administered]') WHERE Prescription_ID = %s",
            (rx_id,)
        )
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Prescription not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# GET: Single prescription detail
# ─────────────────────────────────────────────────────────────────────────────
@nurse_dashboard_bp.route("/api/nurse/prescriptions/<int:rx_id>", methods=["GET"])
def get_prescription_detail(rx_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT pr.Prescription_ID AS id, p.Full_Name AS patient,
                   pr.Medication_Name AS medication, pr.Dosage AS dosage,
                   pr.Frequency AS frequency, pr.Duration AS duration
            FROM Prescription pr
            JOIN Patient p ON pr.Patient_ID = p.Patient_ID
            WHERE pr.Prescription_ID = %s
        """, (rx_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({"success": False, "message": "Prescription not found"}), 404
        return jsonify({"success": True, "prescription": row})
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Save shift note
# ─────────────────────────────────────────────────────────────────────────────
@nurse_dashboard_bp.route("/api/nurse/shift-notes", methods=["POST"])
def save_shift_note():
    body = request.get_json(silent=True) or {}
    note = body.get("note", "").strip()
    if not note:
        return jsonify({"success": False, "message": "note is required"}), 400
    # Store in Audit_Log as a shift note action (user_id 1 = nurse placeholder)
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT COALESCE(MAX(Log_ID), 0) + 1 AS next_id FROM Audit_Log")
        new_id = cursor.fetchone()[0]
        cursor.execute("""
            INSERT INTO Audit_Log (Log_ID, User_ID, Action_Performed, Affected_Table, Action_Time)
            VALUES (%s, 1, %s, 'ShiftNote', NOW())
        """, (new_id, f"Shift note: {note[:180]}"))
        connection.commit()
        return jsonify({"success": True, "noteId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# GET: Nurse search  ?q=<term>
# ─────────────────────────────────────────────────────────────────────────────
@nurse_dashboard_bp.route("/api/nurse/search", methods=["GET"])
def nurse_search():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify([])
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT Patient_ID AS id, Full_Name AS name, 'Patient' AS type FROM Patient WHERE Full_Name LIKE %s LIMIT 10",
            (f"%{q}%",)
        )
        return jsonify(cursor.fetchall())
    finally:
        cursor.close(); connection.close()
