from flask import Blueprint, jsonify
from db import get_connection

doctor_bp = Blueprint('doctor_bp', __name__)

@doctor_bp.route('/api/doctors', methods=['GET'])
def get_doctors():
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                d.Doctor_ID         AS id,
                d.Full_Name         AS name,
                d.Specialization,
                d.Phone_Number      AS phone,
                d.Email,
                dep.Department_Name AS department
            FROM Doctor d
            LEFT JOIN Department dep ON d.Department_ID = dep.Department_ID
            ORDER BY d.Full_Name
        """)
        return jsonify(cursor.fetchall())
    finally:
        cursor.close()
        connection.close()