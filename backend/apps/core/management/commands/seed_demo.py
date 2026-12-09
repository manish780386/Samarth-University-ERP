"""Fills the database with a realistic demo university.  Usage: python manage.py seed_demo [--reset]"""
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.academics.models import AcademicYear, Batch, CourseOffering, Department, Enrollment, Program, Section, Semester, Subject
from apps.accounts.models import User
from apps.attendance.models import AttendanceRecord, AttendanceSession
from apps.campus.models import Hostel, HostelAllocation, HostelRoom, MessMenu, RouteStop, TransportAllocation, TransportRoute
from apps.exams import services as exam_services
from apps.exams.models import Exam, ExamSchedule, GradeScale, Mark
from apps.feedback.models import CourseFeedback
from apps.fees.models import FeeInvoice, FeeStructure, Payment
from apps.leave.models import LeaveRequest
from apps.library.models import Book, BookIssue
from apps.lms.models import Assignment, CourseMaterial, Submission
from apps.notices.models import Notice
from apps.people.models import AdmissionApplication, FacultyProfile, StudentProfile
from apps.placement.models import Company, JobApplication, JobPosting
from apps.services.models import CertificateRequest, Grievance
from apps.timetable.models import Room, TimetableEntry

PASSWORD = "Demo@12345"
FIRST = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Arjun", "Rohan", "Kabir", "Dev", "Karan", "Yash", "Ananya", "Diya", "Isha", "Kavya", "Meera", "Nisha", "Pooja", "Riya", "Sneha", "Tanvi", "Vani", "Zoya", "Neha", "Priya", "Rahul", "Sahil", "Tushar", "Varun", "Manav", "Harsh", "Simran", "Anjali", "Mohit", "Nikhil", "Pranav", "Shreya"]
LAST = ["Sharma", "Verma", "Patel", "Gupta", "Singh", "Joshi", "Mishra", "Dange", "Rajput", "Chouhan", "Jain", "Agrawal", "Tiwari", "Yadav", "Pandey", "Soni"]
SUBJECTS = {
    1: [("Engineering Mathematics I", 4, "THEORY"), ("Engineering Physics", 3, "THEORY"), ("Programming Fundamentals", 4, "THEORY"), ("Communication Skills", 2, "THEORY")],
    2: [("Engineering Mathematics II", 4, "THEORY"), ("Data Structures", 4, "THEORY"), ("Digital Electronics", 3, "THEORY"), ("Environmental Science", 2, "THEORY")],
    3: [("Database Management Systems", 4, "THEORY"), ("Object Oriented Programming", 4, "THEORY"), ("Discrete Mathematics", 3, "THEORY"), ("Computer Networks", 3, "THEORY")],
}
rng = random.Random(42)


class Command(BaseCommand):
    help = "Seed demo data"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="flush the database first")

    @transaction.atomic
    def handle(self, *a, **o):
        if o["reset"]:
            call_command("flush", "--no-input")
        if User.objects.filter(username="admin").exists():
            self.stdout.write("Demo data already present (use --reset to rebuild).")
            return
        today = timezone.localdate()
        self.seed_users_and_academics(today)
        self.seed_timetable_attendance(today)
        self.seed_exams()
        self.seed_fees(today)
        self.seed_misc(today)
        self.summary()

    # ------------------------------------------------------------------
    def mkuser(self, username, role, first, last, dept=None, password=PASSWORD):
        u = User(username=username, role=role, first_name=first, last_name=last, email=f"{username}@samarth.edu.in", department=dept)
        u.set_password(password)
        u.save()
        return u

    def seed_users_and_academics(self, today):
        admin = User(username="admin", first_name="Registrar", last_name="Office", email="registrar@samarth.edu.in", is_staff=True, is_superuser=True)
        admin.set_password("Admin@12345")
        admin.save()
        self.ay = AcademicYear.objects.create(name="2026-27", start_date=date(2026, 7, 1), end_date=date(2027, 6, 30), is_current=True)
        self.depts = {c: Department.objects.create(code=c, name=n) for c, n in [("CSE", "Computer Science & Engineering"), ("ECE", "Electronics & Communication"), ("MGT", "Management Studies")]}
        self.programs = {
            "BTCSE": Program.objects.create(department=self.depts["CSE"], code="BTCSE", name="B.Tech Computer Science", level="UG", duration_semesters=8),
            "BTECE": Program.objects.create(department=self.depts["ECE"], code="BTECE", name="B.Tech Electronics & Communication", level="UG", duration_semesters=8),
            "MBA": Program.objects.create(department=self.depts["MGT"], code="MBA", name="Master of Business Administration", level="PG", duration_semesters=4),
        }
        self.hod = {c: self.mkuser(f"hod.{c.lower()}", "HOD", "Dr. " + FIRST[i * 3], LAST[i], self.depts[c]) for i, c in enumerate(self.depts)}
        for r, (u, f, l) in {"ACCOUNTS": ("accounts", "Anita", "Kulkarni"), "EXAM_CELL": ("examcell", "Rakesh", "Menon"), "LIBRARIAN": ("librarian", "Sunita", "Rao"),
                             "WARDEN": ("warden", "Deepak", "Thakur"), "PLACEMENT": ("placement", "Vikram", "Bhatt")}.items():
            setattr(self, r.lower(), self.mkuser(u, r, f, l))
        # faculty
        self.faculty = {"CSE": [], "ECE": []}
        n = 0
        for dept, count in (("CSE", 10), ("ECE", 5)):
            for _ in range(count):
                n += 1
                u = self.mkuser(f"fac{n:02d}", "FACULTY", rng.choice(FIRST), rng.choice(LAST), self.depts[dept])
                FacultyProfile.objects.create(user=u, employee_id=f"EMP{1000 + n}", department=self.depts[dept], designation=rng.choice(["Assistant Professor", "Associate Professor", "Professor"]),
                                              qualification="Ph.D.", specialization=rng.choice(["Databases", "AI/ML", "Networks", "VLSI", "Signal Processing", "Software Engineering"]), experience_years=rng.randint(2, 20), joining_date=date(2015 + n % 8, 7, 1))
                self.faculty[dept].append(u)
        # batches, semesters, sections
        self.batch, self.sem, self.sections = {}, {}, {}
        for code in ("BTCSE", "BTECE"):
            b = Batch.objects.create(program=self.programs[code], start_year=2025)
            self.batch[code] = b
            for num in (1, 2, 3):
                start = date(2025, 7, 1) if num == 1 else date(2026, 1, 5) if num == 2 else date(2026, 7, 1)
                self.sem[(code, num)] = Semester.objects.create(batch=b, academic_year=self.ay, number=num, start_date=start, end_date=start + timedelta(days=150), is_current=(num == 3))
            self.sections[code] = [Section.objects.create(batch=b, name=nm, capacity=60) for nm in (["A", "B"] if code == "BTCSE" else ["A"])]
        Batch.objects.create(program=self.programs["MBA"], start_year=2026)
        # subjects + offerings
        self.offerings = {}
        fi = {"CSE": 0, "ECE": 0}
        for code, dept in (("BTCSE", "CSE"), ("BTECE", "ECE")):
            for num, subs in SUBJECTS.items():
                for i, (name, cr, typ) in enumerate(subs):
                    sub = Subject.objects.create(code=f"{code[2:]}{num}0{i + 1}", name=name, department=self.depts[dept], program=self.programs[code], semester_number=num, credits=cr, subject_type=typ)
                    for sec in self.sections[code]:
                        fac = self.faculty[dept][fi[dept] % len(self.faculty[dept])] if num == 3 else self.faculty[dept][(fi[dept] + 3) % len(self.faculty[dept])]
                        fi[dept] += 1
                        self.offerings[(code, num, sub.code, sec.name)] = CourseOffering.objects.create(subject=sub, section=sec, semester=self.sem[(code, num)], faculty=fac)
        # students
        self.students = []
        k = 0
        for code, sec_idx_count in (("BTCSE", 24), ("BTECE", 12)):
            secs = self.sections[code]
            for i in range(sec_idx_count):
                k += 1
                first, last = FIRST[k % len(FIRST)], LAST[(k * 3) % len(LAST)]
                eno = f"25{code[2:]}{i + 1:03d}"
                u = self.mkuser(eno.lower(), "STUDENT", first, last, self.depts["CSE" if code == "BTCSE" else "ECE"])
                sp = StudentProfile.objects.create(user=u, enrollment_no=eno, roll_no=str(i + 1), program=self.programs[code], batch=self.batch[code], section=secs[i % len(secs)],
                                                   current_semester=3, dob=date(2006, 1 + i % 12, 1 + i % 27), gender="F" if first in FIRST[10:25] else "M", guardian_name=f"Mr. {last}",
                                                   guardian_phone=f"98270{10000 + k}", address="Indore, Madhya Pradesh", admission_date=date(2025, 7, 10))
                self.students.append(sp)
        for off in self.offerings.values():
            for sp in self.students:
                if sp.section_id == off.section_id:
                    Enrollment.objects.create(student=sp, offering=off)
        for i in range(4):
            AdmissionApplication.objects.create(applicant_name=f"{FIRST[i + 5]} {LAST[i + 2]}", email=f"applicant{i}@example.com", phone=f"90000000{i}", program=self.programs["BTCSE"],
                                                previous_percentage=Decimal(70 + i * 5), entrance_score=Decimal(60 + i * 8), status="APPLIED" if i < 3 else "SHORTLISTED")

    # ------------------------------------------------------------------
    def seed_timetable_attendance(self, today):
        rooms = {}
        slots = [(time(9, 0), time(10, 0)), (time(10, 0), time(11, 0)), (time(11, 15), time(12, 15)), (time(12, 15), time(13, 15))]
        for code, secs in self.sections.items():
            for sec in secs:
                rooms[sec.id] = Room.objects.create(name=f"{code[2:]}-{sec.name}-101", building="Main Block", capacity=70)
                offs = [o for o in self.offerings.values() if o.section_id == sec.id and o.semester.number == 3]
                for day in range(5):
                    for k, (st, en) in enumerate(slots):
                        TimetableEntry.objects.create(offering=offs[(day + k) % 4], room=rooms[sec.id], day=day, start_time=st, end_time=en)
        Room.objects.create(name="LAB-1", building="Lab Block", capacity=40, room_type="LAB")
        Room.objects.create(name="SEMINAR-HALL", building="Main Block", capacity=200, room_type="SEMINAR")
        # attendance: 14 weekdays of sessions for current semester offerings
        days = []
        d = today - timedelta(days=1)
        while len(days) < 14:
            if d.weekday() < 5:
                days.append(d)
            d -= timedelta(days=1)
        weak = {sp.id for sp in self.students[::7]}  # a few students with shortage
        recs = []
        for off in [o for o in self.offerings.values() if o.semester.number == 3]:
            studs = [e.student_id for e in off.enrollments.all()]
            for day in days:
                s = AttendanceSession.objects.create(offering=off, date=day, period=1, topic="Lecture", marked_by=off.faculty)
                for sid in studs:
                    p = 0.55 if sid in weak else 0.9
                    recs.append(AttendanceRecord(session=s, student_id=sid, status="P" if rng.random() < p else "A"))
        AttendanceRecord.objects.bulk_create(recs)

    # ------------------------------------------------------------------
    def seed_exams(self):
        quality = {sp.id: rng.uniform(0.42, 0.95) for sp in self.students}
        quality.update({self.students[3].id: 0.28})  # one student with backlog
        for code in ("BTCSE", "BTECE"):
            for num in (1, 2, 3):
                sem = self.sem[(code, num)]
                kinds = [("Internal Test 1", "INTERNAL", 20), ("Mid Semester", "MIDSEM", 30)] + ([("End Semester", "ENDSEM", 60)] if num < 3 else [])
                for k, (name, typ, mx) in enumerate(kinds):
                    ex = Exam.objects.create(name=name, exam_type=typ, semester=sem, start_date=sem.start_date + timedelta(days=30 + 40 * k), end_date=sem.start_date + timedelta(days=36 + 40 * k))
                    for off in CourseOffering.objects.filter(semester=sem):
                        sch = ExamSchedule.objects.create(exam=ex, offering=off, date=ex.start_date, start_time=time(10, 0), end_time=time(13, 0), max_marks=mx, is_locked=num < 3)
                        for e in off.enrollments.all():
                            got = max(0, min(mx, rng.gauss(quality[e.student_id], 0.08) * mx))
                            Mark.objects.create(schedule=sch, student=e.student, marks_obtained=round(got, 1), entered_by=off.faculty)
        for code in ("BTCSE", "BTECE"):
            for num in (1, 2):
                exam_services.compute_semester(self.sem[(code, num)])
        from apps.exams.models import SemesterResult, SubjectResult

        SubjectResult.objects.update(is_published=True)
        SemesterResult.objects.update(is_published=True)
        for g, mn, pts in [("O", 90, 10), ("A+", 80, 9), ("A", 70, 8), ("B+", 60, 7), ("B", 50, 6), ("C", 45, 5), ("P", 40, 4), ("F", 0, 0)]:
            GradeScale.objects.create(grade=g, min_percent=mn, points=pts)

    # ------------------------------------------------------------------
    def seed_fees(self, today):
        for code in ("BTCSE", "BTECE"):
            fs = FeeStructure.objects.create(program=self.programs[code], academic_year=self.ay, semester_number=3, title="Tuition Fee - Semester 3", amount=Decimal("62500"), due_date=today - timedelta(days=20), late_fine_per_day=Decimal("50"))
            FeeStructure.objects.create(program=self.programs[code], academic_year=self.ay, semester_number=3, title="Examination Fee - Semester 3", amount=Decimal("2500"), due_date=today + timedelta(days=25))
            for s in StudentProfile.objects.filter(program=self.programs[code]):
                inv = FeeInvoice.objects.create(student=s, structure=fs, title=fs.title, amount=fs.amount, due_date=fs.due_date)
                roll = rng.random()
                if roll < 0.6:
                    p = Payment.objects.create(invoice=inv, amount=inv.amount, mode=rng.choice(["UPI", "NETBANKING", "CARD", "CASH"]), received_by=self.accounts, paid_on=timezone.now() - timedelta(days=rng.randint(21, 45)))
                    inv.status = "PAID"
                    inv.save()
                elif roll < 0.75:
                    Payment.objects.create(invoice=inv, amount=Decimal("30000"), mode="UPI", received_by=self.accounts, paid_on=timezone.now() - timedelta(days=rng.randint(10, 30)))
                    inv.status = "PARTIAL"
                    inv.save()

    # ------------------------------------------------------------------
    def seed_misc(self, today):
        now = timezone.now()
        ntc = [("Mid-semester exam schedule released", "The Semester 3 mid-semester examination begins next month. Check the Exams section for the schedule.", "ALL", True),
               ("CSE Department: Hackathon registrations open", "Register your team of 3-4 members with the HOD office before Friday.", "DEPARTMENT", False),
               ("Library timings extended", "The central library will remain open until 9 PM during the exam period.", "ALL", False),
               ("Fee payment reminder", "Students with pending semester fees are requested to clear dues to avoid late fines.", "STUDENTS", False)]
        for t, b, aud, pin in ntc:
            Notice.objects.create(title=t, body=b, audience=aud, department=self.depts["CSE"] if aud == "DEPARTMENT" else None, is_pinned=pin, created_by=self.hod["CSE"] if aud == "DEPARTMENT" else User.objects.get(username="admin"))
        # LMS
        for off in [o for o in self.offerings.values() if o.semester.number == 3][:4]:
            CourseMaterial.objects.create(offering=off, title=f"{off.subject.name} - Unit 1 notes", description="Lecture notes and reading list.", link="https://example.com/notes", uploaded_by=off.faculty)
            a = Assignment.objects.create(offering=off, title="Assignment 1", description="Solve the problem set shared in class.", due_at=now + timedelta(days=5), max_marks=10, created_by=off.faculty)
            for e in list(off.enrollments.all())[:4]:
                Submission.objects.create(assignment=a, student=e.student, text="Submitted solution.", marks=None)
        # library
        titles = [("Database System Concepts", "Silberschatz", "Databases"), ("Introduction to Algorithms", "Cormen", "Algorithms"), ("Operating System Concepts", "Galvin", "Systems"), ("Computer Networks", "Tanenbaum", "Networks"),
                  ("Clean Code", "Robert Martin", "Software"), ("Digital Design", "Morris Mano", "Electronics"), ("Engineering Mathematics", "B.S. Grewal", "Mathematics"), ("Python Crash Course", "Eric Matthes", "Programming"),
                  ("Artificial Intelligence", "Russell & Norvig", "AI"), ("Discrete Mathematics", "Kenneth Rosen", "Mathematics")]
        books = [Book.objects.create(isbn=f"978000000{i:04d}", title=t, author=a, category=c, copies_total=4, copies_available=4, shelf_location=f"R{i % 5 + 1}-S{i % 3 + 1}", year=2015 + i % 8) for i, (t, a, c) in enumerate(titles)]
        for i, sp in enumerate(self.students[:5]):
            b = books[i]
            iss = today - timedelta(days=20 if i < 2 else 3)
            BookIssue.objects.create(book=b, member=sp.user, issued_on=iss, due_on=iss + timedelta(days=14), issued_by=self.librarian)
            b.copies_available -= 1
            b.save()
        # hostel & transport
        boys, girls = Hostel.objects.create(name="Aryabhata Boys Hostel", hostel_type="BOYS", warden=self.warden), Hostel.objects.create(name="Gargi Girls Hostel", hostel_type="GIRLS", warden=self.warden)
        for h in (boys, girls):
            for floor in range(2):
                for r in range(1, 5):
                    HostelRoom.objects.create(hostel=h, number=f"{floor}{r:02d}", floor=floor, capacity=2)
            for day in range(7):
                for meal, items in (("BREAKFAST", "Poha, Tea, Banana"), ("LUNCH", "Dal, Rice, Roti, Sabzi, Salad"), ("DINNER", "Paneer, Roti, Rice, Kheer" if day == 6 else "Mixed veg, Dal fry, Roti, Rice")):
                    MessMenu.objects.create(hostel=h, day=day, meal=meal, items=items)
        rooms_b, rooms_g = list(boys.rooms.all()), list(girls.rooms.all())
        for i, sp in enumerate(self.students[:8]):
            pool = rooms_g if sp.gender == "F" else rooms_b
            HostelAllocation.objects.create(student=sp, room=pool[i // 2 % len(pool)], from_date=date(2025, 7, 15))
        route = TransportRoute.objects.create(name="Route 1: Vijay Nagar - Campus", vehicle_no="MP09 AB 1234", driver_name="Ramesh Kumar", driver_phone="9876500001", capacity=40, fare_per_semester=Decimal("9000"))
        stops = [RouteStop.objects.create(route=route, name=n, pickup_time=time(7, m), order=i + 1) for i, (n, m) in enumerate([("Vijay Nagar Square", 10), ("Palasia", 25), ("Rajwada", 40)])]
        TransportRoute.objects.create(name="Route 2: Rau - Campus", vehicle_no="MP09 CD 5678", driver_name="Suresh Patil", driver_phone="9876500002", capacity=40, fare_per_semester=Decimal("8000"))
        for i, sp in enumerate(self.students[8:14]):
            TransportAllocation.objects.create(student=sp, route=route, stop=stops[i % 3])
        # placement
        cos = [Company.objects.create(name=n, industry=ind, website=f"https://{n.lower().replace(' ', '')}.example.com", hr_name="HR Team", hr_email="hr@example.com") for n, ind in [("Nimbus Systems", "Cloud software"), ("Kavach Security", "Cyber security"), ("Trident Analytics", "Data & AI")]]
        for i, c in enumerate(cos):
            j = JobPosting.objects.create(company=c, title=["Software Engineer", "Security Analyst", "Data Analyst Intern"][i], job_type="INTERNSHIP" if i == 2 else "PLACEMENT",
                                          description="Campus drive for pre-final and final year students.", location="Indore / Remote", ctc_lpa=Decimal(["8.5", "10", "0.6"][i]), min_cgpa=Decimal("6.0"), deadline=today + timedelta(days=15 + i * 5), created_by=self.placement)
            j.programs.add(self.programs["BTCSE"])
        for sp in self.students[:6]:
            JobApplication.objects.create(job=JobPosting.objects.first(), student=sp, status=rng.choice(["APPLIED", "SHORTLISTED", "INTERVIEW"]))
        # leave / feedback / services
        LeaveRequest.objects.create(applicant=self.students[0].user, leave_type="MEDICAL", from_date=today, to_date=today + timedelta(days=2), reason="Fever, doctor advised rest.")
        LeaveRequest.objects.create(applicant=self.students[1].user, leave_type="DUTY", from_date=today + timedelta(days=3), to_date=today + timedelta(days=4), reason="Representing the university at an inter-college event.")
        LeaveRequest.objects.create(applicant=self.faculty["CSE"][0], leave_type="CASUAL", from_date=today + timedelta(days=7), to_date=today + timedelta(days=7), reason="Personal work.")
        for off in [o for o in self.offerings.values() if o.semester.number == 3][:3]:
            for e in list(off.enrollments.all())[:6]:
                CourseFeedback.objects.create(offering=off, student=e.student, teaching_quality=rng.randint(3, 5), course_content=rng.randint(3, 5), engagement=rng.randint(2, 5), punctuality=rng.randint(3, 5), comments="")
        CertificateRequest.objects.create(student=self.students[0], cert_type="BONAFIDE", purpose="Bank account opening")
        CertificateRequest.objects.create(student=self.students[2], cert_type="CHARACTER", purpose="Scholarship application")
        Grievance.objects.create(raised_by=self.students[0].user, category="FEES", subject="Fee receipt not showing", description="My last payment is not visible in the portal.", assigned_to=self.accounts)
        Grievance.objects.create(raised_by=self.students[1].user, category="IT", subject="Campus Wi-Fi is slow in the library", description="Speeds drop below 1 Mbps after 4 PM.")

    def summary(self):
        w = self.stdout.write
        w(self.style.SUCCESS("\nDemo data ready. Sign in with:"))
        for role, u, p in [("Admin", "admin", "Admin@12345"), ("HOD (CSE)", "hod.cse", PASSWORD), ("Faculty", "fac01", PASSWORD), ("Student", self.students[0].user.username, PASSWORD),
                           ("Accounts", "accounts", PASSWORD), ("Exam cell", "examcell", PASSWORD), ("Librarian", "librarian", PASSWORD), ("Warden", "warden", PASSWORD), ("Placement", "placement", PASSWORD)]:
            w(f"  {role:<10} {u:<12} {p}")
