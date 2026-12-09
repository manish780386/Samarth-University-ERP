<<<<<<< HEAD
# Samarth University ERP

A full-stack university ERP: **React + TypeScript** frontend, **Django REST Framework** backend, PostgreSQL, Celery/Redis.
"Samarth University" is a placeholder: change `UNIVERSITY_NAME` (and the brand text in `frontend/src/components/Layout.tsx`).

## What is inside

| Area | Features |
|---|---|
| Access | JWT login with refresh, 9 roles (Admin, HOD, Faculty, Student, Accounts, Exam cell, Librarian, Warden, Placement), department-scoped data, password change/reset, **audit trail** of every write, soft delete (records are archived, never erased) |
| Academic structure | Departments, programmes, academic years, batches, semesters, sections, subjects, course offerings, enrollments |
| People | Students and faculty (login created with the profile), admissions pipeline (applicant → admitted student), student documents, CSV bulk import |
| Timetable | Weekly grid per student/faculty/section, rooms, **clash detection** (room, faculty, section) |
| Attendance | Roll-call per period, per-subject percentage, shortage list, low-attendance alerts, approved leave excluded automatically |
| Exams & results | Exams, schedules, marks entry with locking, configurable grade scale, subject results, **SGPA/CGPA**, backlogs, publish/unpublish, **marksheet & transcript PDFs**, revaluation workflow |
| Fees | Fee structures, bulk invoice generation, partial payments, late fine, waiver, receipts (PDF), student online payment (**simulated gateway**) |
| LMS (light) | Course materials, assignments, submissions with late flag, grading + feedback |
| Library | Catalogue, issue/return, loan limits, overdue block, fines |
| Hostel & mess | Hostels, rooms, allocations (capacity enforced), weekly mess menu |
| Transport | Routes, stops, passes (seat limit enforced) |
| Placement | Recruiters, openings with CGPA/programme eligibility, applications, status tracking |
| Services | Leave with approval chain, anonymous course feedback + faculty summary, certificate requests (bonafide, character, NOC, migration) with PDF, help desk with auto-routing and threaded replies |
| Platform | Notice board by audience (all/department/batch/section), in-app notifications + optional email via Celery, role dashboards with charts, OpenAPI docs |

## Quick start (no Docker, SQLite)

```bash
# 1. backend
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo          # demo university with ~36 students, marks, fees, library, etc.
python manage.py runserver          # http://localhost:8000  (API docs: /api/docs/)

# 2. frontend (new terminal)
cd frontend
npm install
npm run dev                         # http://localhost:5173  (proxies /api to :8000)
```

### Demo logins

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin@12345` |
| HOD (CSE) | `hod.cse` | `Demo@12345` |
| Faculty | `fac01` | `Demo@12345` |
| Student | `25cse001` | `Demo@12345` |
| Accounts / Exam cell / Librarian / Warden / Placement | `accounts` / `examcell` / `librarian` / `warden` / `placement` | `Demo@12345` |

Also `hod.ece`, `fac02`…`fac15`, students `25cse001`–`25cse024` and `25ece001`–`25ece012`.

## Docker (PostgreSQL + Redis + Celery + nginx)

```bash
cp .env.example .env     # edit secrets
docker compose up --build
# open http://localhost:8080   (set SEED_DEMO=0 once you have real data)
```

## Project layout

```
backend/
  config/            settings, urls, celery
  apps/core/         base model (soft delete), RBAC permission, generic viewset, PDF helpers, seed_demo, tests
  apps/accounts/     User (role), auth endpoints, audit log
  apps/academics/    structure + course offerings + enrollments
  apps/people/       students, faculty, documents, admissions
  apps/timetable/ attendance/ exams/ fees/ notices/ notifications/
  apps/lms/ library/ campus/ (hostel+transport) placement/ leave/ feedback/ services/ analytics/
  apps/api/urls.py   every route in one place
frontend/src/
  resources.ts       declarative config for ~45 CRUD screens + the sidebar (add a screen = add an entry)
  ResourcePage.tsx   generic table / form / row-action engine
  pages/             dashboard, attendance, timetable, marks entry, results, profile, notifications, login
```

### How access control works
Each viewset declares `read_roles`, `write_roles` and optional per-action roles, plus a *scope*
(`student_path`, `dept_path`, `faculty_path`, `owner_path`) so students see only their own rows, HODs only their department,
faculty only their own courses. After every create/update the saved row is re-checked against the caller's scope, so a user cannot
write outside it. The UI hides what you cannot use, but the **server is the authority**.

## Tests
```bash
cd backend && python manage.py test apps.core     # 26 API tests (RBAC, attendance, results+PDF, fees, library, leave, workflows)
cd frontend && npm run build                      # type-checks and builds
```

## Before real production use
This is a strong foundation, not a certified product. Items you should handle:
- **Payment gateway**: `pay_online` is a simulation. Integrate Razorpay/PayU (order creation + signed webhook) in `apps/fees/views.py`.
- Set a real `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, HTTPS, and `SECURE_COOKIES=1`; serve media from object storage (S3) and virus-scan uploads.
- Email/SMS/WhatsApp: email works via SMTP settings; SMS/WhatsApp need a provider hooked into `apps/notifications/services.py`.
- Move JWT storage from `localStorage` to httpOnly cookies if your threat model requires it; add 2FA for admin accounts.
- Review the grading rules in `apps/exams/services.py` (pass = 40% overall and 40% of external; 10-point scale) against your university ordinance.
- Not included: payroll/accounting, biometric devices, multi-university tenancy, video LMS.
=======
# Samarth-University-ERP
>>>>>>> 1c61c24cd786efdfa9948677d0ee3f3f8dc72921
