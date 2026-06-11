from flask import Blueprint, request, jsonify
from db import get_connection

auth_bp = Blueprint("auth_bp", __name__)

# ── Credential map: username → (password_hash, role, redirect_url) ─────────────
VALID_ACCOUNTS = {
    "admin_hospital":   ("hash_admin_001",       "Administrator", "/admin"),
    "dr_system":        ("hash_doctor_002",       "Doctor",        "/doctor"),
    "nurse_portal":     ("hash_nurse_003",        "Nurse",         "/nurse"),
    "lab_tech":         ("hash_lab_004",          "Lab Technician","/lab"),
    "reception_desk":   ("hash_reception_005",    "Receptionist",  "/reception"),
    "data_analyst":     ("hash_analytics_006",    "Data Analyst",  "/analyst"),
}


@auth_bp.route("/api/auth/login", methods=["POST"])
def login():
    body = request.get_json(silent=True) or {}
    username = (body.get("username") or "").strip()
    password = (body.get("password") or "").strip()

    account = VALID_ACCOUNTS.get(username)
    if account and account[0] == password:
        return jsonify({
            "success":  True,
            "role":     account[1],
            "redirect": account[2]
        })

    return jsonify({
        "success": False,
        "message": "Invalid username or password."
    }), 401


@auth_bp.route("/api/auth/logout", methods=["POST"])
def logout():
    # Session-less for now; frontend just redirects to "/"
    return jsonify({"success": True, "redirect": "/"})