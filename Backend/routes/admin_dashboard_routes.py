from flask import Blueprint, jsonify, request
from db import get_connection

admin_dashboard_bp = Blueprint("admin_dashboard_bp", __name__)


# ─────────────────────────────────────────────────────────────────────────────
# DASHBOARD OVERVIEW  GET /api/admin/dashboard
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/dashboard", methods=["GET"])
def admin_dashboard():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT COUNT(*) AS total FROM Appointment
            WHERE Appointment_Date = CURDATE()
        """)
        today_appts = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM Patient")
        active_patients = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Lab_Test
            WHERE Test_Status = 'Pending'
        """)
        pending_labs = cursor.fetchone()["total"]

        # Recent activity from audit log
        cursor.execute("""
            SELECT
                al.Action_Performed AS title,
                al.Affected_Table   AS meta,
                DATE_FORMAT(al.Action_Time, '%H:%i') AS time
            FROM Audit_Log al
            ORDER BY al.Action_Time DESC
            LIMIT 6
        """)
        activity = cursor.fetchall()

        # Daily visits for the last 7 days (for bar chart)
        cursor.execute("""
            SELECT
                DATE_FORMAT(Appointment_Date, '%a') AS label,
                COUNT(*)                            AS value
            FROM Appointment
            WHERE Appointment_Date >= CURDATE() - INTERVAL 6 DAY
            GROUP BY Appointment_Date
            ORDER BY Appointment_Date
        """)
        visits = cursor.fetchall()

        return jsonify({
            "kpis": [
                {"label": "Today Appointments", "value": today_appts,     "note": "Scheduled today"},
                {"label": "Active Patients",    "value": active_patients, "note": "All registered"},
                {"label": "Available Beds",     "value": "—",             "note": "Not tracked yet"},
                {"label": "Pending Labs",       "value": pending_labs,    "note": "Awaiting result"},
            ],
            "visits":   visits,
            "activity": activity
        })
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# USERS  GET /api/admin/users
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/users", methods=["GET"])
def admin_users():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                ua.User_ID          AS id,
                ua.Username         AS name,
                ur.Role_Name        AS role,
                '—'                 AS department,
                ua.Account_Status   AS status
            FROM User_Account ua
            JOIN User_Role ur ON ua.Role_ID = ur.Role_ID
            ORDER BY ua.User_ID
        """)
        rows = cursor.fetchall()
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# DEPARTMENTS  GET /api/admin/departments
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/departments", methods=["GET"])
def admin_departments():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                dep.Department_Name     AS department,
                COUNT(DISTINCT doc.Doctor_ID) AS doctors,
                '—'                     AS beds,
                '—'                     AS occupancy,
                'Normal'                AS status
            FROM Department dep
            LEFT JOIN Doctor doc ON dep.Department_ID = doc.Department_ID
            GROUP BY dep.Department_ID
            ORDER BY dep.Department_Name
        """)
        rows = cursor.fetchall()
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATIENTS  GET /api/admin/patients
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/patients", methods=["GET"])
def admin_patients():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                p.Patient_ID                                    AS id,
                p.Full_Name                                     AS name,
                TIMESTAMPDIFF(YEAR, p.Date_of_Birth, CURDATE()) AS age,
                p.Gender                                        AS gender,
                p.Phone_Number                                  AS phone,
                'Active'                                        AS status
            FROM Patient p
            ORDER BY p.Patient_ID DESC
        """)
        rows = cursor.fetchall()
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# APPOINTMENTS  GET /api/admin/appointments
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/appointments", methods=["GET"])
def admin_appointments():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                a.Appointment_ID                            AS id,
                p.Full_Name                                 AS patient,
                d.Full_Name                                 AS doctor,
                dep.Department_Name                         AS department,
                TIME_FORMAT(a.Appointment_Time, '%H:%i')    AS time,
                a.Appointment_Status                        AS status
            FROM Appointment a
            JOIN Patient    p   ON a.Patient_ID    = p.Patient_ID
            JOIN Doctor     d   ON a.Doctor_ID     = d.Doctor_ID
            LEFT JOIN Department dep ON d.Department_ID = dep.Department_ID
            ORDER BY a.Appointment_Date DESC, a.Appointment_Time DESC
            LIMIT 50
        """)
        rows = cursor.fetchall()
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# CLINICAL TASKS  GET /api/admin/clinical-tasks
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/clinical-tasks", methods=["GET"])
def admin_clinical_tasks():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        # Pending lab tests serve as the main clinical task list
        cursor.execute("""
            SELECT
                CONCAT('Lab: ', lt.Test_Name)   AS task,
                p.Full_Name                     AS patient,
                d.Full_Name                     AS owner,
                'Normal'                        AS priority
            FROM Lab_Test lt
            JOIN Patient p ON lt.Patient_ID = p.Patient_ID
            JOIN Doctor  d ON lt.Doctor_ID  = d.Doctor_ID
            WHERE lt.Test_Status = 'Pending'
            ORDER BY lt.Test_Date
            LIMIT 10
        """)
        rows = cursor.fetchall()
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# ANALYTICS  GET /api/admin/analytics
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/analytics", methods=["GET"])
def admin_analytics():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        # Appointment completion rate
        cursor.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(Appointment_Status = 'Completed') AS completed
            FROM Appointment
        """)
        appt_row = cursor.fetchone()
        total    = appt_row["total"] or 1
        rate     = round((appt_row["completed"] or 0) / total * 100, 1)

        # Admissions by department
        cursor.execute("""
            SELECT
                dep.Department_Name AS label,
                COUNT(*)            AS value
            FROM Appointment a
            JOIN Doctor      d   ON a.Doctor_ID    = d.Doctor_ID
            JOIN Department  dep ON d.Department_ID = dep.Department_ID
            GROUP BY dep.Department_Name
            ORDER BY value DESC
        """)
        admissions = cursor.fetchall()

        # Billing revenue split (dummy labels since no category column)
        cursor.execute("""
            SELECT
                Payment_Status AS label,
                ROUND(SUM(Total_Amount), 2) AS value
            FROM Billing
            GROUP BY Payment_Status
        """)
        revenue = cursor.fetchall()
        for row in revenue:
            if row.get("value") is not None:
                row["value"] = float(row["value"])

        return jsonify({
            "kpis": [
                {"label": "Completion Rate",    "value": f"{rate}%",  "note": "All appointments"},
                {"label": "Total Departments",  "value": len(admissions), "note": "Active"},
                {"label": "Readmission Rate",   "value": "—",         "note": "Not tracked yet"},
                {"label": "Claim Approval",     "value": "—",         "note": "Not tracked yet"},
            ],
            "admissions": admissions,
            "revenue":    revenue
        })
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# REPORTS  GET /api/admin/reports
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/reports", methods=["GET"])
def admin_reports():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                CONCAT('LR-', lr.Report_ID) AS id,
                lt.Test_Name                AS name,
                ua.Username                 AS owner,
                lr.Report_Date              AS generated,
                COALESCE(lr.Remarks, 'Ready') AS status
            FROM Lab_Report lr
            JOIN Lab_Test     lt ON lr.Test_ID       = lt.Test_ID
            JOIN User_Account ua ON lr.Technician_ID = ua.User_ID
            ORDER BY lr.Report_Date DESC
            LIMIT 20
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("generated"):
                row["generated"] = str(row["generated"])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# AUDIT LOGS  GET /api/admin/audit-logs
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/audit-logs", methods=["GET"])
def admin_audit_logs():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                al.Action_Time      AS time,
                ua.Username         AS user,
                al.Action_Performed AS action,
                al.Affected_Table   AS module,
                'Success'           AS result
            FROM Audit_Log al
            LEFT JOIN User_Account ua ON al.User_ID = ua.User_ID
            ORDER BY al.Action_Time DESC
            LIMIT 50
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("time"):
                row["time"] = str(row["time"])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()

# ─────────────────────────────────────────────────────────────────────────────
# POST: Create User Account
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/users", methods=["POST"])
def create_user():
    body       = request.get_json(silent=True) or {}
    name       = body.get("name", "").strip()
    email      = body.get("email", "").strip()
    role_name  = body.get("role", "Doctor").strip()
    department = body.get("department", "").strip()
    if not name or not email:
        return jsonify({"success": False, "message": "name and email are required"}), 400

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        # Resolve Role_ID
        cursor.execute("SELECT Role_ID FROM User_Role WHERE Role_Name = %s LIMIT 1", (role_name,))
        role_row = cursor.fetchone()
        role_id  = role_row["Role_ID"] if role_row else 1

        cursor.execute("SELECT COALESCE(MAX(User_ID), 0) + 1 AS next_id FROM User_Account")
        new_id = cursor.fetchone()["next_id"]

        # Username = first word of name + ID
        username = name.split()[0].lower() + str(new_id)
        password_hash = f"hash_{username}"

        cursor.execute("""
            INSERT INTO User_Account (User_ID, Username, Password_Hash, Role_ID, Account_Status)
            VALUES (%s, %s, %s, %s, 'Active')
        """, (new_id, username, password_hash, role_id))
        connection.commit()
        return jsonify({"success": True, "userId": new_id, "username": username})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Create Patient (admin panel)
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/patients", methods=["POST"])
def create_patient():
    body        = request.get_json(silent=True) or {}
    name        = body.get("name", "").strip()
    dob         = body.get("dob", "").strip() or None
    gender      = body.get("gender", "Other").strip()
    blood_group = body.get("blood_group", "").strip() or None
    phone       = body.get("phone", "").strip()
    address     = body.get("address", "").strip()
    if not name:
        return jsonify({"success": False, "message": "name is required"}), 400

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COALESCE(MAX(Patient_ID), 0) + 1 AS next_id FROM Patient")
        new_id = cursor.fetchone()["next_id"]
        cursor.execute("""
            INSERT INTO Patient
                (Patient_ID, Full_Name, Gender, Date_of_Birth,
                 Blood_Group, Phone_Number, Address, Registration_Date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, CURDATE())
        """, (new_id, name, gender, dob, blood_group, phone, address))
        connection.commit()
        return jsonify({"success": True, "patientId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Book Appointment (admin panel)
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/appointments", methods=["POST"])
def create_appointment():
    body       = request.get_json(silent=True) or {}
    patient_id = body.get("patient_id") or body.get("patient")
    doctor_id  = body.get("doctor_id")  or body.get("doctor")
    date       = body.get("date", "").strip()
    time       = body.get("time", "").strip()
    reason     = body.get("reason", "").strip()
    if not patient_id or not date or not time:
        return jsonify({"success": False, "message": "patient_id, date and time are required"}), 400

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        # If doctor sent as name string, resolve to ID
        if isinstance(doctor_id, str) and not doctor_id.isdigit():
            cursor.execute("SELECT Doctor_ID FROM Doctor WHERE Full_Name LIKE %s LIMIT 1", (f"%{doctor_id}%",))
            row = cursor.fetchone()
            doctor_id = row["Doctor_ID"] if row else 1
        doctor_id = int(doctor_id) if doctor_id else 1
        patient_id = int(patient_id)

        cursor.execute("SELECT COALESCE(MAX(Appointment_ID), 0) + 1 AS next_id FROM Appointment")
        new_id = cursor.fetchone()["next_id"]

        cursor.execute("""
            INSERT INTO Appointment
                (Appointment_ID, Patient_ID, Doctor_ID, Appointment_Date, Appointment_Time,
                 Appointment_Status, Reason_For_Visit)
            VALUES (%s, %s, %s, %s, %s, 'Scheduled', %s)
        """, (new_id, patient_id, doctor_id, date, time, reason))
        connection.commit()
        return jsonify({"success": True, "appointmentId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Submit Diagnosis (admin panel)
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/diagnoses", methods=["POST"])
def create_diagnosis():
    body       = request.get_json(silent=True) or {}
    patient_id = body.get("patient_id") or body.get("patient")
    diagnosis  = body.get("diagnosis", "").strip()
    if not patient_id or not diagnosis:
        return jsonify({"success": False, "message": "patient_id and diagnosis required"}), 400

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        if isinstance(patient_id, str) and not patient_id.isdigit():
            cursor.execute("SELECT Patient_ID FROM Patient WHERE Full_Name LIKE %s LIMIT 1", (f"%{patient_id}%",))
            row = cursor.fetchone()
            patient_id = row["Patient_ID"] if row else 1
        patient_id = int(patient_id)

        symptoms       = body.get("symptoms", "").strip() or None
        clinical_notes = body.get("clinical_notes", "").strip() or None
        diag_date      = body.get("diagnosis_date", "").strip() or None
        doctor_id_raw  = body.get("doctor_id") or 1
        try:
            doctor_id = int(doctor_id_raw)
        except (ValueError, TypeError):
            doctor_id = 1

        cursor.execute("SELECT COALESCE(MAX(Diagnosis_ID), 0) + 1 AS next_id FROM Diagnosis")
        new_id = cursor.fetchone()["next_id"]
        cursor.execute("""
            INSERT INTO Diagnosis
                (Diagnosis_ID, Patient_ID, Doctor_ID, Diagnosis_Name,
                 Symptoms, Diagnosis_Date, Clinical_Notes)
            VALUES (%s, %s, %s, %s, %s, COALESCE(%s, CURDATE()), %s)
        """, (new_id, patient_id, doctor_id, diagnosis,
              symptoms, diag_date or None, clinical_notes))
        connection.commit()
        return jsonify({"success": True, "diagnosisId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Record Vitals (admin panel) — patient selected via patientForm context
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/vitals", methods=["POST"])
def record_vitals_admin():
    body          = request.get_json(silent=True) or {}
    patient_id    = body.get("patient_id") or 1
    bp            = body.get("bp", "").strip()
    pulse         = body.get("pulse")
    recorded_date = body.get("recorded_date", "").strip() or None
    try:
        patient_id = int(patient_id)
    except (ValueError, TypeError):
        patient_id = 1

    # Temperature: store as-is (database column is DECIMAL(4,1))
    try:
        temp_val = float(str(body.get("temp", "")).strip())
    except Exception:
        temp_val = None

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COALESCE(MAX(Vital_ID), 0) + 1 AS next_id FROM Vital_Signs")
        new_id = cursor.fetchone()["next_id"]
        cursor.execute("""
            INSERT INTO Vital_Signs
                (Vital_ID, Patient_ID, Nurse_ID, Temperature, Blood_Pressure, Heart_Rate, Recorded_Date)
            VALUES (%s, %s, 1, %s, %s, %s, COALESCE(%s, CURDATE()))
        """, (new_id, patient_id, temp_val, bp, pulse, recorded_date))
        connection.commit()
        return jsonify({"success": True, "vitalId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Upload Lab Report (admin panel)
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/lab-reports", methods=["POST"])
def upload_lab_report_admin():
    body       = request.get_json(silent=True) or {}
    patient_id = body.get("patient_id") or body.get("patient")
    test_type  = body.get("type", "General Test").strip()
    if not patient_id:
        return jsonify({"success": False, "message": "patient_id required"}), 400

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        if isinstance(patient_id, str) and not patient_id.isdigit():
            cursor.execute("SELECT Patient_ID FROM Patient WHERE Full_Name LIKE %s LIMIT 1", (f"%{patient_id}%",))
            row = cursor.fetchone()
            patient_id = row["Patient_ID"] if row else 1
        patient_id = int(patient_id)

        # Create a Lab_Test record first
        cursor.execute("SELECT COALESCE(MAX(Test_ID), 0) + 1 AS next_id FROM Lab_Test")
        test_id = cursor.fetchone()["next_id"]
        cursor.execute("""
            INSERT INTO Lab_Test (Test_ID, Patient_ID, Doctor_ID, Test_Name, Test_Date, Test_Status)
            VALUES (%s, %s, 1, %s, CURDATE(), 'Completed')
        """, (test_id, patient_id, test_type))

        cursor.execute("SELECT COALESCE(MAX(Report_ID), 0) + 1 AS next_id FROM Lab_Report")
        report_id = cursor.fetchone()["next_id"]
        cursor.execute("""
            INSERT INTO Lab_Report (Report_ID, Test_ID, Technician_ID, Result_Summary, Report_Date, Remarks)
            VALUES (%s, %s, 1, 'Uploaded by admin', CURDATE(), 'Generated')
        """, (report_id, test_id))
        connection.commit()
        return jsonify({"success": True, "reportId": report_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Generate Report (summary report stored in Audit_Log)
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/reports/generate", methods=["POST"])
def generate_report():
    body   = request.get_json(silent=True) or {}
    rtype  = body.get("type", "Operational Report").strip()
    date   = body.get("date", "").strip()
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COALESCE(MAX(Log_ID), 0) + 1 AS next_id FROM Audit_Log")
        new_id = cursor.fetchone()["next_id"]
        cursor.execute("""
            INSERT INTO Audit_Log (Log_ID, User_ID, Action_Performed, Affected_Table, Action_Time)
            VALUES (%s, 1, %s, 'Report', NOW())
        """, (new_id, f"Report generated: {rtype} for {date or 'today'}"))
        connection.commit()
        return jsonify({"success": True, "reportId": new_id, "type": rtype})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# GET: Admin global search  ?q=<term>
# ─────────────────────────────────────────────────────────────────────────────
@admin_dashboard_bp.route("/api/admin/search", methods=["GET"])
def admin_search():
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
            UNION
            SELECT User_ID, Username, 'User' FROM User_Account WHERE Username LIKE %s
            LIMIT 10
        """, (f"%{q}%", f"%{q}%", f"%{q}%"))
        return jsonify(cursor.fetchall())
    finally:
        cursor.close(); connection.close()
