from flask import Blueprint, jsonify
from db import get_connection

patient_bp = Blueprint('patient_bp', __name__)

@patient_bp.route('/api/patients-all', methods=['GET'])
def get_patients():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                Patient_ID      AS id,
                Full_Name       AS name,
                Gender          AS gender,
                Date_of_Birth   AS dob,
                Blood_Group     AS bloodGroup,
                Phone_Number    AS phone,
                Address         AS address,
                Registration_Date AS registered
            FROM Patient
            ORDER BY Full_Name
        """)
        rows = cursor.fetchall()
        for row in rows:
            for date_field in ("dob", "registered"):
                if row.get(date_field):
                    row[date_field] = str(row[date_field])
        return jsonify(rows)
    finally:
        cursor.close()
        connection.close()