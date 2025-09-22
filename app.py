from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.secret_key = "your_secret_key"  # Change this in production

# Ensure instance folder exists
if not os.path.exists('instance'):
    os.makedirs('instance')

# Database config
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'instance', 'users.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# User model
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

# Create database tables
with app.app_context():
    db.create_all()

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Signup route
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        hashed_pw = generate_password_hash(password) 

        if User.query.filter_by(username=username).first():
            flash("Username already exists", "danger")
            return redirect(url_for("signup"))

        new_user = User(username=username, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        flash("Signup successful! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("signup.html")

# Login route
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("index"))
        else:
            flash("Invalid credentials", "danger")
            return redirect(url_for("login"))
    return render_template("login.html")

# Logout route
@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully", "success")
    return redirect(url_for("login"))

# Dropout prediction function
def predict_dropout(attendance, grades, participation, financial_issue, family_support, health_issue):
    score = 0
    if attendance < 75: score += 1
    if grades < 50: score += 1
    if participation < 5: score += 1
    if financial_issue == "Yes": score += 1
    if family_support == "Poor": score += 1
    if health_issue == "Yes": score += 1

    if score >= 4:
        return "High Risk", ["Immediate counseling required", "Check financial aid", "Provide health support"]
    elif score >= 2:
        return "Moderate Risk", ["Monitor closely", "Offer academic help"]
    else:
        return "Low Risk", ["Encourage continued performance"]

# Protected Dropout prediction page
@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "POST":
        try:
            attendance = float(request.form.get("attendance", 0))
            grades = float(request.form.get("grades", 0))
            participation = int(request.form.get("participation", 0))
            financial_issue = request.form.get("financial_issue", "No")
            family_support = request.form.get("family_support", "Good")
            health_issue = request.form.get("health_issue", "No")

            risk, suggestions = predict_dropout(
                attendance, grades, participation,
                financial_issue, family_support, health_issue
            )

            return render_template("index.html", risk=risk, suggestions=suggestions)
        except Exception as e:
            return f"Error: {e}", 500

    return render_template("index.html", risk=None, suggestions=None)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
