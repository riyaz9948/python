import calendar
import os
from datetime import datetime, timedelta
from functools import wraps

import pytz
from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    session,
    url_for,
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///smartrecruiter.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB max file size
app.config["SECRET_KEY"] = "wpp-tcs-secret-key-2025"  # For session management

db = SQLAlchemy(app)

# Timezone configuration
IST = pytz.timezone("Asia/Kolkata")


def get_ist_now():
    """Get current time in IST"""
    return datetime.now(IST)


def to_ist(dt):
    """Convert datetime to IST"""
    if dt is None:
        return None
    if dt.tzinfo is None:
        # Assume UTC if no timezone info
        dt = pytz.utc.localize(dt)
    return dt.astimezone(IST)


# Login credentials
WPP_CREDENTIALS = {"username": "wppmedia", "password": "password@123"}
TCS_CREDENTIALS = {"username": "tcshiring", "password": "password@123"}


# Login required decorators
def wpp_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "wpp_logged_in" not in session:
            return redirect(url_for("wpp_login"))
        return f(*args, **kwargs)

    return decorated_function


def tcs_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "tcs_logged_in" not in session:
            return redirect(url_for("tcs_login"))
        return f(*args, **kwargs)

    return decorated_function


# Role icons mapping
ROLE_ICONS = {
    "Data Engineer": "📊",
    "Fullstack Developer": "💻",
    "Python Developer": "🐍",
    "Data Analyst": "📈",
    "Software Engineer": "⚙️",
    "UX/UI Designer": "🎨",
    "AI/ML Developer": "🤖",
}


def get_role_icon(role_name):
    return ROLE_ICONS.get(role_name, "📁")  # Default icon for new roles


# Make function available in templates
app.jinja_env.globals.update(get_role_icon=get_role_icon)


# Helper functions for SLA calculation
def calculate_sla_days(start_time, end_time):
    """Calculate SLA in calendar days"""
    if not start_time or not end_time:
        return None
    delta = end_time - start_time
    # If there's any time difference, count at least 1 day
    # This ensures consistency with weekday calculation
    if delta.total_seconds() > 0:
        return max(1, delta.days + (1 if delta.seconds > 0 else 0))
    return 0


def calculate_sla_weekdays(start_time, end_time):
    """Calculate SLA in weekdays (excluding weekends)"""
    if not start_time or not end_time:
        return None

    weekdays = 0
    current = start_time.date()
    end = end_time.date()

    while current <= end:
        if current.weekday() < 5:  # Monday = 0, Sunday = 6
            weekdays += 1
        current = current + __import__("datetime").timedelta(days=1)

    return weekdays


# Make SLA functions available in templates
app.jinja_env.globals.update(calculate_sla_days=calculate_sla_days)
app.jinja_env.globals.update(calculate_sla_weekdays=calculate_sla_weekdays)


# Database Models
class Role(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role_name = db.Column(db.String(100), nullable=False)
    job_description = db.Column(db.Text, nullable=False)
    skills = db.Column(db.Text, nullable=False)
    experience = db.Column(db.String(50), nullable=False)
    positions = db.Column(db.Integer, nullable=False)
    remarks = db.Column(db.Text)
    managers = db.Column(db.Text)  # Comma-separated manager names
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(IST).replace(tzinfo=None)
    )
    is_predefined = db.Column(db.Boolean, default=False)
    acknowledged = db.Column(db.Boolean, default=False)  # TCS acknowledgment status
    candidates = db.relationship("Candidate", backref="role", lazy=True)
    hires = db.relationship(
        "Hire", backref="role", lazy=True, cascade="all, delete-orphan"
    )


class Hire(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("role.id"), nullable=False)
    hire_number = db.Column(db.Integer, nullable=False)  # Hire 1, Hire 2, etc.
    job_role = db.Column(
        db.String(200)
    )  # Specific job role (e.g., Backend Developer, Frontend Developer)
    job_description = db.Column(db.Text, nullable=False)
    skills = db.Column(db.Text, nullable=False)
    experience = db.Column(db.String(50), nullable=False)
    positions = db.Column(db.Integer, nullable=False)
    remarks = db.Column(db.Text)
    location = db.Column(db.String(200))  # Location (free text field)
    acknowledged = db.Column(db.Boolean, default=False)  # TCS acknowledgment per hire
    acknowledgement_time = db.Column(db.DateTime)  # Time when TCS acknowledged
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(IST).replace(tzinfo=None)
    )
    candidates = db.relationship("Candidate", backref="hire", lazy=True)


class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(200))  # Candidate email address
    experience = db.Column(db.String(50), nullable=False)
    resume_filename = db.Column(db.String(255), nullable=False)
    profile_link = db.Column(db.String(500))  # LinkedIn/Portfolio URL
    role_id = db.Column(db.Integer, db.ForeignKey("role.id"), nullable=False)
    hire_id = db.Column(
        db.Integer, db.ForeignKey("hire.id"), nullable=True
    )  # Link to specific hire
    status = db.Column(
        db.String(50), default="Pending"
    )  # Pending, WPP Accepted, WPP Rejected, Interview Scheduled, Hired, Final Rejected
    feedback = db.Column(db.Text)
    rating = db.Column(db.Integer)  # Rating 1-10 (only for final review)
    interview_date = db.Column(db.String(50))
    interview_time = db.Column(db.String(50))
    interview_timezone = db.Column(
        db.String(50), default="IST"
    )  # Timezone for interview
    interview_date_range_start = db.Column(
        db.String(50)
    )  # Recommended interview start date
    interview_date_range_end = db.Column(
        db.String(50)
    )  # Recommended interview end date
    meeting_link = db.Column(db.String(255))
    submitted_at = db.Column(
        db.DateTime, default=lambda: datetime.now(IST).replace(tzinfo=None)
    )
    hired_at = db.Column(db.DateTime)  # Time when candidate was hired
    onboarding_start_date = db.Column(db.String(50))  # Onboarding start date


class Timesheet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    approver = db.Column(db.String(100), nullable=False)
    billable_days = db.Column(db.Float, nullable=False)
    location = db.Column(db.String(100), nullable=False)
    rate = db.Column(db.Float, nullable=False)
    invoice_amount = db.Column(db.Float, nullable=False)
    remark = db.Column(db.String(255))
    status = db.Column(
        db.String(50), default="pending"
    )  # pending, approved, unapproved
    reason = db.Column(db.String(255))  # Reason for unapproval
    batch_id = db.Column(
        db.String(100)
    )  # Unique batch identifier for grouped submissions
    submitted_at = db.Column(
        db.DateTime, default=lambda: datetime.now(IST).replace(tzinfo=None)
    )
    approved_at = db.Column(db.DateTime)


# Initialize database and create predefined roles
def init_db():
    with app.app_context():
        db.create_all()

        # Check if predefined roles exist
        if Role.query.filter_by(is_predefined=True).count() == 0:
            predefined_roles = [
                {
                    "role_name": "Software Engineering",
                    "job_description": "Design, develop and maintain software applications",
                    "skills": "Java, Python, JavaScript, React, Node.js, Microservices, Cloud",
                    "experience": "3-6 years",
                    "positions": 0,
                    "is_predefined": True,
                },
                {
                    "role_name": "Architecture and Experience Design",
                    "job_description": "Design system architecture and user experience solutions",
                    "skills": "System Design, UX/UI, Figma, Solution Architecture, Design Patterns",
                    "experience": "5-8 years",
                    "positions": 0,
                    "is_predefined": True,
                },
                {
                    "role_name": "DevOps & Quality Assurance",
                    "job_description": "Implement CI/CD pipelines and ensure quality standards",
                    "skills": "Jenkins, Docker, Kubernetes, Selenium, Test Automation, AWS",
                    "experience": "3-6 years",
                    "positions": 0,
                    "is_predefined": True,
                },
                {
                    "role_name": "Data Analytics",
                    "job_description": "Analyze data and provide business insights",
                    "skills": "SQL, Python, Power BI, Tableau, Data Modeling, Statistics",
                    "experience": "2-5 years",
                    "positions": 0,
                    "is_predefined": True,
                },
                {
                    "role_name": "Delivery Including Agile",
                    "job_description": "Manage project delivery using Agile methodologies",
                    "skills": "Scrum, Kanban, JIRA, Project Management, Stakeholder Management",
                    "experience": "4-7 years",
                    "positions": 0,
                    "is_predefined": True,
                },
            ]

            for role_data in predefined_roles:
                role = Role(**role_data)
                db.session.add(role)

            db.session.commit()
            print("Predefined roles created successfully!")


# Helper function to get current month statistics
def get_current_month_stats():
    now = datetime.now()
    first_day = datetime(now.year, now.month, 1)
    if now.month == 12:
        last_day = datetime(now.year + 1, 1, 1) - timedelta(seconds=1)
    else:
        last_day = datetime(now.year, now.month + 1, 1) - timedelta(seconds=1)

    # Get hires for current month
    hires_this_month = Hire.query.filter(
        Hire.acknowledgement_time >= first_day, Hire.acknowledgement_time <= last_day
    ).all()

    total_hires_requested = sum(hire.positions for hire in hires_this_month)

    candidates_this_month = Candidate.query.filter(
        Candidate.submitted_at >= first_day, Candidate.submitted_at <= last_day
    ).all()

    # Calculate SLA for hired candidates
    hired_candidates = [c for c in candidates_this_month if c.status == "Hired"]
    sla_days_list = []
    sla_weekdays_list = []
    for c in hired_candidates:
        if c.hire and c.hire.acknowledgement_time and c.hired_at:
            days = calculate_sla_days(c.hire.acknowledgement_time, c.hired_at)
            weekdays = calculate_sla_weekdays(c.hire.acknowledgement_time, c.hired_at)
            if days is not None:
                sla_days_list.append(days)
            if weekdays is not None:
                sla_weekdays_list.append(weekdays)

    avg_sla_days = (
        round(sum(sla_days_list) / len(sla_days_list), 1) if sla_days_list else 0
    )
    avg_sla_weekdays = (
        round(sum(sla_weekdays_list) / len(sla_weekdays_list), 1)
        if sla_weekdays_list
        else 0
    )

    return {
        "total_hires_requested": total_hires_requested,
        "total_candidates": len(candidates_this_month),
        "pending": len([c for c in candidates_this_month if c.status == "Pending"]),
        "wpp_accepted": len(
            [c for c in candidates_this_month if c.status == "WPP Accepted"]
        ),
        "wpp_rejected": len(
            [c for c in candidates_this_month if c.status == "WPP Rejected"]
        ),
        "interview_scheduled": len(
            [c for c in candidates_this_month if c.status == "Interview Scheduled"]
        ),
        "hired": len([c for c in candidates_this_month if c.status == "Hired"]),
        "rejected": len(
            [
                c
                for c in candidates_this_month
                if c.status in ["WPP Rejected", "Final Rejected"]
            ]
        ),
        "avg_sla_days": avg_sla_days,
        "avg_sla_weekdays": avg_sla_weekdays,
        "month_name": calendar.month_name[now.month],
        "year": now.year,
    }


# Routes
@app.route("/")
def index():
    # Landing page with portal selection
    return render_template("index.html")


# Login routes
@app.route("/wpp-login")
def wpp_login():
    return render_template("wpp_login.html")


@app.route("/tcs-login")
def tcs_login():
    return render_template("tcs_login.html")


@app.route("/api/wpp-login", methods=["POST"])
def api_wpp_login():
    data = request.json
    username = data.get("username")
    password = data.get("password")

    if (
        username == WPP_CREDENTIALS["username"]
        and password == WPP_CREDENTIALS["password"]
    ):
        session["wpp_logged_in"] = True
        session["user_type"] = "wpp"
        return jsonify({"success": True, "message": "Login successful"})
    else:
        return (
            jsonify({"success": False, "message": "Invalid username or password"}),
            401,
        )


@app.route("/api/tcs-login", methods=["POST"])
def api_tcs_login():
    data = request.json
    username = data.get("username")
    password = data.get("password")

    if (
        username == TCS_CREDENTIALS["username"]
        and password == TCS_CREDENTIALS["password"]
    ):
        session["tcs_logged_in"] = True
        session["user_type"] = "tcs"
        return jsonify({"success": True, "message": "Login successful"})
    else:
        return (
            jsonify({"success": False, "message": "Invalid username or password"}),
            401,
        )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/wpp-portal")
@wpp_login_required
def wpp_portal():
    roles = Role.query.all()
    current_month_stats = get_current_month_stats()

    # Calculate current month positions for each role
    now = datetime.now()
    first_day = datetime(now.year, now.month, 1)
    if now.month == 12:
        last_day = datetime(now.year + 1, 1, 1) - timedelta(seconds=1)
    else:
        last_day = datetime(now.year, now.month + 1, 1) - timedelta(seconds=1)

    # Get current month positions
    role_positions = {}
    for role in roles:
        # Get hires created in current month (using created_at, not acknowledgement_time)
        current_month_hires = Hire.query.filter(
            Hire.role_id == role.id,
            Hire.created_at >= first_day,
            Hire.created_at <= last_day,
        ).all()

        total_positions = sum(hire.positions for hire in current_month_hires)
        role_positions[role.id] = total_positions

    return render_template(
        "wpp_portal.html",
        roles=roles,
        current_month_stats=current_month_stats,
        role_positions=role_positions,
    )


@app.route("/tcs-portal")
@tcs_login_required
def tcs_portal():
    # Show all roles
    roles = Role.query.all()
    # Count approved candidates waiting for interview
    approved_count = Candidate.query.filter_by(status="WPP Accepted").count()
    current_month_stats = get_current_month_stats()

    # Calculate current month positions for each role
    now = datetime.now()
    first_day = datetime(now.year, now.month, 1)
    if now.month == 12:
        last_day = datetime(now.year + 1, 1, 1) - timedelta(seconds=1)
    else:
        last_day = datetime(now.year, now.month + 1, 1) - timedelta(seconds=1)

    # Get current month positions
    role_positions = {}
    for role in roles:
        # Get hires created in current month (using created_at, not acknowledgement_time)
        current_month_hires = Hire.query.filter(
            Hire.role_id == role.id,
            Hire.created_at >= first_day,
            Hire.created_at <= last_day,
        ).all()

        total_positions = sum(hire.positions for hire in current_month_hires)
        role_positions[role.id] = total_positions

    return render_template(
        "tcs_portal.html",
        roles=roles,
        approved_count=approved_count,
        current_month_stats=current_month_stats,
        role_positions=role_positions,
    )


@app.route("/customer-portal")
def customer_portal():
    # Redirect old route to new WPP portal
    roles = Role.query.all()
    return render_template("wpp_portal.html", roles=roles)


@app.route("/role/<int:role_id>")
def role_details(role_id):
    role = Role.query.get_or_404(role_id)
    return render_template("new_hire.html", role=role, role_name=role.role_name)


@app.route("/api/submit-role", methods=["POST"])
def submit_role():
    try:
        data = request.json
        positions_data = data.get("positions_data", [])

        if not positions_data:
            return (
                jsonify({"success": False, "message": "No positions data provided"}),
                400,
            )

        # Process each position row
        for pos_data in positions_data:
            role_name = pos_data.get("role_name")
            job_role = pos_data.get(
                "job_role", ""
            )  # This is the specific job title like "Junior AI Developer"

            # Check if role already exists
            existing_role = Role.query.filter_by(role_name=role_name).first()

            if existing_role:
                # Create a new hire for this existing role
                hire_count = Hire.query.filter_by(role_id=existing_role.id).count()
                hire_number = f"HIRE-{existing_role.id}-{hire_count + 1:03d}"
                new_hire = Hire(
                    role_id=existing_role.id,
                    hire_number=hire_number,
                    job_role=job_role,  # Store the specific job role
                    job_description=pos_data.get("job_description", ""),
                    skills=pos_data.get("skills", ""),
                    experience=pos_data.get("experience", ""),
                    positions=int(pos_data.get("positions", 1)),
                    location=pos_data.get("location", ""),
                    remarks=pos_data.get("remarks", ""),
                    acknowledged=False,
                    acknowledgement_time=datetime.now(IST).replace(
                        tzinfo=None
                    ),  # Set to current IST time when hire is created
                )
                db.session.add(new_hire)

                # Update role's total positions
                existing_role.positions += int(pos_data.get("positions", 1))
                existing_role.acknowledged = False
            else:
                # Skip if role doesn't exist - don't create new role cards from Excel upload
                # Only create hire requests for existing roles
                continue

        db.session.commit()
        return jsonify(
            {"success": True, "message": "Hire request(s) submitted successfully!"}
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/download-template")
def download_template():
    """Download the Excel template for multi-hire with Software Engineering roles"""
    from io import BytesIO

    import pandas as pd

    # Define Software Engineering job roles with descriptions and skills
    data = {
        "Job Role": [
            "Application Support Analyst",
            "Backend Developer",
            "Frontend Developer",
            "Full Stack Engineer",
            "Principal Software Engineer",
        ],
        "Job Description": [
            "Provide technical support and troubleshooting for software applications, ensuring optimal performance and user satisfaction",
            "Design and develop server-side logic, APIs, and database structures for web applications",
            "Create responsive and interactive user interfaces using modern web technologies",
            "Develop both client-side and server-side software, handling complete application development",
            "Lead technical architecture and design decisions, mentor teams, and drive engineering excellence",
        ],
        "Skills": [
            "Application Support, Troubleshooting, SQL, ITIL, Incident Management, Problem Solving",
            "Java, Python, Node.js, REST APIs, SQL, NoSQL, Microservices, Spring Boot",
            "React, Angular, Vue.js, JavaScript, HTML5, CSS3, TypeScript, Responsive Design",
            "React, Node.js, Java, Python, MongoDB, PostgreSQL, REST APIs, Docker, AWS",
            "System Architecture, Microservices, Cloud (AWS/Azure), Leadership, Design Patterns, Scalability",
        ],
        "Experience": [
            "Junior (0-2 years)",
            "Intermediate (2-5 years)",
            "Senior (5-8 years)",
            "Senior (5-8 years)",
            "Specialist (8+ years)",
        ],
        "Positions": [1, 1, 1, 1, 1],
        "Location": ["India", "India", "India", "India", "India"],
        "Remarks": ["", "", "", "", ""],
    }

    # Create DataFrame
    df = pd.DataFrame(data)

    # Create Excel file in memory
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Software Engineering Roles")

        # Get the workbook and worksheet
        workbook = writer.book
        worksheet = writer.sheets["Software Engineering Roles"]

        # Set column widths
        worksheet.column_dimensions["A"].width = 30
        worksheet.column_dimensions["B"].width = 80
        worksheet.column_dimensions["C"].width = 80
        worksheet.column_dimensions["D"].width = 25
        worksheet.column_dimensions["E"].width = 12
        worksheet.column_dimensions["F"].width = 15
        worksheet.column_dimensions["G"].width = 30

    output.seek(0)

    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="Software_Engineering_Roles_Template.xlsx",
    )


@app.route("/api/parse-excel", methods=["POST"])
def parse_excel():
    """Parse Excel file and return data for preview"""
    try:
        if "excel_file" not in request.files:
            return jsonify({"success": False, "message": "No file uploaded"}), 400

        file = request.files["excel_file"]
        if file.filename == "":
            return jsonify({"success": False, "message": "No file selected"}), 400

        # Read Excel file
        import pandas as pd

        df = pd.read_excel(file)

        # Remove 'Actions' column if it exists
        if "Actions" in df.columns:
            df = df.drop("Actions", axis=1)

        # Validate required columns (removed Select Managers)
        required_columns = [
            "Job Role",
            "Job Description",
            "Skills",
            "Experience",
            "Positions",
            "Location",
            "Remarks",
        ]
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return (
                jsonify(
                    {
                        "success": False,
                        "message": f"Missing columns: {', '.join(missing_columns)}",
                    }
                ),
                400,
            )

        positions = []

        # Process each row
        for index, row in df.iterrows():
            # Skip empty rows
            if pd.isna(row["Job Role"]) or str(row["Job Role"]).strip() == "":
                continue

            positions.append(
                {
                    "job_role": str(row["Job Role"]).strip(),
                    "job_description": (
                        str(row["Job Description"])
                        if pd.notna(row["Job Description"])
                        else ""
                    ),
                    "skills": str(row["Skills"]) if pd.notna(row["Skills"]) else "",
                    "experience": (
                        str(row["Experience"])
                        if pd.notna(row["Experience"])
                        else "Junior (0-2 years)"
                    ),
                    "positions": (
                        int(row["Positions"]) if pd.notna(row["Positions"]) else 1
                    ),
                    "location": (
                        str(row["Location"]) if pd.notna(row["Location"]) else "India"
                    ),
                    "remarks": str(row["Remarks"]) if pd.notna(row["Remarks"]) else "",
                }
            )

        return jsonify(
            {"success": True, "positions": positions, "count": len(positions)}
        )
    except Exception as e:
        import traceback

        error_details = traceback.format_exc()
        print(f"Error parsing Excel: {error_details}")  # Log to console
        return (
            jsonify({"success": False, "message": f"Error processing file: {str(e)}"}),
            400,
        )


@app.route("/api/add-new-role", methods=["POST"])
def add_new_role():
    try:
        data = request.json
        role_name = data.get("role_name")

        # Check if role already exists
        existing_role = Role.query.filter_by(role_name=role_name).first()
        if existing_role:
            return jsonify({"success": False, "message": "Role already exists!"}), 400

        # Create new role with default values
        new_role = Role(
            role_name=role_name,
            job_description="Job description to be defined",
            skills="Skills to be defined",
            experience="1-3 years",
            positions=1,
            remarks="",
            is_predefined=False,
        )
        db.session.add(new_role)
        db.session.commit()

        return jsonify({"success": True, "message": "New role added successfully!"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/api/delete-role/<int:role_id>", methods=["DELETE"])
def delete_role(role_id):
    try:
        role = Role.query.get(role_id)
        if not role:
            return jsonify({"success": False, "message": "Role not found!"}), 404

        # Delete associated candidates
        Candidate.query.filter_by(role_id=role_id).delete()

        # Delete associated hires
        Hire.query.filter_by(role_id=role_id).delete()

        # Delete the role
        db.session.delete(role)
        db.session.commit()

        return jsonify(
            {
                "success": True,
                "message": f'Role "{role.role_name}" deleted successfully!',
            }
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/api/send-hire-notification", methods=["POST"])
def send_hire_notification():
    try:
        data = request.json
        to_email = data.get("to")
        subject = data.get("subject")
        message = data.get("message")
        role_name = data.get("role_name")
        ack_time = data.get("acknowledgement_time")

        # In production, you would send actual email here using SMTP
        # For now, we'll just log it and return success
        print(f"\n{'=' * 60}")
        print(f"EMAIL NOTIFICATION")
        print(f"{'=' * 60}")
        print(f"To: {to_email}")
        print(f"Subject: {subject}")
        print(f"Role: {role_name}")
        print(f"Acknowledgement Time: {ack_time}")
        print(f"Message:\n{message}")
        print(f"{'=' * 60}\n")

        # TODO: Implement actual email sending with SMTP
        # Example:
        # send_email(to_email, subject, message)

        return jsonify(
            {
                "success": True,
                "message": "Email notification sent successfully! (Note: Configure SMTP for actual email delivery)",
            }
        )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/delivery-manager")
def delivery_manager():
    # Redirect old route to new TCS portal
    roles = Role.query.all()
    approved_count = Candidate.query.filter_by(status="Customer Accepted").count()
    return render_template(
        "tcs_portal.html", roles=roles, approved_count=approved_count
    )


@app.route("/apply/<int:role_id>")
def apply_role(role_id):
    role = Role.query.get_or_404(role_id)

    # Get month and year from query parameters (default to current month)
    now = datetime.now()
    month = request.args.get("month", now.month, type=int)
    year = request.args.get("year", now.year, type=int)

    # Calculate date range for selected month
    first_day = datetime(year, month, 1)
    if month == 12:
        last_day = datetime(year + 1, 1, 1) - timedelta(seconds=1)
    else:
        last_day = datetime(year, month + 1, 1) - timedelta(seconds=1)

    # Get hires for this role ONLY for the current/selected month
    all_hires = (
        Hire.query.filter(
            Hire.role_id == role_id,
            Hire.created_at >= first_day,
            Hire.created_at <= last_day,
        )
        .order_by(Hire.hire_number)
        .all()
    )

    # Remove duplicates based on job_role (show unique job roles as filters)
    seen_job_roles = set()
    hires = []
    for hire in all_hires:
        if hire.job_role not in seen_job_roles:
            seen_job_roles.add(hire.job_role)
            hires.append(hire)

    return render_template(
        "apply_form.html",
        role=role,
        hires=hires,
        selected_month=month,
        selected_year=year,
    )


@app.route("/api/submit-candidate", methods=["POST"])
def submit_candidate():
    try:
        name = request.form.get("name")
        email = request.form.get("email", "")
        experience = request.form.get("experience")
        profile_link = request.form.get("profile_link", "")
        role_id = request.form.get("role_id")
        hire_id = request.form.get("hire_id")  # Get selected hire

        # Validate required fields
        if not name:
            return (
                jsonify({"success": False, "message": "Candidate name is required"}),
                400,
            )
        if not experience:
            return jsonify({"success": False, "message": "Experience is required"}), 400
        if not role_id:
            return jsonify({"success": False, "message": "Role ID is required"}), 400

        # Handle file upload
        if "resume" not in request.files:
            return (
                jsonify({"success": False, "message": "No resume file uploaded"}),
                400,
            )

        file = request.files["resume"]
        if file.filename == "":
            return jsonify({"success": False, "message": "No file selected"}), 400

        # Validate file extension
        allowed_extensions = {"pdf", "doc", "docx"}
        if (
            "." not in file.filename
            or file.filename.rsplit(".", 1)[1].lower() not in allowed_extensions
        ):
            return (
                jsonify(
                    {
                        "success": False,
                        "message": "Invalid file type. Only PDF, DOC, DOCX allowed",
                    }
                ),
                400,
            )

        # Ensure upload folder exists
        upload_folder = app.config["UPLOAD_FOLDER"]
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder)

        # Save file
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{filename}"
        file_path = os.path.join(upload_folder, filename)
        file.save(file_path)

        # Create candidate record
        candidate = Candidate(
            name=name,
            email=email if email else None,
            experience=experience,
            profile_link=profile_link if profile_link else None,
            resume_filename=filename,
            role_id=int(role_id),
            hire_id=int(hire_id) if hire_id else None,
            status="Pending",
        )
        db.session.add(candidate)
        db.session.commit()

        return jsonify({"success": True, "message": "Profile submitted successfully!"})
    except Exception as e:
        db.session.rollback()
        print(f"Error submitting candidate: {str(e)}")  # Log error to console
        return jsonify({"success": False, "message": f"Error: {str(e)}"}), 400


@app.route("/dm-worklist")
def dm_worklist():
    # Show candidates approved by WPP (waiting for interview scheduling)
    candidates = (
        Candidate.query.filter_by(status="WPP Accepted")
        .order_by(Candidate.submitted_at.desc())
        .all()
    )
    return render_template("dm_worklist.html", candidates=candidates)


@app.route("/api/candidate/<int:candidate_id>/review", methods=["POST"])
def review_candidate(candidate_id):
    # This endpoint is no longer used - DM doesn't review, only customer does
    return jsonify({"success": False, "message": "This endpoint is deprecated"}), 400


@app.route("/api/candidate/<int:candidate_id>/schedule-interview", methods=["POST"])
def schedule_interview(candidate_id):
    try:
        data = request.json
        candidate = Candidate.query.get_or_404(candidate_id)

        candidate.status = "Interview Scheduled"
        candidate.interview_date = data.get("date")
        candidate.interview_time = data.get("time")
        candidate.interview_timezone = data.get("timezone", "IST")
        candidate.meeting_link = data.get("meeting_link")

        db.session.commit()

        return jsonify(
            {"success": True, "message": "TCS says: Interview scheduled successfully!"}
        )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/api/candidate/<int:candidate_id>/hire", methods=["POST"])
def hire_candidate(candidate_id):
    try:
        data = request.json
        candidate = Candidate.query.get_or_404(candidate_id)

        candidate.status = "Hired"
        candidate.hired_at = datetime.now(IST).replace(tzinfo=None)
        candidate.feedback = data.get("feedback", "")
        candidate.onboarding_start_date = data.get("onboarding_start_date", "")
        candidate.rating = data.get("rating")

        db.session.commit()

        return jsonify({"success": True, "message": "Candidate hired successfully!"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/api/candidate/<int:candidate_id>/reschedule-interview", methods=["POST"])
def reschedule_interview(candidate_id):
    try:
        data = request.json
        candidate = Candidate.query.get_or_404(candidate_id)

        candidate.status = "Interview Rescheduled"
        candidate.interview_date = data.get("date")
        candidate.interview_time = data.get("time")
        candidate.interview_timezone = data.get("timezone", "IST")
        candidate.meeting_link = data.get("meeting_link", candidate.meeting_link)

        db.session.commit()

        return jsonify(
            {"success": True, "message": "Interview rescheduled successfully!"}
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/api/hire/<int:hire_id>/acknowledge", methods=["POST"])
def acknowledge_hire(hire_id):
    try:
        hire = Hire.query.get_or_404(hire_id)

        if not hire.acknowledged:
            hire.acknowledged = True
            hire.acknowledgement_time = datetime.now(IST).replace(tzinfo=None)
            db.session.commit()
            return jsonify(
                {
                    "success": True,
                    "message": f"TCS says: Acknowledgment sent to WPP for Hire {hire.hire_number}!",
                    "send_email": True,
                }
            )
        else:
            return jsonify(
                {
                    "success": True,
                    "message": "Already acknowledged",
                    "send_email": False,
                }
            )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/customer-worklist")
def customer_worklist():
    candidates = Candidate.query.order_by(Candidate.submitted_at.desc()).all()
    # Count pending candidates waiting for WPP review
    pending_count = Candidate.query.filter_by(status="Pending").count()
    return render_template(
        "customer_worklist.html", candidates=candidates, pending_count=pending_count
    )


@app.route("/tcs-status")
def tcs_status():
    # Get date range parameters
    start_date_param = request.args.get("start_date")
    end_date_param = request.args.get("end_date")

    if start_date_param and end_date_param:
        # Parse date strings (format: YYYY-MM-DD)
        start_date = datetime.strptime(start_date_param, "%Y-%m-%d")
        end_date = datetime.strptime(end_date_param, "%Y-%m-%d")
        # Set end_date to end of day
        end_date = end_date.replace(hour=23, minute=59, second=59)

        candidates = (
            Candidate.query.filter(
                Candidate.submitted_at >= start_date, Candidate.submitted_at <= end_date
            )
            .order_by(Candidate.submitted_at.desc())
            .all()
        )
    else:
        # Default to current month
        now = datetime.now()
        first_day = datetime(now.year, now.month, 1)
        if now.month == 12:
            last_day = datetime(now.year + 1, 1, 1) - timedelta(seconds=1)
        else:
            last_day = datetime(now.year, now.month + 1, 1) - timedelta(seconds=1)

        candidates = (
            Candidate.query.filter(
                Candidate.submitted_at >= first_day, Candidate.submitted_at <= last_day
            )
            .order_by(Candidate.submitted_at.desc())
            .all()
        )

        # Set default date range to current month
        start_date_param = first_day.strftime("%Y-%m-%d")
        end_date_param = last_day.strftime("%Y-%m-%d")

    return render_template(
        "tcs_status.html",
        candidates=candidates,
        start_date=start_date_param,
        end_date=end_date_param,
    )


@app.route("/api/candidates")
def get_candidates():
    candidates = Candidate.query.all()
    candidates_data = []
    for candidate in candidates:
        candidates_data.append(
            {
                "id": candidate.id,
                "name": candidate.name,
                "role": candidate.role.role_name,
                "experience": candidate.experience,
                "status": candidate.status,
                "feedback": candidate.feedback,
                "interview_date": candidate.interview_date,
                "interview_time": candidate.interview_time,
                "meeting_link": candidate.meeting_link,
                "submitted_at": candidate.submitted_at.strftime("%Y-%m-%d %H:%M"),
            }
        )
    return jsonify(candidates_data)


@app.route("/workflow")
def workflow():
    # Get date filter parameters
    start_date_str = request.args.get("start_date")
    end_date_str = request.args.get("end_date")

    # Build query based on date filter
    if start_date_str and end_date_str:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
        end_date = end_date.replace(
            hour=23, minute=59, second=59
        )  # Include full end date

        candidates_query = Candidate.query.filter(
            Candidate.submitted_at >= start_date, Candidate.submitted_at <= end_date
        )
    else:
        candidates_query = Candidate.query

    # Calculate statistics
    total_roles = Role.query.count()
    total_candidates = candidates_query.count()
    pending = candidates_query.filter_by(status="Pending").count()
    wpp_accepted = candidates_query.filter_by(status="WPP Accepted").count()
    wpp_rejected = candidates_query.filter_by(status="WPP Rejected").count()
    interview_scheduled = candidates_query.filter_by(
        status="Interview Scheduled"
    ).count()
    hired = candidates_query.filter_by(status="Hired").count()
    final_rejected = candidates_query.filter_by(status="Final Rejected").count()

    # Get all hires for KPI calculations
    if start_date_str and end_date_str:
        all_hires = Hire.query.filter(
            Hire.created_at >= start_date, Hire.created_at <= end_date
        ).all()
    else:
        all_hires = Hire.query.all()

    # KPI 1: Time to Respond (%)
    # Formula: (No. of hire requests acknowledged within 24 hours / Total hire requests) × 100
    total_hire_requests = len(all_hires)
    acknowledged_within_24hrs = 0
    for hire in all_hires:
        if hire.acknowledged and hire.acknowledgement_time and hire.created_at:
            time_diff = hire.acknowledgement_time - hire.created_at
            if time_diff.total_seconds() <= 86400:  # 24 hours = 86400 seconds
                acknowledged_within_24hrs += 1

    kpi_time_to_respond = (
        round((acknowledged_within_24hrs / total_hire_requests * 100), 1)
        if total_hire_requests > 0
        else 0
    )

    # KPI 2: Time to Provide (%)
    # Formula: (Positions with 1-3 candidates submitted within 10 days / Total positions) × 100
    total_positions = sum(hire.positions for hire in all_hires)
    positions_filled_on_time = 0
    for hire in all_hires:
        if hire.acknowledged and hire.acknowledgement_time:
            # Count candidates submitted within 10 days
            candidates_for_hire = [
                c for c in candidates_query.all() if c.hire_id == hire.id
            ]
            candidates_within_10_days = []
            for candidate in candidates_for_hire:
                if candidate.submitted_at:
                    time_diff = candidate.submitted_at - hire.acknowledgement_time
                    if time_diff.days <= 10 and time_diff.days >= 0:
                        candidates_within_10_days.append(candidate)

            # Check if 1-3 candidates submitted
            if 1 <= len(candidates_within_10_days) <= 3:
                positions_filled_on_time += hire.positions

    kpi_time_to_provide = (
        round((positions_filled_on_time / total_positions * 100), 1)
        if total_positions > 0
        else 0
    )

    # KPI 3: Time to Staff (%)
    # Formula: (Associates who started work within 8 weeks / Total selected) × 100
    all_candidates = candidates_query.all()
    hired_candidates_list = [c for c in all_candidates if c.status == "Hired"]
    started_within_8_weeks = 0
    for candidate in hired_candidates_list:
        if (
            candidate.hire
            and candidate.hire.acknowledgement_time
            and candidate.hired_at
        ):
            time_diff = candidate.hired_at - candidate.hire.acknowledgement_time
            if time_diff.days <= 56:  # 8 weeks = 56 days
                started_within_8_weeks += 1

    kpi_time_to_staff = (
        round((started_within_8_weeks / len(hired_candidates_list) * 100), 1)
        if hired_candidates_list
        else 0
    )

    # KPI 4: Profile Quality (%)
    # Formula: (Resumes accepted / Resumes submitted) × 100
    total_resumes = len(all_candidates)
    accepted_resumes = len(
        [
            c
            for c in all_candidates
            if c.status in ["WPP Accepted", "Interview Scheduled", "Hired"]
        ]
    )
    kpi_profile_quality = (
        round((accepted_resumes / total_resumes * 100), 1) if total_resumes > 0 else 0
    )

    # KPI 5: Conversion Rate (%)
    # Formula: (Candidates accepted after interview / Candidates interviewed) × 100
    interviewed_candidates = len(
        [
            c
            for c in all_candidates
            if c.status in ["Interview Scheduled", "Hired", "Final Rejected"]
        ]
    )
    accepted_after_interview = len([c for c in all_candidates if c.status == "Hired"])
    kpi_conversion_rate = (
        round((accepted_after_interview / interviewed_candidates * 100), 1)
        if interviewed_candidates > 0
        else 0
    )

    # Get role-wise statistics with SLA
    roles = Role.query.all()
    role_stats = []
    for role in roles:
        if start_date_str and end_date_str:
            role_candidates = candidates_query.filter_by(role_id=role.id).all()
            # Get hires for this role in date range
            role_hires = Hire.query.filter(
                Hire.role_id == role.id,
                Hire.created_at >= start_date,
                Hire.created_at <= end_date,
            ).all()
        else:
            role_candidates = Candidate.query.filter_by(role_id=role.id).all()
            role_hires = Hire.query.filter_by(role_id=role.id).all()

        hire_requests = sum(hire.positions for hire in role_hires)
        hired_candidates = [c for c in role_candidates if c.status == "Hired"]

        # Calculate SLA for hired candidates
        sla_days_list = []
        sla_weekdays_list = []
        for c in hired_candidates:
            if c.hire and c.hire.acknowledgement_time and c.hired_at:
                days = calculate_sla_days(c.hire.acknowledgement_time, c.hired_at)
                weekdays = calculate_sla_weekdays(
                    c.hire.acknowledgement_time, c.hired_at
                )
                if days is not None:
                    sla_days_list.append(days)
                if weekdays is not None:
                    sla_weekdays_list.append(weekdays)

        avg_sla_days = (
            round(sum(sla_days_list) / len(sla_days_list), 1) if sla_days_list else 0
        )
        avg_sla_weekdays = (
            round(sum(sla_weekdays_list) / len(sla_weekdays_list), 1)
            if sla_weekdays_list
            else 0
        )

        stats = {
            "role_name": role.role_name,
            "hire_requests": hire_requests,
            "total": len(role_candidates),
            "pending": len([c for c in role_candidates if c.status == "Pending"]),
            "wpp_accepted": len(
                [c for c in role_candidates if c.status == "WPP Accepted"]
            ),
            "wpp_rejected": len(
                [c for c in role_candidates if c.status == "WPP Rejected"]
            ),
            "interview_scheduled": len(
                [c for c in role_candidates if c.status == "Interview Scheduled"]
            ),
            "hired": len(hired_candidates),
            "final_rejected": len(
                [c for c in role_candidates if c.status == "Final Rejected"]
            ),
            "avg_sla_days": avg_sla_days,
            "avg_sla_weekdays": avg_sla_weekdays,
        }
        role_stats.append(stats)

    return render_template(
        "workflow.html",
        total_roles=total_roles,
        total_candidates=total_candidates,
        pending=pending,
        wpp_accepted=wpp_accepted,
        wpp_rejected=wpp_rejected,
        interview_scheduled=interview_scheduled,
        hired=hired,
        final_rejected=final_rejected,
        role_stats=role_stats,
        kpi_time_to_respond=kpi_time_to_respond,
        kpi_time_to_provide=kpi_time_to_provide,
        kpi_time_to_staff=kpi_time_to_staff,
        kpi_profile_quality=kpi_profile_quality,
        kpi_conversion_rate=kpi_conversion_rate,
    )


@app.route("/flowchart")
def flowchart():
    """Flowchart creator tool"""
    return render_template("flowchart.html")


@app.route("/timesheet")
def timesheet():
    """Unified TCS Timesheet page (entry + status)"""
    return render_template("timesheet.html")


@app.route("/wpp-timesheet")
def wpp_timesheet():
    """WPP Timesheet review page"""
    return render_template("wpp_timesheet.html")


@app.route("/tcs-timesheet")
def tcs_timesheet():
    """TCS Timesheet status page"""
    return render_template("tcs_timesheet.html")


@app.route("/uploads/<filename>")
def download_file(filename):
    # Check if it's a preview request (for PDF viewing in browser)
    if request.args.get("preview") == "1":
        return send_from_directory(
            app.config["UPLOAD_FOLDER"], filename, as_attachment=False
        )
    return send_from_directory(
        app.config["UPLOAD_FOLDER"], filename, as_attachment=True
    )


@app.route("/submissions/<int:role_id>")
def submissions(role_id):
    role = Role.query.get_or_404(role_id)

    # Get month filter from query parameter (default to current month)
    month_filter = request.args.get("month")

    if month_filter:
        # Filter by specific month
        year, month = map(int, month_filter.split("-"))
        first_day = datetime(year, month, 1)
        if month == 12:
            last_day = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            last_day = datetime(year, month + 1, 1) - timedelta(seconds=1)

        candidates = (
            Candidate.query.filter(
                Candidate.role_id == role_id,
                Candidate.submitted_at >= first_day,
                Candidate.submitted_at <= last_day,
            )
            .order_by(Candidate.submitted_at.desc())
            .all()
        )
    else:
        # Default: show current month only
        now = datetime.now()
        first_day = datetime(now.year, now.month, 1)
        if now.month == 12:
            last_day = datetime(now.year + 1, 1, 1) - timedelta(seconds=1)
        else:
            last_day = datetime(now.year, now.month + 1, 1) - timedelta(seconds=1)

        candidates = (
            Candidate.query.filter(
                Candidate.role_id == role_id,
                Candidate.submitted_at >= first_day,
                Candidate.submitted_at <= last_day,
            )
            .order_by(Candidate.submitted_at.desc())
            .all()
        )

    # Get all hires for this role
    hires = Hire.query.filter_by(role_id=role_id).order_by(Hire.hire_number).all()

    # Calculate total positions from all hire requests
    total_hire_positions = sum(hire.positions for hire in hires)

    # Group candidates by job role name (not by hire ID)
    candidates_by_job_role = {}
    unique_job_roles = []

    for candidate in candidates:
        if candidate.hire_id:
            hire = next((h for h in hires if h.id == candidate.hire_id), None)
            if hire:
                job_role = hire.job_role if hire.job_role else "Unknown Job Role"
                if job_role not in candidates_by_job_role:
                    candidates_by_job_role[job_role] = []
                    unique_job_roles.append(job_role)
                candidates_by_job_role[job_role].append(candidate)

    # Candidates without hire assignment
    unassigned_candidates = [c for c in candidates if c.hire_id is None]

    # Determine if this is WPP or TCS view based on referrer or parameter
    view_type = request.args.get("view", "wpp")  # default to wpp
    return render_template(
        "submissions.html",
        role=role,
        candidates=candidates,
        candidates_by_job_role=candidates_by_job_role,
        unique_job_roles=unique_job_roles,
        unassigned_candidates=unassigned_candidates,
        view_type=view_type,
        total_hire_positions=total_hire_positions,
    )


@app.route("/preview-resume/<int:candidate_id>")
def preview_resume(candidate_id):
    candidate = Candidate.query.get_or_404(candidate_id)
    # Get view_type from query parameter (wpp or tcs)
    view_type = request.args.get("view", "wpp")
    return render_template(
        "preview_resume.html", candidate=candidate, view_type=view_type
    )


@app.route("/api/customer-review/<int:candidate_id>", methods=["POST"])
def customer_review(candidate_id):
    try:
        data = request.json
        candidate = Candidate.query.get_or_404(candidate_id)

        action = data.get("action")  # 'accept' or 'reject'
        feedback = data.get("feedback", "")
        interview_start = data.get("interview_date_range_start", "")
        interview_end = data.get("interview_date_range_end", "")

        if action == "accept":
            candidate.status = "WPP Accepted"
            candidate.feedback = (
                f"Initial Screening: Proceed with interview\n{feedback}"
            )
            if interview_start and interview_end:
                candidate.interview_date_range_start = interview_start
                candidate.interview_date_range_end = interview_end
                candidate.feedback += f"\nRecommended Interview Dates: {interview_start} to {interview_end}"
        elif action == "reject":
            candidate.status = "WPP Rejected"
            candidate.feedback = f"Initial Screening: Rejected\n{feedback}"

        db.session.commit()

        action_text = "accepted" if action == "accept" else "rejected"
        return jsonify(
            {
                "success": True,
                "message": f"WPP says: Candidate {action_text} successfully!",
            }
        )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/api/final-review/<int:candidate_id>", methods=["POST"])
def final_review(candidate_id):
    try:
        data = request.json
        candidate = Candidate.query.get_or_404(candidate_id)

        action = data.get("action")  # 'accept' or 'reject'

        if action == "accept":
            candidate.status = "Hired"
            candidate.hired_at = datetime.now(IST).replace(tzinfo=None)
            # Reduce available positions
            role = Role.query.get(candidate.role_id)
            if role and role.positions > 0:
                role.positions -= 1
        elif action == "reject":
            candidate.status = "Final Rejected"

        db.session.commit()

        if action == "accept":
            return jsonify({"success": True, "message": "🎉 Hired! Onboarding started"})
        else:
            return jsonify(
                {"success": True, "message": "Candidate rejected successfully!"}
            )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400


@app.route("/api/role-submissions/<int:role_id>")
def get_role_submissions(role_id):
    # Get month parameter or default to current month
    month_param = request.args.get("month")

    if month_param:
        year, month = map(int, month_param.split("-"))
        first_day = datetime(year, month, 1)
        if month == 12:
            last_day = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            last_day = datetime(year, month + 1, 1) - timedelta(seconds=1)
    else:
        # Default to current month
        now = datetime.now()
        first_day = datetime(now.year, now.month, 1)
        if now.month == 12:
            last_day = datetime(now.year + 1, 1, 1) - timedelta(seconds=1)
        else:
            last_day = datetime(now.year, now.month + 1, 1) - timedelta(seconds=1)

    # Count submissions for the specified month
    total_count = Candidate.query.filter(
        Candidate.role_id == role_id,
        Candidate.submitted_at >= first_day,
        Candidate.submitted_at <= last_day,
    ).count()

    # Count pending submissions (for TCS: candidates waiting for WPP review)
    pending_count = Candidate.query.filter(
        Candidate.role_id == role_id,
        Candidate.status == "Pending",
        Candidate.submitted_at >= first_day,
        Candidate.submitted_at <= last_day,
    ).count()

    # Count all actionable submissions (for WPP: Pending + Interview Scheduled)
    actionable_count = Candidate.query.filter(
        Candidate.role_id == role_id,
        Candidate.status.in_(["Pending", "WPP Accepted", "Interview Scheduled"]),
        Candidate.submitted_at >= first_day,
        Candidate.submitted_at <= last_day,
    ).count()

    # Count TCS actionable (candidates that need TCS action: WPP Accepted - need interview scheduling)
    tcs_actionable_count = Candidate.query.filter(
        Candidate.role_id == role_id,
        Candidate.status == "WPP Accepted",
        Candidate.submitted_at >= first_day,
        Candidate.submitted_at <= last_day,
    ).count()

    return jsonify(
        {
            "count": total_count,
            "pending": pending_count,
            "actionable": actionable_count,
            "tcs_actionable": tcs_actionable_count,
        }
    )


@app.route("/api/role-submissions-detailed/<int:role_id>")
def get_role_submissions_detailed(role_id):
    candidates = Candidate.query.filter_by(role_id=role_id).all()
    candidates_data = []
    for candidate in candidates:
        candidates_data.append(
            {
                "id": candidate.id,
                "name": candidate.name,
                "status": candidate.status,
                "feedback": candidate.feedback,
                "interview_date": candidate.interview_date,
                "interview_time": candidate.interview_time,
                "interview_timezone": candidate.interview_timezone,
                "meeting_link": candidate.meeting_link,
            }
        )
    return jsonify({"candidates": candidates_data})


@app.route("/api/monthly-stats")
def get_monthly_stats():
    """Get statistics for a specific month"""
    month_param = request.args.get("month")  # Format: YYYY-MM

    if not month_param:
        return jsonify({"error": "Month parameter required"}), 400

    try:
        year, month = map(int, month_param.split("-"))
        first_day = datetime(year, month, 1)
        if month == 12:
            last_day = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            last_day = datetime(year, month + 1, 1) - timedelta(seconds=1)

        # Get hires for this month (filter by created_at)
        hires_in_month = Hire.query.filter(
            Hire.created_at >= first_day, Hire.created_at <= last_day
        ).all()

        total_hires_requested = sum(hire.positions for hire in hires_in_month)

        # Get candidates submitted in this month
        candidates_in_month = Candidate.query.filter(
            Candidate.submitted_at >= first_day, Candidate.submitted_at <= last_day
        ).all()

        # Calculate SLA for hired candidates
        hired_candidates = [c for c in candidates_in_month if c.status == "Hired"]
        sla_days_list = []
        sla_weekdays_list = []
        for c in hired_candidates:
            if c.hire and c.hire.acknowledgement_time and c.hired_at:
                days = calculate_sla_days(c.hire.acknowledgement_time, c.hired_at)
                weekdays = calculate_sla_weekdays(
                    c.hire.acknowledgement_time, c.hired_at
                )
                if days is not None:
                    sla_days_list.append(days)
                if weekdays is not None:
                    sla_weekdays_list.append(weekdays)

        avg_sla_days = (
            round(sum(sla_days_list) / len(sla_days_list), 1) if sla_days_list else 0
        )
        avg_sla_weekdays = (
            round(sum(sla_weekdays_list) / len(sla_weekdays_list), 1)
            if sla_weekdays_list
            else 0
        )

        # Get role-wise positions for this month (filter by created_at)
        roles = Role.query.all()
        role_positions = {}
        for role in roles:
            role_hires = Hire.query.filter(
                Hire.role_id == role.id,
                Hire.created_at >= first_day,
                Hire.created_at <= last_day,
            ).all()
            role_positions[role.id] = sum(hire.positions for hire in role_hires)

        stats = {
            "total_hires_requested": total_hires_requested,
            "total_candidates": len(candidates_in_month),
            "pending": len([c for c in candidates_in_month if c.status == "Pending"]),
            "wpp_accepted": len(
                [c for c in candidates_in_month if c.status == "WPP Accepted"]
            ),
            "wpp_rejected": len(
                [c for c in candidates_in_month if c.status == "WPP Rejected"]
            ),
            "interview_scheduled": len(
                [c for c in candidates_in_month if c.status == "Interview Scheduled"]
            ),
            "hired": len([c for c in candidates_in_month if c.status == "Hired"]),
            "rejected": len(
                [
                    c
                    for c in candidates_in_month
                    if c.status in ["WPP Rejected", "Final Rejected"]
                ]
            ),
            "avg_sla_days": avg_sla_days,
            "avg_sla_weekdays": avg_sla_weekdays,
            "month_name": calendar.month_name[month],
            "year": year,
            "role_positions": role_positions,
        }

        return jsonify(stats)
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/role-hire-count/<int:role_id>")
def get_role_hire_count(role_id):
    """Get unacknowledged hire request count for a specific role and month (for red dot on Apply button)"""
    month_param = request.args.get("month")

    if month_param:
        year, month = map(int, month_param.split("-"))
        first_day = datetime(year, month, 1)
        if month == 12:
            last_day = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            last_day = datetime(year, month + 1, 1) - timedelta(seconds=1)
    else:
        # Default to current month
        now = datetime.now()
        first_day = datetime(now.year, now.month, 1)
        if now.month == 12:
            last_day = datetime(now.year + 1, 1, 1) - timedelta(seconds=1)
        else:
            last_day = datetime(now.year, now.month + 1, 1) - timedelta(seconds=1)

    # Count ONLY unacknowledged hire requests for this role in the specified month
    # Red dot should only show when there are hires that need acknowledgement
    hire_count = Hire.query.filter(
        Hire.role_id == role_id,
        Hire.acknowledged == False,  # Only unacknowledged hires
        Hire.acknowledgement_time >= first_day,
        Hire.acknowledgement_time <= last_day,
    ).count()

    return jsonify({"count": hire_count})


# Timesheet API Routes
@app.route("/api/submit-timesheets", methods=["POST"])
def submit_timesheets():
    """TCS submits timesheets for WPP approval"""
    try:
        data = request.json
        timesheets = data.get("timesheets", [])

        if not timesheets:
            return jsonify({"success": False, "message": "No timesheets provided"})

        # Generate a unique batch ID for this submission
        import uuid

        batch_id = str(uuid.uuid4())[:8]
        submission_time = datetime.now(IST).replace(tzinfo=None)

        # Check for duplicate submissions (same name, approver, billable_days, location within last 5 minutes)
        duplicate_count = 0
        added_count = 0

        for timesheet_data in timesheets:
            # Check if this exact timesheet was submitted recently (within 5 minutes)
            five_minutes_ago = submission_time - timedelta(minutes=5)
            existing = Timesheet.query.filter(
                Timesheet.name == timesheet_data["name"],
                Timesheet.approver == timesheet_data["approver"],
                Timesheet.billable_days == timesheet_data["billableDays"],
                Timesheet.location == timesheet_data["location"],
                Timesheet.submitted_at >= five_minutes_ago,
                Timesheet.status == "pending",
            ).first()

            if existing:
                duplicate_count += 1
                continue  # Skip duplicate

            # Add new timesheet with batch ID
            timesheet = Timesheet(
                name=timesheet_data["name"],
                approver=timesheet_data["approver"],
                billable_days=timesheet_data["billableDays"],
                location=timesheet_data["location"],
                rate=timesheet_data["rate"],
                invoice_amount=timesheet_data["invoiceAmount"],
                remark=timesheet_data["remark"],
                status="pending",
                batch_id=batch_id,
                submitted_at=submission_time,
            )
            db.session.add(timesheet)
            added_count += 1

        db.session.commit()

        message = f"Successfully submitted {added_count} timesheet(s)"
        if duplicate_count > 0:
            message += (
                f". Skipped {duplicate_count} duplicate(s) from recent submissions."
            )

        return jsonify(
            {
                "success": True,
                "message": message,
                "added": added_count,
                "duplicates": duplicate_count,
            }
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)})


@app.route("/api/get-pending-timesheets")
def get_pending_timesheets():
    """WPP gets all pending timesheets"""
    try:
        pending_timesheets = Timesheet.query.filter_by(status="pending").all()

        timesheets_data = []
        for timesheet in pending_timesheets:
            timesheets_data.append(
                {
                    "id": timesheet.id,
                    "name": timesheet.name,
                    "approver": timesheet.approver,
                    "billableDays": timesheet.billable_days,
                    "location": timesheet.location,
                    "rate": timesheet.rate,
                    "invoiceAmount": timesheet.invoice_amount,
                    "remark": timesheet.remark,
                    "status": timesheet.status,
                    "batchId": timesheet.batch_id,
                    "submittedAt": (
                        timesheet.submitted_at.strftime("%Y-%m-%d %H:%M:%S")
                        if timesheet.submitted_at
                        else None
                    ),
                    "approvedAt": (
                        timesheet.approved_at.strftime("%Y-%m-%d %H:%M:%S")
                        if timesheet.approved_at
                        else None
                    ),
                }
            )

        return jsonify({"success": True, "timesheets": timesheets_data})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})


@app.route("/api/get-all-timesheets")
def get_all_timesheets():
    """WPP gets all timesheets (pending, approved, unapproved)"""
    try:
        pending_timesheets = Timesheet.query.filter_by(status="pending").all()
        approved_timesheets = (
            Timesheet.query.filter_by(status="approved")
            .order_by(Timesheet.approved_at.desc())
            .all()
        )
        unapproved_timesheets = (
            Timesheet.query.filter_by(status="unapproved")
            .order_by(Timesheet.approved_at.desc())
            .all()
        )

        def format_timesheet(timesheet):
            return {
                "id": timesheet.id,
                "name": timesheet.name,
                "approver": timesheet.approver,
                "billableDays": timesheet.billable_days,
                "location": timesheet.location,
                "rate": timesheet.rate,
                "invoiceAmount": timesheet.invoice_amount,
                "remark": timesheet.remark,
                "status": timesheet.status,
                "batchId": timesheet.batch_id,
                "submittedAt": (
                    timesheet.submitted_at.strftime("%Y-%m-%d %H:%M:%S")
                    if timesheet.submitted_at
                    else None
                ),
                "approvedAt": (
                    timesheet.approved_at.strftime("%Y-%m-%d %H:%M:%S")
                    if timesheet.approved_at
                    else None
                ),
                "reason": (
                    timesheet.reason if timesheet.status == "unapproved" else None
                ),
            }

        return jsonify(
            {
                "success": True,
                "pending": [format_timesheet(ts) for ts in pending_timesheets],
                "approved": [format_timesheet(ts) for ts in approved_timesheets],
                "unapproved": [format_timesheet(ts) for ts in unapproved_timesheets],
            }
        )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})


@app.route("/api/approve-timesheets", methods=["POST"])
def approve_timesheets():
    """WPP approves or unapproves timesheets"""
    try:
        data = request.json
        approved = data.get("approved", [])
        unapproved = data.get("unapproved", [])

        # Process approved timesheets
        for timesheet_data in approved:
            timesheet = Timesheet.query.get(timesheet_data["id"])
            if timesheet:
                timesheet.status = "approved"
                timesheet.approved_at = datetime.now(IST).replace(tzinfo=None)

        # Process unapproved timesheets
        for timesheet_data in unapproved:
            timesheet = Timesheet.query.get(timesheet_data["id"])
            if timesheet:
                timesheet.status = "unapproved"
                timesheet.reason = timesheet_data.get("reason", "Not approved by WPP")

        db.session.commit()
        return jsonify(
            {"success": True, "message": "Timesheets processed successfully"}
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)})


@app.route("/api/get-timesheet-status")
def get_timesheet_status():
    """TCS gets approved and unapproved timesheets"""
    try:
        approved_timesheets = Timesheet.query.filter_by(status="approved").all()
        unapproved_timesheets = Timesheet.query.filter_by(status="unapproved").all()

        approved_data = []
        for timesheet in approved_timesheets:
            approved_data.append(
                {
                    "id": timesheet.id,
                    "name": timesheet.name,
                    "approver": timesheet.approver,
                    "billableDays": timesheet.billable_days,
                    "location": timesheet.location,
                    "rate": timesheet.rate,
                    "invoiceAmount": timesheet.invoice_amount,
                    "remark": timesheet.remark,
                    "status": timesheet.status,
                    "batchId": timesheet.batch_id,
                    "submittedAt": (
                        timesheet.submitted_at.strftime("%Y-%m-%d %H:%M:%S")
                        if timesheet.submitted_at
                        else None
                    ),
                    "approvedAt": (
                        timesheet.approved_at.strftime("%Y-%m-%d %H:%M:%S")
                        if timesheet.approved_at
                        else None
                    ),
                }
            )

        unapproved_data = []
        for timesheet in unapproved_timesheets:
            unapproved_data.append(
                {
                    "id": timesheet.id,
                    "name": timesheet.name,
                    "approver": timesheet.approver,
                    "billableDays": timesheet.billable_days,
                    "location": timesheet.location,
                    "rate": timesheet.rate,
                    "invoiceAmount": timesheet.invoice_amount,
                    "remark": timesheet.remark,
                    "status": timesheet.status,
                    "batchId": timesheet.batch_id,
                    "reason": timesheet.reason,
                    "submittedAt": (
                        timesheet.submitted_at.strftime("%Y-%m-%d %H:%M:%S")
                        if timesheet.submitted_at
                        else None
                    ),
                    "approvedAt": (
                        timesheet.approved_at.strftime("%Y-%m-%d %H:%M:%S")
                        if timesheet.approved_at
                        else None
                    ),
                }
            )

        return jsonify(
            {"success": True, "approved": approved_data, "unapproved": unapproved_data}
        )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})


@app.route("/api/role/<int:role_id>/counts")
def get_role_counts(role_id):
    """Get counts for all status buttons for a specific role"""
    try:
        # Get month parameter (format: YYYY-MM)
        month_str = request.args.get("month")

        # Build base queries
        hire_query = Hire.query.filter_by(role_id=role_id, acknowledged=True)
        candidate_query = Candidate.query.filter_by(role_id=role_id)

        # Filter by month if provided
        if month_str:
            try:
                year, month = map(int, month_str.split("-"))
                start_date = datetime(year, month, 1)
                # Get last day of month
                if month == 12:
                    end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
                else:
                    end_date = datetime(year, month + 1, 1) - timedelta(days=1)
                end_date = end_date.replace(hour=23, minute=59, second=59)

                # Filter hires by acknowledgement_time
                hire_query = hire_query.filter(
                    Hire.acknowledgement_time >= start_date,
                    Hire.acknowledgement_time <= end_date,
                )

                # Filter candidates by submitted_at
                candidate_query = candidate_query.filter(
                    Candidate.submitted_at >= start_date,
                    Candidate.submitted_at <= end_date,
                )
            except (ValueError, AttributeError):
                pass  # If month parsing fails, return all data

        # Count acknowledged hires
        ack_count = hire_query.count()

        # Count submitted candidates (all candidates that have been submitted)
        submitted_count = candidate_query.filter(
            Candidate.status.in_(
                [
                    "Pending",
                    "WPP Accepted",
                    "WPP Rejected",
                    "Interview Scheduled",
                    "Hired",
                ]
            )
        ).count()

        # Count scheduled interviews
        schedule_count = candidate_query.filter_by(status="Interview Scheduled").count()

        # Count onboarded/hired candidates
        onboarding_count = candidate_query.filter_by(status="Hired").count()

        return jsonify(
            {
                "success": True,
                "ack": ack_count,
                "submitted": submitted_count,  # For TCS portal
                "received": submitted_count,  # For WPP portal (same count, different label)
                "schedule": schedule_count,
                "onboarding": onboarding_count,
            }
        )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})


@app.route("/api/role/<int:role_id>/acknowledged-hires")
def get_acknowledged_hires(role_id):
    """Get list of acknowledged hires for a specific role"""
    try:
        # Get month parameter (format: YYYY-MM)
        month_str = request.args.get("month")

        # Build base query
        hire_query = Hire.query.filter_by(role_id=role_id, acknowledged=True)

        # Filter by month if provided
        if month_str:
            try:
                year, month = map(int, month_str.split("-"))
                start_date = datetime(year, month, 1)
                # Get last day of month
                if month == 12:
                    end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
                else:
                    end_date = datetime(year, month + 1, 1) - timedelta(days=1)
                end_date = end_date.replace(hour=23, minute=59, second=59)

                # Filter hires by acknowledgement_time
                hire_query = hire_query.filter(
                    Hire.acknowledgement_time >= start_date,
                    Hire.acknowledgement_time <= end_date,
                )
            except (ValueError, AttributeError):
                pass  # If month parsing fails, return all data

        hires = hire_query.all()

        hires_data = []
        for hire in hires:
            hires_data.append(
                {
                    "id": hire.id,
                    "hire_number": hire.hire_number,
                    "job_role": hire.job_role,
                    "job_description": hire.job_description,
                    "skills": hire.skills,
                    "experience": hire.experience,
                    "positions": hire.positions,
                    "location": hire.location,
                    "remarks": hire.remarks,
                    "acknowledged_time": (
                        hire.acknowledgement_time.strftime("%Y-%m-%d %H:%M:%S")
                        if hire.acknowledgement_time
                        else None
                    ),
                }
            )

        return jsonify({"success": True, "hires": hires_data, "count": len(hires_data)})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})


@app.route("/api/role/<int:role_id>/scheduled-candidates")
def get_scheduled_candidates(role_id):
    """Get list of candidates with scheduled interviews for a specific role"""
    try:
        candidates = Candidate.query.filter_by(
            role_id=role_id, status="Interview Scheduled"
        ).all()

        candidates_data = []
        for candidate in candidates:
            # Get hire information if available
            hire_info = None
            if candidate.hire_id:
                hire = Hire.query.get(candidate.hire_id)
                if hire:
                    hire_info = {
                        "job_role": hire.job_role,
                        "hire_number": hire.hire_number,
                    }

            candidates_data.append(
                {
                    "id": candidate.id,
                    "name": candidate.name,
                    "email": candidate.email,
                    "experience": candidate.experience,
                    "profile_link": candidate.profile_link,
                    "resume_filename": candidate.resume_filename,
                    "interview_date": candidate.interview_date,
                    "interview_time": candidate.interview_time,
                    "interview_timezone": candidate.interview_timezone,
                    "status": candidate.status,
                    "hire_info": hire_info,
                }
            )

        return jsonify(
            {
                "success": True,
                "candidates": candidates_data,
                "count": len(candidates_data),
            }
        )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})


@app.route("/api/role/<int:role_id>/onboarded-candidates")
def get_onboarded_candidates(role_id):
    """Get list of hired/onboarded candidates for a specific role"""
    try:
        candidates = Candidate.query.filter_by(role_id=role_id, status="Hired").all()

        candidates_data = []
        for candidate in candidates:
            # Get hire information if available
            hire_info = None
            if candidate.hire_id:
                hire = Hire.query.get(candidate.hire_id)
                if hire:
                    hire_info = {
                        "job_role": hire.job_role,
                        "hire_number": hire.hire_number,
                    }

            candidates_data.append(
                {
                    "id": candidate.id,
                    "name": candidate.name,
                    "email": candidate.email,
                    "experience": candidate.experience,
                    "profile_link": candidate.profile_link,
                    "resume_filename": candidate.resume_filename,
                    "rating": candidate.rating,
                    "feedback": candidate.feedback,
                    "status": candidate.status,
                    "hire_info": hire_info,
                }
            )

        return jsonify(
            {
                "success": True,
                "candidates": candidates_data,
                "count": len(candidates_data),
            }
        )
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
