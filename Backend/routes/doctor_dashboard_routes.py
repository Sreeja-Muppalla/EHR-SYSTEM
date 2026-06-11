from flask import Blueprint, request, jsonify
from db import get_connection

doctor_dashboard_bp = Blueprint("doctor_dashboard_bp", __name__)

CURRENT_DOCTOR_ID = 1


# ─────────────────────────────────────────────────────────────────────────────
# HOME  GET /api/doctor/home-data
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/home-data", methods=["GET"])
def get_home_data():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COUNT(*) AS total FROM Patient")
        total_patients = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM Appointment")
        total_appointments = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Appointment
            WHERE Appointment_Status = 'Completed'
        """)
        completed = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Appointment
            WHERE Appointment_Status = 'Missed'
        """)
        missed = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT
                p.Full_Name                                    AS patient,
                TIME_FORMAT(a.Appointment_Time, '%H:%i')       AS time,
                a.Appointment_Status                           AS status,
                a.Reason_For_Visit                             AS reason
            FROM Appointment a
            JOIN Patient p ON a.Patient_ID = p.Patient_ID
            ORDER BY a.Appointment_Date DESC, a.Appointment_Time DESC
            LIMIT 5
        """)
        appointments = cursor.fetchall()

        return jsonify({
            "kpis": [
                {"label": "Total Patients",     "value": total_patients,     "note": "All registered patients"},
                {"label": "Total Appointments", "value": total_appointments, "note": "All visits"},
                {"label": "Completed Visits",   "value": completed,          "note": "Done"},
                {"label": "Missed Visits",      "value": missed,             "note": "No-shows"},
            ],
            "appointments": appointments,
            "activity": []
        })
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATIENTS  GET /api/doctor/patients
# FIX: removed GROUP BY on Diagnosis_Name — was producing one row per diagnosis.
#      Now picks the most recent diagnosis per patient with a subquery.
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/patients", methods=["GET"])
def get_doctor_patients():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                p.Patient_ID                                        AS id,
                p.Full_Name                                         AS patient,
                p.Gender                                            AS gender,
                TIMESTAMPDIFF(YEAR, p.Date_of_Birth, CURDATE())     AS age,
                p.Blood_Group                                       AS bloodGroup,
                p.Phone_Number                                      AS phone,
                p.Address                                           AS address,
                MAX(a.Appointment_Date)                             AS lastVisit,
                (
                    SELECT d2.Diagnosis_Name
                    FROM Diagnosis d2
                    WHERE d2.Patient_ID = p.Patient_ID
                    ORDER BY d2.Diagnosis_Date DESC
                    LIMIT 1
                )                                                   AS 'condition'
            FROM Patient p
            LEFT JOIN Appointment a ON p.Patient_ID = a.Patient_ID
            GROUP BY p.Patient_ID
            ORDER BY lastVisit DESC
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("lastVisit"):
                row["lastVisit"] = str(row["lastVisit"])
            if row["condition"] is None:
                row["condition"] = "No diagnosis recorded"
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# APPOINTMENTS  GET /api/doctor/appointments
# FIX: added age via subquery so the table column renders correctly
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/appointments", methods=["GET"])
def get_doctor_appointments():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                a.Appointment_ID                                    AS id,
                p.Full_Name                                         AS patient,
                TIMESTAMPDIFF(YEAR, p.Date_of_Birth, CURDATE())     AS age,
                a.Appointment_Date                                  AS date,
                TIME_FORMAT(a.Appointment_Time, '%H:%i')            AS time,
                a.Appointment_Status                                AS status,
                a.Reason_For_Visit                                  AS reason
            FROM Appointment a
            JOIN Patient p ON a.Patient_ID = p.Patient_ID
            ORDER BY a.Appointment_Date DESC, a.Appointment_Time DESC
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("date"):
                row["date"] = str(row["date"])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# CLINICAL DATA  GET /api/doctor/clinical-data
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/clinical-data", methods=["GET"])
def get_clinical_data():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COUNT(*) AS total FROM Diagnosis")
        total_diagnoses = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM Prescription")
        total_prescriptions = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM Lab_Test WHERE Test_Status = 'Pending'")
        pending_labs = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT
                p.Full_Name         AS patient,
                d.Diagnosis_Name    AS item,
                d.Diagnosis_Date    AS date,
                'Completed'         AS status
            FROM Diagnosis d
            JOIN Patient p ON d.Patient_ID = p.Patient_ID
            ORDER BY d.Diagnosis_Date DESC
            LIMIT 10
        """)
        entries = cursor.fetchall()
        for row in entries:
            if row.get("date"):
                row["date"] = str(row["date"])

        return jsonify({
            "kpis": [
                {"label": "Total Diagnoses",      "value": total_diagnoses,     "note": "All recorded"},
                {"label": "Active Prescriptions", "value": total_prescriptions, "note": "All prescriptions"},
                {"label": "Pending Lab Tests",    "value": pending_labs,        "note": "Awaiting result"},
            ],
            "entries": entries
        })
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PRESCRIPTIONS  GET /api/doctor/prescriptions
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/prescriptions", methods=["GET"])
def get_doctor_prescriptions():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                p.Full_Name         AS patient,
                pr.Medication_Name  AS medication,
                pr.Dosage           AS dosage,
                pr.Frequency        AS frequency,
                pr.Duration         AS duration,
                'Active'            AS status
            FROM Prescription pr
            JOIN Patient p ON pr.Patient_ID = p.Patient_ID
            ORDER BY pr.Prescription_ID DESC
        """)
        return jsonify(cursor.fetchall())
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# LABS  GET /api/doctor/labs
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/labs", methods=["GET"])
def get_doctor_labs():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                lt.Test_Name        AS test,
                p.Full_Name         AS patient,
                lt.Test_Date        AS dateOrdered,
                lt.Test_Status      AS status
            FROM Lab_Test lt
            JOIN Patient p ON lt.Patient_ID = p.Patient_ID
            ORDER BY lt.Test_Date DESC
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("dateOrdered"):
                row["dateOrdered"] = str(row["dateOrdered"])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Submit clinical entry (diagnosis)
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/clinical-entries", methods=["POST"])
def submit_clinical_entry():
    body = request.get_json(silent=True) or {}
    patient_id = body.get("patient_id")
    diagnosis  = body.get("diagnosis", "").strip()
    symptoms   = body.get("symptoms", "").strip()
    notes      = body.get("notes", "").strip()

    if not patient_id or not diagnosis:
        return jsonify({"success": False, "message": "patient_id and diagnosis are required"}), 400

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT COALESCE(MAX(Diagnosis_ID), 0) + 1 AS next_id FROM Diagnosis")
        new_id = cursor.fetchone()[0]
        cursor.execute("""
            INSERT INTO Diagnosis
                (Diagnosis_ID, Patient_ID, Doctor_ID, Diagnosis_Name, Symptoms, Diagnosis_Date, Clinical_Notes)
            VALUES (%s, %s, %s, %s, %s, CURDATE(), %s)
        """, (new_id, patient_id, CURRENT_DOCTOR_ID, diagnosis, symptoms, notes))
        connection.commit()
        return jsonify({"success": True, "diagnosisId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Create prescription
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/prescriptions", methods=["POST"])
def create_prescription():
    body = request.get_json(silent=True) or {}
    patient_id = body.get("patient_id")
    medication = body.get("medication", "").strip()
    dosage     = body.get("dosage", "").strip()
    frequency  = body.get("frequency", "").strip()
    duration   = body.get("duration", "").strip()

    if not patient_id or not medication:
        return jsonify({"success": False, "message": "patient_id and medication are required"}), 400

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT COALESCE(MAX(Prescription_ID), 0) + 1 AS next_id FROM Prescription")
        new_id = cursor.fetchone()[0]
        cursor.execute("""
            INSERT INTO Prescription
                (Prescription_ID, Diagnosis_ID, Patient_ID, Doctor_ID,
                 Medication_Name, Dosage, Frequency, Duration)
            VALUES (%s, NULL, %s, %s, %s, %s, %s, %s)
        """, (new_id, patient_id, CURRENT_DOCTOR_ID, medication, dosage, frequency, duration))
        connection.commit()
        return jsonify({"success": True, "prescriptionId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Order lab test
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/lab-orders", methods=["POST"])
def create_lab_order():
    body = request.get_json(silent=True) or {}
    patient_id = body.get("patient_id")
    test_name  = body.get("test_name", "").strip()

    if not patient_id or not test_name:
        return jsonify({"success": False, "message": "patient_id and test_name are required"}), 400

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT COALESCE(MAX(Test_ID), 0) + 1 AS next_id FROM Lab_Test")
        new_id = cursor.fetchone()[0]
        cursor.execute("""
            INSERT INTO Lab_Test
                (Test_ID, Patient_ID, Doctor_ID, Test_Name, Test_Date, Test_Status)
            VALUES (%s, %s, %s, %s, CURDATE(), 'Pending')
        """, (new_id, patient_id, CURRENT_DOCTOR_ID, test_name))
        connection.commit()
        return jsonify({"success": True, "testId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close()
        connection.close()

# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Update appointment status  (Completed / Missed / Scheduled)
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/appointments/<int:appt_id>/status", methods=["PATCH"])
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
# PATCH: Mark prescription completed
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/prescriptions/<int:rx_id>/complete", methods=["PATCH"])
def complete_prescription(rx_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        # Add a Completed flag — store in Duration field suffix if no status column exists
        # Use a notes-style approach: mark Duration as "COMPLETED"
        cursor.execute(
            "UPDATE Prescription SET Duration = CONCAT(IFNULL(Duration,''), ' [Completed]') WHERE Prescription_ID = %s",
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
# PATCH: Edit prescription (dosage / frequency / duration)
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/prescriptions/<int:rx_id>", methods=["PATCH"])
def edit_prescription(rx_id):
    body      = request.get_json(silent=True) or {}
    dosage    = body.get("dosage", "").strip()
    frequency = body.get("frequency", "").strip()
    duration  = body.get("duration", "").strip()
    connection = get_connection()
    cursor = connection.cursor()
    try:
        fields, values = [], []
        if dosage:    fields.append("Dosage = %s");    values.append(dosage)
        if frequency: fields.append("Frequency = %s"); values.append(frequency)
        if duration:  fields.append("Duration = %s");  values.append(duration)
        if not fields:
            return jsonify({"success": False, "message": "Nothing to update"}), 400
        values.append(rx_id)
        cursor.execute(f"UPDATE Prescription SET {', '.join(fields)} WHERE Prescription_ID = %s", values)
        connection.commit()
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# GET: Lab report for a test
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/lab-reports/<int:test_id>", methods=["GET"])
def get_lab_report(test_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT lr.Report_ID AS reportId, lt.Test_Name AS test,
                   p.Full_Name AS patient, lr.Result_Summary AS summary,
                   lr.Remarks AS remarks, lr.Report_Date AS reportDate
            FROM Lab_Report lr
            JOIN Lab_Test lt ON lr.Test_ID = lt.Test_ID
            JOIN Patient  p  ON lt.Patient_ID = p.Patient_ID
            WHERE lt.Test_ID = %s
            LIMIT 1
        """, (test_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({"success": False, "message": "No report found for this test"}), 404
        if row.get("reportDate"):
            row["reportDate"] = str(row["reportDate"])
        return jsonify({"success": True, "report": row})
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# GET: Lab order status
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/lab-orders/<int:test_id>/status", methods=["GET"])
def get_lab_order_status(test_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT Test_ID AS id, Test_Name AS test, Test_Status AS status, Test_Date AS date FROM Lab_Test WHERE Test_ID = %s",
            (test_id,)
        )
        row = cursor.fetchone()
        if not row:
            return jsonify({"success": False, "message": "Test not found"}), 404
        if row.get("date"):
            row["date"] = str(row["date"])
        return jsonify({"success": True, "test": row})
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# GET: Patient-scoped search  ?q=<term>
# ─────────────────────────────────────────────────────────────────────────────
@doctor_dashboard_bp.route("/api/doctor/search", methods=["GET"])
def doctor_search():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify([])
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        like = f"%{q}%"
        cursor.execute("""
            SELECT Patient_ID AS id, Full_Name AS name, 'Patient' AS type FROM Patient
            WHERE Full_Name LIKE %s
            UNION
            SELECT Appointment_ID, Reason_For_Visit, 'Appointment' FROM Appointment
            WHERE Reason_For_Visit LIKE %s
            LIMIT 10
        """, (like, like))
        return jsonify(cursor.fetchall())
    finally:
        cursor.close(); connection.close()
