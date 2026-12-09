import { Field, Resource } from "./schema";
import { Role } from "./types";

const A: Role = "ADMIN", H: Role = "HOD", F: Role = "FACULTY", S: Role = "STUDENT", AC: Role = "ACCOUNTS", EX: Role = "EXAM_CELL", L: Role = "LIBRARIAN", W: Role = "WARDEN", P: Role = "PLACEMENT";

// ---- field helpers ----
const text = (name: string, label: string, required = false, extra: Partial<Field> = {}): Field => ({ name, label, type: "text", required, ...extra });
const num = (name: string, label: string, required = false, extra: Partial<Field> = {}): Field => ({ name, label, type: "number", required, ...extra });
const date = (name: string, label: string, required = false): Field => ({ name, label, type: "date", required });
const area = (name: string, label: string, required = false): Field => ({ name, label, type: "textarea", required });
const check = (name: string, label: string, defaultValue = false): Field => ({ name, label, type: "checkbox", defaultValue });
const choice = (name: string, label: string, choices: [string, string][], required = false, defaultValue?: any): Field => ({ name, label, type: "select", choices, required, defaultValue });
const pick = (name: string, label: string, endpoint: string, required = false, params?: Record<string, any>): Field => ({ name, label, type: "select", options: { endpoint, params }, required });
const people = (name: string, label: string, role: string, required = false) => pick(name, label, "/users/directory/", required, { role });
const file = (name: string, label: string, required = false): Field => ({ name, label, type: "file", required });

const me = (u: any) => ({ student: u.student?.id });
const DAYS: [string, string][] = [["0", "Monday"], ["1", "Tuesday"], ["2", "Wednesday"], ["3", "Thursday"], ["4", "Friday"], ["5", "Saturday"], ["6", "Sunday"]];
const GENDER: [string, string][] = [["M", "Male"], ["F", "Female"], ["O", "Other"]];
const ROLES: [string, string][] = [["ADMIN", "Admin / Registrar"], ["HOD", "HOD / Dean"], ["FACULTY", "Faculty"], ["STUDENT", "Student"], ["ACCOUNTS", "Accounts"], ["EXAM_CELL", "Exam cell"], ["LIBRARIAN", "Librarian"], ["WARDEN", "Warden"], ["PLACEMENT", "Placement officer"]];

export const RESOURCES: Record<string, Resource> = {
  users: {
    title: "User accounts", subtitle: "Every login in the system. Students and faculty are better created from their own pages.", endpoint: "/users/", writeRoles: [A],
    columns: [{ key: "username", label: "Username" }, { key: "first_name", label: "First name" }, { key: "last_name", label: "Last name" }, { key: "role", label: "Role", badge: true }, { key: "department_label", label: "Department" }, { key: "is_active", label: "Active" }],
    fields: [text("username", "Username", true), text("first_name", "First name", true), text("last_name", "Last name"), { name: "email", label: "Email", type: "email" }, choice("role", "Role", ROLES, true), pick("department", "Department", "/departments/"), text("phone", "Phone"), { name: "password", label: "Password", type: "password", help: "Leave blank to use the default for new users." }, check("is_active", "Account is active", true)],
    filters: [choice("role", "Role", ROLES)],
    rowActions: [{ label: "Reset password", roles: [A], endpoint: (r) => `/users/${r.id}/set_password/`, prompt: [{ name: "password", label: "New password", type: "password", required: true }] }],
  },
  departments: {
    title: "Departments", endpoint: "/departments/", writeRoles: [A], deleteRoles: [A],
    columns: [{ key: "code", label: "Code" }, { key: "name", label: "Name" }, { key: "description", label: "Description" }],
    fields: [text("code", "Code", true), text("name", "Name", true), area("description", "Description")],
  },
  programs: {
    title: "Programmes", endpoint: "/programs/", writeRoles: [A], deleteRoles: [A],
    columns: [{ key: "code", label: "Code" }, { key: "name", label: "Name" }, { key: "department_label", label: "Department" }, { key: "level", label: "Level" }, { key: "duration_semesters", label: "Semesters" }],
    fields: [text("code", "Code", true), text("name", "Name", true), pick("department", "Department", "/departments/", true), choice("level", "Level", [["UG", "Undergraduate"], ["PG", "Postgraduate"], ["DIPLOMA", "Diploma"], ["PHD", "PhD"]], true, "UG"), num("duration_semesters", "Number of semesters", true, { defaultValue: 8 })],
  },
  "academic-years": {
    title: "Academic years", endpoint: "/academic-years/", writeRoles: [A],
    columns: [{ key: "name", label: "Year" }, { key: "start_date", label: "Starts" }, { key: "end_date", label: "Ends" }, { key: "is_current", label: "Current" }],
    fields: [text("name", "Name (e.g. 2026-27)", true), date("start_date", "Start date", true), date("end_date", "End date", true), check("is_current", "This is the current year")],
  },
  batches: {
    title: "Batches", endpoint: "/batches/", writeRoles: [A], deleteRoles: [A],
    columns: [{ key: "label", label: "Batch" }, { key: "program_label", label: "Programme" }, { key: "start_year", label: "Joined in" }],
    fields: [pick("program", "Programme", "/programs/", true), num("start_year", "Admission year", true)],
  },
  semesters: {
    title: "Semesters", endpoint: "/semesters/", writeRoles: [A, H],
    columns: [{ key: "label", label: "Semester" }, { key: "academic_year_label", label: "Academic year" }, { key: "start_date", label: "Starts" }, { key: "end_date", label: "Ends" }, { key: "is_current", label: "Current" }],
    fields: [pick("batch", "Batch", "/batches/", true), pick("academic_year", "Academic year", "/academic-years/", true), num("number", "Semester number", true), date("start_date", "Start date", true), date("end_date", "End date", true), check("is_current", "Running now")],
  },
  sections: {
    title: "Sections", endpoint: "/sections/", writeRoles: [A, H], deleteRoles: [A],
    columns: [{ key: "label", label: "Section" }, { key: "capacity", label: "Capacity" }],
    fields: [pick("batch", "Batch", "/batches/", true), text("name", "Section name", true), num("capacity", "Capacity", true, { defaultValue: 60 })],
  },
  subjects: {
    title: "Subjects", endpoint: "/subjects/", writeRoles: [A, H], deleteRoles: [A],
    columns: [{ key: "code", label: "Code" }, { key: "name", label: "Name" }, { key: "department_label", label: "Department" }, { key: "semester_number", label: "Sem" }, { key: "credits", label: "Credits" }, { key: "subject_type", label: "Type" }],
    fields: [text("code", "Subject code", true), text("name", "Name", true), pick("department", "Department", "/departments/", true), pick("program", "Programme", "/programs/"), num("semester_number", "Semester", true, { defaultValue: 1 }), num("credits", "Credits", true, { defaultValue: 3 }), choice("subject_type", "Type", [["THEORY", "Theory"], ["LAB", "Lab / Practical"], ["ELECTIVE", "Elective"], ["PROJECT", "Project"]], true, "THEORY"), num("max_internal", "Internal marks", true, { defaultValue: 40 }), num("max_external", "External marks", true, { defaultValue: 60 })],
    filters: [pick("department", "Department", "/departments/")],
  },
  offerings: {
    title: "Course offerings", subtitle: "Who teaches which subject to which section this semester.", endpoint: "/offerings/", writeRoles: [A, H], deleteRoles: [A],
    columns: [{ key: "label", label: "Offering" }, { key: "subject_label", label: "Subject" }, { key: "faculty_label", label: "Faculty" }, { key: "semester_label", label: "Semester" }],
    fields: [pick("subject", "Subject", "/subjects/", true), pick("section", "Section", "/sections/", true), pick("semester", "Semester", "/semesters/", true), people("faculty", "Faculty", "FACULTY,HOD")],
    filters: [pick("semester", "Semester", "/semesters/")],
    rowActions: [{ label: "Enroll section", roles: [A, H], endpoint: (r) => `/offerings/${r.id}/enroll_section/`, confirm: "Enroll every active student of this section into this course?" }],
  },
  enrollments: {
    title: "Enrollments", endpoint: "/enrollments/", writeRoles: [A, H], deleteRoles: [A, H],
    columns: [{ key: "student_label", label: "Student" }, { key: "offering_label", label: "Course" }],
    fields: [pick("student", "Student", "/students/", true), pick("offering", "Course offering", "/offerings/", true)],
    filters: [pick("offering", "Course", "/offerings/")],
  },
  students: {
    title: "Students", endpoint: "/students/", writeRoles: [A, H], addLabel: "Add student",
    columns: [{ key: "enrollment_no", label: "Enrollment no." }, { key: "name", label: "Name" }, { key: "program_label", label: "Programme" }, { key: "section_label", label: "Section" }, { key: "current_semester", label: "Sem" }, { key: "status", label: "Status", badge: true }],
    fields: [text("enrollment_no", "Enrollment number", true, { createOnly: true, help: "Also becomes the login username." }), text("first_name", "First name", true), text("last_name", "Last name"), { name: "email", label: "Email", type: "email" }, text("phone", "Phone"), pick("program", "Programme", "/programs/", true), pick("batch", "Batch", "/batches/", true), pick("section", "Section", "/sections/"), num("current_semester", "Current semester", true, { defaultValue: 1 }), date("dob", "Date of birth"), choice("gender", "Gender", GENDER), text("blood_group", "Blood group"), text("guardian_name", "Guardian name"), text("guardian_phone", "Guardian phone"), { name: "guardian_email", label: "Guardian email", type: "email" }, date("admission_date", "Admission date"), choice("status", "Status", [["ACTIVE", "Active"], ["SUSPENDED", "Suspended"], ["DROPPED", "Dropped out"], ["ALUMNI", "Alumni"]], true, "ACTIVE"), area("address", "Address")],
    filters: [pick("program", "Programme", "/programs/"), pick("section", "Section", "/sections/"), choice("status", "Status", [["ACTIVE", "Active"], ["SUSPENDED", "Suspended"], ["DROPPED", "Dropped"], ["ALUMNI", "Alumni"]])],
    toolbar: [{ label: "Import CSV", roles: [A, H], endpoint: "/students/import_csv/", multipart: true, promptTitle: "Import students from CSV", prompt: [{ ...file("file", "CSV file", true), help: "Columns: enrollment_no, first_name, last_name, email, program_code, batch_year, section, dob, gender, guardian_name, guardian_phone" }] }],
  },
  faculty: {
    title: "Faculty", endpoint: "/faculty/", writeRoles: [A, H], addLabel: "Add faculty",
    columns: [{ key: "employee_id", label: "Employee ID" }, { key: "name", label: "Name" }, { key: "department_label", label: "Department" }, { key: "designation", label: "Designation" }, { key: "specialization", label: "Specialization" }],
    fields: [text("employee_id", "Employee ID", true, { createOnly: true, help: "Also becomes the login username." }), text("first_name", "First name", true), text("last_name", "Last name"), { name: "email", label: "Email", type: "email" }, text("phone", "Phone"), pick("department", "Department", "/departments/", true), text("designation", "Designation", true, { defaultValue: "Assistant Professor" }), text("qualification", "Qualification"), text("specialization", "Specialization"), num("experience_years", "Years of experience", false, { defaultValue: 0 }), date("joining_date", "Joining date"), text("office_room", "Office room")],
    filters: [pick("department", "Department", "/departments/")],
  },
  admissions: {
    title: "Admissions", subtitle: "Applications to admit. Admitting creates the student account.", endpoint: "/admissions/", writeRoles: [A, H], addLabel: "New application",
    columns: [{ key: "applicant_name", label: "Applicant" }, { key: "program_label", label: "Programme" }, { key: "previous_percentage", label: "Prev. %" }, { key: "entrance_score", label: "Entrance" }, { key: "status", label: "Status", badge: true }],
    fields: [text("applicant_name", "Applicant name", true), { name: "email", label: "Email", type: "email", required: true }, text("phone", "Phone", true), pick("program", "Programme", "/programs/", true), date("dob", "Date of birth"), choice("gender", "Gender", GENDER), num("previous_percentage", "Previous percentage"), num("entrance_score", "Entrance score"), choice("status", "Status", [["APPLIED", "Applied"], ["SHORTLISTED", "Shortlisted"], ["REJECTED", "Rejected"]], true, "APPLIED"), text("remarks", "Remarks")],
    filters: [choice("status", "Status", [["APPLIED", "Applied"], ["SHORTLISTED", "Shortlisted"], ["ADMITTED", "Admitted"], ["REJECTED", "Rejected"]])],
    rowActions: [{ label: "Admit", roles: [A, H], show: (r) => r.status !== "ADMITTED" && r.status !== "REJECTED", endpoint: (r) => `/admissions/${r.id}/admit/`, promptTitle: "Admit applicant", prompt: [pick("batch", "Batch", "/batches/", true), pick("section", "Section", "/sections/")] }],
  },
  documents: {
    title: "Documents", endpoint: "/student-documents/", writeRoles: [A, H, S], multipart: true, addLabel: "Upload document", fixedValues: me,
    columns: [{ key: "student_label", label: "Student" }, { key: "doc_type", label: "Type" }, { key: "file", label: "File", render: (r) => (r.file ? "Uploaded" : "—") }, { key: "verified", label: "Verified" }],
    fields: [pick("student", "Student", "/students/", true), choice("doc_type", "Document type", [["PHOTO", "Photo"], ["ID_PROOF", "ID proof"], ["MARKSHEET_10", "10th marksheet"], ["MARKSHEET_12", "12th marksheet"], ["TC", "Transfer certificate"], ["CASTE", "Category certificate"], ["OTHER", "Other"]], true), file("file", "File", true), check("verified", "Verified"), text("remarks", "Remarks")],
  },
  rooms: {
    title: "Rooms", endpoint: "/rooms/", writeRoles: [A, H], deleteRoles: [A],
    columns: [{ key: "name", label: "Room" }, { key: "building", label: "Building" }, { key: "capacity", label: "Capacity" }, { key: "room_type", label: "Type" }],
    fields: [text("name", "Name", true), text("building", "Building"), num("capacity", "Capacity", true, { defaultValue: 60 }), choice("room_type", "Type", [["CLASSROOM", "Classroom"], ["LAB", "Lab"], ["SEMINAR", "Seminar hall"], ["AUDITORIUM", "Auditorium"]], true, "CLASSROOM")],
  },
  "timetable-entries": {
    title: "Timetable entries", subtitle: "Clashes in room, faculty or section are rejected automatically.", endpoint: "/timetable/", writeRoles: [A, H], deleteRoles: [A, H], params: { ordering: "day,start_time" },
    columns: [{ key: "offering_label", label: "Course" }, { key: "day", label: "Day", render: (r) => DAYS[r.day]?.[1] }, { key: "start_time", label: "From" }, { key: "end_time", label: "To" }, { key: "room_label", label: "Room" }],
    fields: [pick("offering", "Course offering", "/offerings/", true), pick("room", "Room", "/rooms/"), choice("day", "Day", DAYS, true), { name: "start_time", label: "Start time", type: "time", required: true }, { name: "end_time", label: "End time", type: "time", required: true }],
    filters: [choice("day", "Day", DAYS)],
  },
  exams: {
    title: "Exams", endpoint: "/exams/", writeRoles: [EX],
    columns: [{ key: "name", label: "Exam" }, { key: "exam_type", label: "Type" }, { key: "semester_label", label: "Semester" }, { key: "start_date", label: "From" }, { key: "end_date", label: "To" }],
    fields: [text("name", "Exam name", true), choice("exam_type", "Type", [["INTERNAL", "Internal test"], ["MIDSEM", "Mid-semester"], ["PRACTICAL", "Practical"], ["ENDSEM", "End-semester"], ["SUPPLEMENTARY", "Supplementary"]], true), pick("semester", "Semester", "/semesters/", true), date("start_date", "Start date"), date("end_date", "End date")],
  },
  "exam-schedules": {
    title: "Exam schedule", endpoint: "/exam-schedules/", writeRoles: [EX], deleteRoles: [EX],
    columns: [{ key: "exam_label", label: "Exam" }, { key: "offering_label", label: "Course" }, { key: "date", label: "Date" }, { key: "start_time", label: "From" }, { key: "room_label", label: "Room" }, { key: "max_marks", label: "Max marks" }, { key: "is_locked", label: "Locked" }],
    fields: [pick("exam", "Exam", "/exams/", true), pick("offering", "Course offering", "/offerings/", true), date("date", "Date", true), { name: "start_time", label: "Start time", type: "time" }, { name: "end_time", label: "End time", type: "time" }, pick("room", "Room", "/rooms/"), num("max_marks", "Maximum marks", true, { defaultValue: 100 })],
    filters: [pick("exam", "Exam", "/exams/")],
    rowActions: [{ label: "Lock marks", roles: [EX], show: (r) => !r.is_locked, endpoint: (r) => `/exam-schedules/${r.id}/lock/`, body: () => ({ locked: true }), confirm: "Lock marks? Faculty will no longer be able to edit them." }, { label: "Unlock", roles: [EX], show: (r) => r.is_locked, endpoint: (r) => `/exam-schedules/${r.id}/lock/`, body: () => ({ locked: false }) }],
  },
  "grade-scales": {
    title: "Grading scale", subtitle: "Percentage bands and grade points. The default 10-point scale is used when this list is empty.", endpoint: "/grade-scales/", writeRoles: [EX], deleteRoles: [EX],
    columns: [{ key: "grade", label: "Grade" }, { key: "min_percent", label: "Minimum %" }, { key: "points", label: "Grade points" }],
    fields: [text("grade", "Grade", true), num("min_percent", "Minimum percentage", true), num("points", "Grade points", true)],
  },
  revaluations: {
    title: "Revaluation requests", endpoint: "/revaluations/", writeRoles: [S, EX], addLabel: "Request revaluation", canEdit: false,
    columns: [{ key: "student_label", label: "Student" }, { key: "subject_result_label", label: "Result" }, { key: "reason", label: "Reason" }, { key: "status", label: "Status", badge: true }, { key: "new_external_marks", label: "New external marks" }],
    fields: [pick("subject_result", "Subject result", "/subject-results/", true), area("reason", "Reason")],
    rowActions: [{ label: "Complete", roles: [EX], show: (r) => r.status === "REQUESTED" || r.status === "IN_REVIEW", endpoint: (r) => `/revaluations/${r.id}/complete/`, promptTitle: "Complete revaluation", prompt: [num("new_external_marks", "Revised external marks", true), choice("status", "Outcome", [["COMPLETED", "Completed"], ["REJECTED", "Rejected"]], true, "COMPLETED"), text("remarks", "Remarks")] }],
  },
  "fee-structures": {
    title: "Fee structures", endpoint: "/fee-structures/", writeRoles: [AC], deleteRoles: [AC],
    columns: [{ key: "title", label: "Fee" }, { key: "program_label", label: "Programme" }, { key: "semester_number", label: "Sem" }, { key: "amount", label: "Amount (₹)" }, { key: "due_date", label: "Due date" }, { key: "late_fine_per_day", label: "Fine / day (₹)" }],
    fields: [text("title", "Title", true), pick("program", "Programme", "/programs/", true), pick("academic_year", "Academic year", "/academic-years/", true), num("semester_number", "Semester", true), num("amount", "Amount (₹)", true), date("due_date", "Due date", true), num("late_fine_per_day", "Late fine per day (₹)", false, { defaultValue: 0 })],
    rowActions: [{ label: "Generate invoices", roles: [AC], endpoint: (r) => `/fee-structures/${r.id}/generate_invoices/`, confirm: "Create an invoice for every active student of this programme and semester who does not have one yet?" }],
  },
  invoices: {
    title: "Fee invoices", endpoint: "/invoices/", writeRoles: [AC], canEdit: false, addLabel: "Create invoice",
    columns: [{ key: "invoice_no", label: "Invoice" }, { key: "student_name", label: "Student" }, { key: "title", label: "Fee" }, { key: "amount", label: "Amount" }, { key: "fine", label: "Fine" }, { key: "paid_amount", label: "Paid" }, { key: "balance", label: "Balance" }, { key: "due_date", label: "Due" }, { key: "status", label: "Status", badge: true }],
    fields: [pick("student", "Student", "/students/", true), text("title", "Title", true), num("amount", "Amount (₹)", true), num("discount", "Discount (₹)", false, { defaultValue: 0 }), date("due_date", "Due date", true)],
    filters: [choice("status", "Status", [["PENDING", "Pending"], ["PARTIAL", "Partially paid"], ["PAID", "Paid"], ["WAIVED", "Waived"]])],
    rowActions: [
      { label: "Record payment", roles: [AC], show: (r) => r.status === "PENDING" || r.status === "PARTIAL", endpoint: (r) => `/invoices/${r.id}/pay/`, promptTitle: "Record payment", prompt: [num("amount", "Amount (₹)", true), choice("mode", "Mode", [["CASH", "Cash"], ["UPI", "UPI"], ["CARD", "Card"], ["NETBANKING", "Net banking"], ["CHEQUE", "Cheque / DD"]], true, "CASH"), text("reference", "Reference / transaction id")] },
      { label: "Pay online", roles: [S], show: (r) => r.status === "PENDING" || r.status === "PARTIAL", endpoint: (r) => `/invoices/${r.id}/pay_online/`, body: (r) => ({ amount: r.balance }), confirm: "Pay the full outstanding balance now? (Demo gateway: no real money moves.)" },
      { label: "Waive", roles: [AC], danger: true, show: (r) => r.status === "PENDING" || r.status === "PARTIAL", endpoint: (r) => `/invoices/${r.id}/waive/`, confirm: "Waive this invoice, including any fine?" },
    ],
  },
  payments: {
    title: "Payments & receipts", endpoint: "/payments/", writeRoles: [],
    columns: [{ key: "receipt_no", label: "Receipt" }, { key: "invoice_label", label: "Invoice" }, { key: "amount", label: "Amount (₹)" }, { key: "mode", label: "Mode" }, { key: "paid_on", label: "Paid on" }],
    fields: [],
    rowActions: [{ label: "Download receipt", endpoint: (r) => `/payments/${r.id}/receipt/`, download: (r) => `${r.receipt_no}.pdf` }],
  },
  notices: {
    title: "Notice board", endpoint: "/notices/", writeRoles: [H, F, EX, AC, L, W, P], deleteRoles: [A, H], multipart: true, addLabel: "Post notice",
    columns: [{ key: "title", label: "Title" }, { key: "audience", label: "For" }, { key: "department_label", label: "Department" }, { key: "is_pinned", label: "Pinned" }, { key: "created_at", label: "Posted" }, { key: "body", label: "Notice" }],
    fields: [text("title", "Title", true), area("body", "Notice", true), choice("audience", "Audience", [["ALL", "Everyone"], ["STUDENTS", "All students"], ["FACULTY", "All staff"], ["DEPARTMENT", "A department"], ["BATCH", "A batch"], ["SECTION", "A section"]], true, "ALL"), pick("department", "Department", "/departments/"), pick("batch", "Batch", "/batches/"), pick("section", "Section", "/sections/"), file("attachment", "Attachment"), date("expires_on", "Expires on"), check("is_pinned", "Pin to the top")],
  },
  materials: {
    title: "Course materials", endpoint: "/materials/", writeRoles: [F, H], multipart: true, deleteRoles: [F, H, A], addLabel: "Add material",
    columns: [{ key: "title", label: "Title" }, { key: "offering_label", label: "Course" }, { key: "link", label: "Link", render: (r) => (r.link ? r.link : r.file ? "File uploaded" : "—") }, { key: "created_at", label: "Added" }],
    fields: [pick("offering", "Course", "/offerings/", true), text("title", "Title", true), area("description", "Description"), { name: "link", label: "Link", type: "text" }, file("file", "File")],
    filters: [pick("offering", "Course", "/offerings/")],
  },
  assignments: {
    title: "Assignments", endpoint: "/assignments/", writeRoles: [F, H], multipart: true, deleteRoles: [F, H, A], addLabel: "New assignment",
    columns: [{ key: "title", label: "Title" }, { key: "offering_label", label: "Course" }, { key: "due_at", label: "Due" }, { key: "max_marks", label: "Marks" }],
    fields: [pick("offering", "Course", "/offerings/", true), text("title", "Title", true), area("description", "Instructions"), { name: "due_at", label: "Due", type: "datetime", required: true }, num("max_marks", "Maximum marks", true, { defaultValue: 10 }), file("attachment", "Attachment")],
    filters: [pick("offering", "Course", "/offerings/")],
  },
  submissions: {
    title: "Submissions", subtitle: "Students hand in work here. Faculty grade it.", endpoint: "/submissions/", writeRoles: [S], multipart: true, addLabel: "Submit work",
    columns: [{ key: "assignment_label", label: "Assignment" }, { key: "student_label", label: "Student" }, { key: "submitted_at", label: "Submitted" }, { key: "is_late", label: "Late" }, { key: "marks", label: "Marks" }, { key: "feedback", label: "Feedback" }],
    fields: [pick("assignment", "Assignment", "/assignments/", true), area("text", "Answer"), file("file", "File")],
    filters: [pick("assignment", "Assignment", "/assignments/")],
    rowActions: [{ label: "Grade", roles: [F, H], endpoint: (r) => `/submissions/${r.id}/grade/`, promptTitle: "Grade submission", prompt: [num("marks", "Marks", true), area("feedback", "Feedback")] }],
  },
  books: {
    title: "Library catalogue", endpoint: "/books/", writeRoles: [L], deleteRoles: [L],
    columns: [{ key: "title", label: "Title" }, { key: "author", label: "Author" }, { key: "category", label: "Category" }, { key: "copies_available", label: "Available" }, { key: "copies_total", label: "Copies" }, { key: "shelf_location", label: "Shelf" }],
    fields: [text("isbn", "ISBN", true), text("title", "Title", true), text("author", "Author", true), text("publisher", "Publisher"), text("category", "Category"), num("year", "Year"), num("copies_total", "Total copies", true, { defaultValue: 1 }), num("copies_available", "Copies available", true, { defaultValue: 1 }), text("shelf_location", "Shelf location")],
  },
  "book-issues": {
    title: "Book issues", subtitle: "Loan period: 14 days for students, 30 for staff. Fine is ₹2 per late day.", endpoint: "/book-issues/", writeRoles: [L], canEdit: false, addLabel: "Issue a book",
    columns: [{ key: "book_label", label: "Book" }, { key: "member_label", label: "Member" }, { key: "issued_on", label: "Issued" }, { key: "due_on", label: "Due" }, { key: "returned_on", label: "Returned" }, { key: "fine_amount", label: "Fine (₹)" }, { key: "status", label: "Status", badge: true }],
    fields: [pick("book", "Book", "/books/", true), people("member", "Member", "STUDENT,FACULTY,HOD", true)],
    filters: [choice("status", "Status", [["ISSUED", "Issued"], ["RETURNED", "Returned"]])],
    rowActions: [{ label: "Mark returned", roles: [L], show: (r) => r.status === "ISSUED", endpoint: (r) => `/book-issues/${r.id}/return_book/`, confirm: "Record this book as returned? Any late fine is calculated automatically." }],
  },
  hostels: {
    title: "Hostels", endpoint: "/hostels/", writeRoles: [A, W],
    columns: [{ key: "name", label: "Hostel" }, { key: "hostel_type", label: "For" }, { key: "warden_label", label: "Warden" }],
    fields: [text("name", "Name", true), choice("hostel_type", "For", [["BOYS", "Boys"], ["GIRLS", "Girls"]], true), people("warden", "Warden", "WARDEN")],
  },
  "hostel-rooms": {
    title: "Hostel rooms", endpoint: "/hostel-rooms/", writeRoles: [A, W], deleteRoles: [A, W],
    columns: [{ key: "label", label: "Room" }, { key: "floor", label: "Floor" }, { key: "capacity", label: "Beds" }],
    fields: [pick("hostel", "Hostel", "/hostels/", true), text("number", "Room number", true), num("floor", "Floor", false, { defaultValue: 0 }), num("capacity", "Beds", true, { defaultValue: 2 })],
    filters: [pick("hostel", "Hostel", "/hostels/")],
  },
  "hostel-allocations": {
    title: "Room allocations", endpoint: "/hostel-allocations/", writeRoles: [A, W], deleteRoles: [A, W], addLabel: "Allocate room",
    columns: [{ key: "student_label", label: "Student" }, { key: "room_label", label: "Room" }, { key: "from_date", label: "From" }, { key: "status", label: "Status", badge: true }],
    fields: [pick("student", "Student", "/students/", true), pick("room", "Room", "/hostel-rooms/", true), date("from_date", "From", true), date("to_date", "To"), choice("status", "Status", [["ACTIVE", "Active"], ["VACATED", "Vacated"]], true, "ACTIVE")],
  },
  "mess-menu": {
    title: "Mess menu", endpoint: "/mess-menu/", writeRoles: [A, W], deleteRoles: [A, W],
    columns: [{ key: "hostel_label", label: "Hostel" }, { key: "day", label: "Day", render: (r) => DAYS[r.day]?.[1] }, { key: "meal", label: "Meal" }, { key: "items", label: "Menu" }],
    fields: [pick("hostel", "Hostel", "/hostels/", true), choice("day", "Day", DAYS, true), choice("meal", "Meal", [["BREAKFAST", "Breakfast"], ["LUNCH", "Lunch"], ["SNACKS", "Snacks"], ["DINNER", "Dinner"]], true), text("items", "Items", true)],
    filters: [pick("hostel", "Hostel", "/hostels/"), choice("day", "Day", DAYS)],
  },
  "transport-routes": {
    title: "Transport routes", endpoint: "/transport-routes/", writeRoles: [A], deleteRoles: [A],
    columns: [{ key: "name", label: "Route" }, { key: "vehicle_no", label: "Vehicle" }, { key: "driver_name", label: "Driver" }, { key: "driver_phone", label: "Phone" }, { key: "capacity", label: "Seats" }, { key: "fare_per_semester", label: "Fare / sem (₹)" }],
    fields: [text("name", "Route name", true), text("vehicle_no", "Vehicle number"), text("driver_name", "Driver"), text("driver_phone", "Driver phone"), num("capacity", "Seats", true, { defaultValue: 40 }), num("fare_per_semester", "Fare per semester (₹)", false, { defaultValue: 0 })],
  },
  "route-stops": {
    title: "Route stops", endpoint: "/route-stops/", writeRoles: [A], deleteRoles: [A],
    columns: [{ key: "route_label", label: "Route" }, { key: "name", label: "Stop" }, { key: "pickup_time", label: "Pickup" }, { key: "order", label: "Order" }],
    fields: [pick("route", "Route", "/transport-routes/", true), text("name", "Stop name", true), { name: "pickup_time", label: "Pickup time", type: "time", required: true }, num("order", "Order", true, { defaultValue: 1 })],
    filters: [pick("route", "Route", "/transport-routes/")],
  },
  "transport-allocations": {
    title: "Transport passes", endpoint: "/transport-allocations/", writeRoles: [A], deleteRoles: [A], addLabel: "Issue pass",
    columns: [{ key: "student_label", label: "Student" }, { key: "route_label", label: "Route" }, { key: "stop_label", label: "Stop" }, { key: "is_active", label: "Active" }],
    fields: [pick("student", "Student", "/students/", true), pick("route", "Route", "/transport-routes/", true), pick("stop", "Stop", "/route-stops/"), check("is_active", "Active", true)],
  },
  companies: {
    title: "Recruiters", endpoint: "/companies/", writeRoles: [A, P], deleteRoles: [A, P],
    columns: [{ key: "name", label: "Company" }, { key: "industry", label: "Industry" }, { key: "hr_name", label: "HR contact" }, { key: "hr_email", label: "HR email" }],
    fields: [text("name", "Company", true), text("industry", "Industry"), { name: "website", label: "Website", type: "text" }, text("hr_name", "HR contact"), { name: "hr_email", label: "HR email", type: "email" }, area("description", "About")],
  },
  jobs: {
    title: "Openings", endpoint: "/jobs/", writeRoles: [A, P], deleteRoles: [A, P], addLabel: "Post opening",
    columns: [{ key: "title", label: "Role" }, { key: "company_label", label: "Company" }, { key: "job_type", label: "Type" }, { key: "ctc_lpa", label: "CTC (LPA)" }, { key: "min_cgpa", label: "Min CGPA" }, { key: "deadline", label: "Apply by" }, { key: "is_open", label: "Open" }],
    fields: [pick("company", "Company", "/companies/", true), text("title", "Role", true), choice("job_type", "Type", [["PLACEMENT", "Full-time placement"], ["INTERNSHIP", "Internship"]], true, "PLACEMENT"), area("description", "Description"), text("location", "Location"), num("ctc_lpa", "CTC (LPA)"), num("min_cgpa", "Minimum CGPA", false, { defaultValue: 0 }), date("deadline", "Apply by", true), check("is_open", "Accepting applications", true)],
    rowActions: [{ label: "Apply", roles: [S], show: (r) => r.is_open, endpoint: (r) => `/jobs/${r.id}/apply/`, multipart: true, promptTitle: "Apply for this opening", prompt: [file("resume", "Resume (PDF)")], confirm: "Eligibility (programme and CGPA) is checked automatically." }],
  },
  "job-applications": {
    title: "Applications", endpoint: "/job-applications/", writeRoles: [A, P],
    columns: [{ key: "student_label", label: "Student" }, { key: "job_label", label: "Opening" }, { key: "status", label: "Status", badge: true }, { key: "remarks", label: "Remarks" }],
    fields: [choice("status", "Status", [["APPLIED", "Applied"], ["SHORTLISTED", "Shortlisted"], ["INTERVIEW", "Interview"], ["SELECTED", "Selected"], ["REJECTED", "Rejected"]], true), text("remarks", "Remarks")],
    filters: [pick("job", "Opening", "/jobs/")],
  },
  leaves: {
    title: "Leave", subtitle: "Students apply to their HOD / faculty. Faculty apply to their HOD.", endpoint: "/leaves/", writeRoles: [S, F, H, AC, EX, L, W, P], multipart: true, canEdit: false, addLabel: "Apply for leave",
    columns: [{ key: "applicant_label", label: "Applicant" }, { key: "leave_type", label: "Type" }, { key: "from_date", label: "From" }, { key: "to_date", label: "To" }, { key: "reason", label: "Reason" }, { key: "status", label: "Status", badge: true }, { key: "remarks", label: "Remarks" }],
    fields: [choice("leave_type", "Leave type", [["CASUAL", "Casual"], ["MEDICAL", "Medical"], ["DUTY", "On duty / event"], ["OTHER", "Other"]], true, "CASUAL"), date("from_date", "From", true), date("to_date", "To", true), area("reason", "Reason", true), file("attachment", "Supporting document")],
    filters: [choice("status", "Status", [["PENDING", "Pending"], ["APPROVED", "Approved"], ["REJECTED", "Rejected"], ["CANCELLED", "Cancelled"]])],
    rowActions: [
      { label: "Approve", roles: [F, H, A], show: (r) => r.status === "PENDING", endpoint: (r) => `/leaves/${r.id}/decide/`, body: () => ({ status: "APPROVED" }), promptTitle: "Approve leave", prompt: [text("remarks", "Remarks")] },
      { label: "Reject", roles: [F, H, A], danger: true, show: (r) => r.status === "PENDING", endpoint: (r) => `/leaves/${r.id}/decide/`, body: () => ({ status: "REJECTED" }), promptTitle: "Reject leave", prompt: [text("remarks", "Reason", true)] },
      { label: "Cancel", show: (r) => r.status === "PENDING", endpoint: (r) => `/leaves/${r.id}/cancel/`, confirm: "Cancel this request?" },
    ],
  },
  feedback: {
    title: "Course feedback", subtitle: "Ratings are anonymous to faculty. 5 is best.", endpoint: "/feedback/", writeRoles: [S], canEdit: false, addLabel: "Rate a course", fixedValues: me,
    columns: [{ key: "offering_label", label: "Course" }, { key: "teaching_quality", label: "Teaching" }, { key: "course_content", label: "Content" }, { key: "engagement", label: "Engagement" }, { key: "punctuality", label: "Punctuality" }, { key: "comments", label: "Comments" }],
    fields: [pick("offering", "Course", "/offerings/mine/", true), num("teaching_quality", "Teaching quality (1-5)", true), num("course_content", "Course content (1-5)", true), num("engagement", "Engagement (1-5)", true), num("punctuality", "Punctuality (1-5)", true), area("comments", "Comments")],
  },
  certificates: {
    title: "Certificates", endpoint: "/certificates/", writeRoles: [S, EX], canEdit: false, addLabel: "Request certificate", fixedValues: me,
    columns: [{ key: "student_label", label: "Student" }, { key: "cert_type", label: "Certificate" }, { key: "purpose", label: "Purpose" }, { key: "status", label: "Status", badge: true }, { key: "certificate_no", label: "Number" }],
    fields: [pick("student", "Student", "/students/", true), choice("cert_type", "Certificate", [["BONAFIDE", "Bonafide certificate"], ["CHARACTER", "Character certificate"], ["NOC", "No-objection certificate"], ["MIGRATION", "Migration certificate"]], true), text("purpose", "Purpose")],
    rowActions: [
      { label: "Issue", roles: [A, EX], show: (r) => r.status === "REQUESTED", endpoint: (r) => `/certificates/${r.id}/issue/`, confirm: "Issue this certificate?" },
      { label: "Reject", roles: [A, EX], danger: true, show: (r) => r.status === "REQUESTED", endpoint: (r) => `/certificates/${r.id}/reject/`, prompt: [text("remarks", "Reason", true)] },
      { label: "Download", show: (r) => r.status === "ISSUED", endpoint: (r) => `/certificates/${r.id}/download/`, download: (r) => `${r.cert_type}_${r.certificate_no.replace(/\//g, "_")}.pdf` },
    ],
  },
  grievances: {
    title: "Help desk", subtitle: "Raise a problem. It is routed to the right office automatically.", endpoint: "/grievances/", writeRoles: [S, F, H, AC, EX, L, W, P], addLabel: "Raise an issue",
    columns: [{ key: "id", label: "#" }, { key: "subject", label: "Subject" }, { key: "category", label: "Category" }, { key: "priority", label: "Priority", badge: true }, { key: "status", label: "Status", badge: true }, { key: "assigned_to_label", label: "Assigned to" }],
    fields: [choice("category", "Category", [["ACADEMIC", "Academic"], ["FEES", "Fees"], ["HOSTEL", "Hostel"], ["LIBRARY", "Library"], ["TRANSPORT", "Transport"], ["IT", "IT / Network"], ["OTHER", "Other"]], true, "OTHER"), text("subject", "Subject", true), area("description", "Describe the issue", true), choice("priority", "Priority", [["LOW", "Low"], ["MEDIUM", "Medium"], ["HIGH", "High"]], true, "MEDIUM"), choice("status", "Status", [["OPEN", "Open"], ["IN_PROGRESS", "In progress"], ["RESOLVED", "Resolved"], ["CLOSED", "Closed"]], false, "OPEN")],
    filters: [choice("status", "Status", [["OPEN", "Open"], ["IN_PROGRESS", "In progress"], ["RESOLVED", "Resolved"], ["CLOSED", "Closed"]])],
    rowActions: [{ label: "Replies", endpoint: "", thread: true }],
  },
  "audit-logs": {
    title: "Audit trail", subtitle: "Every create, change and delete, with who did it.", endpoint: "/audit-logs/", writeRoles: [], search: true,
    columns: [{ key: "created_at", label: "When" }, { key: "user_label", label: "Who" }, { key: "action", label: "Action", badge: true }, { key: "model", label: "Record type" }, { key: "object_repr", label: "Record" }, { key: "ip_address", label: "IP" }],
    fields: [],
  },
};

// ---- navigation ----
export interface NavItem { label: string; path: string; roles?: Role[]; }
export interface NavGroup { title: string; items: NavItem[]; }
const ALL_STAFF: Role[] = [A, H, F, AC, EX, L, W, P];

export const NAV: NavGroup[] = [
  { title: "Overview", items: [{ label: "Dashboard", path: "/" }, { label: "Notice board", path: "/notices" }, { label: "Help desk", path: "/grievances" }] },
  { title: "Academics", items: [
    { label: "Timetable", path: "/timetable" },
    { label: "Attendance", path: "/attendance", roles: [A, H, F, S, EX] },
    { label: "Materials", path: "/materials", roles: [A, H, F, S] },
    { label: "Assignments", path: "/assignments", roles: [A, H, F, S] },
    { label: "Submissions", path: "/submissions", roles: [A, H, F, S] },
    { label: "Course feedback", path: "/feedback", roles: [A, H, F, S] },
    { label: "Results", path: "/results", roles: [A, H, F, S, EX] },
    { label: "Marks entry", path: "/marks-entry", roles: [F, H, EX] },
    { label: "Exams", path: "/exams", roles: [A, H, F, S, EX] },
    { label: "Exam schedule", path: "/exam-schedules", roles: [A, H, F, S, EX] },
    { label: "Revaluation", path: "/revaluations", roles: [A, H, S, EX] },
  ]},
  { title: "People", items: [
    { label: "Students", path: "/students", roles: [A, H, F, AC, EX, L, W, P] },
    { label: "Faculty", path: "/faculty", roles: [A, H, F] },
    { label: "Admissions", path: "/admissions", roles: [A, H] },
    { label: "My documents", path: "/documents", roles: [S, A, H] },
    { label: "User accounts", path: "/users", roles: [A, H] },
  ]},
  { title: "Fees", items: [
    { label: "Invoices", path: "/invoices", roles: [A, H, AC, S] },
    { label: "Payments & receipts", path: "/payments", roles: [A, H, AC, S] },
    { label: "Fee structures", path: "/fee-structures", roles: [A, H, AC] },
  ]},
  { title: "Campus", items: [
    { label: "Library", path: "/book-issues", roles: [A, L, S, F, H] },
    { label: "Catalogue", path: "/books" },
    { label: "Hostels", path: "/hostels", roles: [A, W] },
    { label: "Hostel rooms", path: "/hostel-rooms", roles: [A, W] },
    { label: "Room allocations", path: "/hostel-allocations", roles: [A, W, S] },
    { label: "Mess menu", path: "/mess-menu" },
    { label: "Transport routes", path: "/transport-routes" },
    { label: "Route stops", path: "/route-stops" },
    { label: "Transport passes", path: "/transport-allocations", roles: [A, S] },
  ]},
  { title: "Careers", items: [
    { label: "Openings", path: "/jobs", roles: [A, P, S] },
    { label: "Applications", path: "/job-applications", roles: [A, P, S] },
    { label: "Recruiters", path: "/companies", roles: [A, P] },
  ]},
  { title: "Services", items: [
    { label: "Leave", path: "/leaves" },
    { label: "Certificates", path: "/certificates", roles: [A, EX, S] },
  ]},
  { title: "Administration", items: [
    { label: "Departments", path: "/departments", roles: [A, H, F] },
    { label: "Programmes", path: "/programs", roles: [A, H, F] },
    { label: "Academic years", path: "/academic-years", roles: [A, H] },
    { label: "Batches", path: "/batches", roles: [A, H] },
    { label: "Semesters", path: "/semesters", roles: [A, H] },
    { label: "Sections", path: "/sections", roles: [A, H] },
    { label: "Subjects", path: "/subjects", roles: [A, H, F] },
    { label: "Course offerings", path: "/offerings", roles: [A, H, F] },
    { label: "Enrollments", path: "/enrollments", roles: [A, H] },
    { label: "Rooms", path: "/rooms", roles: [A, H] },
    { label: "Timetable entries", path: "/timetable-entries", roles: [A, H] },
    { label: "Grading scale", path: "/grade-scales", roles: [A, EX] },
    { label: "Audit trail", path: "/audit-logs", roles: [A] },
  ]},
];
export const visibleNav = (role: Role) => NAV.map((g) => ({ ...g, items: g.items.filter((i) => !i.roles || i.roles.includes(role)) })).filter((g) => g.items.length);
export { ALL_STAFF };
