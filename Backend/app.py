from flask import Flask, render_template
import os
from routes.patient_routes import patient_bp
from routes.doctor_routes import doctor_bp
from routes.doctor_dashboard_routes import doctor_dashboard_bp
from routes.nurse_dashboard_routes import nurse_dashboard_bp
from routes.receptionist_dashboard_routes import receptionist_dashboard_bp
from routes.lab_dashboard_routes import lab_dashboard_bp
from routes.admin_dashboard_routes import admin_dashboard_bp
from routes.analyst_dashboard_routes import analyst_dashboard_bp
from routes.auth_routes import auth_bp

app = Flask(__name__, template_folder=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'templates')))
# ── Core entity routes ─────────────────────────────────────────────────────────
app.register_blueprint(patient_bp)
app.register_blueprint(doctor_bp)

# ── Dashboard routes ───────────────────────────────────────────────────────────
app.register_blueprint(doctor_dashboard_bp)
app.register_blueprint(nurse_dashboard_bp)
app.register_blueprint(receptionist_dashboard_bp)
app.register_blueprint(lab_dashboard_bp)
app.register_blueprint(admin_dashboard_bp)
app.register_blueprint(analyst_dashboard_bp)

# ── Auth routes (login / logout) ───────────────────────────────────────────────
app.register_blueprint(auth_bp)


# ── Page serving routes ────────────────────────────────────────────────────────
@app.route('/')
def login_page():
    return render_template("index.html")

@app.route('/doctor')
def doctor_dashboard():
    return render_template("doctor-dashboard-spa.html")

@app.route('/nurse')
def nurse_dashboard():
    return render_template("nurse-dashboard-spa.html")

@app.route('/reception')
def receptionist_dashboard():
    return render_template("receptionist-dashboard-spa.html")

@app.route('/lab')
def lab_dashboard():
    return render_template("lab-technician-dashboard-spa.html")

@app.route('/admin')
def admin_dashboard():
    return render_template("admin-dashboard-spa.html")

@app.route('/analyst')
def analyst_dashboard():
    return render_template("clinical-data-analyst-dashboard-spa.html")


if __name__ == '__main__':
    app.run(debug=True)
