ADMIN = "ADMIN"
HOD = "HOD"
FACULTY = "FACULTY"
STUDENT = "STUDENT"
ACCOUNTS = "ACCOUNTS"
EXAM_CELL = "EXAM_CELL"
LIBRARIAN = "LIBRARIAN"
WARDEN = "WARDEN"
PLACEMENT = "PLACEMENT"

ROLE_CHOICES = [
    (ADMIN, "Admin / Registrar"),
    (HOD, "HOD / Dean"),
    (FACULTY, "Faculty"),
    (STUDENT, "Student"),
    (ACCOUNTS, "Accounts / Fees"),
    (EXAM_CELL, "Exam Cell"),
    (LIBRARIAN, "Librarian"),
    (WARDEN, "Hostel Warden"),
    (PLACEMENT, "Placement Officer"),
]
STAFF_ROLES = [ADMIN, HOD, FACULTY, ACCOUNTS, EXAM_CELL, LIBRARIAN, WARDEN, PLACEMENT]
ANY = "*"
