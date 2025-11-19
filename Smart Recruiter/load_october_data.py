"""
Load October data into the Smart Recruiter database
This script loads sample data for October month including roles, hires, candidates, and timesheets
"""

import random
from datetime import datetime, timedelta

from app import Candidate, Hire, Role, Timesheet, app, db


def load_october_data():
    """Load October sample data"""
    with app.app_context():
        print("Loading October data...")

        # Create roles for October
        roles_data = [
            {
                "role_name": "Senior Full Stack Developer",
                "job_description": "Develop and maintain full-stack applications using modern frameworks",
                "skills": "React, Node.js, Python, AWS, Docker",
                "experience": "Senior (5-8 years)",
                "positions": 3,
                "status": "Active",
            },
            {
                "role_name": "DevOps Engineer",
                "job_description": "Manage CI/CD pipelines and cloud infrastructure",
                "skills": "Kubernetes, Jenkins, Terraform, AWS, Python",
                "experience": "Intermediate (2-5 years)",
                "positions": 2,
                "status": "Active",
            },
            {
                "role_name": "Data Scientist",
                "job_description": "Analyze data and build ML models",
                "skills": "Python, TensorFlow, SQL, Statistics, ML",
                "experience": "Senior (5-8 years)",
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
        print(f"Created {len(created_roles)} roles for October")

        # Create hires for October
        hires_data = []
        for i, role in enumerate(created_roles):
            for j in range(2):  # 2 hires per role
                hire = Hire(
                    role_id=role.id,
                    job_role=f"{role.role_name} - Project {j + 1}",
                    job_description=role.job_description,
                    skills=role.skills,
                    experience=role.experience,
                    positions=random.randint(1, 3),
                    remarks=f"October hiring for {role.role_name}",
                    status="Active",
                    acknowledged=True,
                    acknowledged_at=datetime(2024, 10, random.randint(1, 15)),
                )
                db.session.add(hire)
                hires_data.append(hire)

        db.session.commit()
        print(f"Created {len(hires_data)} hires for October")

        # Create candidates for October
        candidate_names = [
            "Rahul Sharma",
            "Priya Patel",
            "Amit Kumar",
            "Sneha Reddy",
            "Vikram Singh",
            "Ananya Iyer",
            "Rohan Gupta",
            "Kavya Nair",
            "Arjun Mehta",
            "Divya Krishnan",
            "Karthik Rao",
            "Meera Joshi",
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
                    resume_filename=f"resume_oct_{i}_{j}.pdf",
                    profile_link=f"https://linkedin.com/in/candidate{i}{j}",
                    role_id=hire.role_id,
                    hire_id=hire.id,
                    status=random.choice(statuses),
                    submitted_at=datetime(2024, 10, random.randint(1, 31)),
                    feedback="Good technical skills" if random.random() > 0.5 else None,
                    rating=random.randint(6, 10) if random.random() > 0.5 else None,
                )
                db.session.add(candidate)
                candidates_created.append(candidate)

        db.session.commit()
        print(f"Created {len(candidates_created)} candidates for October")

        # Create timesheets for October
        timesheet_names = [
            "John Doe",
            "Jane Smith",
            "Mike Johnson",
            "Sarah Williams",
            "David Brown",
        ]
        locations = ["Bangalore", "Mumbai", "Hyderabad", "Pune", "Chennai"]
        approvers = ["Manager A", "Manager B", "Manager C"]

        timesheets_created = []
        for i in range(10):
            timesheet = Timesheet(
                name=random.choice(timesheet_names),
                approver=random.choice(approvers),
                billable_days=random.uniform(15, 22),
                location=random.choice(locations),
                rate=random.uniform(800, 1500),
                invoice_amount=0,  # Will be calculated
                remark=f"October timesheet - Week {i + 1}",
                status=random.choice(["pending", "approved", "unapproved"]),
                submitted_at=datetime(2024, 10, random.randint(1, 31)),
            )
            timesheet.invoice_amount = timesheet.billable_days * timesheet.rate
            db.session.add(timesheet)
            timesheets_created.append(timesheet)

        db.session.commit()
        print(f"Created {len(timesheets_created)} timesheets for October")

        print("\n✅ October data loaded successfully!")
        print(f"Summary:")
        print(f"  - Roles: {len(created_roles)}")
        print(f"  - Hires: {len(hires_data)}")
        print(f"  - Candidates: {len(candidates_created)}")
        print(f"  - Timesheets: {len(timesheets_created)}")


if __name__ == "__main__":
    load_october_data()
