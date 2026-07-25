# Bright Path Clinic — Web-Based Clinic Management System

A full-stack web application (Flask + SQLite backend, HTML/CSS/JavaScript
frontend) built for the Database Systems research project on clinic
management for small healthcare facilities.

## Features

- Patient registration and management
- Appointment scheduling
- Electronic medical records
- Billing management
- Administrator-controlled account creation (see "Sign Up" flow below)
- Session-based authentication

## Running the application

1. Install dependencies (Flask and Werkzeug — both already included in
   most Python environments that have Flask installed):

   ```
   pip install -r requirements.txt
   ```

2. Start the server:

   ```
   python app.py
   ```

3. Open your browser to `http://localhost:5000`.

The SQLite database file `clinic.db` is created automatically on first
run, along with the default administrator account described below.

## Accounts

The system ships with one seeded administrator account:

| Username    | Password     | Role          |
|-------------|--------------|---------------|
| LordyAdu    | lordy@2003   | Administrator |

### How sign-up works

Regular visitors cannot create their own accounts. Clicking **Sign Up**
on the sign-in page leads to an **Administrator Verification** page. The
person must enter a valid administrator's username and password. Only
after that is confirmed does the system unlock the **Sign Up** page,
where the administrator can register a new staff member (Doctor, Nurse,
Receptionist, or another Administrator). This keeps control over who has
access to the system in the administrator's hands, as required by the
project brief.

## Project structure

```
clinic-system/
├── app.py                 Flask application and REST API
├── database.py             SQLite schema and seed data
├── requirements.txt
├── templates/               Server-rendered HTML pages
│   ├── about.html            Public landing page
│   ├── login.html            Sign in
│   ├── verify_admin.html     Administrator verification (sign-up gate)
│   ├── signup.html           Add new member (admin only)
│   ├── dashboard.html
│   ├── patients.html
│   ├── appointments.html
│   ├── records.html
│   ├── billing.html
│   └── _sidebar.html         Shared navigation partial
└── static/
    ├── css/style.css        Site-wide styling (Times New Roman, navy/teal/gold palette)
    └── js/common.js         Shared frontend helpers
```
