from datetime import date, time

from django.core.management import call_command
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from apps.academics.models import CourseOffering
from apps.accounts.models import User
from apps.people.models import StudentProfile

PW = "Demo@12345"


class ERPApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def client_for(self, username, password=PW):
        cache.clear()  # reset login throttle between helper logins
        c = APIClient()
        r = c.post("/api/auth/login/", {"username": username, "password": password}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        c.credentials(HTTP_AUTHORIZATION="Bearer " + r.data["access"])
        c.me = r.data["user"]
        return c

    def test_login_and_me(self):
        c = self.client_for("25cse001")
        self.assertEqual(c.me["role"], "STUDENT")
        self.assertIn("student", c.me)
        self.assertEqual(APIClient().post("/api/auth/login/", {"username": "25cse001", "password": "bad"}, format="json").status_code, 401)

    def test_unauthenticated_blocked(self):
        self.assertEqual(APIClient().get("/api/students/").status_code, 401)

    def test_student_cannot_write_or_see_others(self):
        c = self.client_for("25cse001")
        self.assertEqual(c.post("/api/departments/", {"code": "X", "name": "X"}, format="json").status_code, 403)
        self.assertEqual(c.get("/api/students/").data["count"], 1)
        self.assertEqual(c.get("/api/users/").status_code, 403)
        self.assertEqual(c.get("/api/audit-logs/").status_code, 403)

    def test_hod_sees_only_own_department(self):
        c = self.client_for("hod.ece")
        studs = c.get("/api/students/?page_size=100").data["results"]
        self.assertTrue(studs)
        self.assertTrue(all(s["enrollment_no"].startswith("25ECE") for s in studs))

    def test_admin_creates_student_with_login(self):
        c = self.client_for("admin", "Admin@12345")
        p = StudentProfile.objects.first()
        r = c.post("/api/students/", {"enrollment_no": "25NEW001", "first_name": "Test", "last_name": "User", "email": "t@x.com", "program": p.program_id, "batch": p.batch_id, "section": p.section_id}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        u = User.objects.get(username="25NEW001")
        self.assertEqual(u.role, "STUDENT")
        self.assertTrue(u.check_password("ChangeMe@123"))
        self.assertTrue(c.get("/api/audit-logs/").data["count"] > 0)

    def test_attendance_flow(self):
        fac = User.objects.get(username="fac01")
        off = CourseOffering.objects.filter(faculty=fac, semester__is_current=True).first()
        c = self.client_for("fac01")
        sheet = c.get(f"/api/attendance/sheet/?offering={off.id}&date=2026-11-17&period=2").data
        self.assertTrue(sheet["students"])
        recs = [{"student": s["id"], "status": "A" if i == 0 else "P"} for i, s in enumerate(sheet["students"])]
        r = c.post("/api/attendance/mark/", {"offering": off.id, "date": "2026-11-17", "period": 2, "records": recs}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["records"], len(recs))
        # other faculty cannot mark someone else's course
        other = self.client_for("fac07")
        self.assertEqual(other.post("/api/attendance/mark/", {"offering": off.id, "date": "2026-11-17", "records": []}, format="json").status_code, 403)
        # student summary
        st = self.client_for("25cse001")
        rows = st.get("/api/attendance/my_summary/").data
        self.assertTrue(rows and "percent" in rows[0])
        self.assertEqual(st.post("/api/attendance/mark/", {}, format="json").status_code, 403)

    def test_timetable_clash_detection(self):
        c = self.client_for("hod.cse")
        from apps.timetable.models import TimetableEntry

        e = TimetableEntry.objects.filter(day=0, start_time=time(9, 0)).first()
        other_off = CourseOffering.objects.filter(section=e.offering.section).exclude(pk=e.offering_id).first()
        r = c.post("/api/timetable/", {"offering": other_off.id, "room": e.room_id, "day": 0, "start_time": "09:30", "end_time": "10:30"}, format="json")
        self.assertEqual(r.status_code, 400, r.content)

    def test_results_and_marksheet(self):
        st = self.client_for("25cse001")
        rows = st.get("/api/semester-results/").data["results"]
        self.assertEqual(len(rows), 2)
        self.assertTrue(0 <= float(rows[0]["sgpa"]) <= 10)
        r = st.get(f"/api/semester-results/{rows[0]['id']}/marksheet/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b"%PDF"))
        t = st.get("/api/semester-results/transcript/")
        self.assertTrue(t.content.startswith(b"%PDF"))
        # student cannot see another student's result
        other = StudentProfile.objects.exclude(user__username="25cse001").first()
        self.assertEqual(st.get(f"/api/semester-results/?student={other.id}").data["count"], 0)

    def test_marks_entry_and_compute(self):
        from apps.exams.models import ExamSchedule

        c = self.client_for("fac01")
        sch = ExamSchedule.objects.filter(offering__faculty__username="fac01", is_locked=False).first()
        sheet = c.get(f"/api/exam-schedules/{sch.id}/sheet/").data
        r = c.post(f"/api/exam-schedules/{sch.id}/enter_marks/", {"marks": [{"student": sheet["students"][0]["id"], "marks_obtained": 999}]}, format="json")
        self.assertEqual(r.status_code, 400)
        ok = c.post(f"/api/exam-schedules/{sch.id}/enter_marks/", {"marks": [{"student": sheet["students"][0]["id"], "marks_obtained": 11}]}, format="json")
        self.assertEqual(ok.status_code, 200, ok.content)
        ec = self.client_for("examcell")
        self.assertEqual(ec.post("/api/subject-results/compute/", {"semester": sch.exam.semester_id}, format="json").status_code, 200)

    def test_fees_pay_and_receipt(self):
        from apps.fees.models import FeeInvoice

        pending = FeeInvoice.objects.filter(status="PENDING", student__program__code="BTCSE").first()
        st = self.client_for(pending.student.user.username)
        inv = [i for i in st.get("/api/invoices/").data["results"] if i["id"] == pending.id][0]
        self.assertGreater(float(inv["balance"]), 0)
        r = st.post(f"/api/invoices/{inv['id']}/pay_online/", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        again = st.post(f"/api/invoices/{inv['id']}/pay_online/", {}, format="json")
        self.assertEqual(again.status_code, 400)
        rc = st.get(f"/api/payments/{r.data['payment']}/receipt/")
        self.assertTrue(rc.content.startswith(b"%PDF"))
        self.assertEqual(st.post("/api/invoices/", {}, format="json").status_code, 403)

    def test_overpayment_rejected(self):
        ac = self.client_for("accounts")
        inv = ac.get("/api/invoices/?status=PENDING").data["results"][0]
        r = ac.post(f"/api/invoices/{inv['id']}/pay/", {"amount": float(inv["balance"]) + 1, "mode": "CASH"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_library_issue_return(self):
        lib = self.client_for("librarian")
        from apps.library.models import Book

        stud = StudentProfile.objects.exclude(user__book_issues__isnull=False).first()
        book = Book.objects.filter(copies_available__gt=0).first()
        before = book.copies_available
        r = lib.post("/api/book-issues/", {"book": book.id, "member": stud.user_id}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        book.refresh_from_db()
        self.assertEqual(book.copies_available, before - 1)
        ret = lib.post(f"/api/book-issues/{r.data['id']}/return_book/")
        self.assertEqual(ret.status_code, 200)
        book.refresh_from_db()
        self.assertEqual(book.copies_available, before)

    def test_leave_approval_chain(self):
        stu = self.client_for("25cse005")
        r = stu.post("/api/leaves/", {"leave_type": "CASUAL", "from_date": "2026-11-20", "to_date": "2026-11-21", "reason": "Family function"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        lid = r.data["id"]
        self.assertEqual(stu.post(f"/api/leaves/{lid}/decide/", {"status": "APPROVED"}, format="json").status_code, 403)
        self.assertIn(self.client_for("hod.ece").post(f"/api/leaves/{lid}/decide/", {"status": "APPROVED"}, format="json").status_code, (403, 404))
        self.assertEqual(self.client_for("hod.cse").post(f"/api/leaves/{lid}/decide/", {"status": "APPROVED"}, format="json").status_code, 200)

    def test_notices_scoped(self):
        ece = self.client_for("25ece001").get("/api/notices/").data["results"]
        titles = [n["title"] for n in ece]
        self.assertNotIn("CSE Department: Hackathon registrations open", titles)
        cse = [n["title"] for n in self.client_for("25cse001").get("/api/notices/").data["results"]]
        self.assertIn("CSE Department: Hackathon registrations open", cse)

    def test_dashboards_for_every_role(self):
        for u, pw in [("admin", "Admin@12345"), ("hod.cse", PW), ("fac01", PW), ("25cse001", PW), ("accounts", PW), ("examcell", PW), ("librarian", PW), ("warden", PW), ("placement", PW)]:
            r = self.client_for(u, pw).get("/api/dashboard/")
            self.assertEqual(r.status_code, 200, f"{u}: {r.content}")

    def test_every_list_endpoint_for_admin(self):
        c = self.client_for("admin", "Admin@12345")
        root = c.get("/api/").data
        for name, url in root.items():
            r = c.get(url)
            self.assertEqual(r.status_code, 200, f"{name}: {r.content[:300]}")

    def test_filter_is_safe(self):
        c = self.client_for("admin", "Admin@12345")
        self.assertEqual(c.get("/api/users/?password__startswith=pbkdf2").status_code, 200)
        self.assertEqual(c.get("/api/students/?nonsense=1&program=abc").status_code, 200)


    # ---- extra workflow coverage ----
    def test_admission_to_student(self):
        from apps.academics.models import Batch
        from apps.people.models import AdmissionApplication

        c = self.client_for("admin", "Admin@12345")
        app = AdmissionApplication.objects.filter(status="APPLIED").first()
        batch = Batch.objects.get(program=app.program, start_year=2025)
        r = c.post(f"/api/admissions/{app.id}/admit/", {"batch": batch.id}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(User.objects.filter(username=r.data["username"], role="STUDENT").exists())
        self.assertEqual(c.post(f"/api/admissions/{app.id}/admit/", {"batch": batch.id}, format="json").status_code, 400)

    def test_csv_import(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        c = self.client_for("admin", "Admin@12345")
        csv_data = ("enrollment_no,first_name,last_name,email,program_code,batch_year,section,dob,gender,guardian_name,guardian_phone\n"
                    "25CSE900,Asha,Verma,a@x.com,BTCSE,2025,A,2006-05-01,F,Mr Verma,9999999999\n"
                    "25CSE901,Bad,Row,b@x.com,NOPE,2025,A,,M,,\n")
        r = c.post("/api/students/import_csv/", {"file": SimpleUploadedFile("s.csv", csv_data.encode())}, format="multipart")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["created"], 1)
        self.assertEqual(len(r.data["errors"]), 1)

    def test_job_apply_eligibility(self):
        st = self.client_for("25cse001")
        job = st.get("/api/jobs/").data["results"][0]
        r = st.post(f"/api/jobs/{job['id']}/apply/")
        self.assertIn(r.status_code, (201, 400), r.content)
        if r.status_code == 201:
            self.assertEqual(st.post(f"/api/jobs/{job['id']}/apply/").status_code, 400)  # no double apply
        ece = self.client_for("25ece001")
        self.assertEqual(ece.post(f"/api/jobs/{job['id']}/apply/").status_code, 400)  # programme not eligible

    def test_certificate_flow(self):
        st = self.client_for("25cse001")
        r = st.post("/api/certificates/", {"cert_type": "BONAFIDE", "purpose": "Visa"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        cid = r.data["id"]
        self.assertEqual(st.get(f"/api/certificates/{cid}/download/").status_code, 400)  # not issued yet
        self.assertEqual(st.post(f"/api/certificates/{cid}/issue/").status_code, 403)
        self.assertEqual(self.client_for("examcell").post(f"/api/certificates/{cid}/issue/").status_code, 200)
        d = st.get(f"/api/certificates/{cid}/download/")
        self.assertTrue(d.content.startswith(b"%PDF"))

    def test_revaluation_flow(self):
        from apps.exams.models import SubjectResult

        st = self.client_for("25cse001")
        sr = SubjectResult.objects.filter(student__user__username="25cse001", is_published=True).first()
        r = st.post("/api/revaluations/", {"subject_result": sr.id, "reason": "Check totalling"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        done = self.client_for("examcell").post(f"/api/revaluations/{r.data['id']}/complete/", {"new_external_marks": 55}, format="json")
        self.assertEqual(done.status_code, 200, done.content)
        sr.refresh_from_db()
        self.assertEqual(float(sr.external_marks), 55.0)

    def test_grievance_routing_and_thread(self):
        st = self.client_for("25cse002")
        r = st.post("/api/grievances/", {"category": "FEES", "subject": "Wrong amount", "description": "Invoice is wrong"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        gid = r.data["id"]
        self.assertEqual(r.data["assigned_to_label"].split("(")[-1].strip(")"), "accounts")
        self.assertEqual(st.patch(f"/api/grievances/{gid}/", {"status": "CLOSED"}, format="json").status_code, 403)
        ac = self.client_for("accounts")
        self.assertEqual(ac.post(f"/api/grievances/{gid}/comment/", {"message": "Looking into it"}, format="json").status_code, 200)
        self.assertEqual(len(st.get(f"/api/grievances/{gid}/comment/").data), 1)
        self.assertEqual(self.client_for("25cse003").get(f"/api/grievances/{gid}/").status_code, 404)  # not visible to others

    def test_misc_endpoints_used_by_ui(self):
        st = self.client_for("25cse001")
        self.assertTrue(st.get("/api/offerings/mine/").data)
        self.assertTrue(st.get("/api/timetable/mine/").data)
        self.assertEqual(st.get("/api/users/directory/").status_code, 403)
        fac = self.client_for("fac01")
        self.assertTrue(fac.get("/api/users/directory/?role=FACULTY").data)
        n = st.get("/api/notifications/unread_count/").data["count"]
        self.assertGreaterEqual(n, 0)
        self.assertEqual(st.post("/api/notifications/mark_all_read/").status_code, 200)
        self.assertEqual(st.get("/api/notifications/unread_count/").data["count"], 0)

    def test_hostel_capacity(self):
        from apps.campus.models import HostelRoom

        c = self.client_for("warden")
        room = HostelRoom.objects.filter(allocations__isnull=True).first()
        studs = list(StudentProfile.objects.exclude(hostel_allocations__isnull=False)[:3])
        codes = [c.post("/api/hostel-allocations/", {"student": s.id, "room": room.id, "from_date": "2026-07-01"}, format="json").status_code for s in studs]
        self.assertEqual(codes, [201, 201, 400])  # room capacity is 2

    def test_password_change(self):
        c = self.client_for("25cse004")
        self.assertEqual(c.post("/api/auth/change-password/", {"old_password": "wrong", "new_password": "Brand#New123"}, format="json").status_code, 400)
        self.assertEqual(c.post("/api/auth/change-password/", {"old_password": PW, "new_password": "Brand#New123"}, format="json").status_code, 200)
        self.client_for("25cse004", "Brand#New123")
