from flask import Blueprint, request, jsonify
from db import get_connection
import re

analyst_dashboard_bp = Blueprint("analyst_dashboard_bp", __name__)

# ── Safety: only SELECT statements are permitted ───────────────────────────────
_ALLOWED_PATTERN = re.compile(r"^\s*SELECT\b", re.IGNORECASE)
_BLOCKED_PATTERN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|REPLACE|EXEC|EXECUTE|GRANT|REVOKE)\b",
    re.IGNORECASE
)


def _is_safe_query(sql: str) -> tuple[bool, str]:
    if not _ALLOWED_PATTERN.match(sql):
        return False, "Only SELECT statements are permitted."
    if _BLOCKED_PATTERN.search(sql):
        return False, "Query contains forbidden keywords."
    return True, ""


# ─────────────────────────────────────────────────────────────────────────────
# EXECUTE SQL  POST /api/analyst/query
# ─────────────────────────────────────────────────────────────────────────────
@analyst_dashboard_bp.route("/api/analyst/query", methods=["POST"])
def execute_query():
    body = request.get_json(silent=True) or {}
    sql  = (body.get("sql") or "").strip()

    if not sql:
        return jsonify({"success": False, "message": "No SQL provided."}), 400

    ok, reason = _is_safe_query(sql)
    if not ok:
        return jsonify({"success": False, "message": reason}), 403

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(sql)
        rows = cursor.fetchall()

        # Convert any non-serialisable types (date, Decimal, timedelta)
        clean_rows = []
        for row in rows:
            clean = {}
            for k, v in row.items():
                if hasattr(v, "isoformat"):          # date / datetime
                    clean[k] = v.isoformat()
                elif hasattr(v, "days"):             # timedelta (TIME fields)
                    total = int(v.total_seconds())
                    clean[k] = f"{total // 3600:02}:{(total % 3600) // 60:02}"
                else:
                    try:
                        import decimal
                        if isinstance(v, decimal.Decimal):
                            clean[k] = float(v)
                        else:
                            clean[k] = v
                    except Exception:
                        clean[k] = str(v)
            clean_rows.append(clean)

        columns = list(clean_rows[0].keys()) if clean_rows else (
            [desc[0] for desc in cursor.description] if cursor.description else []
        )

        return jsonify({
            "success": True,
            "columns": columns,
            "rows":    clean_rows,
            "count":   len(clean_rows)
        })
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    finally:
        cursor.close()
        connection.close()


# ─────────────────────────────────────────────────────────────────────────────
# DATA OVERVIEW  GET /api/analyst/overview
# ─────────────────────────────────────────────────────────────────────────────
@analyst_dashboard_bp.route("/api/analyst/overview", methods=["GET"])
def data_overview():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        counts = {}
        tables = {
            "Patient Records":   "SELECT COUNT(*) AS n FROM Patient",
            "Appointments":      "SELECT COUNT(*) AS n FROM Appointment",
            "Diagnoses":         "SELECT COUNT(*) AS n FROM Diagnosis",
            "Prescriptions":     "SELECT COUNT(*) AS n FROM Prescription",
            "Lab Tests":         "SELECT COUNT(*) AS n FROM Lab_Test",
            "Lab Reports":       "SELECT COUNT(*) AS n FROM Lab_Report",
            "Billing Records":   "SELECT COUNT(*) AS n FROM Billing",
        }
        cards = []
        for label, query in tables.items():
            cursor.execute(query)
            n = cursor.fetchone()["n"]
            cards.append({"label": label, "value": f"{n:,}"})

        return jsonify(cards)
    finally:
        cursor.close()
        connection.close()