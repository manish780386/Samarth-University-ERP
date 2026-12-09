from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from apps.academics import views as ac
from apps.accounts import views as acc
from apps.analytics.views import DashboardView
from apps.attendance import views as att
from apps.campus import views as camp
from apps.exams import views as ex
from apps.feedback import views as fb
from apps.fees import views as fe
from apps.leave import views as lv
from apps.library import views as lib
from apps.lms import views as lms
from apps.notices import views as no
from apps.notifications import views as nt
from apps.people import views as pe
from apps.placement import views as pl
from apps.services import views as sv
from apps.timetable import views as tt

router = DefaultRouter()
R = router.register
R("users", acc.UserViewSet, "user")
R("audit-logs", acc.AuditLogViewSet, "auditlog")
R("departments", ac.DepartmentViewSet, "department")
R("programs", ac.ProgramViewSet, "program")
R("academic-years", ac.AcademicYearViewSet, "academicyear")
R("batches", ac.BatchViewSet, "batch")
R("semesters", ac.SemesterViewSet, "semester")
R("sections", ac.SectionViewSet, "section")
R("subjects", ac.SubjectViewSet, "subject")
R("offerings", ac.CourseOfferingViewSet, "offering")
R("enrollments", ac.EnrollmentViewSet, "enrollment")
R("students", pe.StudentViewSet, "student")
R("faculty", pe.FacultyViewSet, "faculty")
R("student-documents", pe.StudentDocumentViewSet, "studentdocument")
R("admissions", pe.AdmissionViewSet, "admission")
R("rooms", tt.RoomViewSet, "room")
R("timetable", tt.TimetableViewSet, "timetable")
R("attendance", att.AttendanceSessionViewSet, "attendance")
R("grade-scales", ex.GradeScaleViewSet, "gradescale")
R("exams", ex.ExamViewSet, "exam")
R("exam-schedules", ex.ExamScheduleViewSet, "examschedule")
R("marks", ex.MarkViewSet, "mark")
R("subject-results", ex.SubjectResultViewSet, "subjectresult")
R("semester-results", ex.SemesterResultViewSet, "semesterresult")
R("revaluations", ex.RevaluationViewSet, "revaluation")
R("fee-structures", fe.FeeStructureViewSet, "feestructure")
R("invoices", fe.InvoiceViewSet, "invoice")
R("payments", fe.PaymentViewSet, "payment")
R("notices", no.NoticeViewSet, "notice")
R("notifications", nt.NotificationViewSet, "notification")
R("materials", lms.MaterialViewSet, "material")
R("assignments", lms.AssignmentViewSet, "assignment")
R("submissions", lms.SubmissionViewSet, "submission")
R("books", lib.BookViewSet, "book")
R("book-issues", lib.BookIssueViewSet, "bookissue")
R("hostels", camp.HostelViewSet, "hostel")
R("hostel-rooms", camp.HostelRoomViewSet, "hostelroom")
R("hostel-allocations", camp.HostelAllocationViewSet, "hostelallocation")
R("mess-menu", camp.MessMenuViewSet, "messmenu")
R("transport-routes", camp.TransportRouteViewSet, "transportroute")
R("route-stops", camp.RouteStopViewSet, "routestop")
R("transport-allocations", camp.TransportAllocationViewSet, "transportallocation")
R("companies", pl.CompanyViewSet, "company")
R("jobs", pl.JobViewSet, "job")
R("job-applications", pl.JobApplicationViewSet, "jobapplication")
R("leaves", lv.LeaveViewSet, "leave")
R("feedback", fb.FeedbackViewSet, "feedback")
R("certificates", sv.CertificateViewSet, "certificate")
R("grievances", sv.GrievanceViewSet, "grievance")

urlpatterns = [
    path("auth/login/", acc.LoginView.as_view()),
    path("auth/refresh/", TokenRefreshView.as_view()),
    path("auth/me/", acc.MeView.as_view()),
    path("auth/change-password/", acc.ChangePasswordView.as_view()),
    path("auth/forgot-password/", acc.ForgotPasswordView.as_view()),
    path("auth/reset-password/", acc.ResetPasswordView.as_view()),
    path("dashboard/", DashboardView.as_view()),
] + router.urls
