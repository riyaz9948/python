"""
Clean September data from the Smart Recruiter database
This script removes all September data (roles, hires, candidates, timesheets created in September)
"""

from app import app, db, Role, Hire, Candidate, Timesheet
from datetime import datetime

def clean_september_data():
    """Remove all September data"""
    with app.app_context():
        print("Cleaning September data...")
        
        # Delete timesheets from September
        timesheets_deleted = Timesheet.query.filter(
            db.extract('month', Timesheet.submitted_at) == 9,
            db.extract('year', Timesheet.submitted_at) == 2024
        ).delete()
        
        # Delete candidates from September
        candidates_deleted = Candidate.query.filter(
            db.extract('month', Candidate.submitted_at) == 9,
            db.extract('year', Candidate.submitted_at) == 2024
        ).delete()
        
        # Delete hires from September
        hires_deleted = Hire.query.filter(
            db.extract('month', Hire.acknowledged_at) == 9,
            db.extract('year', Hire.acknowledged_at) == 2024
        ).delete()
        
        # Note: We don't delete roles as they might be referenced by other months
        # If you want to delete specific roles, do it manually
        
        db.session.commit()
        
        print("\n✅ September data cleaned successfully!")
        print(f"Summary:")
        print(f"  - Timesheets deleted: {timesheets_deleted}")
        print(f"  - Candidates deleted: {candidates_deleted}")
        print(f"  - Hires deleted: {hires_deleted}")
        print(f"\nNote: Roles were not deleted as they may be referenced by other data.")

if __name__ == '__main__':
    response = input("Are you sure you want to delete all September data? (yes/no): ")
    if response.lower() == 'yes':
        clean_september_data()
    else:
        print("Operation cancelled.")
