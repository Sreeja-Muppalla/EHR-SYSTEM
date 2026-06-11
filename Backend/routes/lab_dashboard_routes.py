from flask import Blueprint, request, jsonify
from db import get_connection

lab_dashboard_bp = Blueprint("lab_dashboard_bp", __name__)


# ─────────────────────────────────────────────────────────────────────────────
# HOME  GET /api/lab/home-data
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/home-data", methods=["GET"])
def lab_home_data():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT COUNT(*) AS total FROM Lab_Test
            WHERE Test_Status = 'Pending'
        """)
        pending = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Lab_Test
            WHERE Test_Status = 'Completed'
              AND Test_Date = CURDATE()
        """)
        completed_today = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total FROM Lab_Test
            WHERE Test_Status = 'In Progress'
        """)
        in_progress = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM Lab_Test")
        total_tests = cursor.fetchone()["total"]

        # Urgent queue — pending tests ordered by date
        cursor.execute("""
            SELECT
                lt.Test_Name        AS test,
                p.Full_Name         AS patient,
                lt.Test_Status      AS status,
                'Normal'            AS priority
            FROM Lab_Test lt
            JOIN Patient p ON lt.Patient_ID = p.Patient_ID
            WHERE lt.Test_Status = 'Pending'
            ORDER BY lt.Test_Date
            LIMIT 5
        """)
        queue = cursor.fetchall()

        # Recent activity from lab reports
        cursor.execute("""
            SELECT
                CONCAT('Report generated: ', lt.Test_Name)  AS title,
                p.Full_Name                                  AS meta,
                lr.Report_Date                               AS time
            FROM Lab_Report lr
            JOIN Lab_Test lt ON lr.Test_ID = lt.Test_ID
            JOIN Patient  p  ON lt.Patient_ID = p.Patient_ID
            ORDER BY lr.Report_Date DESC
            LIMIT 5
        """)
        activity = cursor.fetchall()
        for row in activity:
            if row.get("time"):
                row["time"] = str(row["time"])

        return jsonify({
            "kpis": [
                {"label": "Pending Tests",    "value": pending,         "note": "Awaiting acceptance"},
                {"label": "Completed Today",  "value": completed_today, "note": "Today"},
                {"label": "In Progress",      "value": in_progress,     "note": "Processing queue"},
                {"label": "Total Tests",      "value": total_tests,     "note": "All time"},
            ],
            "queue":    queue,
            "activity": activity
        })
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# TESTS  GET /api/lab/tests
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/tests", methods=["GET"])
def get_lab_tests():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                lt.Test_ID          AS id,
                lt.Test_Name        AS test,
                p.Full_Name         AS patient,
                d.Full_Name         AS doctor,
                'Normal'            AS priority,
                lt.Test_Date        AS requestDate,
                lt.Test_Status      AS status
            FROM Lab_Test lt
            JOIN Patient p ON lt.Patient_ID = p.Patient_ID
            JOIN Doctor  d ON lt.Doctor_ID  = d.Doctor_ID
            ORDER BY lt.Test_Date DESC
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("requestDate"):
                row["requestDate"] = str(row["requestDate"])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# RESULTS (in-progress tests)  GET /api/lab/results
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/results", methods=["GET"])
def get_lab_results():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                lt.Test_Name        AS test,
                p.Full_Name         AS patient,
                'Normal'            AS priority,
                lt.Test_Status      AS status,
                lt.Test_Date        AS lastUpdate
            FROM Lab_Test lt
            JOIN Patient p ON lt.Patient_ID = p.Patient_ID
            WHERE lt.Test_Status IN ('In Progress', 'Completed')
            ORDER BY lt.Test_Date DESC
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("lastUpdate"):
                row["lastUpdate"] = str(row["lastUpdate"])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# REPORTS  GET /api/lab/reports
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/reports", methods=["GET"])
def get_lab_reports():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                CONCAT('LR-', lr.Report_ID)     AS reportId,
                lt.Test_Name                    AS test,
                p.Full_Name                     AS patient,
                d.Full_Name                     AS doctor,
                lr.Remarks                      AS status,
                lr.Report_Date                  AS dateGenerated
            FROM Lab_Report lr
            JOIN Lab_Test lt ON lr.Test_ID    = lt.Test_ID
            JOIN Patient  p  ON lt.Patient_ID = p.Patient_ID
            JOIN Doctor   d  ON lt.Doctor_ID  = d.Doctor_ID
            ORDER BY lr.Report_Date DESC
        """)
        rows = cursor.fetchall()
        for row in rows:
            if row.get("dateGenerated"):
                row["dateGenerated"] = str(row["dateGenerated"])
            # Fall back to a sensible default if Remarks is null
            if not row.get("status"):
                row["status"] = "Generated"
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# ANALYTICS  GET /api/lab/analytics
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/analytics", methods=["GET"])
def get_lab_analytics():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COUNT(*) AS total FROM Lab_Test WHERE Test_Date = CURDATE()")
        daily_volume = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM Lab_Test WHERE Test_Status = 'Pending'")
        pending = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM Lab_Test WHERE Test_Status = 'Completed'")
        completed = cursor.fetchone()["total"]

        # Test type breakdown for bar chart
        cursor.execute("""
            SELECT Test_Name AS label, COUNT(*) AS value
            FROM Lab_Test
            GROUP BY Test_Name
            ORDER BY value DESC
            LIMIT 6
        """)
        requested_tests = cursor.fetchall()

        # Daily volume for the last 7 days
        cursor.execute("""
            SELECT
                DATE_FORMAT(Test_Date, '%a') AS label,
                COUNT(*)                     AS value
            FROM Lab_Test
            WHERE Test_Date >= CURDATE() - INTERVAL 6 DAY
            GROUP BY Test_Date
            ORDER BY Test_Date
        """)
        daily_chart = cursor.fetchall()

        return jsonify({
            "kpis": [
                {"label": "Daily Test Volume",      "value": daily_volume,              "note": "Today"},
                {"label": "Pending vs Completed",   "value": f"{pending}/{completed}",  "note": "Current day"},
                {"label": "Total Test Types",       "value": len(requested_tests),      "note": "Distinct tests"},
            ],
            "dailyVolume":    daily_chart,
            "requestedTests": requested_tests
        })
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Upload / update a lab report
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/reports", methods=["POST"])
def upload_lab_report():
    body = request.get_json(silent=True) or {}
    test_id  = body.get("test_id")
    summary  = body.get("result_summary", "").strip()
    remarks  = body.get("remarks", "Verified").strip()

    if not test_id or not summary:
        return jsonify({"success": False, "message": "test_id and result_summary are required"}), 400

    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("SELECT COALESCE(MAX(Report_ID), 0) + 1 AS next_id FROM Lab_Report")
        new_id = cursor.fetchone()[0]

        # Technician_ID = 1 as placeholder
        cursor.execute("""
            INSERT INTO Lab_Report
                (Report_ID, Test_ID, Technician_ID, Result_Summary, Report_Date, Remarks)
            VALUES (%s, %s, 1, %s, CURDATE(), %s)
        """, (new_id, test_id, summary, remarks))

        # Mark the linked test as Completed
        cursor.execute("""
            UPDATE Lab_Test SET Test_Status = 'Completed' WHERE Test_ID = %s
        """, (test_id,))

        connection.commit()
        return jsonify({"success": True, "reportId": new_id})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close()
        connection.close()

# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Accept test (Pending → Accepted)
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/tests/<int:test_id>/accept", methods=["PATCH"])
def accept_test(test_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE Lab_Test SET Test_Status = 'Accepted' WHERE Test_ID = %s",
            (test_id,)
        )
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Test not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Mark test In Progress
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/tests/<int:test_id>/in-progress", methods=["PATCH"])
def mark_in_progress(test_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE Lab_Test SET Test_Status = 'In Progress' WHERE Test_ID = %s",
            (test_id,)
        )
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Test not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Move to processing queue
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/tests/<int:test_id>/processing-queue", methods=["PATCH"])
def move_to_processing(test_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE Lab_Test SET Test_Status = 'Processing' WHERE Test_ID = %s",
            (test_id,)
        )
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Test not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Save result entry (creates/updates Lab_Report)
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/results", methods=["POST"])
def save_result():
    body    = request.get_json(silent=True) or {}
    test_id = body.get("test_id")
    summary = body.get("summary", "").strip()
    if not test_id or not summary:
        return jsonify({"success": False, "message": "test_id and summary are required"}), 400

    connection = get_connection()
    cursor = connection.cursor()
    try:
        # Check if report already exists for this test
        cursor.execute("SELECT Report_ID FROM Lab_Report WHERE Test_ID = %s", (test_id,))
        existing = cursor.fetchone()
        if existing:
            cursor.execute(
                "UPDATE Lab_Report SET Result_Summary = %s, Report_Date = CURDATE() WHERE Test_ID = %s",
                (summary, test_id)
            )
        else:
            cursor.execute("SELECT COALESCE(MAX(Report_ID), 0) + 1 AS next_id FROM Lab_Report")
            new_id = cursor.fetchone()[0]
            cursor.execute("""
                INSERT INTO Lab_Report (Report_ID, Test_ID, Technician_ID, Result_Summary, Report_Date, Remarks)
                VALUES (%s, %s, 1, %s, CURDATE(), 'Draft')
            """, (new_id, test_id, summary))
        cursor.execute(
            "UPDATE Lab_Test SET Test_Status = 'In Progress' WHERE Test_ID = %s AND Test_Status = 'Pending'",
            (test_id,)
        )
        connection.commit()
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# PATCH: Verify result
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/results/<int:test_id>/verify", methods=["PATCH"])
def verify_result(test_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE Lab_Report SET Remarks = 'Verified' WHERE Test_ID = %s",
            (test_id,)
        )
        cursor.execute(
            "UPDATE Lab_Test SET Test_Status = 'Completed' WHERE Test_ID = %s",
            (test_id,)
        )
        connection.commit()
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# GET: Single lab report  /api/lab/reports/<test_id>
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/reports/<int:test_id>", methods=["GET"])
def get_single_report(test_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT lr.Report_ID AS reportId, lt.Test_Name AS test,
                   p.Full_Name AS patient, d.Full_Name AS doctor,
                   lr.Result_Summary AS summary, lr.Remarks AS status,
                   lr.Report_Date AS dateGenerated
            FROM Lab_Report lr
            JOIN Lab_Test lt ON lr.Test_ID = lt.Test_ID
            JOIN Patient  p  ON lt.Patient_ID = p.Patient_ID
            JOIN Doctor   d  ON lt.Doctor_ID  = d.Doctor_ID
            WHERE lt.Test_ID = %s
            LIMIT 1
        """, (test_id,))
        row = cursor.fetchone()
        if not row:
            return jsonify({"success": False, "message": "Report not found"}), 404
        if row.get("dateGenerated"):
            row["dateGenerated"] = str(row["dateGenerated"])
        return jsonify({"success": True, "report": row})
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# POST: Reissue lab report
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/reports/<int:test_id>/reissue", methods=["POST"])
def reissue_report(test_id):
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "UPDATE Lab_Report SET Remarks = 'Reissued', Report_Date = CURDATE() WHERE Test_ID = %s",
            (test_id,)
        )
        connection.commit()
        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Report not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        connection.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close(); connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# GET: Lab search  ?q=<term>
# ─────────────────────────────────────────────────────────────────────────────
@lab_dashboard_bp.route("/api/lab/search", methods=["GET"])
def lab_search():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify([])
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT lt.Test_ID AS id, lt.Test_Name AS name, p.Full_Name AS patient,
                   lt.Test_Status AS status, 'Lab Test' AS type
            FROM Lab_Test lt
            JOIN Patient p ON lt.Patient_ID = p.Patient_ID
            WHERE lt.Test_Name LIKE %s OR p.Full_Name LIKE %s
            LIMIT 10
        """, (f"%{q}%", f"%{q}%"))
        return jsonify(cursor.fetchall())
    finally:
        cursor.close(); connection.close()
