Smart Recruiter - WPP Media Resource Management System

📋 Project Overview

A comprehensive web-based resource management system for managing the complete lifecycle of hiring requests, candidate submissions, interviews, and timesheet approvals between WPP and TCS.

🚀 Quick Start


Prerequisites
Python 3.8 or higher
pip (Python package installer)
Installation & Run


Option 1: Quick Start (Windows)
Step 1: Install dependencies
Double-click: install_dependencies.bat
OR 
run in terminal:
install_dependencies.bat

Step 2: Run the application
Double-click: start.bat
OR 
run in terminal:
start.bat


Option 2: Manual Setup

1. Install dependencies
pip install -r requirements.txt

 2. Run the application
python app.py
Access the Application
Open browser: http://localhost:5000
WPP Login: Username: wppmedia| Password: password@123
TCS Login: Username: tcshiring | Password:password@123


🎯 Key Features

1. WPP Portal

Create and manage hire requests
Review candidate submissions
Initial screening (Accept/Reject)
Schedule interviews
Final hiring decisions
Timesheet review and approval
Invoice generation


2. TCS Portal

View hire requests
Submit candidates with resumes
Track submission status
Schedule interviews
Timesheet entry and submission
View timesheet status (Approved/Unapproved)
Download invoices


3. Timesheet Management

TCS: Submit timesheets with billable days, rates, and remarks
WPP: Review and approve/reject timesheets
Timestamps: Auto-captured submit and approve times
Filters: Filter by date range (submit time/approve time)
Invoices: Individual and bulk invoice generation (PDF)
Notifications: Real-time status updates


4. Workflow Tracking

Complete candidate lifecycle tracking
Status updates at each stage
Visual workflow diagram
Monthly statistics dashboard