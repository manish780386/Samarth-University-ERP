export type Role = "ADMIN" | "HOD" | "FACULTY" | "STUDENT" | "ACCOUNTS" | "EXAM_CELL" | "LIBRARIAN" | "WARDEN" | "PLACEMENT";

export interface Me {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  phone: string;
  full_name: string;
  email: string;
  role: Role;
  department: number | null;
  department_label: string | null;
  student?: { id: number; enrollment_no: string; program_label: string; batch: number; section: number | null; current_semester: number };
  faculty?: { id: number; employee_id: string; designation: string };
}

export const ROLE_NAMES: Record<Role, string> = {
  ADMIN: "Registrar / Admin",
  HOD: "Head of Department",
  FACULTY: "Faculty",
  STUDENT: "Student",
  ACCOUNTS: "Accounts",
  EXAM_CELL: "Exam cell",
  LIBRARIAN: "Librarian",
  WARDEN: "Hostel warden",
  PLACEMENT: "Placement officer",
};
