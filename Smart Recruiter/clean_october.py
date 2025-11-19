"""
Clean October data from the Smart Recruiter database
This script removes all October data (roles, hires, candidates, timesheets created in October)
"""

from app import app, db, Role, Hire, Candidate, Timesheet
from datetime import datetime

def clean_october_data():
    """Remove all October data"""
    with app.app_context():
        print("Cleaning October data...")
        
        # Delete timesheets from October
        timesheets_deleted = Timesheet.query.filter(
            db.extract('month', Timesheet.submitted_at) == 10,
            db.extract('year', Timesheet.submitted_at) == 2025
        ).delete()
        
        # Delete candidates from October
        candidates_deleted = Candidate.query.filter(
            db.extract('month', Candidate.submitted_at) == 10,
            db.extract('year', Candidate.submitted_at) == 2025
        ).delete()
        
        # Delete hires from October
        hires_deleted = Hire.query.filter(
            db.extract('month', Hire.acknowledgement_time) == 10,
            db.extract('year', Hire.acknowledgement_time) == 2025
        ).delete()
        
        # Note: We don't delete roles as they might be referenced by other months
        # If you want to delete specific roles, do it manually
        
        db.session.commit()
        
        print("\n✅ October data cleaned successfully!")
        print(f"Summary:")
        print(f"  - Timesheets deleted: {timesheets_deleted}")
        print(f"  - Candidates deleted: {candidates_deleted}")
        print(f"  - Hires deleted: {hires_deleted}")
        print(f"\nNote: Roles were not deleted as they may be referenced by other data.")

if __name__ == '__main__':
    response = input("Are you sure you want to delete all October data? (yes/no): ")
    if response.lower() == 'yes':
        clean_october_data()
    else:
        print("Operation cancelled.")
