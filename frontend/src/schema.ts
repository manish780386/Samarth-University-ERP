import { ReactNode } from "react";
import { Role } from "./types";

export type FieldType = "text" | "number" | "date" | "time" | "datetime" | "textarea" | "checkbox" | "select" | "file" | "email" | "password";

export interface Field {
  name: string;
  label: string;
  type?: FieldType;
  choices?: [string, string][];
  options?: { endpoint: string; params?: Record<string, any> };
  required?: boolean;
  help?: string;
  createOnly?: boolean; // hidden when editing
  defaultValue?: any;
}

export interface Column {
  key: string;
  label: string;
  render?: (row: any) => ReactNode;
  badge?: boolean;
}

/** An action on a row (or on the toolbar when `endpoint` is a string). */
export interface ActionDef {
  label: string;
  roles?: Role[]; // who sees it (default: everyone who can see the page)
  show?: (row: any) => boolean;
  endpoint: string | ((row: any) => string);
  method?: "post" | "patch";
  body?: (row: any) => any; // fixed payload
  prompt?: Field[]; // ask for input first
  promptTitle?: string;
  confirm?: string;
  download?: (row: any) => string; // filename => response is a file
  danger?: boolean;
  thread?: boolean; // opens the comment thread modal instead
  multipart?: boolean;
}

export interface Resource {
  title: string;
  subtitle?: string;
  endpoint: string;
  columns: Column[];
  fields: Field[];
  writeRoles?: Role[]; // can create/edit
  deleteRoles?: Role[];
  canEdit?: boolean;
  search?: boolean;
  filters?: Field[]; // rendered as selects above the table, sent as query params
  rowActions?: ActionDef[];
  toolbar?: ActionDef[];
  params?: Record<string, any>;
  addLabel?: string;
  empty?: string;
  fixedValues?: (user: any) => Record<string, any>; // merged into create payload (e.g. student = me)
  multipart?: boolean;
}
