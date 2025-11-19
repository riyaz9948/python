"""
Load September data into the Smart Recruiter database
This script loads sample data for September month including roles, hires, candidates, and timesheets
"""

import random
from datetime import datetime, timedelta

from app import Candidate, Hire, Role, Timesheet, app, db


def load_september_data():
    """Load September sample data"""
    with app.app_context():
        print("Loading September data...")

        # Create roles for September
        roles_data = [
            {
                "role_name": "Frontend Developer",
                "job_description": "Build responsive web applications using modern frameworks",
                "skills": "React, TypeScript, CSS, HTML5, Redux",
                "experience": "Intermediate (2-5 years)",
                "positions": 4,
                "status": "Active",
            },
            {
                "role_name": "Backend Developer",
                "job_description": "Design and implement scalable backend services",
                "skills": "Java, Spring Boot, PostgreSQL, Redis, Kafka",
                "experience": "Senior (5-8 years)",
                "positions": 3,
                "status": "Active",
            },
            {
                "role_name": "QA Automation Engineer",
                "job_description": "Develop automated testing frameworks",
                "skills": "Selenium, Python, Jenkins, TestNG, API Testing",
                "experience": "Intermediate (2-5 years)",
                "positions": 2,
                "status": "Active",
            },
        ]

        created_roles = []
        for role_data in roles_data:
            role = Role(**role_data)
            db.session.add(role)
            created_roles.append(role)

        db.session.commit()
        print(f"Created {len(created_roles)} roles for September")

        # Create hires for September
        hires_data = []
        for i, role in enumerate(created_roles):
            for j in range(2):  # 2 hires per role
                hire = Hire(
                    role_id=role.id,
                    job_role=f"{role.role_name} - Team {j + 1}",
                    job_description=role.job_description,
                    skills=role.skills,
                    experience=role.experience,
                    positions=random.randint(1, 3),
                    remarks=f"September hiring for {role.role_name}",
                    status="Active",
                    acknowledged=True,
                    acknowledged_at=datetime(2024, 9, random.randint(1, 15)),
                )
                db.session.add(hire)
                hires_data.append(hire)

        db.session.commit()
        print(f"Created {len(hires_data)} hires for September")

        # Create candidates for September
        candidate_names = [
            "Aditya Verma",
            "Pooja Desai",
            "Sanjay Kapoor",
            "Neha Agarwal",
            "Rajesh Kumar",
            "Swati Malhotra",
            "Manish Jain",
            "Ritu Sharma",
            "Varun Chopra",
            "Anjali Bose",
            "Nikhil Pandey",
            "Shreya Bansal",
        ]

        experiences = [
            "Junior (0-2 years)",
            "Intermediate (2-5 years)",
            "Senior (5-8 years)",
            "Specialist (8+ years)",
        ]
        statuses = [
            "Pending",
            "WPP Accepted",
            "Interview Scheduled",
            "Hired",
            "Final Rejected",
        ]

        candidates_created = []
        for i, hire in enumerate(hires_data[:6]):  # Create candidates for first 6 hires
            for j in range(random.randint(2, 4)):
                candidate = Candidate(
                    name=random.choice(candidate_names),
                    email=f"candidate{i}{j}@example.com",
                    experience=random.choice(experiences),
                    resume_filename=f"resume_sep_{i}_{j}.pdf",
                    profile_link=f"https://linkedin.com/in/candidate{i}{j}",
                    role_id=hire.role_id,
                    hire_id=hire.id,
                    status=random.choice(statuses),
                    submitted_at=datetime(2024, 9, random.randint(1, 30)),
                    feedback=(
                        "Excellent communication skills"
                        if random.random() > 0.5
                        else None
                    ),
                    rating=random.randint(5, 10) if random.random() > 0.5 else None,
                )
                db.session.add(candidate)
                candidates_created.append(candidate)

        db.session.commit()
        print(f"Created {len(candidates_created)} candidates for September")

        # Create timesheets for September
        timesheet_names = [
            "Alice Cooper",
            "Bob Martin",
            "Carol White",
            "Daniel Garcia",
            "Emma Davis",
        ]
        locations = ["Bangalore", "Mumbai", "Hyderabad", "Pune", "Chennai"]
        approvers = ["Manager X", "Manager Y", "Manager Z"]

        timesheets_created = []
        for i in range(10):
            timesheet = Timesheet(
                name=random.choice(timesheet_names),
                approver=random.choice(approvers),
                billable_days=random.uniform(15, 22),
                location=random.choice(locations),
                rate=random.uniform(800, 1500),
                invoice_amount=0,  # Will be calculated
                remark=f"September timesheet - Week {i + 1}",
                status=random.choice(["pending", "approved", "unapproved"]),
                submitted_at=datetime(2024, 9, random.randint(1, 30)),
            )
            timesheet.invoice_amount = timesheet.billable_days * timesheet.rate
            db.session.add(timesheet)
            timesheets_created.append(timesheet)

        db.session.commit()
        print(f"Created {len(timesheets_created)} timesheets for September")

        print("\n✅ September data loaded successfully!")
        print(f"Summary:")
        print(f"  - Roles: {len(created_roles)}")
        print(f"  - Hires: {len(hires_data)}")
        print(f"  - Candidates: {len(candidates_created)}")
        print(f"  - Timesheets: {len(timesheets_created)}")


if __name__ == "__main__":
    load_september_data()
