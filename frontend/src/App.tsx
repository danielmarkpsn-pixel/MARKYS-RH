import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { Activity, AlertCircle, ArrowRight, Bell, Building2, CalendarDays, CheckCircle2, Clock3, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, ClipboardList, Download, Upload, FileText, LayoutDashboard, LogOut, Menu, Plus, Search, Settings, ShieldCheck, Users, X } from "lucide-react";

const API = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
type Company = { id: number; company: number; company_name: string; role: string };
type Department = { id: number; name: string; is_active: boolean; employee_count?: number };
type Unit = { id: number; name: string; code: string; is_active: boolean; employee_count?: number };
type Employee = { id: number; employee_number: string; full_name: string; cpf?: string; email: string; job_title: string; birth_date: string | null; hire_date: string; weekly_hours: string | number; work_start_time: string; daily_work_minutes: number; tolerance_minutes: number; work_schedule?:number|null; schedule_cycle_anchor?:string|null; is_active: boolean; department?: number | null; unit?: number | null; department_name?: string; unit_name?: string };
type LeaveRecord = { id: number; employee: number; employee_name: string; employee_number: string; kind: string; start_date: string; end_date: string; duration_days: number; status: string; notes: string; vacation_period?: number | null };
type VacationPeriod = { id:number; employee:number; employee_name:string; employee_number:string; acquisition_start:string; acquisition_end:string; entitlement_days:number; days_used:number; days_reserved:number; days_available:number; notes:string };
type TimeEntry = { id: number; employee: number; employee_name: string; employee_number: string; event_type: string; occurred_at: string; notes: string; has_photo?: boolean };
type AttendanceRow = { employee: number; employee_name: string; employee_number: string; worked_minutes: number; expected_minutes: number; delay_minutes: number; overtime_minutes: number; incomplete: boolean; status: string; events: TimeEntry[] };
type HrIndicators = { as_of: string; active_total: number; inactive_total: number; plan_limit: number; hires_12m: number; separations_12m: number; turnover_12m_percent: number | null; average_tenure_months: number | null; by_department: {name:string;total:number}[]; by_unit: {name:string;total:number}[] };
type AttendanceSummary = { date: string; closed: boolean; closed_at: string | null; closed_by: string | null; employees: AttendanceRow[] };
type TimeBankRow = { employee:number; employee_name:string; employee_number:string; complete_days:number; incomplete_days:number; worked_minutes:number; expected_minutes:number; delay_minutes:number; overtime_minutes:number; calculated_balance_minutes:number; adjustment_minutes:number; bank_balance_minutes:number };
type TimeBankReport = { month:string; employees:TimeBankRow[]; calculation_note:string };
type AttendanceDetailDay = {date:string;schedule_name:string;scheduled:boolean;scheduled_minutes:number;status:string;events:{id:number;event_type:string;occurred_at:string;local_time:string;notes:string}[];clock_in:string|null;break_start:string|null;break_end:string|null;clock_out:string|null;worked_minutes:number;expected_minutes:number;delay_minutes:number;overtime_minutes:number;adjustment_minutes:number;bank_balance_minutes:number;closed:boolean};
type EmployeeAdmission = {id:number;full_name:string;cpf:string;email:string;phone:string;employee_number:string;job_title:string;department:number|null;unit:number|null;birth_date:string|null;planned_hire_date:string|null;weekly_hours:string|number;required_documents:string[];notes:string;status:string;employee_id:number|null;completed_at:string|null;created_at:string};
type AdmissionHistory = {id:number;action:string;description:string;actor_name:string;created_at:string;metadata:Record<string,unknown>};
type EmployeeTrainingRequirement = {id:number;course_name:string;department:number|null;department_name:string;job_title:string;workload_hours:string|number;validity_months:number|null;due_soon_days:number;is_active:boolean;notes:string};
type TrainingComplianceRow = {employee_id:number;employee_name:string;employee_number:string;department:string;job_title:string;requirement_id:number;course_name:string;completed_on:string|null;due_date:string|null;status:"compliant"|"expiring"|"expired"|"pending";status_label:string;training_id:number|null};
type TrainingCompliance = {as_of:string;summary:{employees:number;requirements:number;items:number;compliant:number;expiring:number;expired:number;pending:number};results:TrainingComplianceRow[]};
type EmployeeTraining = {id:number;employee:number;employee_name:string;employee_number:string;course_name:string;provider:string;training_type:string;start_date:string;end_date:string|null;workload_hours:string|number;status:string;notes:string;created_by_name:string;created_at:string;updated_at:string;certificate_documents:{id:number;title:string;original_filename:string;file_size:number;download_url:string}[]};
type EmployeeSeparation = {id:number;employee:number;employee_name:string;employee_number:string;reason:string;request_date:string;planned_last_working_day:string|null;termination_date:string|null;status:string;notes:string;checklist:{key:string;label:string;done:boolean}[];homologation_checklist:{key:string;label:string;done:boolean}[];approved_by:number|null;approved_by_name:string;approved_at:string|null;approval_notes:string;responsible_name:string;completed_at:string|null;created_at:string};
type SeparationHistory = {id:number;action:string;description:string;actor_name:string;created_at:string;metadata:Record<string,unknown>};
type SeparationSignature = {signer_name:string;signer_role:string;signed_at:string;report_hash:string;integrity_valid:boolean};
type EmployeeDocument = {id:number;employee:number|null;admission:number|null;separation:number|null;employee_name:string;employee_number:string;category:string;title:string;description:string;issued_at:string|null;expires_at:string|null;original_filename:string;file_size:number;download_url:string;created_at:string};
type HRNotification = {id:number;category:string;title:string;message:string;employee_name:string|null;target_date:string|null;is_read:boolean;created_at:string};
type AuditEvent = {id:number;action:string;entity_type:string;entity_id:string;description:string;employee_name:string|null;actor_name:string;created_at:string;ip_address:string|null;metadata:Record<string,unknown>};
type AttendanceReview = {reviewed:boolean;already_reviewed?:boolean;month:string;reviewed_at?:string;reviewed_by?:string;notes?:string};
type AttendanceDetail = {month:string;employee:{id:number;name:string;employee_number:string};totals:{complete_days:number;incomplete_days:number;worked_minutes:number;expected_minutes:number;delay_minutes:number;overtime_minutes:number;adjustment_minutes:number;calculated_balance_minutes:number;bank_balance_minutes:number};days:AttendanceDetailDay[];calculation_note:string};
type ScheduleHistory = { id:number; schedule:number|null; schedule_name:string|null; effective_from:string; effective_to:string|null; cycle_anchor:string|null; assigned_by_name:string|null; created_at:string };
type WorkSchedule = { id:number; name:string; schedule_type:"fixed"|"custom"|"12x36"; start_time:string; end_time:string; break_minutes:number; daily_work_minutes:number; tolerance_minutes:number; weekdays:number[]; cycle_work_days:number; cycle_rest_days:number; is_active:boolean };
type UserSession = { access: string; refresh: string };
const leaveKinds = [{value:"vacation",label:"Férias"},{value:"medical_leave",label:"Afastamento médico"},{value:"personal_leave",label:"Afastamento pessoal"},{value:"parental_leave",label:"Licença parental"},{value:"other",label:"Outro"}];
const timeEventTypes = [{value:"clock_in",label:"Entrada"},{value:"break_start",label:"Início do intervalo"},{value:"break_end",label:"Fim do intervalo"},{value:"clock_out",label:"Saída"}];
const leaveStatuses = [{value:"requested",label:"Solicitado"},{value:"approved",label:"Aprovado"},{value:"in_progress",label:"Em andamento"},{value:"completed",label:"Concluído"},{value:"cancelled",label:"Cancelado"}];
const localDateKey = () => { const d=new Date(); return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`; };
const formatMinutes = (value:number) => `${Math.floor(value/60)}h ${String(value%60).padStart(2,"0")}min`;
const formatDateTime = (value: string) => value ? new Date(value).toLocaleString("pt-BR", { dateStyle:"short", timeStyle:"short" }) : "—";
const csvSafeCell = (value: unknown) => { const text = String(value ?? ""); return typeof value === "string" && /^[=+\-@\t\r]/.test(text) ? "'" + text : text; };
const formatDate = (value: string) => value ? new Date(`${value}T12:00:00`).toLocaleDateString("pt-BR") : "—";

let refreshRequest: Promise<string | null> | null = null;

function getSavedSession(): UserSession | null {
  try {
    const value = localStorage.getItem("markys-rh-session");
    return value ? JSON.parse(value) as UserSession : null;
  } catch {
    localStorage.removeItem("markys-rh-session");
    return null;
  }
}

function apiErrorMessage(value: unknown): string {
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value.map(apiErrorMessage).filter(Boolean).join(" ");
  if (value && typeof value === "object") {
    return Object.entries(value as Record<string, unknown>)
      .map(([key, item]) => {
        const message = apiErrorMessage(item);
        return message ? (key === "detail" ? message : `${key}: ${message}`) : "";
      })
      .filter(Boolean).join(" ");
  }
  return "";
}

async function refreshAccessToken(): Promise<string | null> {
  const session = getSavedSession();
  if (!session?.refresh) return null;
  if (!refreshRequest) {
    refreshRequest = (async () => {
      try {
        const response = await fetch(`${API}/api/auth/token/refresh/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh: session.refresh })
        });
        if (!response.ok) return null;
        const data = await response.json() as { access?: string; refresh?: string };
        if (!data.access) return null;
        const updated = { access: data.access, refresh: data.refresh || session.refresh };
        localStorage.setItem("markys-rh-session", JSON.stringify(updated));
        return updated.access;
      } catch {
        return null;
      } finally {
        refreshRequest = null;
      }
    })();
  }
  return refreshRequest;
}

async function uploadWithSession(path: string, formData: FormData, session: UserSession): Promise<Response> {
  const send = (access: string) => fetch(`${API}/api/${path}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${access}` },
    body: formData
  });
  let response = await send(getSavedSession()?.access || session.access);
  if (response.status === 401) {
    const refreshed = await refreshAccessToken();
    if (!refreshed) {
      localStorage.removeItem("markys-rh-session");
      window.dispatchEvent(new Event("markys-rh-session-expired"));
      return response;
    }
    response = await send(refreshed);
  }
  return response;
}

async function request<T>(path: string, token?: string, options: RequestInit = {}): Promise<T> {
  const send = (access?: string) => fetch(`${API}/api/${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(access ? { Authorization: `Bearer ${access}` } : {}), ...options.headers }
  });
  const saved = token ? getSavedSession() : null;
  let activeToken = saved?.access || token;
  let response = await send(activeToken);
  if (response.status === 401 && token && path !== "auth/token/refresh/") {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      activeToken = refreshed;
      response = await send(activeToken);
    } else {
      localStorage.removeItem("markys-rh-session");
      window.dispatchEvent(new Event("markys-rh-session-expired"));
    }
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = response.status === 429 ? "Muitas tentativas em pouco tempo. Aguarde um instante e tente novamente." : apiErrorMessage(data) || "Não foi possível concluir a operação.";
    throw new Error(message);
  }
  return data as T;
}

export default function App() {
  const [token, setToken] = useState<UserSession | null>(() => getSavedSession());
  const [companies, setCompanies] = useState<Company[]>([]);
  const [companyId, setCompanyId] = useState<number | null>(null);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [units, setUnits] = useState<Unit[]>([]);
  const [workSchedules,setWorkSchedules] = useState<WorkSchedule[]>([]);
  const [showScheduleForm,setShowScheduleForm] = useState(false);
  const [showDepartmentForm, setShowDepartmentForm] = useState(false);
  const [showUnitForm, setShowUnitForm] = useState(false);
  const [editingDepartment, setEditingDepartment] = useState<Department | null>(null);
  const [editingUnit, setEditingUnit] = useState<Unit | null>(null);
  const [page, setPage] = useState("Início");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [search, setSearch] = useState("");
  const [showEmployeeForm, setShowEmployeeForm] = useState(false);
  const [editingEmployee, setEditingEmployee] = useState<Employee | null>(null);
  const [scheduleHistoryEmployee,setScheduleHistoryEmployee] = useState<Employee|null>(null);
  const [leaveHistoryEmployee,setLeaveHistoryEmployee] = useState<Employee|null>(null);
  const [employeeLeaveHistory,setEmployeeLeaveHistory] = useState<LeaveRecord[]>([]);
  const [loadingEmployeeLeaveHistory,setLoadingEmployeeLeaveHistory] = useState(false);
  const [scheduleHistory,setScheduleHistory] = useState<ScheduleHistory[]>([]);
  const [loadingScheduleHistory,setLoadingScheduleHistory] = useState(false);
  const [leaveRecords, setLeaveRecords] = useState<LeaveRecord[]>([]);
  const [vacationPeriods,setVacationPeriods] = useState<VacationPeriod[]>([]);
  const [showVacationPeriodForm,setShowVacationPeriodForm] = useState(false);
  const [timeEntries, setTimeEntries] = useState<TimeEntry[]>([]);
  const [showTimeEntryForm, setShowTimeEntryForm] = useState(false);
  const [timeEntrySearch, setTimeEntrySearch] = useState("");
  const [attendanceDate, setAttendanceDate] = useState(localDateKey);
  const [dailyEmployeeFilter,setDailyEmployeeFilter] = useState("");
  const [terminalEmployeeNumber,setTerminalEmployeeNumber] = useState("");
  const [terminalEmployee,setTerminalEmployee] = useState<{employee_name:string;employee_number:string}|null>(null);
  const [terminalAllowedEvents,setTerminalAllowedEvents] = useState<Array<{value:string;label:string}>>([]);
  const [terminalEvent,setTerminalEvent] = useState("clock_in");
  const [terminalPhoto,setTerminalPhoto] = useState<File|null>(null);
  const [terminalPhotoPreview,setTerminalPhotoPreview] = useState("");
  const [terminalCameraActive,setTerminalCameraActive] = useState(false);
  const [terminalCameraError,setTerminalCameraError] = useState("");
  const terminalVideoRef = useRef<HTMLVideoElement|null>(null);
  const terminalCameraStreamRef = useRef<MediaStream|null>(null);
  const [terminalBusy,setTerminalBusy] = useState(false);
  const [terminalMessage,setTerminalMessage] = useState("");
  const [terminalKioskMode,setTerminalKioskMode] = useState(() => window.location.pathname === "/terminal-ponto" || localStorage.getItem("markys-rh-kiosk")==="true");
  const [attendanceSummary, setAttendanceSummary] = useState<AttendanceSummary | null>(null);
  const [monthlyMonth,setMonthlyMonth] = useState(localDateKey().slice(0,7));
  const [monthlyReport,setMonthlyReport] = useState<TimeBankReport | null>(null);
  const [monthlyDetailEmployee,setMonthlyDetailEmployee] = useState<Employee|null>(null);
  const [monthlyDetail,setMonthlyDetail] = useState<AttendanceDetail|null>(null);
  const [monthlyReview,setMonthlyReview] = useState<AttendanceReview|null>(null);
  const [savingMonthlyReview,setSavingMonthlyReview] = useState(false);
  const [loadingMonthlyDetail,setLoadingMonthlyDetail] = useState(false);
  const [attendanceEmployeeFilter,setAttendanceEmployeeFilter] = useState("");
  const [attendanceDepartmentFilter,setAttendanceDepartmentFilter] = useState("");
  const [showAdjustmentForm,setShowAdjustmentForm] = useState(false);
  const [showLeaveForm, setShowLeaveForm] = useState(false);
  const [editingLeave, setEditingLeave] = useState<LeaveRecord | null>(null);
  const [leaveSearch, setLeaveSearch] = useState("");
  const [vacationCalendarMonth,setVacationCalendarMonth] = useState(localDateKey().slice(0,7));
  const [vacationCalendarDate,setVacationCalendarDate] = useState(localDateKey());
  const [reportEmployeeFilter,setReportEmployeeFilter] = useState("");
  const [reportDepartmentFilter,setReportDepartmentFilter] = useState("");
  const [reportStartDate,setReportStartDate] = useState("");
  const [reportEndDate,setReportEndDate] = useState("");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [auditEvents,setAuditEvents] = useState<AuditEvent[]>([]);
  const [auditCount,setAuditCount] = useState(0);
  const [auditSearch,setAuditSearch] = useState("");
  const [auditStart,setAuditStart] = useState("");
  const [auditEnd,setAuditEnd] = useState("");
  const [loadingAudit,setLoadingAudit] = useState(false);
  const [hrNotifications,setHrNotifications] = useState<HRNotification[]>([]);
  const [notificationUnread,setNotificationUnread] = useState(0);
  const [loadingNotifications,setLoadingNotifications] = useState(false);
  const [employeeDocuments,setEmployeeDocuments] = useState<EmployeeDocument[]>([]);
  const [loadingDocuments,setLoadingDocuments] = useState(false);
  const [showDocumentForm,setShowDocumentForm] = useState(false);
  const [documentEmployeeFilter,setDocumentEmployeeFilter] = useState("");
  const [admissions,setAdmissions] = useState<EmployeeAdmission[]>([]);
  const [loadingAdmissions,setLoadingAdmissions] = useState(false);
  const [showAdmissionForm,setShowAdmissionForm] = useState(false);
  const [editingAdmission,setEditingAdmission] = useState<EmployeeAdmission|null>(null);
  const [showAdmissionDocs,setShowAdmissionDocs] = useState(false);
  const [activeAdmissionDocs,setActiveAdmissionDocs] = useState<EmployeeAdmission|null>(null);
  const [admissionDocuments,setAdmissionDocuments] = useState<EmployeeDocument[]>([]);
  const [loadingAdmissionDocs,setLoadingAdmissionDocs] = useState(false);
  const [admissionHistory,setAdmissionHistory] = useState<AdmissionHistory[]>([]);
  const [trainings,setTrainings] = useState<EmployeeTraining[]>([]);
  const [loadingTrainings,setLoadingTrainings] = useState(false);
  const [showTrainingForm,setShowTrainingForm] = useState(false);
  const [trainingRequirements,setTrainingRequirements] = useState<EmployeeTrainingRequirement[]>([]);
  const [trainingCompliance,setTrainingCompliance] = useState<TrainingCompliance|null>(null);
  const [showTrainingRequirementForm,setShowTrainingRequirementForm] = useState(false);
  const [loadingTrainingMatrix,setLoadingTrainingMatrix] = useState(false);
  const [separations,setSeparations] = useState<EmployeeSeparation[]>([]);
  const [loadingSeparations,setLoadingSeparations] = useState(false);
  const [showSeparationForm,setShowSeparationForm] = useState(false);
  const [activeSeparation,setActiveSeparation] = useState<EmployeeSeparation|null>(null);
  const [separationHistory,setSeparationHistory] = useState<SeparationHistory[]>([]);
  const [separationSignature,setSeparationSignature] = useState<SeparationSignature|null>(null);
  const [separationDocuments,setSeparationDocuments] = useState<EmployeeDocument[]>([]);
  const [loadingSeparationDocuments,setLoadingSeparationDocuments] = useState(false);

  const activeCompany = companies.find(c => c.company === companyId);
  const [indicators, setIndicators] = useState<HrIndicators | null>(null);
  useEffect(() => {
    setIndicators(null);
    if (!token || !companyId || page !== "Início" || !["owner","admin","hr"].includes(activeCompany?.role || "")) return;
    let cancelled = false;
    request<HrIndicators>(`companies/${companyId}/indicators/`, token.access).then(data => { if (!cancelled) setIndicators(data); }).catch(() => {});
    return () => { cancelled = true; };
  }, [companyId, page, employees.length, activeCompany?.role]);
  const visibleEmployees = useMemo(() => employees.filter(e => [e.full_name, e.employee_number, e.job_title].join(" ").toLowerCase().includes(search.toLowerCase())), [employees, search]);
  const visibleLeaves = useMemo(() => leaveRecords.filter(r => [r.employee_name, r.employee_number, r.kind, r.status].join(" ").toLowerCase().includes(leaveSearch.toLowerCase())), [leaveRecords, leaveSearch]);
  const vacationReportRows = useMemo(() => {
    const today=localDateKey();
    const todayUtc=Date.parse(today+"T00:00:00Z");
    return vacationPeriods.map(period => {
      const endUtc=Date.parse(period.acquisition_end+"T00:00:00Z");
      const daysUntilEnd=Math.ceil((endUtc-todayUtc)/86400000);
      const status=daysUntilEnd<0
        ? (period.days_available>0 ? "Período encerrado com saldo" : "Período encerrado")
        : daysUntilEnd<=90 ? "Encerra em até 90 dias" : "Em andamento";
      return {...period,daysUntilEnd,status};
    }).sort((a,b)=>a.daysUntilEnd-b.daysUntilEnd);
  },[vacationPeriods]);
  const upcomingLeaveRecords = useMemo(() => {
    const today=localDateKey();
    return leaveRecords.filter(record =>
      record.status!=="cancelled" &&
      (record.status==="requested" || record.status==="approved") &&
      record.end_date>=today
    ).sort((a,b)=>a.start_date.localeCompare(b.start_date));
  },[leaveRecords]);
  const filteredVacationReportRows = useMemo(() => vacationReportRows.filter(period => {
    const employee=employees.find(e=>e.id===period.employee);
    if(reportEmployeeFilter && String(period.employee)!==reportEmployeeFilter) return false;
    if(reportDepartmentFilter && String(employee?.department ?? "")!==reportDepartmentFilter) return false;
    if(reportStartDate && period.acquisition_end<reportStartDate) return false;
    if(reportEndDate && period.acquisition_start>reportEndDate) return false;
    return true;
  }),[vacationReportRows,employees,reportEmployeeFilter,reportDepartmentFilter,reportStartDate,reportEndDate]);
  const filteredUpcomingLeaveRecords = useMemo(() => upcomingLeaveRecords.filter(record => {
    const employee=employees.find(e=>e.id===record.employee);
    if(reportEmployeeFilter && String(record.employee)!==reportEmployeeFilter) return false;
    if(reportDepartmentFilter && String(employee?.department ?? "")!==reportDepartmentFilter) return false;
    if(reportStartDate && record.end_date<reportStartDate) return false;
    if(reportEndDate && record.start_date>reportEndDate) return false;
    return true;
  }),[upcomingLeaveRecords,employees,reportEmployeeFilter,reportDepartmentFilter,reportStartDate,reportEndDate]);
  const vacationReportTotals = useMemo(() => ({
    periods:filteredVacationReportRows.length,
    available:filteredVacationReportRows.reduce((sum,p)=>sum+p.days_available,0),
    reserved:filteredVacationReportRows.reduce((sum,p)=>sum+p.days_reserved,0),
    closedWithBalance:filteredVacationReportRows.filter(p=>p.status==="Período encerrado com saldo").length,
    closingSoon:filteredVacationReportRows.filter(p=>p.daysUntilEnd>=0 && p.daysUntilEnd<=90).length,
    scheduled:filteredUpcomingLeaveRecords.length
  }),[filteredVacationReportRows,filteredUpcomingLeaveRecords]);
  const vacationCalendarCells = useMemo(() => {
    const [year,month] = vacationCalendarMonth.split("-").map(Number);
    const firstDay = new Date(year,month-1,1);
    const offset = (firstDay.getDay()+6)%7;
    return Array.from({length:42},(_,index) => {
      const date = new Date(year,month-1,index-offset+1);
      const key = `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,"0")}-${String(date.getDate()).padStart(2,"0")}`;
      return {key,day:date.getDate(),inMonth:date.getMonth()===month-1,records:leaveRecords.filter(r=>r.status!=="cancelled" && r.start_date<=key && r.end_date>=key)};
    });
  },[vacationCalendarMonth,leaveRecords]);
  const selectedDayLeaves = useMemo(() => leaveRecords.filter(r=>r.status!=="cancelled" && r.start_date<=vacationCalendarDate && r.end_date>=vacationCalendarDate),[leaveRecords,vacationCalendarDate]);
  const vacationMonthLabel = useMemo(() => {
    const [year,month]=vacationCalendarMonth.split("-").map(Number);
    return new Date(year,month-1,1).toLocaleDateString("pt-BR",{month:"long",year:"numeric"});
  },[vacationCalendarMonth]);
  function moveVacationCalendarMonth(offset:number) {
    const [year,month]=vacationCalendarMonth.split("-").map(Number);
    const next=new Date(year,month-1+offset,1);
    const key=`${next.getFullYear()}-${String(next.getMonth()+1).padStart(2,"0")}`;
    setVacationCalendarMonth(key);
    setVacationCalendarDate(`${key}-01`);
  }
  const visibleTimeEntries = useMemo(() => timeEntries.filter(r => [r.employee_name,r.employee_number,r.event_type,r.notes].join(" ").toLowerCase().includes(timeEntrySearch.toLowerCase())), [timeEntries,timeEntrySearch]);
  const filteredMonthlyRows = useMemo(() => (monthlyReport?.employees || []).filter(row => String(row.employee)===attendanceEmployeeFilter && attendanceEmployeeFilter!==""), [monthlyReport,attendanceEmployeeFilter]);
  const monthlyTotals = useMemo(() => filteredMonthlyRows.reduce((totals,row)=>({employees:totals.employees+1,complete:totals.complete+row.complete_days,incomplete:totals.incomplete+row.incomplete_days,worked:totals.worked+row.worked_minutes,expected:totals.expected+row.expected_minutes,delay:totals.delay+row.delay_minutes,overtime:totals.overtime+row.overtime_minutes,adjustments:totals.adjustments+row.adjustment_minutes,balance:totals.balance+row.bank_balance_minutes}),{employees:0,complete:0,incomplete:0,worked:0,expected:0,delay:0,overtime:0,adjustments:0,balance:0}),[filteredMonthlyRows]);
  const selectedDailyAttendance = useMemo(() => (attendanceSummary?.employees || []).find(row=>String(row.employee)===dailyEmployeeFilter) || null,[attendanceSummary,dailyEmployeeFilter]);

  async function loadWorkspace(access: string) {
    const memberships = await request<Company[]>("me/companies/", access);
    setCompanies(memberships);
    if (memberships.length) {
      const id = memberships[0].company;
      setCompanyId(id);
      const [rows, departmentRows, unitRows, leaveRows, timeRows, monthlyRows, dailyRows, scheduleRows, vacationRows] = await Promise.all([
        request<Employee[]>(`companies/${id}/employees/`, access),
        request<Department[]>(`companies/${id}/departments/`, access),
        request<Unit[]>(`companies/${id}/units/`, access),
        request<LeaveRecord[]>(`companies/${id}/leaves/`, access),
        request<TimeEntry[]>(`companies/${id}/time-entries/`, access),
        request<TimeBankReport>(`companies/${id}/attendance/monthly-summary/?month=${monthlyMonth}`, access),
        request<AttendanceSummary>(`companies/${id}/attendance/daily-summary/?date=${attendanceDate}`, access),
        request<WorkSchedule[]>(`companies/${id}/work-schedules/`, access),
        request<VacationPeriod[]>(`companies/${id}/vacation-periods/`, access)
      ]);
      setEmployees(rows); setDepartments(departmentRows); setUnits(unitRows); setLeaveRecords(leaveRows); setTimeEntries(timeRows); setMonthlyReport(monthlyRows); setAttendanceSummary(dailyRows); setWorkSchedules(scheduleRows); setVacationPeriods(vacationRows);
    }
  }

  useEffect(() => {
    const handleExpiredSession = () => {
      setToken(null); setCompanies([]); setEmployees([]); setDepartments([]); setUnits([]);
      setLeaveRecords([]); setTimeEntries([]); setAttendanceSummary(null); setMonthlyReport(null);
      setCompanyId(null); setPage("Início"); localStorage.removeItem("markys-rh-kiosk"); setTerminalKioskMode(window.location.pathname === "/terminal-ponto"); setError("Sua sessão expirou. Entre novamente.");
    };
    window.addEventListener("markys-rh-session-expired", handleExpiredSession);
    return () => window.removeEventListener("markys-rh-session-expired", handleExpiredSession);
  }, []);

  useEffect(() => {
    if (!token) return;
    loadWorkspace(token.access).catch(() => {
      localStorage.removeItem("markys-rh-session");
      setToken(null);
      setError("Sua sessão expirou. Entre novamente.");
    });
  }, [token?.access]);

  useEffect(() => {
    if (token && companyId) loadHRNotifications();
  }, [token?.access,companyId]);

  async function identifyTerminalEmployee() {
    if (!token || !companyId || !terminalEmployeeNumber.trim()) return;
    setTerminalBusy(true); setTerminalMessage("");
    try {
      const data=await request<{employee_name:string;employee_number:string;allowed_events:Array<{value:string;label:string}>}>(`companies/${companyId}/time-clock/?employee_number=${encodeURIComponent(terminalEmployeeNumber.trim())}`,token.access);
      setTerminalEmployee({employee_name:data.employee_name,employee_number:data.employee_number});
      setTerminalAllowedEvents(data.allowed_events || []);
      setTerminalEvent(data.allowed_events?.[0]?.value || "clock_in");
      setTerminalPhoto(null); setTerminalPhotoPreview("");
    } catch(err) {
      setTerminalEmployee(null); setTerminalAllowedEvents([]);
      setError(err instanceof Error ? err.message : "Não foi possível localizar a matrícula.");
    } finally { setTerminalBusy(false); }
  }

  function stopTerminalCamera() {
    terminalCameraStreamRef.current?.getTracks().forEach(track=>track.stop());
    terminalCameraStreamRef.current=null;
    setTerminalCameraActive(false);
  }

  async function startTerminalCamera() {
    setTerminalCameraError("");
    if (!navigator.mediaDevices?.getUserMedia) {
      setTerminalCameraError("Este navegador não permite acesso à câmera. Abra o MARKYS RH em uma conexão segura (HTTPS) e use um navegador atualizado.");
      return;
    }
    try {
      stopTerminalCamera();
      const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:"user",width:{ideal:1280},height:{ideal:960}},audio:false});
      terminalCameraStreamRef.current=stream;
      setTerminalCameraActive(true);
      requestAnimationFrame(()=>{if(terminalVideoRef.current){terminalVideoRef.current.srcObject=stream;terminalVideoRef.current.play().catch(()=>{});}});
    } catch {
      setTerminalCameraError("Não foi possível abrir a câmera. Verifique a permissão de câmera do navegador e se há uma câmera conectada.");
      setTerminalCameraActive(false);
    }
  }

  function captureTerminalPhoto() {
    const video=terminalVideoRef.current;
    if(!video || !video.videoWidth || !video.videoHeight) {
      setTerminalCameraError("A câmera ainda está iniciando. Aguarde um instante e tente novamente.");
      return;
    }
    const canvas=document.createElement("canvas");
    canvas.width=video.videoWidth;
    canvas.height=video.videoHeight;
    const context=canvas.getContext("2d");
    if(!context){setTerminalCameraError("Não foi possível capturar a imagem. Tente novamente.");return;}
    context.translate(canvas.width,0);
    context.scale(-1,1);
    context.drawImage(video,0,0,canvas.width,canvas.height);
    canvas.toBlob(blob=>{
      if(!blob){setTerminalCameraError("Não foi possível gerar a fotografia. Tente novamente.");return;}
      const file=new File([blob],`ponto-${Date.now()}.jpg`,{type:"image/jpeg",lastModified:Date.now()});
      setTerminalPhoto(file);
      setTerminalPhotoPreview(URL.createObjectURL(file));
      setTerminalCameraError("");
      stopTerminalCamera();
    },"image/jpeg",0.88);
  }

  async function submitTerminalPunch() {
    if (!token || !companyId || !terminalEmployee || !terminalPhoto) return;
    setTerminalBusy(true); setTerminalMessage(""); setError("");
    try {
      const formData=new FormData();
      formData.append("employee_number",terminalEmployee.employee_number);
      formData.append("event_type",terminalEvent);
      formData.append("photo",terminalPhoto);
      const response=await uploadWithSession(`companies/${companyId}/time-clock/`,formData,token);
      const data=await response.json().catch(()=>({}));
      if (!response.ok) throw new Error(apiErrorMessage(data) || "Não foi possível registrar a marcação.");
      setTerminalMessage(`${data.message || "Marcação registrada."} ${data.employee_name || terminalEmployee.employee_name} — ${data.event_label || terminalEvent} às ${formatDateTime(data.occurred_at)}.`);
      setTerminalEmployee(null); setTerminalEmployeeNumber(""); setTerminalAllowedEvents([]);
      setTerminalPhoto(null); setTerminalPhotoPreview(""); stopTerminalCamera();
      refreshAttendanceSummary(attendanceDate).catch(()=>{});
      loadWorkspace(token.access).catch(()=>{});
    } catch(err) {
      setError(err instanceof Error ? err.message : "Não foi possível registrar a marcação.");
    } finally { setTerminalBusy(false); }
  }

  useEffect(() => {
    return () => { if (terminalPhotoPreview) URL.revokeObjectURL(terminalPhotoPreview); };
  }, [terminalPhotoPreview]);

  useEffect(() => () => { terminalCameraStreamRef.current?.getTracks().forEach(track=>track.stop()); }, []);

  async function openTimeEntryPhoto(entryId:number) {
    if (!token || !companyId) return;
    const previewWindow=window.open("about:blank","_blank");
    if (!previewWindow) { setError("Permita a abertura de nova aba para visualizar a fotografia."); return; }
    previewWindow.opener=null;
    try {
      let access=getSavedSession()?.access || token.access;
      let response=await fetch(`${API}/api/companies/${companyId}/time-entries/${entryId}/photo/`,{headers:{Authorization:`Bearer ${access}`}});
      if(response.status===401) {
        const refreshed=await refreshAccessToken();
        if(refreshed) response=await fetch(`${API}/api/companies/${companyId}/time-entries/${entryId}/photo/`,{headers:{Authorization:`Bearer ${refreshed}`}});
      }
      if(!response.ok) throw new Error("Não foi possível consultar a fotografia desta marcação.");
      const objectUrl=URL.createObjectURL(await response.blob());
      previewWindow.location.href=objectUrl;
      window.setTimeout(()=>URL.revokeObjectURL(objectUrl),60000);
    } catch(err) {
      previewWindow.close();
      setError(err instanceof Error ? err.message : "Não foi possível abrir a fotografia.");
    }
  }

  async function loadAuditEvents() {
    if (!token || !companyId) return;
    setLoadingAudit(true); setError("");
    try {
      const params=new URLSearchParams();
      if(auditSearch.trim()) params.set("search",auditSearch.trim());
      if(auditStart) params.set("start",auditStart);
      if(auditEnd) params.set("end",auditEnd);
      const data=await request<{count:number;limit:number;results:AuditEvent[]}>(`companies/${companyId}/audit/events/?${params.toString()}`,token.access);
      setAuditEvents(data.results); setAuditCount(data.count);
    } catch(err) { setError(err instanceof Error ? err.message : "Não foi possível carregar a auditoria."); }
    finally { setLoadingAudit(false); }
  }

  async function loadHRNotifications() {
    if (!token || !companyId) return;
    setLoadingNotifications(true); setError("");
    try {
      const data=await request<{count:number;unread_count:number;limit:number;results:HRNotification[]}>(`companies/${companyId}/notifications/`,token.access);
      setHrNotifications(data.results); setNotificationUnread(data.unread_count);
    } catch(err) { setError(err instanceof Error ? err.message : "Não foi possível carregar as notificações."); }
    finally { setLoadingNotifications(false); }
  }

  async function deleteHRNotification(id:number) {
    if (!token || !companyId) return;
    try {
      await request(`companies/${companyId}/notifications/?id=${id}`,token.access,{method:"DELETE"});
      await loadHRNotifications();
      setNotice("Notificação excluída.");
    } catch(err) { setError(err instanceof Error ? err.message : "Não foi possível excluir a notificação."); }
  }

  async function markHRNotificationRead(id?:number) {
    if (!token || !companyId) return;
    try {
      await request(`companies/${companyId}/notifications/`,token.access,{method:"POST",body:JSON.stringify(id ? {id} : {mark_all:true})});
      await loadHRNotifications();
    } catch(err) { setError(err instanceof Error ? err.message : "Não foi possível atualizar a notificação."); }
  }



  async function loadTrainings() {
    if(!token || !companyId) return;
    setLoadingTrainings(true); setError("");
    try { setTrainings(await request<EmployeeTraining[]>(`companies/${companyId}/trainings/`,token.access)); }
    catch(err) { setError(err instanceof Error ? err.message : "Não foi possível carregar os treinamentos."); }
    finally { setLoadingTrainings(false); }
  }

  async function loadTrainingMatrix() {
    if(!token || !companyId) return;
    setLoadingTrainingMatrix(true);setError("");
    try {
      const [requirements,matrix]=await Promise.all([
        request<EmployeeTrainingRequirement[]>(`companies/${companyId}/training-requirements/`,token.access),
        request<TrainingCompliance>(`companies/${companyId}/training-compliance/`,token.access)
      ]);
      setTrainingRequirements(requirements);setTrainingCompliance(matrix);
    } catch(err) {setError(err instanceof Error?err.message:"Não foi possível carregar a matriz de treinamentos.");}
    finally {setLoadingTrainingMatrix(false);}
  }

  async function saveTrainingRequirement(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();if(!token || !companyId)return;
    const form=new FormData(event.currentTarget);
    const payload={course_name:form.get("course_name"),department:form.get("department")?Number(form.get("department")):null,job_title:form.get("job_title"),workload_hours:form.get("workload_hours"),validity_months:form.get("validity_months")?Number(form.get("validity_months")):null,due_soon_days:Number(form.get("due_soon_days")||30),is_active:true,notes:form.get("notes")};
    setLoading(true);setError("");
    try {
      await request(`companies/${companyId}/training-requirements/`,token.access,{method:"POST",body:JSON.stringify(payload)});
      await loadTrainingMatrix();setShowTrainingRequirementForm(false);setNotice("Exigência adicionada à matriz de treinamentos.");
    } catch(err) {setError(err instanceof Error?err.message:"Não foi possível salvar a exigência.");}
    finally {setLoading(false);}
  }

  async function saveTraining(event:FormEvent<HTMLFormElement>) {
    event.preventDefault(); if(!token || !companyId) return;
    const form=new FormData(event.currentTarget);
    const payload={employee:Number(form.get("employee")),course_name:form.get("course_name"),provider:form.get("provider"),training_type:form.get("training_type"),start_date:form.get("start_date"),end_date:form.get("end_date")||null,workload_hours:form.get("workload_hours"),status:form.get("status"),notes:form.get("notes")};
    setLoading(true);setError("");
    try {
      await request(`companies/${companyId}/trainings/`,token.access,{method:"POST",body:JSON.stringify(payload)});
      await loadTrainings();setShowTrainingForm(false);setNotice("Treinamento cadastrado com sucesso.");
    } catch(err) { setError(err instanceof Error?err.message:"Não foi possível cadastrar o treinamento."); }
    finally { setLoading(false); }
  }

  async function updateTrainingStatus(item:EmployeeTraining,status:string) {
    if(!token || !companyId) return;
    setLoading(true);setError("");
    try {
      await request(`companies/${companyId}/trainings/${item.id}/`,token.access,{method:"PATCH",body:JSON.stringify({status})});
      await loadTrainings();setNotice("Situação do treinamento atualizada.");
    } catch(err) { setError(err instanceof Error?err.message:"Não foi possível atualizar o treinamento."); }
    finally { setLoading(false); }
  }

  async function uploadTrainingCertificate(event:FormEvent<HTMLFormElement>,item:EmployeeTraining) {
    event.preventDefault(); if(!token || !companyId) return;
    const form=event.currentTarget;const data=new FormData(form);setLoading(true);setError("");
    try {
      const response=await uploadWithSession(`companies/${companyId}/trainings/${item.id}/documents/`,data,token);
      const result=await response.json().catch(()=>({}));
      if(!response.ok) throw new Error(apiErrorMessage(result)||"Não foi possível anexar o certificado.");
      await loadTrainings();form.reset();setNotice("Certificado anexado ao treinamento.");
    } catch(err) {setError(err instanceof Error?err.message:"Falha ao anexar certificado.");}
    finally {setLoading(false);}
  }

  async function loadAdmissions() {
    if(!token || !companyId) return;
    setLoadingAdmissions(true); setError("");
    try { setAdmissions(await request<EmployeeAdmission[]>(`companies/${companyId}/admissions/`,token.access)); }
    catch(err) { setError(err instanceof Error ? err.message : "Não foi possível carregar as admissões."); }
    finally { setLoadingAdmissions(false); }
  }

  async function loadAdmissionDocuments(admission:EmployeeAdmission) {
    if(!token || !companyId) return;
    setActiveAdmissionDocs(admission); setShowAdmissionDocs(true); setLoadingAdmissionDocs(true); setError("");
    try { const [docs,history]=await Promise.all([request<EmployeeDocument[]>(`companies/${companyId}/admissions/${admission.id}/documents/`,token.access),request<AdmissionHistory[]>(`companies/${companyId}/admissions/${admission.id}/history/`,token.access)]); setAdmissionDocuments(docs); setAdmissionHistory(history); }
    catch(err) { setError(err instanceof Error?err.message:"Não foi possível carregar os documentos da admissão."); }
    finally { setLoadingAdmissionDocs(false); }
  }

  async function uploadAdmissionDocument(event:FormEvent<HTMLFormElement>) {
    event.preventDefault(); if(!token || !companyId || !activeAdmissionDocs) return;
    const formElement=event.currentTarget; const form=new FormData(formElement); setLoading(true); setError("");
    try {
      const response=await uploadWithSession(`companies/${companyId}/admissions/${activeAdmissionDocs.id}/documents/`,form,token);
      const data=await response.json().catch(()=>({}));
      if(!response.ok) throw new Error(apiErrorMessage(data) || "Não foi possível anexar o documento.");
      setNotice("Documento anexado ao processo de admissão.");
      await loadAdmissionDocuments(activeAdmissionDocs); await loadAdmissions();
      formElement.reset();
    } catch(err) { setError(err instanceof Error?err.message:"Falha ao anexar documento."); }
    finally { setLoading(false); }
  }


  async function loadSeparations() {
    if(!token || !companyId) return; setLoadingSeparations(true); setError("");
    try { setSeparations(await request<EmployeeSeparation[]>(`companies/${companyId}/separations/`,token.access)); }
    catch(err) { setError(err instanceof Error?err.message:"Não foi possível carregar desligamentos."); }
    finally { setLoadingSeparations(false); }
  }
  async function saveSeparation(event:FormEvent<HTMLFormElement>) {
    event.preventDefault(); if(!token || !companyId) return;
    const form=new FormData(event.currentTarget);
    const checklist=[{key:"equipment",label:"Devolução de equipamentos e materiais",done:false},{key:"access",label:"Revogação de acessos e credenciais",done:false},{key:"badge",label:"Devolução de crachá e chaves",done:false},{key:"benefits",label:"Conferência de benefícios",done:false},{key:"documents",label:"Documentação de desligamento",done:false},{key:"financial",label:"Conferência financeira e folha",done:false}];
    const payload={employee:Number(form.get("employee")),reason:form.get("reason"),request_date:form.get("request_date"),planned_last_working_day:form.get("planned_last_working_day")||null,notes:form.get("notes"),checklist};
    setLoading(true);setError("");
    try { await request(`companies/${companyId}/separations/`,token.access,{method:"POST",body:JSON.stringify(payload)});setShowSeparationForm(false);setNotice("Processo de desligamento iniciado.");await loadSeparations(); }
    catch(err) { setError(err instanceof Error?err.message:"Não foi possível abrir o desligamento."); }
    finally { setLoading(false); }
  }
  async function updateSeparation(item:EmployeeSeparation,patch:Partial<EmployeeSeparation>) {
    if(!token || !companyId) return;
    setLoading(true);setError("");
    try { await request(`companies/${companyId}/separations/${item.id}/`,token.access,{method:"PATCH",body:JSON.stringify(patch)});await loadSeparations();if(activeSeparation?.id===item.id)setActiveSeparation({...item,...patch});setNotice("Processo atualizado."); }
    catch(err) { setError(err instanceof Error?err.message:"Não foi possível atualizar o processo."); }
    finally { setLoading(false); }
  }
  async function openSeparation(item:EmployeeSeparation) {
    if(!token || !companyId) return;setActiveSeparation(item);setSeparationHistory([]);setSeparationDocuments([]);setSeparationSignature(null);setLoadingSeparationDocuments(true);
    try {
      const [history,documents,report]=await Promise.all([
        request<SeparationHistory[]>('companies/'+companyId+'/separations/'+item.id+'/history/',token.access),
        request<EmployeeDocument[]>('companies/'+companyId+'/separations/'+item.id+'/documents/',token.access),
        item.approved_at?request<any>('companies/'+companyId+'/separations/'+item.id+'/report/',token.access):Promise.resolve(null)
      ]);
      setSeparationHistory(history);setSeparationDocuments(documents);setSeparationSignature(report?.signature||null);
    } catch(err) { setError(err instanceof Error?err.message:"Não foi possível carregar os dados do desligamento."); }
    finally { setLoadingSeparationDocuments(false); }
  }
  async function uploadSeparationDocument(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();if(!token || !companyId || !activeSeparation) return;
    const formElement=event.currentTarget;const form=new FormData(formElement);setLoading(true);setError("");
    try {
      const response=await fetch(API+'/api/companies/'+companyId+'/separations/'+activeSeparation.id+'/documents/',{method:"POST",headers:{Authorization:'Bearer '+token.access},body:form});
      const data=await response.json().catch(()=>({}));
      if(!response.ok) throw new Error(JSON.stringify(data));
      setSeparationDocuments(await request<EmployeeDocument[]>('companies/'+companyId+'/separations/'+activeSeparation.id+'/documents/',token.access));
      setSeparationHistory(await request<SeparationHistory[]>('companies/'+companyId+'/separations/'+activeSeparation.id+'/history/',token.access));
      formElement.reset();setNotice("Documento rescisório anexado ao processo.");
    } catch(err) { setError(err instanceof Error?err.message:"Não foi possível anexar o documento."); }
    finally { setLoading(false); }
  }
  async function downloadSeparationDocument(doc:EmployeeDocument) {
    if(!token || !companyId) return;
    try {
      const response=await fetch(API+'/api/companies/'+companyId+'/documents/'+doc.id+'/download/',{headers:{Authorization:'Bearer '+token.access}});
      if(!response.ok) throw new Error("Não foi possível baixar o documento.");
      const blob=await response.blob();const url=URL.createObjectURL(blob);const link=document.createElement("a");
      link.href=url;link.download=doc.original_filename;link.click();URL.revokeObjectURL(url);
    } catch(err) { setError(err instanceof Error?err.message:"Falha ao baixar o arquivo."); }
  }

  async function downloadImportTemplate() {
    if(!token || !companyId) return;
    try {
      const fetchTemplate=(access:string)=>fetch(API+'/api/companies/'+companyId+'/employees/import/template/',{headers:{Authorization:'Bearer '+access}});
      let response=await fetchTemplate(getSavedSession()?.access || token.access);
      if(response.status===401){const refreshed=await refreshAccessToken();if(refreshed) response=await fetchTemplate(refreshed);}
      if(!response.ok) throw new Error("Não foi possível baixar o modelo.");
      const blob=await response.blob();const url=URL.createObjectURL(blob);const link=document.createElement("a");
      link.href=url;link.download="modelo-importacao-colaboradores.csv";document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);
    } catch(err) { setError(err instanceof Error?err.message:"Falha ao baixar o modelo."); }
  }

  async function importEmployeesCsv(file: File) {
    if(!token || !companyId) return;
    setError("");
    const send=async (confirm:boolean) => {
      const body=new FormData(); body.append("file",file); body.append("create_missing","true"); if(confirm) body.append("confirm","true");
      const post=(access:string)=>fetch(API+'/api/companies/'+companyId+'/employees/import/',{method:"POST",headers:{Authorization:'Bearer '+access},body});
      let response=await post(getSavedSession()?.access || token.access);
      if(response.status===401){const refreshed=await refreshAccessToken();if(refreshed) response=await post(refreshed);}
      const data=await response.json().catch(()=>({}));
      return {ok:response.ok,status:response.status,data};
    };
    try {
      const preview=await send(false);
      if(!preview.ok) throw new Error(apiErrorMessage(preview.data) || "Não foi possível ler a planilha.");
      const report=preview.data;
      if(report.invalid>0 || report.limit_error) {
        const lines=(report.errors||[]).slice(0,5).map((item:{line:number;errors:Record<string,string>})=>"Linha "+item.line+": "+Object.values(item.errors).join(" ")).join(" | ");
        throw new Error("Importação cancelada. "+(report.limit_error||"")+" "+(report.invalid>0?report.invalid+" linha(s) com erro. "+lines+(report.invalid>5?" ...":""):""));
      }
      const newDepartments:string[]=report.to_create?.departments||[]; const newUnits:string[]=report.to_create?.units||[];
      const creation=(newDepartments.length?"\nSerão criados os departamentos: "+newDepartments.join(", ")+".":"")+(newUnits.length?"\nSerão criadas as unidades: "+newUnits.join(", ")+".":"");
      if(!window.confirm("Importar "+report.valid+" colaborador(es) da planilha?"+creation)) return;
      const done=await send(true);
      if(!done.ok) throw new Error(apiErrorMessage(done.data) || "Não foi possível concluir a importação.");
      const rows=await request<Employee[]>(`companies/${companyId}/employees/`,token.access);
      setEmployees(rows); setNotice(done.data.created+" colaborador(es) importado(s) com sucesso.");
      if(newDepartments.length) setDepartments(await request<Department[]>(`companies/${companyId}/departments/`,token.access));
      if(newUnits.length) setUnits(await request<Unit[]>(`companies/${companyId}/units/`,token.access));
    } catch(err) { setError(err instanceof Error?err.message:"Falha ao importar a planilha."); }
  }

  async function exportEmployeesCsv() {
    if(!token || !companyId) return;
    setError("");
    try {
      const query=search.trim()?"?search="+encodeURIComponent(search.trim()):"";
      const fetchCsv=(access:string)=>fetch(API+'/api/companies/'+companyId+'/employees/export/'+query,{headers:{Authorization:'Bearer '+access}});
      let response=await fetchCsv(getSavedSession()?.access || token.access);
      if(response.status===401){const refreshed=await refreshAccessToken();if(refreshed) response=await fetchCsv(refreshed);}
      if(!response.ok) throw new Error(response.status===403?"Seu perfil não pode exportar colaboradores.":"Não foi possível exportar os colaboradores.");
      const blob=await response.blob();const url=URL.createObjectURL(blob);const link=document.createElement("a");
      link.href=url;link.download="colaboradores.csv";document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);
      setNotice("Exportação de colaboradores concluída.");
    } catch(err) { setError(err instanceof Error?err.message:"Falha ao exportar os colaboradores."); }
  }

  async function approveSeparation(item:EmployeeSeparation) {
    if(!token || !companyId || !window.confirm(`Aprovar a homologação de ${item.employee_name}? A aprovação ficará registrada no histórico.`)) return;
    setLoading(true);setError("");
    try {
      await request(`companies/${companyId}/separations/${item.id}/approve/`,token.access,{method:"POST",body:JSON.stringify({notes:item.approval_notes||""})});
      await loadSeparations();
      const [history,documents]=await Promise.all([request<SeparationHistory[]>(`companies/${companyId}/separations/${item.id}/history/`,token.access),request<EmployeeDocument[]>(`companies/${companyId}/separations/${item.id}/documents/`,token.access)]);
      setSeparationHistory(history);setSeparationDocuments(documents);
      const rows=await request<EmployeeSeparation[]>(`companies/${companyId}/separations/`,token.access);
      const updated=rows.find(x=>x.id===item.id);if(updated)setActiveSeparation(updated);
      setNotice("Homologação aprovada e registrada.");
    } catch(err) { setError(err instanceof Error?err.message:"Não foi possível aprovar a homologação."); }
    finally { setLoading(false); }
  }

  async function approveSeparationHomologation(item:EmployeeSeparation) {
    if(!token || !companyId || !window.confirm(`Aprovar a homologação do desligamento de ${item.employee_name}? Confirme que documentos, financeiro e benefícios foram revisados.`)) return;
    setLoading(true);setError("");
    try {
      await request(`companies/${companyId}/separations/${item.id}/approve/`,token.access,{method:"POST",body:JSON.stringify({})});
      const rows=await request<EmployeeSeparation[]>(`companies/${companyId}/separations/`,token.access);
      const updated=rows.find(row=>row.id===item.id);
      if(updated)setActiveSeparation(updated);
      setSeparations(rows);setNotice("Homologação aprovada pelo RH. O processo está liberado para conclusão.");
      setSeparationHistory(await request<SeparationHistory[]>(`companies/${companyId}/separations/${item.id}/history/`,token.access));
    } catch(err) { setError(err instanceof Error?err.message:"Não foi possível aprovar a homologação."); }
    finally { setLoading(false); }
  }

  async function signSeparationReport(item:EmployeeSeparation) {
    if(!token || !companyId || !window.confirm("Assinar eletronicamente o relatório de desligamento de "+item.employee_name+"? Após a assinatura, os dados e documentos do processo ficarão bloqueados para alteração.")) return;
    setLoading(true);setError("");
    try {
      const result=await request<{signed:boolean;already_signed?:boolean;signature:SeparationSignature}>("companies/"+companyId+"/separations/"+item.id+"/sign/",token.access,{method:"POST",body:JSON.stringify({})});
      setSeparationSignature(result.signature);
      setSeparationHistory(await request<SeparationHistory[]>("companies/"+companyId+"/separations/"+item.id+"/history/",token.access));
      setNotice(result.already_signed?"Este relatório já estava assinado.":"Assinatura eletrônica registrada com sucesso.");
    } catch(err) { setError(err instanceof Error?err.message:"Não foi possível assinar o relatório."); }
    finally { setLoading(false); }
  }

  async function exportSeparationFinalReport(item:EmployeeSeparation) {
    if(!token || !companyId) return;
    setLoading(true);setError("");
    try {
      const report=await request<any>(`companies/${companyId}/separations/${item.id}/report/`,token.access);
      const escape=(value:unknown)=>String(value??"—").replace(/[&<>"']/g,char=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]||char));
      const checklist=(items:{label:string;done:boolean}[])=>`<ul>${(items||[]).map(entry=>`<li><strong>${entry.done?"☑":"☐"}</strong> ${escape(entry.label)} — ${entry.done?"Concluído":"Pendente"}</li>`).join("")}</ul>`;
      const docs=(report.documents||[]).map((doc:any)=>`<tr><td>${escape(doc.title)}</td><td>${escape(doc.filename)}</td><td>${escape(formatDate(doc.issued_at||""))}</td><td>${escape(doc.uploaded_by)}</td></tr>`).join("");
      const history=(report.history||[]).map((event:any)=>`<tr><td>${escape(formatDateTime(event.created_at))}</td><td>${escape(event.description)}</td><td>${escape(event.actor)}</td></tr>`).join("");
      const w=window.open("","_blank");
      if(!w) throw new Error("O navegador bloqueou a janela do relatório. Permita pop-ups para este sistema.");
      w.document.write(`<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Relatório de homologação — ${escape(report.employee.name)}</title><style>
      @page{size:A4;margin:16mm}body{font:12px Arial,sans-serif;color:#172033}h1{font-size:20px;margin:0}h2{font-size:14px;margin:22px 0 8px;border-bottom:1px solid #cbd5e1;padding-bottom:6px}.brand{color:#166534;font-size:11px;font-weight:bold;letter-spacing:1px;margin-bottom:8px}.muted{color:#64748b}.grid{display:grid;grid-template-columns:1fr 1fr;gap:9px 22px;margin-top:16px}.field{padding:7px 0;border-bottom:1px solid #e2e8f0}.field b{display:block;font-size:10px;color:#64748b;text-transform:uppercase;margin-bottom:4px}table{width:100%;border-collapse:collapse;font-size:10px}th,td{text-align:left;padding:7px;border-bottom:1px solid #e2e8f0;vertical-align:top}th{background:#f1f5f9}ul{padding-left:20px}li{margin:6px 0}.signatures{display:grid;grid-template-columns:1fr 1fr;gap:50px;margin-top:55px}.signature{border-top:1px solid #64748b;padding-top:7px;text-align:center}.foot{margin-top:28px;color:#64748b;font-size:9px}@media print{button{display:none}}</style></head><body>
      <div class="brand">MARKYS RH · GESTÃO DE PESSOAS</div><h1>Relatório Final de Homologação</h1><p class="muted">${escape(report.company_name)} · Processo #${escape(report.separation.id)}</p>
      <h2>Identificação do colaborador</h2><div class="grid">
      <div class="field"><b>Nome</b>${escape(report.employee.name)}</div><div class="field"><b>Matrícula</b>${escape(report.employee.number)}</div>
      <div class="field"><b>Cargo</b>${escape(report.employee.job_title)}</div><div class="field"><b>Departamento / Unidade</b>${escape([report.employee.department,report.employee.unit].filter(Boolean).join(" / ")||"—")}</div></div>
      <h2>Dados do desligamento</h2><div class="grid">
      <div class="field"><b>Motivo</b>${escape(report.separation.reason)}</div><div class="field"><b>Status</b>${escape(report.separation.status)}</div>
      <div class="field"><b>Data da solicitação</b>${escape(formatDate(report.separation.request_date))}</div><div class="field"><b>Último dia previsto</b>${escape(formatDate(report.separation.planned_last_working_day||""))}</div>
      <div class="field"><b>Data efetiva</b>${escape(formatDate(report.separation.termination_date||""))}</div><div class="field"><b>Responsável pelo processo</b>${escape(report.separation.responsible)}</div></div>
      <h2>Checklist de desligamento</h2>${checklist(report.checklist)}
      <h2>Conferência e homologação do RH</h2>${checklist(report.homologation_checklist)}
      <div class="grid"><div class="field"><b>Aprovado por</b>${escape(report.separation.approved_by)}</div><div class="field"><b>Data da aprovação</b>${escape(formatDateTime(report.separation.approved_at))}</div></div>
      <p><b>Observações da aprovação:</b> ${escape(report.separation.approval_notes)}</p>
      <h2>Assinatura eletrônica</h2>${report.signature?`<p><b>Assinado por:</b> ${escape(report.signature.signer_name)} · ${escape(report.signature.signer_role)}<br><b>Data e hora:</b> ${escape(formatDateTime(report.signature.signed_at))}<br><b>Integridade dos dados:</b> ${report.signature.integrity_valid?"Válida":"ATENÇÃO — dados diferentes dos assinados"}<br><b>Resumo SHA-256:</b> <small>${escape(report.signature.report_hash)}</small></p>`:"<p>Relatório ainda sem assinatura eletrônica.</p>"}
      <h2>Documentos rescisórios anexados</h2><table><thead><tr><th>Documento</th><th>Arquivo</th><th>Emissão</th><th>Anexado por</th></tr></thead><tbody>${docs||"<tr><td colspan='4'>Nenhum documento listado.</td></tr>"}</tbody></table>
      <h2>Histórico do processo</h2><table><thead><tr><th>Data e hora</th><th>Movimentação</th><th>Responsável</th></tr></thead><tbody>${history||"<tr><td colspan='3'>Sem movimentações.</td></tr>"}</tbody></table>
      <p><b>Observações gerais:</b> ${escape(report.separation.notes)}</p>
      <div class="signatures"><div class="signature">Responsável pelo RH</div><div class="signature">Conferência / ciência</div></div>
      <p class="foot">Emitido em ${escape(new Date().toLocaleString("pt-BR"))}. Este relatório registra as informações e conferências cadastradas no sistema; não substitui documentos oficiais nem valida cálculos rescisórios.</p>
      <script>window.onload=()=>setTimeout(()=>window.print(),250)</script></body></html>`);
      w.document.close();
      setNotice("Relatório preparado. Na janela de impressão, escolha Salvar como PDF.");
    } catch(err) { setError(err instanceof Error?err.message:"Não foi possível gerar o relatório final."); }
    finally { setLoading(false); }
  }

  async function completeSeparation(item:EmployeeSeparation) {
    if(!token || !companyId || !window.confirm(`Concluir o desligamento de ${item.employee_name}? O cadastro será inativado, sem apagar o histórico.`)) return;
    setLoading(true);setError("");
    try { await request(`companies/${companyId}/separations/${item.id}/complete/`,token.access,{method:"POST",body:JSON.stringify({})});setActiveSeparation(null);setNotice("Desligamento concluído. Histórico preservado.");await loadSeparations();const rows=await request<Employee[]>(`companies/${companyId}/employees/`,token.access);setEmployees(rows); }
    catch(err) { setError(err instanceof Error?err.message:"Não foi possível concluir o desligamento."); }
    finally { setLoading(false); }
  }

  async function saveAdmission(event:FormEvent<HTMLFormElement>) {
    event.preventDefault(); if(!token || !companyId) return;
    const form=new FormData(event.currentTarget);
    const required_documents=["identity","address","education","contract","occupational","benefit"].filter(key=>form.getAll("required_documents").includes(key));
    const payload={full_name:form.get("full_name"),cpf:form.get("cpf"),email:form.get("email"),phone:form.get("phone"),employee_number:form.get("employee_number"),job_title:form.get("job_title"),department:form.get("department")?Number(form.get("department")):null,unit:form.get("unit")?Number(form.get("unit")):null,birth_date:form.get("birth_date")||null,planned_hire_date:form.get("planned_hire_date")||null,weekly_hours:form.get("weekly_hours"),required_documents,notes:form.get("notes")};
    setLoading(true); setError("");
    try {
      const endpoint=editingAdmission?`companies/${companyId}/admissions/${editingAdmission.id}/`:`companies/${companyId}/admissions/`;
      await request(endpoint,token.access,{method:editingAdmission?"PATCH":"POST",body:JSON.stringify(payload)});
      setShowAdmissionForm(false); setEditingAdmission(null); setNotice("Admissão salva. O colaborador ainda não foi ativado."); await loadAdmissions();
    } catch(err) { setError(err instanceof Error?err.message:"Não foi possível salvar a admissão."); }
    finally { setLoading(false); }
  }

  async function finalizeAdmission(admission:EmployeeAdmission) {
    if(!token || !companyId || !window.confirm(`Concluir a admissão de ${admission.full_name}? O colaborador será criado como ativo.`)) return;
    setLoading(true); setError("");
    try {
      await request(`companies/${companyId}/admissions/${admission.id}/finalize/`,token.access,{method:"POST",body:JSON.stringify({})});
      const [rows]=await Promise.all([request<Employee[]>(`companies/${companyId}/employees/`,token.access)]);
      setEmployees(rows); setNotice("Admissão concluída e colaborador cadastrado."); await loadAdmissions();
    } catch(err) { setError(err instanceof Error?err.message:"Não foi possível concluir a admissão."); }
    finally { setLoading(false); }
  }

  async function loadEmployeeDocuments() {
    if(!token || !companyId) return;
    setLoadingDocuments(true); setError("");
    try { const data=await request<EmployeeDocument[]>(`companies/${companyId}/documents/${documentEmployeeFilter ? `?employee=${documentEmployeeFilter}` : ""}`,token.access); setEmployeeDocuments(data); }
    catch(err) { setError(err instanceof Error ? err.message : "Não foi possível carregar os documentos."); }
    finally { setLoadingDocuments(false); }
  }

  async function saveEmployeeDocument(event:FormEvent<HTMLFormElement>) {
    event.preventDefault(); if(!token || !companyId) return;
    const form=new FormData(event.currentTarget); setLoading(true); setError("");
    try {
      const response=await uploadWithSession(`companies/${companyId}/documents/`,form,token);
      const data=await response.json().catch(()=>({}));
      if(!response.ok) throw new Error(apiErrorMessage(data) || "Não foi possível enviar o documento.");
      setNotice("Documento enviado e vinculado ao colaborador."); setShowDocumentForm(false); await loadEmployeeDocuments();
    } catch(err) { setError(err instanceof Error ? err.message : "Falha ao enviar documento."); }
    finally { setLoading(false); }
  }

  async function deleteEmployeeDocument(document:EmployeeDocument) {
    if(!token || !companyId || !window.confirm(`Excluir o documento "${document.title}"?`)) return;
    try { await request(`companies/${companyId}/documents/${document.id}/`,token.access,{method:"DELETE"}); setNotice("Documento excluído."); await loadEmployeeDocuments(); }
    catch(err) { setError(err instanceof Error ? err.message : "Não foi possível excluir o documento."); }
  }

  async function authenticate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setLoading(true);
    const form = new FormData(event.currentTarget);
    try {
      const session = await request<UserSession>("auth/token/", undefined, { method: "POST", body: JSON.stringify({ username: form.get("email"), password: form.get("password") }) });
      localStorage.setItem("markys-rh-session", JSON.stringify(session));
      setToken(session);
      setNotice("Bem-vindo ao MARKYS RH.");
    } catch (err) { setError(err instanceof Error ? err.message : "Falha na autenticação."); }
    finally { setLoading(false); }
  }

  async function createEmployee(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!token || !companyId) return;
    const form = new FormData(event.currentTarget);
    const payload = {
      employee_number: form.get("employee_number"), full_name: form.get("full_name"), cpf: String(form.get("cpf") || "").trim(), email: form.get("email"),
      job_title: form.get("job_title"), department: form.get("department") || null, unit: form.get("unit") || null,
      hire_date: form.get("hire_date"), birth_date: form.get("birth_date") || null,
      weekly_hours: form.get("weekly_hours"), work_start_time:form.get("work_start_time") || "08:00", daily_work_minutes:Number(form.get("daily_work_minutes") || 480), tolerance_minutes:Number(form.get("tolerance_minutes") || 10), work_schedule:form.get("work_schedule") ? Number(form.get("work_schedule")) : null, schedule_cycle_anchor:form.get("schedule_cycle_anchor") || null, is_active: form.get("is_active") ? form.get("is_active") === "true" : true
    };
    setLoading(true); setError("");
    try {
      const editing = editingEmployee !== null;
      const endpoint = editing
        ? `companies/${companyId}/employees/${editingEmployee.id}/`
        : `companies/${companyId}/employees/`;
      await request(endpoint, token.access, { method: editing ? "PATCH" : "POST", body: JSON.stringify(payload) });
      const rows = await request<Employee[]>(`companies/${companyId}/employees/`, token.access);
      setEmployees(rows); setShowEmployeeForm(false); setEditingEmployee(null);
      setNotice(editing ? "Dados do colaborador atualizados com sucesso." : "Colaborador cadastrado com sucesso.");
    } catch (err) { setError(err instanceof Error ? err.message : "Não foi possível salvar o colaborador."); }
    finally { setLoading(false); }
  }

  async function openScheduleHistory(employee:Employee) {
    if(!token || !companyId) return;
    setScheduleHistoryEmployee(employee); setScheduleHistory([]); setLoadingScheduleHistory(true); setError("");
    try { setScheduleHistory(await request<ScheduleHistory[]>(`companies/${companyId}/employees/${employee.id}/schedule-history/`,token.access)); }
    catch(err) { setError(err instanceof Error?err.message:"Não foi possível carregar o histórico de escalas."); setScheduleHistoryEmployee(null); }
    finally { setLoadingScheduleHistory(false); }
  }

  async function openEmployeeLeaveHistory(employee:Employee) {
    if(!token || !companyId) return;
    setLeaveHistoryEmployee(employee); setEmployeeLeaveHistory([]); setLoadingEmployeeLeaveHistory(true); setError("");
    try { setEmployeeLeaveHistory(await request<LeaveRecord[]>(`companies/${companyId}/employees/${employee.id}/leave-history/`,token.access)); }
    catch(err) { setError(err instanceof Error?err.message:"Não foi possível carregar o histórico de férias e afastamentos."); setLeaveHistoryEmployee(null); }
    finally { setLoadingEmployeeLeaveHistory(false); }
  }

  function openEmployeeEditor(employee: Employee) {
    setEditingEmployee(employee);
    setError("");
    setShowEmployeeForm(true);
  }


  async function saveLeave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!token || !companyId) return;
    const form = new FormData(event.currentTarget);
    const payload = {
      employee: Number(form.get("employee")), kind: form.get("kind"),
      start_date: form.get("start_date"), end_date: form.get("end_date"),
      status: form.get("status"), notes: form.get("notes"),
      vacation_period: form.get("kind")==="vacation" && form.get("vacation_period") ? Number(form.get("vacation_period")) : null
    };
    setLoading(true); setError("");
    try {
      const editing = editingLeave !== null;
      const endpoint = editing ? `companies/${companyId}/leaves/${editingLeave.id}/` : `companies/${companyId}/leaves/`;
      await request(endpoint, token.access, { method: editing ? "PATCH" : "POST", body: JSON.stringify(payload) });
      setLeaveRecords(await request<LeaveRecord[]>(`companies/${companyId}/leaves/`, token.access));
      setShowLeaveForm(false); setEditingLeave(null);
      setNotice(editing ? "Registro atualizado com sucesso." : "Férias ou afastamento cadastrado com sucesso.");
    } catch (err) { setError(err instanceof Error ? err.message : "Não foi possível salvar o registro."); }
    finally { setLoading(false); }
  }
  async function saveVacationPeriod(event:FormEvent<HTMLFormElement>) {
    event.preventDefault(); if(!token || !companyId) return;
    const form=new FormData(event.currentTarget);
    const payload={employee:Number(form.get("employee")),acquisition_start:form.get("acquisition_start"),acquisition_end:form.get("acquisition_end"),entitlement_days:Number(form.get("entitlement_days")),notes:form.get("notes")};
    setLoading(true);setError("");
    try {
      await request("companies/"+companyId+"/vacation-periods/",token.access,{method:"POST",body:JSON.stringify(payload)});
      setVacationPeriods(await request<VacationPeriod[]>("companies/"+companyId+"/vacation-periods/",token.access));
      setShowVacationPeriodForm(false);setNotice("Período aquisitivo cadastrado com sucesso.");
    } catch(err) {setError(err instanceof Error?err.message:"Não foi possível cadastrar o período aquisitivo.");}
    finally {setLoading(false);}
  }

  function exportVacationReport() {
    const escapeCsv=(value:unknown) => {
      const text=csvSafeCell(value);
      return '"' + text.replace(/"/g,'""') + '"';
    };
    const rows=[
      ["Categoria","Colaborador","Matrícula","Departamento","Início","Término","Dias","Direito","Utilizados","Reservados","Disponíveis","Situação"],
      ...filteredVacationReportRows.map(period=>{
        const employee=employees.find(e=>e.id===period.employee);
        return ["Período aquisitivo",period.employee_name,period.employee_number,employee?.department_name || "",period.acquisition_start,period.acquisition_end,"",period.entitlement_days,period.days_used,period.days_reserved,period.days_available,period.status];
      }),
      ...filteredUpcomingLeaveRecords.map(record=>{
        const employee=employees.find(e=>e.id===record.employee);
        return ["Programação",record.employee_name,record.employee_number,employee?.department_name || "",record.start_date,record.end_date,record.duration_days,"","","","",leaveStatuses.find(x=>x.value===record.status)?.label || record.status];
      })
    ];
    const csv="\uFEFF"+rows.map(row=>row.map(escapeCsv).join(";")).join("\r\n");
    const blob=new Blob([csv],{type:"text/csv;charset=utf-8;"});
    const url=URL.createObjectURL(blob);
    const link=document.createElement("a");
    link.href=url;
    link.download="relatorio-ferias-afastamentos.csv";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function openLeaveEditor(record: LeaveRecord) {
    setEditingLeave(record); setError(""); setShowLeaveForm(true);
  }


  async function saveWorkSchedule(event:FormEvent<HTMLFormElement>) {
    event.preventDefault(); if(!token || !companyId) return;
    const form=new FormData(event.currentTarget);
    const scheduleType=String(form.get("schedule_type"));
    const payload={name:form.get("name"),schedule_type:scheduleType,start_time:form.get("start_time"),end_time:form.get("end_time"),break_minutes:Number(form.get("break_minutes")),daily_work_minutes:Number(form.get("daily_work_minutes")),tolerance_minutes:Number(form.get("tolerance_minutes")),weekdays:form.getAll("weekdays").map(Number),cycle_work_days:Number(form.get("cycle_work_days")||1),cycle_rest_days:Number(form.get("cycle_rest_days")||1),is_active:true};
    setLoading(true);setError("");
    try { await request(`companies/${companyId}/work-schedules/`,token.access,{method:"POST",body:JSON.stringify(payload)}); setWorkSchedules(await request<WorkSchedule[]>(`companies/${companyId}/work-schedules/`,token.access)); setShowScheduleForm(false); setNotice("Escala cadastrada com sucesso. Agora ela pode ser vinculada aos colaboradores."); }
    catch(err) { setError(err instanceof Error?err.message:"Não foi possível salvar a escala."); } finally {setLoading(false);}
  }

  async function refreshAttendanceSummary(date=attendanceDate) {
    if (!token || !companyId) return;
    setAttendanceSummary(await request<AttendanceSummary>(`companies/${companyId}/attendance/daily-summary/?date=${date}`,token.access));
  }

  async function refreshMonthlyReport(month=monthlyMonth) {
    if (!token || !companyId) return;
    setMonthlyReport(await request<TimeBankReport>(`companies/${companyId}/attendance/monthly-summary/?month=${month}`,token.access));
  }
  async function openAttendanceDetail(employee:Employee) {
    if (!token || !companyId) return;
    setMonthlyDetailEmployee(employee); setMonthlyDetail(null); setLoadingMonthlyDetail(true);
    try {
      const base="companies/"+companyId+"/employees/"+employee.id+"/attendance/";
      const [detail,review]=await Promise.all([
        request<AttendanceDetail>(base+"monthly-detail/?month="+monthlyMonth,token.access),
        request<AttendanceReview>(base+"monthly-review/?month="+monthlyMonth,token.access)
      ]);
      setMonthlyDetail(detail); setMonthlyReview(review);
    }
    catch(err) { setError(err instanceof Error ? err.message : "Não foi possível carregar o espelho de ponto."); setMonthlyDetailEmployee(null); }
    finally { setLoadingMonthlyDetail(false); }
  }

  async function confirmMonthlyAttendanceReview() {
    if (!token || !companyId || !monthlyDetailEmployee || !monthlyDetail || monthlyReview?.reviewed) return;
    setSavingMonthlyReview(true); setError("");
    try {
      const review=await request<AttendanceReview>(
        "companies/"+companyId+"/employees/"+monthlyDetailEmployee.id+"/attendance/monthly-review/?month="+monthlyDetail.month,
        token.access,{method:"POST",body:JSON.stringify({month:monthlyDetail.month})}
      );
      setMonthlyReview(review);
      setNotice(review.already_reviewed ? "Este espelho já havia sido conferido pelo RH." : "Conferência do espelho registrada com sucesso.");
    } catch(err) { setError(err instanceof Error ? err.message : "Não foi possível registrar a conferência."); }
    finally { setSavingMonthlyReview(false); }
  }

  function exportAttendanceDetailPdf() {
    if (!monthlyDetail || !monthlyDetailEmployee) return;
    const printWindow=window.open("", "_blank");
    if (!printWindow) {
      setError("O navegador bloqueou a janela de impressão. Permita pop-ups para exportar o PDF.");
      return;
    }
    const escapeHtml=(value:unknown)=>String(value ?? "").replace(/[&<>"']/g,char=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char] || char));
    const signedMinutes=(value:number)=>`${value>0?"+":value<0?"−":""}${formatMinutes(Math.abs(value))}`;
    const companyName=activeCompany?.company_name || "Empresa";
    const rows=monthlyDetail.days.map(day=>`<tr>
      <td>${formatDate(day.date)}</td><td>${escapeHtml(day.schedule_name)}</td>
      <td>${day.clock_in || "—"}</td><td>${day.break_start || "—"}</td><td>${day.break_end || "—"}</td><td>${day.clock_out || "—"}</td>
      <td>${day.worked_minutes?formatMinutes(day.worked_minutes):"—"}</td><td>${day.delay_minutes?formatMinutes(day.delay_minutes):"—"}</td>
      <td>${day.overtime_minutes?formatMinutes(day.overtime_minutes):"—"}</td><td>${day.adjustment_minutes?signedMinutes(day.adjustment_minutes):"—"}</td>
      <td>${day.bank_balance_minutes?signedMinutes(day.bank_balance_minutes):"—"}</td><td>${escapeHtml(day.closed?day.status+" · Fechado":day.status)}</td>
    </tr>`).join("");
    const totals=monthlyDetail.totals;
    const html=`<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Espelho de ponto - ${escapeHtml(monthlyDetail.employee.name)} - ${monthlyDetail.month}</title>
    <style>
      @page{size:A4 landscape;margin:12mm}*{box-sizing:border-box}body{font-family:Arial,sans-serif;color:#172b4d;font-size:9px;margin:0}
      header{border-bottom:2px solid #1d4e89;padding-bottom:10px;margin-bottom:12px}h1{font-size:18px;margin:0 0 4px;color:#153b67}
      h2{font-size:12px;margin:0 0 5px}.muted{color:#667085}.meta{display:flex;gap:24px;margin-top:10px}.meta div{min-width:150px}
      .summary{display:grid;grid-template-columns:repeat(6,1fr);gap:7px;margin:12px 0}
      .metric{border:1px solid #dce4ee;border-radius:5px;padding:7px}.metric small{display:block;color:#667085;font-size:7px;margin-bottom:4px}.metric strong{font-size:12px}
      table{width:100%;border-collapse:collapse;font-size:8px}th{background:#edf3f9;text-align:left;color:#344054;font-size:7px}
      th,td{border:1px solid #d8e0e9;padding:5px 4px;vertical-align:middle}tbody tr:nth-child(even){background:#f8fafc}
      .note{margin-top:10px;color:#667085;font-size:8px}.signature{display:flex;gap:70px;margin-top:34px}.signature div{border-top:1px solid #667085;width:230px;text-align:center;padding-top:5px}
      footer{margin-top:12px;border-top:1px solid #d8e0e9;padding-top:6px;color:#667085;font-size:7px}
    </style></head><body>
    <header><h1>${escapeHtml(companyName)}</h1><h2>ESPELHO INDIVIDUAL DE PONTO</h2><div class="muted">Competência: ${escapeHtml(monthlyDetail.month)}</div>
    <div class="meta"><div><b>Colaborador:</b> ${escapeHtml(monthlyDetail.employee.name)}</div><div><b>Matrícula:</b> ${escapeHtml(monthlyDetail.employee.employee_number || "—")}</div><div><b>Cargo:</b> ${escapeHtml(monthlyDetailEmployee.job_title || "—")}</div></div></header>
    <section class="summary">
      <div class="metric"><small>HORAS TRABALHADAS</small><strong>${formatMinutes(totals.worked_minutes)}</strong></div>
      <div class="metric"><small>JORNADA PREVISTA</small><strong>${formatMinutes(totals.expected_minutes)}</strong></div>
      <div class="metric"><small>DIAS INCOMPLETOS</small><strong>${totals.incomplete_days}</strong></div>
      <div class="metric"><small>ATRASOS</small><strong>${formatMinutes(totals.delay_minutes)}</strong></div>
      <div class="metric"><small>HORAS EXTRAS</small><strong>${formatMinutes(totals.overtime_minutes)}</strong></div>
      <div class="metric"><small>SALDO DO BANCO</small><strong>${signedMinutes(totals.bank_balance_minutes)}</strong></div>
    </section>
    <table><thead><tr><th>DATA</th><th>ESCALA</th><th>ENTRADA</th><th>INÍCIO INTERVALO</th><th>FIM INTERVALO</th><th>SAÍDA</th><th>TRABALHADO</th><th>ATRASO</th><th>EXTRA</th><th>AJUSTE</th><th>SALDO</th><th>SITUAÇÃO</th></tr></thead><tbody>${rows}</tbody></table>
    <p class="note">${escapeHtml(monthlyDetail.calculation_note)} Ajustes do período: ${signedMinutes(totals.adjustment_minutes)}.</p>
    <div class="signature"><div>Assinatura do colaborador</div><div>Responsável pela conferência</div></div>
    <p class="note">Conferência do RH: ${monthlyReview?.reviewed ? "CONFERIDO por "+escapeHtml(monthlyReview.reviewed_by)+" em "+escapeHtml(formatDateTime(monthlyReview.reviewed_at || "")) : "PENDENTE"}.</p>
    <footer>Documento gerado pelo MARKYS RH em ${new Date().toLocaleString("pt-BR")}.</footer>
    <script>window.onload=()=>window.print();<\/script></body></html>`;
    printWindow.document.open();
    printWindow.document.write(html);
    printWindow.document.close();
  }

  function exportAttendanceReport() {
    if (!monthlyReport || !filteredMonthlyRows.length) return;
    const quote=(value:unknown)=>'"'+csvSafeCell(value).replace(/"/g,'""')+'"';
    const rows=[
      ["Mês",monthlyReport.month],
      ["Colaborador","Matrícula","Departamento","Dias completos","Dias incompletos","Horas apuradas (min)","Jornada prevista (min)","Atrasos (min)","Horas extras (min)","Ajustes (min)","Saldo do banco (min)"],
      ...filteredMonthlyRows.map(row=>[row.employee_name,row.employee_number,employees.find(e=>e.id===row.employee)?.department_name || "",row.complete_days,row.incomplete_days,row.worked_minutes,row.expected_minutes,row.delay_minutes,row.overtime_minutes,row.adjustment_minutes,row.bank_balance_minutes])
    ];
    const csv="\uFEFF"+rows.map(row=>row.map(quote).join(";")).join("\r\n");
    const url=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8;"}));
    const link=document.createElement("a");link.href=url;link.download="markys-rh-ponto-"+monthlyReport.month+".csv";link.click();URL.revokeObjectURL(url);
  }

  async function saveTimeBankAdjustment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!token || !companyId) return;
    const form=new FormData(event.currentTarget);
    const payload={employee:Number(form.get("employee")),adjustment_date:form.get("adjustment_date"),minutes:Number(form.get("minutes")),reason:form.get("reason")};
    setLoading(true);setError("");
    try { await request(`companies/${companyId}/time-bank-adjustments/`,token.access,{method:"POST",body:JSON.stringify(payload)}); await refreshMonthlyReport(); setShowAdjustmentForm(false); setNotice("Ajuste lançado no banco de horas."); }
    catch(err) { setError(err instanceof Error ? err.message : "Não foi possível lançar o ajuste."); } finally { setLoading(false); }
  }

  async function closeAttendance() {
    if (!token || !companyId || !attendanceSummary || attendanceSummary.closed) return;
    setLoading(true); setError("");
    try { await request(`companies/${companyId}/attendance/daily-summary/`,token.access,{method:"POST",body:JSON.stringify({date:attendanceDate})}); await refreshAttendanceSummary(); setNotice("Frequência do dia fechada com sucesso."); }
    catch(err) { setError(err instanceof Error ? err.message : "Não foi possível fechar a frequência."); } finally { setLoading(false); }
  }

  async function saveTimeEntry(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!token || !companyId) return;
    const form = new FormData(event.currentTarget);
    const payload = { employee:Number(form.get("employee")), event_type:form.get("event_type"), occurred_at:new Date(String(form.get("occurred_at"))).toISOString(), notes:form.get("notes") };
    setLoading(true); setError("");
    try { await request(`companies/${companyId}/time-entries/`,token.access,{method:"POST",body:JSON.stringify(payload)}); setTimeEntries(await request<TimeEntry[]>(`companies/${companyId}/time-entries/`,token.access)); await refreshAttendanceSummary(); setShowTimeEntryForm(false); setNotice("Registro de ponto lançado com sucesso."); }
    catch(err) { setError(err instanceof Error ? err.message : "Não foi possível lançar o ponto."); } finally { setLoading(false); }
  }

  async function toggleStructureActive(kind: "department" | "unit", item: Department | Unit) {
    if (!token || !companyId) return;
    setError("");
    try {
      await request(`companies/${companyId}/${kind === "department" ? "departments" : "units"}/${item.id}/`, token.access, { method: "PATCH", body: JSON.stringify({ is_active: !item.is_active }) });
      if (kind === "department") setDepartments(await request<Department[]>(`companies/${companyId}/departments/`, token.access));
      else setUnits(await request<Unit[]>(`companies/${companyId}/units/`, token.access));
      setNotice((kind === "department" ? "Departamento " : "Unidade ") + (item.is_active ? "inativado(a)." : "reativado(a)."));
    } catch (err) { setError(err instanceof Error ? err.message : "Não foi possível alterar a situação."); }
  }

  async function createStructure(event: FormEvent<HTMLFormElement>, kind: "department" | "unit") {
    event.preventDefault(); if (!token || !companyId) return;
    const form = new FormData(event.currentTarget);
    const endpoint = kind === "department" ? "departments" : "units";
    const payload = kind === "department" ? { name: form.get("name") } : { name: form.get("name"), code: form.get("code") };
    setLoading(true); setError("");
    const editingId = kind === "department" ? editingDepartment?.id : editingUnit?.id;
    try {
      await request(`companies/${companyId}/${endpoint}/${editingId ? editingId + "/" : ""}`, token.access, { method: editingId ? "PATCH" : "POST", body: JSON.stringify(payload) });
      if (kind === "department") {
        setDepartments(await request<Department[]>(`companies/${companyId}/departments/`, token.access));
        setShowDepartmentForm(false); setEditingDepartment(null); setNotice(editingId ? "Departamento atualizado com sucesso." : "Departamento cadastrado com sucesso.");
      } else {
        setUnits(await request<Unit[]>(`companies/${companyId}/units/`, token.access));
        setShowUnitForm(false); setEditingUnit(null); setNotice(editingId ? "Unidade atualizada com sucesso." : "Unidade cadastrada com sucesso.");
      }
    } catch (err) { setError(err instanceof Error ? err.message : "Não foi possível salvar o cadastro."); }
    finally { setLoading(false); }
  }

  function logout() { stopTerminalCamera(); localStorage.removeItem("markys-rh-session"); setToken(null); setCompanies([]); setEmployees([]); setDepartments([]); setUnits([]); setLeaveRecords([]); setTimeEntries([]); setAttendanceSummary(null); setMonthlyReport(null); setCompanyId(null); setPage("Início"); localStorage.removeItem("markys-rh-kiosk"); setTerminalKioskMode(window.location.pathname === "/terminal-ponto"); setTerminalEmployee(null); setTerminalEmployeeNumber(""); setTerminalPhoto(null); setTerminalPhotoPreview(""); }

  if (!token) return <main className="auth-shell"><section className="auth-brand"><div className="brand-mark"><Users size={25}/></div><span className="eyebrow">GESTÃO INTELIGENTE DE PESSOAS</span><h1>Seu RH mais simples.<br/><em>Sua empresa mais forte.</em></h1><p>Uma plataforma completa para organizar pessoas, rotinas e decisões em um só lugar.</p><div className="auth-points"><span><ShieldCheck size={17}/> Dados protegidos por empresa</span><span><CheckCircle2 size={17}/> Plano Starter com até 100 colaboradores</span></div><small>MARKYS RH · Recursos Humanos</small></section><section className="auth-panel"><form className="auth-card" onSubmit={authenticate}><div className="mini-brand"><span className="brand-mark"><Users size={20}/></span><strong>MARKYS <b>RH</b></strong></div><span className="eyebrow">ACESSO RESTRITO</span><h2>Acesse sua conta</h2><p className="muted">Entre para acompanhar a gestão da sua equipe.</p>
      <label>E-mail<input name="email" type="email" required placeholder="voce@empresa.com"/></label><label>Senha<input name="password" type="password" required minLength={8} placeholder="Sua senha"/></label>
      {error && <div className="alert error">{error}</div>}<button className="primary full" disabled={loading}>{loading ? "Aguarde..." : "Entrar na plataforma"} <ArrowRight size={17}/></button><small className="secure-note"><ShieldCheck size={14}/> Cadastro de empresas restrito à administração MARKYS</small></form></section></main>;

  const nav = [{name:"Início",icon:LayoutDashboard},{name:"Colaboradores",icon:Users},{name:"Departamentos",icon:Building2},{name:"Unidades",icon:Building2},{name:"Férias e afastamentos",icon:CalendarDays},{name:"Ponto e frequência",icon:Activity},{name:"Escalas e jornadas",icon:Clock3},{name:"Admissões",icon:ClipboardList},{name:"Desligamentos",icon:Users},{name:"Treinamentos",icon:ClipboardList},{name:"Documentos",icon:FileText},{name:"Relatórios",icon:ClipboardList},{name:"Auditoria",icon:ShieldCheck},{name:"Notificações",icon:Bell}];
  if (terminalKioskMode) return <main className="terminal-kiosk-shell"><section className="terminal-kiosk-card"><header className="terminal-kiosk-header"><div className="brand-mark"><Clock3 size={24}/></div><div><strong>MARKYS RH</strong><small>TERMINAL DE PONTO · {activeCompany?.company_name || "EMPRESA"}</small></div><button className="secondary" type="button" onClick={logout}>Encerrar terminal</button></header><div className="terminal-kiosk-title"><span className="eyebrow">REGISTRO DE JORNADA</span><h1>Marque seu ponto</h1><p>Digite sua matrícula, escolha o evento e tire uma foto para confirmar.</p></div>{terminalMessage && <div className="alert success">{terminalMessage}</div>}{error && <div className="alert error">{error}<button type="button" onClick={()=>setError("")}><X size={15}/></button></div>}{!terminalEmployee ? <form className="form-grid terminal-kiosk-form" onSubmit={e=>{e.preventDefault();identifyTerminalEmployee();}}><label className="full">Matrícula do profissional<input autoFocus value={terminalEmployeeNumber} onChange={e=>setTerminalEmployeeNumber(e.target.value)} placeholder="Digite sua matrícula" autoComplete="off" required/></label><div className="form-actions full"><button className="primary" type="submit" disabled={terminalBusy || !companyId || !terminalEmployeeNumber.trim()}>{!companyId ? "Carregando empresa..." : terminalBusy ? "Consultando..." : "Continuar"} <ArrowRight size={17}/></button></div></form> : <div className="terminal-punch-flow"><div className="terminal-employee"><span className="avatar"><Users size={20}/></span><div><small>COLABORADOR IDENTIFICADO</small><strong>{terminalEmployee.employee_name}</strong><span>Matrícula: {terminalEmployee.employee_number}</span></div><button className="secondary" type="button" onClick={()=>{setTerminalEmployee(null);setTerminalAllowedEvents([]);setTerminalPhoto(null);setTerminalPhotoPreview("");setTerminalCameraError("");stopTerminalCamera();}}>Voltar</button></div><label>Qual horário deseja registrar?<select value={terminalEvent} onChange={e=>setTerminalEvent(e.target.value)}>{terminalAllowedEvents.map(item=><option key={item.value} value={item.value}>{item.label}</option>)}</select></label>{terminalAllowedEvents.length===0 && <div className="alert error">Não há uma marcação disponível neste momento. Confira sua última marcação ou procure o RH.</div>}<div className="terminal-camera-section"><strong>Fotografia obrigatória</strong><p>Use a câmera para fotografar no momento da marcação. Não é permitido enviar uma imagem da galeria.</p>{terminalCameraActive ? <div className="terminal-camera-view"><video ref={terminalVideoRef} autoPlay muted playsInline/><button type="button" className="primary" onClick={captureTerminalPhoto}> <CheckCircle2 size={17}/> Fotografar agora</button><button type="button" className="secondary" onClick={stopTerminalCamera}>Cancelar câmera</button></div> : !terminalPhotoPreview && <button type="button" className="primary" onClick={startTerminalCamera}><Clock3 size={17}/> Abrir câmera</button>}{terminalCameraError && <div className="alert error">{terminalCameraError}</div>}{terminalPhotoPreview && <div className="terminal-photo-wrap"><img src={terminalPhotoPreview} alt="Prévia da fotografia capturada"/><button type="button" className="secondary" onClick={()=>{setTerminalPhoto(null);setTerminalPhotoPreview("");setTerminalCameraError("");}}>Tirar outra foto</button></div>}</div><div className="form-actions"><button className="primary" type="button" onClick={submitTerminalPunch} disabled={terminalBusy || !terminalPhoto || terminalAllowedEvents.length===0}>{terminalBusy ? "Registrando..." : "Confirmar marcação"} <CheckCircle2 size={17}/></button></div><small className="secure-note"><ShieldCheck size={14}/> O horário é gerado pelo servidor. A foto será vinculada ao registro e terá acesso restrito.</small></div>}</section></main>;

  return <div className="app-shell"><aside className={mobileMenu ? "sidebar open" : "sidebar"}><div className="sidebar-brand"><span className="brand-mark"><Users size={21}/></span><span>MARKYS <b>RH</b><small>GESTÃO DE PESSOAS</small></span><button className="mobile-close" onClick={() => setMobileMenu(false)}><X/></button></div><div className="company-switch"><span className="company-icon"><Building2 size={18}/></span><span><small>EMPRESA ATUAL</small><strong>{activeCompany?.company_name || "Minha empresa"}</strong></span><ChevronDown size={15}/></div><span className="nav-caption">MENU PRINCIPAL</span><nav>{nav.map(item => <button key={item.name} className={page === item.name ? "nav-item active" : "nav-item"} onClick={() => {setPage(item.name);setMobileMenu(false);if(item.name==="Auditoria") loadAuditEvents();if(item.name==="Notificações") loadHRNotifications();if(item.name==="Documentos") loadEmployeeDocuments();if(item.name==="Admissões") loadAdmissions();if(item.name==="Desligamentos") loadSeparations();if(item.name==="Treinamentos"){loadTrainings();loadTrainingMatrix();}}}><item.icon size={18}/>{item.name}</button>)}</nav><div className="sidebar-bottom"><button className="nav-item"><Settings size={18}/> Configurações</button><button className="nav-item"><CircleHelp size={18}/> Ajuda e suporte</button><div className="plan-card"><span>SEU PLANO</span><strong>Starter</strong><div className="plan-track"><i style={{width:`${Math.min(100,employees.filter(e=>e.is_active).length)}%`}}/></div><small>{employees.filter(e=>e.is_active).length} de 100 colaboradores ativos</small></div><button className="profile" onClick={logout}><span className="avatar">RH</span><span><strong>Minha conta</strong><small>Sair da plataforma</small></span><LogOut size={17}/></button></div></aside><div className="main-area"><header className="topbar"><button className="menu-toggle" onClick={() => setMobileMenu(true)}><Menu/></button><div className="breadcrumb">MARKYS RH <span>/</span> {page}</div><div className="top-actions"><span className="online-dot">● Sistema online</span><button className="icon-button notification-trigger" onClick={()=>{setPage("Notificações");loadHRNotifications();}} aria-label="Abrir notificações"><Bell size={19}/>{notificationUnread>0 && <span className="notification-count">{notificationUnread>99?"99+":notificationUnread}</span>}</button><span className="avatar">RH</span></div></header><main className="content"><div className="page-heading"><div><span className="eyebrow">PAINEL DE GESTÃO</span><h1>{page === "Início" ? "Visão geral" : page}</h1><p>Acompanhe as informações e atividades da sua empresa.</p></div>{page === "Ponto e frequência" && ["owner","admin","hr"].includes(activeCompany?.role || "") && <><button className="secondary" onClick={async()=>{const url=`${window.location.origin}/terminal-ponto`;try{await navigator.clipboard.writeText(url);setNotice(`Link exclusivo do terminal copiado: ${url}`);}catch{setNotice(`Link do terminal: ${url}`);}}}><ClipboardList size={17}/> Copiar link do terminal</button><button className="primary" onClick={()=>{setTerminalMessage("");setTerminalEmployee(null);setTerminalEmployeeNumber("");setTerminalAllowedEvents([]);setTerminalPhoto(null);setTerminalPhotoPreview("");setTerminalCameraError("");stopTerminalCamera();localStorage.setItem("markys-rh-kiosk","true");setTerminalKioskMode(true);}}><Clock3 size={17}/> Abrir terminal de ponto</button></>}{page === "Colaboradores" && <>{["owner","admin","hr"].includes(activeCompany?.role || "") && <><button className="secondary" onClick={exportEmployeesCsv}><Download size={17}/> Exportar CSV</button><button className="secondary" onClick={downloadImportTemplate}>Modelo CSV</button><label className="secondary" style={{cursor:"pointer",display:"inline-flex",alignItems:"center",gap:8}}><Upload size={17}/> Importar CSV<input type="file" accept=".csv,text/csv" style={{display:"none"}} onChange={(event)=>{const file=event.target.files?.[0];event.target.value="";if(file) void importEmployeesCsv(file);}}/></label></>}<button className="primary" onClick={() => {setEditingEmployee(null);setShowEmployeeForm(true);}}><Plus size={17}/> Novo colaborador</button></>}{page === "Departamentos" && <button className="primary" onClick={() => {setEditingDepartment(null);setShowDepartmentForm(true);}}><Plus size={17}/> Novo departamento</button>}{page === "Unidades" && <button className="primary" onClick={() => {setEditingUnit(null);setShowUnitForm(true);}}><Plus size={17}/> Nova unidade</button>}{page === "Férias e afastamentos" && <><button className="secondary" onClick={()=>setShowVacationPeriodForm(true)}><Plus size={17}/> Período aquisitivo</button><button className="primary" onClick={() => {setEditingLeave(null);setShowLeaveForm(true);}}><Plus size={17}/> Novo registro</button></>}{page === "Escalas e jornadas" && <button className="primary" onClick={()=>setShowScheduleForm(true)}><Plus size={17}/> Nova escala</button>}{page === "Documentos" && <button className="primary" onClick={()=>setShowDocumentForm(true)}><Plus size={17}/> Enviar documento</button>}{page === "Ponto e frequência" && <><button className="secondary" onClick={() => setShowAdjustmentForm(true)}><Plus size={17}/> Ajustar banco</button><button className="primary" onClick={() => setShowTimeEntryForm(true)} disabled={attendanceSummary?.closed}><Plus size={17}/> {attendanceSummary?.closed ? "Frequência fechada" : "Lançar ponto"}</button></>}</div>{notice && <div className="alert success">{notice}<button onClick={() => setNotice("")}><X size={15}/></button></div>}{error && <div className="alert error">{error}<button onClick={() => setError("")}><X size={15}/></button></div>}
      {page === "Início" ? <><div className="welcome-card"><div><span className="eyebrow">BEM-VINDO AO MARKYS RH</span><h2>Gestão de pessoas com clareza e eficiência.</h2><p>Centralize as informações da equipe e acompanhe o crescimento da sua empresa.</p><button className="light-button" onClick={() => setPage("Colaboradores")}>Ver colaboradores <ArrowRight size={16}/></button></div><div className="welcome-art"><div className="art-circle"><Users size={66}/></div><span className="art-tag"><CheckCircle2 size={15}/> Tudo organizado</span></div></div><div className="stats-grid"><article className="stat-card"><span className="stat-icon blue"><Users/></span><small>COLABORADORES ATIVOS</small><strong>{employees.filter(e=>e.is_active).length}</strong><span className="stat-foot">de 100 disponíveis no Starter</span></article><article className="stat-card"><span className="stat-icon green"><Building2/></span><small>EMPRESA</small><strong className="stat-company">{activeCompany?.company_name || "—"}</strong><span className="stat-foot">Ambiente empresarial</span></article><article className="stat-card"><span className="stat-icon violet"><CalendarDays/></span><small>CADASTROS NA EQUIPE</small><strong>{employees.length}</strong><span className="stat-foot">Registros cadastrados</span></article></div>{indicators && <section className="panel"><div className="panel-heading"><div><h3>Indicadores de RH</h3><p>Últimos 12 meses (turnover estimado a partir de admissões e desligamentos concluídos).</p></div></div><div className="stats-grid"><article className="stat-card"><small>ADMISSÕES</small><strong>{indicators.hires_12m}</strong><span className="stat-foot">no período</span></article><article className="stat-card"><small>DESLIGAMENTOS</small><strong>{indicators.separations_12m}</strong><span className="stat-foot">concluídos no período</span></article><article className="stat-card"><small>TURNOVER</small><strong>{indicators.turnover_12m_percent === null ? "—" : String(indicators.turnover_12m_percent).replace(".",",")+"%"}</strong><span className="stat-foot">{indicators.average_tenure_months === null ? "Sem datas de admissão" : "Tempo médio de casa: "+String(indicators.average_tenure_months).replace(".",",")+" meses"}</span></article></div><div className="table-wrap"><table><thead><tr><th>DEPARTAMENTO</th><th>COLABORADORES ATIVOS</th></tr></thead><tbody>{indicators.by_department.map(row=><tr key={row.name}><td><strong>{row.name}</strong></td><td>{row.total}</td></tr>)}{indicators.by_department.length===0 && <tr><td colSpan={2}>Nenhum colaborador ativo.</td></tr>}</tbody></table></div></section>}<section className="panel"><div className="panel-heading"><div><h3>Comece a organizar seu RH</h3><p>Próximas etapas para configurar sua empresa.</p></div></div><div className="quick-grid"><button onClick={() => setPage("Colaboradores")}><Users/><span><strong>Cadastrar equipe</strong><small>Adicione seus colaboradores</small></span><ArrowRight/></button><button onClick={() => setPage("Departamentos")}><Building2/><span><strong>Organizar departamentos</strong><small>Estruture sua empresa</small></span><ArrowRight/></button><button onClick={() => setPage("Documentos")}><FileText/><span><strong>Documentos</strong><small>Centralize arquivos e registros</small></span><ArrowRight/></button></div></section></> : page === "Departamentos" ? <section className="panel"><div className="panel-heading"><div><h3>Departamentos da empresa</h3><p>Organize as áreas e equipes da sua estrutura.</p></div></div><div className="table-wrap"><table><thead><tr><th>DEPARTAMENTO</th><th>COLABORADORES</th><th>STATUS</th><th></th></tr></thead><tbody>{departments.map(d=><tr key={d.id}><td><strong>{d.name}</strong></td><td>{d.employee_count ?? "—"}</td><td><span className={d.is_active ? "status active-status" : "status"}>{d.is_active ? "Ativo" : "Inativo"}</span></td><td>{["owner","admin","hr"].includes(activeCompany?.role || "") && <><button className="secondary" onClick={()=>{setEditingDepartment(d);setShowDepartmentForm(true);}}>Editar</button> <button className="secondary" onClick={()=>toggleStructureActive("department",d)}>{d.is_active ? "Inativar" : "Reativar"}</button></>}</td></tr>)}</tbody></table>{departments.length === 0 && <div className="empty-state"><Building2 size={30}/><strong>Nenhum departamento cadastrado</strong><span>Adicione os departamentos para organizar sua equipe.</span></div>}</div><div className="table-footer">{departments.length} departamento(s) cadastrado(s)</div></section> : page === "Unidades" ? <section className="panel"><div className="panel-heading"><div><h3>Unidades da empresa</h3><p>Cadastre filiais, locais e unidades operacionais.</p></div></div><div className="table-wrap"><table><thead><tr><th>NOME DA UNIDADE</th><th>CÓDIGO</th><th>COLABORADORES</th><th>STATUS</th><th></th></tr></thead><tbody>{units.map(u=><tr key={u.id}><td><strong>{u.name}</strong></td><td>{u.code || "—"}</td><td>{u.employee_count ?? "—"}</td><td><span className={u.is_active ? "status active-status" : "status"}>{u.is_active ? "Ativa" : "Inativa"}</span></td><td>{["owner","admin","hr"].includes(activeCompany?.role || "") && <><button className="secondary" onClick={()=>{setEditingUnit(u);setShowUnitForm(true);}}>Editar</button> <button className="secondary" onClick={()=>toggleStructureActive("unit",u)}>{u.is_active ? "Inativar" : "Reativar"}</button></>}</td></tr>)}</tbody></table>{units.length === 0 && <div className="empty-state"><Building2 size={30}/><strong>Nenhuma unidade cadastrada</strong><span>Adicione unidades para distribuir os colaboradores.</span></div>}</div><div className="table-footer">{units.length} unidade(s) cadastrada(s)</div></section> : page === "Colaboradores" ? <section className="panel"><div className="panel-heading"><div><h3>Equipe cadastrada</h3><p>Gerencie os colaboradores vinculados à sua empresa.</p></div><div className="search-box"><Search size={17}/><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Buscar colaborador..."/></div></div><div className="table-wrap employee-table-wrap"><table className="employee-table"><thead><tr><th>COLABORADOR</th><th>MATRÍCULA</th><th>CARGO</th><th>DEPARTAMENTO</th><th>STATUS</th><th>AÇÕES</th></tr></thead><tbody>{visibleEmployees.map(e=><tr key={e.id}><td><div className="person-cell"><span className="avatar">{e.full_name.split(" ").slice(0,2).map(n=>n[0]).join("").toUpperCase()}</span><span><strong>{e.full_name}</strong><small>{e.email || "E-mail não informado"}</small></span></div></td><td>{e.employee_number || "—"}</td><td>{e.job_title || "—"}</td><td>{e.department_name || "—"}</td><td><span className={e.is_active ? "status active-status" : "status"}>{e.is_active ? "Ativo" : "Inativo"}</span></td><td><div className="row-actions"><button type="button" className="secondary action-button" onClick={()=>openEmployeeEditor(e)}>Editar</button><button type="button" className="secondary action-button" onClick={()=>openScheduleHistory(e)}>Histórico</button><button type="button" className="secondary action-button" onClick={()=>openEmployeeLeaveHistory(e)}>Férias/afast.</button></div></td></tr>)}</tbody></table>{visibleEmployees.length === 0 && <div className="empty-state"><Users size={30}/><strong>Nenhum colaborador encontrado</strong><span>Cadastre um novo colaborador ou ajuste sua busca.</span></div>}</div><div className="table-footer">Exibindo {visibleEmployees.length} de {employees.length} colaboradores <span>Limite Starter: 100 ativos</span></div></section> : page === "Escalas e jornadas" ? <section className="panel"><div className="panel-heading"><div><h3>Escalas cadastradas</h3><p>Configure jornadas fixas, dias personalizados e ciclos 12x36. Depois vincule a escala ao colaborador no cadastro ou edição.</p></div></div><div className="table-wrap"><table><thead><tr><th>NOME DA ESCALA</th><th>TIPO</th><th>HORÁRIO</th><th>INTERVALO</th><th>JORNADA</th><th>DIAS</th><th>STATUS</th></tr></thead><tbody>{workSchedules.map(sc=><tr key={sc.id}><td><strong>{sc.name}</strong></td><td>{sc.schedule_type==="12x36"?"12x36":sc.schedule_type==="custom"?"Dias personalizados":"Jornada fixa"}</td><td>{sc.start_time.slice(0,5)} às {sc.end_time.slice(0,5)}</td><td>{sc.break_minutes} min</td><td>{formatMinutes(sc.daily_work_minutes)}</td><td>{sc.schedule_type==="12x36"?`${sc.cycle_work_days} dia(s) de trabalho / ${sc.cycle_rest_days} de descanso`:(sc.weekdays||[0,1,2,3,4]).map(d=>["Seg","Ter","Qua","Qui","Sex","Sáb","Dom"][d]).join(", ")}</td><td><span className={sc.is_active?"status active-status":"status"}>{sc.is_active?"Ativa":"Inativa"}</span></td></tr>)}</tbody></table>{workSchedules.length===0 && <div className="empty-state"><Clock3 size={30}/><strong>Nenhuma escala cadastrada</strong><span>Crie a primeira jornada para organizar os turnos da equipe.</span></div>}</div><div className="table-footer">Escalas da empresa: {workSchedules.length}</div></section> : page === "Férias e afastamentos" ? <><section className="panel vacation-calendar-panel"><div className="panel-heading"><div><h3>Calendário de férias e afastamentos</h3><p>Visualize os períodos ativos e programados da equipe. Selecione um dia para ver quem estará ausente.</p></div><div className="calendar-controls"><button type="button" className="secondary icon-button" aria-label="Mês anterior" onClick={()=>moveVacationCalendarMonth(-1)}><ChevronLeft size={18}/></button><strong>{vacationMonthLabel}</strong><button type="button" className="secondary icon-button" aria-label="Próximo mês" onClick={()=>moveVacationCalendarMonth(1)}><ChevronRight size={18}/></button><button type="button" className="secondary" onClick={()=>{const today=localDateKey();setVacationCalendarMonth(today.slice(0,7));setVacationCalendarDate(today);}}>Hoje</button></div></div><div className="vacation-calendar-grid">{["SEG","TER","QUA","QUI","SEX","SÁB","DOM"].map(day=><div className="calendar-weekday" key={day}>{day}</div>)}{vacationCalendarCells.map(cell=><button type="button" key={cell.key} onClick={()=>setVacationCalendarDate(cell.key)} className={`calendar-day ${cell.inMonth?"":"outside-month"} ${vacationCalendarDate===cell.key?"selected":""} ${cell.records.length?"has-events":""}`}><span className="calendar-day-number">{cell.day}</span>{cell.records.length>0 && <span className="calendar-event-count">{cell.records.length} ausência(s)</span>}<span className="calendar-day-names">{cell.records.slice(0,2).map(record=><small key={record.id} title={record.employee_name}>{record.employee_name.split(" ")[0]}</small>)}{cell.records.length>2 && <small>+{cell.records.length-2}</small>}</span></button>)}</div><div className="calendar-legend"><span><i className="legend-dot approved"/> Aprovado / em andamento</span><span><i className="legend-dot pending"/> Solicitação pendente</span></div></section><section className="panel"><div className="panel-heading"><div><h3>Ausências em {formatDate(vacationCalendarDate)}</h3><p>Registros que abrangem o dia selecionado.</p></div><span className="status">{selectedDayLeaves.length} registro(s)</span></div><div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>TIPO</th><th>PERÍODO</th><th>SITUAÇÃO</th></tr></thead><tbody>{selectedDayLeaves.map(r=><tr key={r.id}><td><strong>{r.employee_name}</strong><small>{r.employee_number}</small></td><td>{leaveKinds.find(k=>k.value===r.kind)?.label || "Outro"}</td><td>{formatDate(r.start_date)} a {formatDate(r.end_date)}</td><td><span className={r.status==="approved"||r.status==="in_progress"?"status active-status":"status"}>{leaveStatuses.find(x=>x.value===r.status)?.label || r.status}</span></td></tr>)}</tbody></table>{selectedDayLeaves.length===0 && <div className="empty-state"><CalendarDays size={28}/><strong>Nenhuma ausência neste dia</strong><span>Selecione outra data ou programe férias e afastamentos para visualizar a equipe.</span></div>}</div></section><section className="stats-grid vacation-report-stats"><article className="stat-card"><span className="stat-icon blue"><CalendarDays/></span><small>PERÍODOS AQUISITIVOS</small><strong>{vacationReportTotals.periods}</strong><span className="stat-foot">Cadastrados para a equipe</span></article><article className="stat-card"><span className="stat-icon green"><CheckCircle2/></span><small>DIAS DISPONÍVEIS</small><strong>{vacationReportTotals.available}</strong><span className="stat-foot">{vacationReportTotals.reserved} dia(s) reservados</span></article><article className="stat-card"><span className="stat-icon violet"><Clock3/></span><small>ENCERRAM EM ATÉ 90 DIAS</small><strong>{vacationReportTotals.closingSoon}</strong><span className="stat-foot">Períodos aquisitivos próximos do fim</span></article><article className="stat-card"><span className="stat-icon blue"><AlertCircle/></span><small>PERÍODOS ENCERRADOS COM SALDO</small><strong>{vacationReportTotals.closedWithBalance}</strong><span className="stat-foot">Exigem avaliação do RH</span></article></section><section className="panel"><div className="panel-heading"><div><h3>Relatório gerencial de férias</h3><p>Filtre por colaborador, departamento e período. Exporte os resultados em CSV para abrir no Excel.</p></div><button type="button" className="primary" onClick={exportVacationReport}><Download size={17}/> Exportar CSV</button></div><div className="report-filter-grid"><label>Colaborador<select value={reportEmployeeFilter} onChange={e=>setReportEmployeeFilter(e.target.value)}><option value="">Todos os colaboradores</option>{employees.filter(e=>e.is_active).map(e=><option key={e.id} value={e.id}>{e.full_name}</option>)}</select></label><label>Departamento<select value={reportDepartmentFilter} onChange={e=>setReportDepartmentFilter(e.target.value)}><option value="">Todos os departamentos</option>{departments.filter(d=>d.is_active).map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label><label>De<input type="date" value={reportStartDate} onChange={e=>setReportStartDate(e.target.value)}/></label><label>Até<input type="date" min={reportStartDate || undefined} value={reportEndDate} onChange={e=>setReportEndDate(e.target.value)}/></label><button type="button" className="secondary" onClick={()=>{setReportEmployeeFilter("");setReportDepartmentFilter("");setReportStartDate("");setReportEndDate("");}}>Limpar filtros</button></div><div className="report-filter-summary"><span>{vacationReportTotals.periods} período(s) · {vacationReportTotals.scheduled} programação(ões)</span><span>{vacationReportTotals.available} dia(s) disponíveis · {vacationReportTotals.reserved} reservados</span></div><div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>DEPARTAMENTO</th><th>PERÍODO AQUISITIVO</th><th>DIREITO</th><th>UTILIZADOS</th><th>RESERVADOS</th><th>DISPONÍVEIS</th><th>SITUAÇÃO</th></tr></thead><tbody>{filteredVacationReportRows.map(period=>{const employee=employees.find(e=>e.id===period.employee);return <tr key={period.id}><td><strong>{period.employee_name}</strong><small>{period.employee_number}</small></td><td>{employee?.department_name || "—"}</td><td>{formatDate(period.acquisition_start)} a {formatDate(period.acquisition_end)}</td><td>{period.entitlement_days}</td><td>{period.days_used}</td><td>{period.days_reserved}</td><td><strong>{period.days_available}</strong></td><td><span className={period.status==="Em andamento"?"status active-status":"status"}>{period.status}</span></td></tr>})}</tbody></table>{filteredVacationReportRows.length===0 && <div className="empty-state"><ClipboardList size={28}/><strong>Nenhum resultado para os filtros</strong><span>Altere os filtros ou cadastre períodos aquisitivos.</span></div>}</div></section><section className="panel"><div className="panel-heading"><div><h3>Férias e afastamentos programados</h3><p>Solicitações e períodos aprovados que ainda não terminaram. Registros cancelados não são exibidos.</p></div></div><div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>DEPARTAMENTO</th><th>TIPO</th><th>INÍCIO</th><th>TÉRMINO</th><th>DIAS</th><th>SITUAÇÃO</th></tr></thead><tbody>{filteredUpcomingLeaveRecords.map(record=>{const employee=employees.find(e=>e.id===record.employee);return <tr key={record.id}><td><strong>{record.employee_name}</strong><small>{record.employee_number}</small></td><td>{employee?.department_name || "—"}</td><td>{leaveKinds.find(k=>k.value===record.kind)?.label || "Outro"}</td><td>{formatDate(record.start_date)}</td><td>{formatDate(record.end_date)}</td><td>{record.duration_days}</td><td><span className={record.status==="approved"?"status active-status":"status"}>{leaveStatuses.find(x=>x.value===record.status)?.label || record.status}</span></td></tr>})}</tbody></table>{filteredUpcomingLeaveRecords.length===0 && <div className="empty-state"><CalendarDays size={28}/><strong>Nenhuma programação encontrada</strong><span>Solicitações e períodos aprovados aparecerão aqui quando corresponderem aos filtros.</span></div>}</div></section><section className="panel"><div className="panel-heading"><div><h3>Saldo de férias por período aquisitivo</h3><p>Direito configurado pelo RH, dias utilizados, dias reservados e saldo disponível.</p></div></div><div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>PERÍODO AQUISITIVO</th><th>DIAS DE DIREITO</th><th>UTILIZADOS</th><th>RESERVADOS</th><th>SALDO</th></tr></thead><tbody>{vacationPeriods.map(v=><tr key={v.id}><td><strong>{v.employee_name}</strong><small>{v.employee_number}</small></td><td>{formatDate(v.acquisition_start)} a {formatDate(v.acquisition_end)}</td><td>{v.entitlement_days}</td><td>{v.days_used}</td><td>{v.days_reserved}</td><td><strong>{v.days_available}</strong></td></tr>)}</tbody></table>{vacationPeriods.length===0 && <div className="empty-state"><CalendarDays size={28}/><strong>Nenhum período aquisitivo cadastrado</strong><span>Cadastre o período e os dias de direito definidos pelo RH para acompanhar o saldo.</span></div>}</div></section><section className="panel"><div className="panel-heading"><div><h3>Férias e afastamentos</h3><p>Controle períodos, solicitações e situação dos registros da equipe.</p></div><div className="search-box"><Search size={17}/><input value={leaveSearch} onChange={e=>setLeaveSearch(e.target.value)} placeholder="Buscar colaborador ou situação..."/></div></div><div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>TIPO</th><th>INÍCIO</th><th>TÉRMINO</th><th>DIAS</th><th>PERÍODO AQUISITIVO</th><th>SITUAÇÃO</th><th>AÇÕES</th></tr></thead><tbody>{visibleLeaves.map(r=><tr key={r.id}><td><div className="person-cell"><span className="avatar">{r.employee_name.split(" ").slice(0,2).map(n=>n[0]).join("").toUpperCase()}</span><span><strong>{r.employee_name}</strong><small>{r.employee_number}</small></span></div></td><td>{leaveKinds.find(k=>k.value===r.kind)?.label || "Outro"}</td><td>{formatDate(r.start_date)}</td><td>{formatDate(r.end_date)}</td><td>{r.duration_days}</td><td>{r.vacation_period ? (()=>{const p=vacationPeriods.find(x=>x.id===r.vacation_period);return p?`${formatDate(p.acquisition_start)} a ${formatDate(p.acquisition_end)}`:"Período não localizado";})() : "—"}</td><td><span className={r.status==="approved"||r.status==="in_progress" ? "status active-status" : "status"}>{leaveStatuses.find(x=>x.value===r.status)?.label || r.status}</span></td><td><button type="button" className="secondary action-button" onClick={()=>openLeaveEditor(r)}>Editar</button></td></tr>)}</tbody></table>{visibleLeaves.length===0 && <div className="empty-state"><CalendarDays size={30}/><strong>Nenhum registro encontrado</strong><span>Cadastre férias ou afastamentos para acompanhar os períodos da equipe.</span></div>}</div><div className="table-footer">Exibindo {visibleLeaves.length} de {leaveRecords.length} registro(s) <span>Os períodos são contados incluindo o primeiro e o último dia.</span></div></section></> : page === "Ponto e frequência" ? <><section className="stats-grid"><article className="stat-card"><span className="stat-icon blue"><Activity/></span><small>HORAS APURADAS</small><strong>{selectedDailyAttendance ? formatMinutes(selectedDailyAttendance.worked_minutes) : "—"}</strong><span className="stat-foot">Horas do colaborador selecionado</span></article><article className="stat-card"><span className="stat-icon violet"><CalendarDays/></span><small>ATRASOS</small><strong>{selectedDailyAttendance ? formatMinutes(selectedDailyAttendance.delay_minutes) : "—"}</strong><span className="stat-foot">Atraso do colaborador selecionado</span></article><article className="stat-card"><span className="stat-icon green"><CheckCircle2/></span><small>HORAS EXTRAS</small><strong>{selectedDailyAttendance ? formatMinutes(selectedDailyAttendance.overtime_minutes) : "—"}</strong><span className="stat-foot">Horas extras do colaborador selecionado</span></article></section><section className="panel"><div className="panel-heading"><div><h3>Resumo diário da frequência</h3><p>Selecione um colaborador para consultar os horários e a situação da jornada.</p></div><div className="row-actions"><label>Data<input type="date" value={attendanceDate} onChange={async e=>{setAttendanceDate(e.target.value);await refreshAttendanceSummary(e.target.value);}}/></label><label>Colaborador<select value={dailyEmployeeFilter} onChange={e=>setDailyEmployeeFilter(e.target.value)}><option value="">Selecione o colaborador</option>{employees.slice().sort((a,b)=>a.full_name.localeCompare(b.full_name)).map(e=><option key={e.id} value={e.id}>{e.full_name} · {e.employee_number}</option>)}</select></label>{attendanceSummary?.closed ? <span className="status-pill success">Fechada</span> : <button className="primary" onClick={closeAttendance} disabled={loading}>Fechar frequência</button>}</div></div><div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>ENTRADA</th><th>INÍCIO DO INTERVALO</th><th>FIM DO INTERVALO</th><th>SAÍDA</th><th>SITUAÇÃO</th></tr></thead><tbody>{(attendanceSummary?.employees || []).filter(r=>String(r.employee)===dailyEmployeeFilter && dailyEmployeeFilter!=="").map(r=>{const eventTime=(type:string)=>{const event=r.events.find(item=>item.event_type===type);return event?new Date(event.occurred_at).toLocaleTimeString("pt-BR",{hour:"2-digit",minute:"2-digit"}):"—";};return <tr key={r.employee}><td><strong>{r.employee_name}</strong><small>{r.employee_number}</small></td><td>{eventTime("clock_in")}</td><td>{eventTime("break_start")}</td><td>{eventTime("break_end")}</td><td>{eventTime("clock_out")}</td><td>{r.incomplete ? <span className="status-pill warning">Incompleto</span> : <span className="status-pill">{r.status}</span>}</td></tr>;})}</tbody></table>{!dailyEmployeeFilter && <div className="empty-state"><Users size={30}/><strong>Selecione um colaborador</strong><span>Os horários e a situação da frequência serão exibidos somente para a pessoa selecionada.</span></div>}{dailyEmployeeFilter && !(attendanceSummary?.employees || []).some(r=>String(r.employee)===dailyEmployeeFilter) && <div className="empty-state"><Activity size={30}/><strong>Nenhuma frequência encontrada</strong><span>Não há resumo para este colaborador na data selecionada.</span></div>}</div>{attendanceSummary?.closed && <div className="table-footer">Fechada em {formatDateTime(attendanceSummary.closed_at || "")} por {attendanceSummary.closed_by || "RH"}</div>}</section><section className="panel"><div className="panel-heading"><div><h3>Banco de horas e relatório mensal</h3><p>Selecione o colaborador para consultar exclusivamente o banco de horas e o relatório mensal dele.</p></div><div className="row-actions"><label>Mês<input type="month" value={monthlyMonth} onChange={async e=>{setMonthlyMonth(e.target.value);await refreshMonthlyReport(e.target.value);}}/></label><button className="secondary" type="button" onClick={()=>setAttendanceEmployeeFilter("")}>Limpar seleção</button><button className="primary" type="button" onClick={exportAttendanceReport} disabled={!filteredMonthlyRows.length}><Download size={16}/> Exportar CSV</button></div></div><div className="report-filter-grid attendance-report-filters"><label>Colaborador<select value={attendanceEmployeeFilter} onChange={e=>setAttendanceEmployeeFilter(e.target.value)}><option value="">Selecione o colaborador</option>{employees.slice().sort((a,b)=>a.full_name.localeCompare(b.full_name)).map(e=><option key={e.id} value={e.id}>{e.full_name} · {e.employee_number}</option>)}</select></label></div><div className="stats-grid attendance-report-totals"><article className="stat-card"><small>COLABORADORES</small><strong>{monthlyTotals.employees}</strong><span className="stat-foot">No filtro atual</span></article><article className="stat-card"><small>HORAS APURADAS</small><strong>{formatMinutes(monthlyTotals.worked)}</strong><span className="stat-foot">{monthlyTotals.complete} dias completos</span></article><article className="stat-card"><small>DIAS INCOMPLETOS</small><strong>{monthlyTotals.incomplete}</strong><span className="stat-foot">Revisar marcações</span></article><article className="stat-card"><small>ATRASOS</small><strong>{formatMinutes(monthlyTotals.delay)}</strong><span className="stat-foot">Após tolerância da escala</span></article><article className="stat-card"><small>HORAS EXTRAS</small><strong>{formatMinutes(monthlyTotals.overtime)}</strong><span className="stat-foot">Acima da jornada diária</span></article><article className="stat-card"><small>SALDO DO BANCO</small><strong>{monthlyTotals.balance>=0?"+":"−"}{formatMinutes(Math.abs(monthlyTotals.balance))}</strong><span className="stat-foot">Inclui ajustes autorizados</span></article></div><div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>DIAS COMPLETOS</th><th>DIAS INCOMPLETOS</th><th>HORAS APURADAS</th><th>JORNADA PREVISTA</th><th>ATRASOS</th><th>HORAS EXTRAS</th><th>AJUSTES</th><th>SALDO DO BANCO</th><th>DETALHES</th></tr></thead><tbody>{filteredMonthlyRows.map(r=><tr key={r.employee}><td><strong>{r.employee_name}</strong><small>{r.employee_number}</small></td><td>{r.complete_days}</td><td>{r.incomplete_days}</td><td>{formatMinutes(r.worked_minutes)}</td><td>{formatMinutes(r.expected_minutes)}</td><td>{formatMinutes(r.delay_minutes)}</td><td>{formatMinutes(r.overtime_minutes)}</td><td>{r.adjustment_minutes>=0?"+":"−"}{formatMinutes(Math.abs(r.adjustment_minutes))}</td><td><strong>{r.bank_balance_minutes>=0?"+":"−"}{formatMinutes(Math.abs(r.bank_balance_minutes))}</strong></td><td><button type="button" className="secondary action-button" onClick={()=>{const employee=employees.find(e=>e.id===r.employee);if(employee)openAttendanceDetail(employee);}}>Espelho</button></td></tr>)}</tbody></table>{filteredMonthlyRows.length===0 && <div className="empty-state"><CalendarDays size={30}/><strong>Nenhum resultado para os filtros</strong><span>Altere o mês ou limpe os filtros para visualizar outros colaboradores.</span></div>}</div><div className="table-footer">{monthlyReport?.calculation_note}<span>Jornada prevista e saldo seguem as regras de apuração do sistema; dias incompletos não são presumidos como falta.</span></div></section><section className="panel"></section></>  : page === "Desligamentos" ? <><section className="stats-grid"><article className="stat-card"><small>PROCESSOS EM ABERTO</small><strong>{separations.filter(x=>!["completed","cancelled"].includes(x.status)).length}</strong><span className="stat-foot">Aguardando conferência</span></article><article className="stat-card"><small>EM CONFERÊNCIA</small><strong>{separations.filter(x=>x.status==="in_review").length}</strong><span className="stat-foot">Checklist em andamento</span></article><article className="stat-card"><small>CONCLUÍDOS</small><strong>{separations.filter(x=>x.status==="completed").length}</strong><span className="stat-foot">Histórico preservado</span></article></section><section className="panel"><div className="panel-heading"><div><h3>Central de desligamento</h3><p>Organize devoluções, acessos, documentos e conferências antes de inativar o cadastro.</p></div><div className="panel-actions"><button className="secondary" onClick={loadSeparations}>Atualizar</button><button className="primary" onClick={()=>setShowSeparationForm(true)}><Plus size={16}/> Novo desligamento</button></div></div>{loadingSeparations?<div className="empty-state"><Clock3/><strong>Carregando processos...</strong></div>:<div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>MOTIVO</th><th>SOLICITAÇÃO</th><th>ÚLTIMO DIA PREVISTO</th><th>CHECKLIST</th><th>SITUAÇÃO</th><th>AÇÕES</th></tr></thead><tbody>{separations.map(item=><tr key={item.id}><td><strong>{item.employee_name}</strong><small>{item.employee_number}</small></td><td>{({resignation:"Pedido de demissão",dismissal_without_cause:"Dispensa sem justa causa",dismissal_with_cause:"Dispensa por justa causa",agreement:"Acordo",end_of_contract:"Término de contrato",other:"Outro"} as Record<string,string>)[item.reason]||item.reason}</td><td>{formatDate(item.request_date)}</td><td>{item.planned_last_working_day?formatDate(item.planned_last_working_day):"—"}</td><td>{item.checklist.filter(x=>x.done).length}/{item.checklist.length}</td><td><span className={item.status==="completed"?"status active-status":item.status==="cancelled"?"status":"status-pill pending"}>{({draft:"Em preparação",pending:"Pendente",in_review:"Em conferência",completed:"Concluído",cancelled:"Cancelado"} as Record<string,string>)[item.status]||item.status}</span></td><td><button className="secondary action-button" onClick={()=>openSeparation(item)}>Abrir processo</button></td></tr>)}</tbody></table>{separations.length===0&&<div className="empty-state"><Users size={28}/><strong>Nenhum desligamento iniciado</strong><span>Os processos abertos serão exibidos aqui.</span></div>}</div>}</section></> : page === "Admissões" ? <><section className="stats-grid"><article className="stat-card"><span className="stat-icon blue"><ClipboardList/></span><small>PROCESSOS ABERTOS</small><strong>{admissions.filter(a=>!["completed","cancelled"].includes(a.status)).length}</strong><span className="stat-foot">Em preparação ou pendentes</span></article><article className="stat-card"><span className="stat-icon green"><CheckCircle2/></span><small>CONCLUÍDAS</small><strong>{admissions.filter(a=>a.status==="completed").length}</strong><span className="stat-foot">Colaboradores efetivados</span></article><article className="stat-card"><span className="stat-icon violet"><Users/></span><small>VAGAS STARTER</small><strong>{Math.max(0,100-employees.filter(e=>e.is_active).length)}</strong><span className="stat-foot">Ativações disponíveis no plano</span></article></section><section className="panel"><div className="panel-heading"><div><h3>Central de admissão digital</h3><p>Prepare o cadastro, confira os documentos e conclua quando estiver tudo pronto.</p></div><button className="secondary" onClick={loadAdmissions} disabled={loadingAdmissions}><Activity size={15}/> Atualizar</button></div>{loadingAdmissions?<div className="empty-state"><Clock3 size={28}/><strong>Carregando processos...</strong></div>:<div className="table-wrap"><table><thead><tr><th>CANDIDATO</th><th>CARGO</th><th>PREVISÃO</th><th>DOCUMENTOS PENDENTES</th><th>SITUAÇÃO</th><th>AÇÕES</th></tr></thead><tbody>{admissions.map(item=><tr key={item.id}><td><strong>{item.full_name}</strong><small>{item.employee_number||"Matrícula a definir"} · {item.cpf||"CPF não informado"}</small></td><td>{item.job_title||"A definir"}</td><td>{item.planned_hire_date?formatDate(item.planned_hire_date):"Não definida"}</td><td>{item.required_documents.length}</td><td><span className={item.status==="completed"?"status active-status":item.status==="cancelled"?"status":"status-pill pending"}>{({draft:"Em preparação",pending_documents:"Documentos pendentes",ready:"Pronta para concluir",completed:"Concluída",cancelled:"Cancelada"} as Record<string,string>)[item.status]||item.status}</span></td><td><div className="row-actions"><button className="secondary action-button" onClick={()=>loadAdmissionDocuments(item)}>Arquivos</button><button className="secondary action-button" disabled={["completed","cancelled"].includes(item.status)} onClick={()=>{setEditingAdmission(item);setShowAdmissionForm(true);}}>Editar</button>{item.status!=="completed"&&item.status!=="cancelled"&&<button className="primary action-button" disabled={loading} onClick={()=>finalizeAdmission(item)}>Concluir</button>}</div></td></tr>)}</tbody></table>{admissions.length===0&&<div className="empty-state"><ClipboardList size={30}/><strong>Nenhuma admissão iniciada</strong><span>Abra um processo para organizar a entrada de um novo colaborador sem ativá-lo imediatamente.</span></div>}</div>}</section></> : page === "Treinamentos" ? <><section className="stats-grid"><article className="stat-card"><span className="stat-icon blue"><ClipboardList/></span><small>TREINAMENTOS CADASTRADOS</small><strong>{trainings.length}</strong><span className="stat-foot">Registros da empresa</span></article><article className="stat-card"><span className="stat-icon green"><CheckCircle2/></span><small>CONCLUÍDOS</small><strong>{trainings.filter(x=>x.status==="completed").length}</strong><span className="stat-foot">Capacitações concluídas</span></article><article className="stat-card"><span className="stat-icon violet"><Clock3/></span><small>PLANEJADOS / EM ANDAMENTO</small><strong>{trainings.filter(x=>["planned","in_progress"].includes(x.status)).length}</strong><span className="stat-foot">Acompanhe os próximos cursos</span></article></section><section className="panel"><div className="panel-heading"><div><h3>Matriz de treinamentos obrigatórios</h3><p>Defina exigências por departamento e cargo e acompanhe a situação de cada colaborador ativo.</p></div><div className="row-actions"><button className="secondary" onClick={loadTrainingMatrix} disabled={loadingTrainingMatrix}><Activity size={15}/> Atualizar matriz</button><button className="primary" onClick={()=>setShowTrainingRequirementForm(v=>!v)}><Plus size={15}/> Nova exigência</button></div></div>{showTrainingRequirementForm&&<form className="form-grid" onSubmit={saveTrainingRequirement}><label>Treinamento exigido<input name="course_name" required maxLength={180} placeholder="Ex.: Segurança no Trabalho"/></label><label>Departamento<select name="department" defaultValue=""><option value="">Todos os departamentos</option>{departments.filter(d=>d.is_active).map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label><label>Cargo (opcional)<input name="job_title" maxLength={120} placeholder="Vazio = todos os cargos"/></label><label>Carga horária mínima (horas)<input name="workload_hours" type="number" min="0" step="0.25" defaultValue="0"/></label><label>Validade em meses<input name="validity_months" type="number" min="1" max="600" placeholder="Vazio = sem vencimento"/></label><label>Avisar antes do vencimento (dias)<input name="due_soon_days" type="number" min="1" max="365" defaultValue="30"/></label><label className="wide">Observações<input name="notes" maxLength={500} placeholder="Critério interno da empresa"/></label><div className="form-actions"><button type="button" className="secondary" onClick={()=>setShowTrainingRequirementForm(false)}>Cancelar</button><button type="submit" className="primary" disabled={loading}>{loading?"Salvando...":"Salvar exigência"}</button></div></form>}<div className="stats-grid"><article className="stat-card"><small>EM DIA</small><strong>{trainingCompliance?.summary.compliant??0}</strong></article><article className="stat-card"><small>PRÓXIMO DO VENCIMENTO</small><strong>{trainingCompliance?.summary.expiring??0}</strong></article><article className="stat-card"><small>VENCIDOS</small><strong>{trainingCompliance?.summary.expired??0}</strong></article><article className="stat-card"><small>PENDENTES</small><strong>{trainingCompliance?.summary.pending??0}</strong></article></div><div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>DEPARTAMENTO / CARGO</th><th>TREINAMENTO EXIGIDO</th><th>ÚLTIMA CONCLUSÃO</th><th>VENCIMENTO</th><th>SITUAÇÃO</th></tr></thead><tbody>{trainingCompliance?.results.map(row=><tr key={row.employee_id+"-"+row.requirement_id}><td><strong>{row.employee_name}</strong><small>{row.employee_number}</small></td><td>{row.department}<small>{row.job_title||"Cargo não informado"}</small></td><td>{row.course_name}</td><td>{row.completed_on?formatDate(row.completed_on):"—"}</td><td>{row.due_date?formatDate(row.due_date):"Sem prazo"}</td><td><span className={row.status==="compliant"?"status active-status":row.status==="expiring"?"status-pill warning":row.status==="expired"?"status-pill danger":"status"}>{row.status_label}</span></td></tr>)}</tbody></table>{loadingTrainingMatrix?<div className="empty-state"><Clock3 size={26}/><strong>Atualizando matriz...</strong></div>:trainingRequirements.length===0?<div className="empty-state"><ClipboardList size={28}/><strong>Nenhuma exigência configurada</strong><span>Cadastre os treinamentos que a empresa deseja acompanhar por departamento ou cargo.</span></div>:trainingCompliance?.results.length===0?<div className="empty-state"><Users size={28}/><strong>Nenhum colaborador corresponde às exigências</strong></div>:null}</div><div className="table-footer">A matriz é um controle interno configurado pela empresa. A definição de obrigatoriedade e validade deve ser revisada pelo responsável de RH e, quando aplicável, por assessoria especializada.</div></section><section className="panel"><div className="panel-heading"><div><h3>Treinamento e desenvolvimento</h3><p>Organize capacitações, treinamentos obrigatórios e carga horária por colaborador.</p></div><button className="secondary" onClick={loadTrainings} disabled={loadingTrainings}><Activity size={15}/> Atualizar</button></div>{showTrainingForm && <form className="form-grid" onSubmit={saveTraining}><label>Colaborador<select name="employee" required defaultValue=""><option value="" disabled>Selecione</option>{employees.filter(e=>e.is_active).map(e=><option key={e.id} value={e.id}>{e.full_name} · {e.employee_number}</option>)}</select></label><label>Nome do treinamento<input name="course_name" required maxLength={180} placeholder="Ex.: Segurança no trabalho"/></label><label>Instituição / instrutor<input name="provider" maxLength={180} placeholder="Opcional"/></label><label>Tipo<select name="training_type" defaultValue="internal"><option value="internal">Interno</option><option value="external">Externo</option><option value="mandatory">Obrigatório</option></select></label><label>Data inicial<input type="date" name="start_date" required/></label><label>Data final<input type="date" name="end_date"/></label><label>Carga horária (horas)<input type="number" name="workload_hours" min="0" step="0.25" defaultValue="0" required/></label><label>Situação<select name="status" defaultValue="planned"><option value="planned">Planejado</option><option value="in_progress">Em andamento</option><option value="completed">Concluído</option><option value="cancelled">Cancelado</option></select></label><label className="wide">Observações<input name="notes" maxLength={1000} placeholder="Informações adicionais"/></label><div className="form-actions"><button type="button" className="secondary" onClick={()=>setShowTrainingForm(false)}>Cancelar</button><button type="submit" className="primary" disabled={loading}>{loading?"Salvando...":"Salvar treinamento"}</button></div></form>}<div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>TREINAMENTO</th><th>TIPO</th><th>PERÍODO</th><th>CARGA HORÁRIA</th><th>SITUAÇÃO</th><th>CERTIFICADOS</th></tr></thead><tbody>{trainings.map(item=><tr key={item.id}><td><strong>{item.employee_name}</strong><small>{item.employee_number}</small></td><td>{item.course_name}<small>{item.provider||"Instituição não informada"}</small></td><td>{({internal:"Interno",external:"Externo",mandatory:"Obrigatório"} as Record<string,string>)[item.training_type]||item.training_type}</td><td>{formatDate(item.start_date)}{item.end_date?" a "+formatDate(item.end_date):""}</td><td>{Number(item.workload_hours).toLocaleString("pt-BR")} h</td><td><select aria-label={"Situação de "+item.course_name} value={item.status} onChange={e=>updateTrainingStatus(item,e.target.value)}><option value="planned">Planejado</option><option value="in_progress">Em andamento</option><option value="completed">Concluído</option><option value="cancelled">Cancelado</option></select></td><td><div className="row-actions">{item.certificate_documents.map(doc=><button key={doc.id} type="button" className="secondary action-button" onClick={async()=>{try{const response=await fetch(doc.download_url,{headers:{Authorization:`Bearer ${token?.access}`}});if(!response.ok)throw new Error("Download não autorizado.");const blob=await response.blob();const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=doc.original_filename;a.click();URL.revokeObjectURL(url);}catch(err){setError(err instanceof Error?err.message:"Falha no download.");}}}>Baixar</button>)}<form onSubmit={e=>uploadTrainingCertificate(e,item)}><input aria-label={"Certificado de "+item.course_name} type="file" name="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" required/><input type="hidden" name="title" value={"Certificado - "+item.course_name}/><button type="submit" className="secondary action-button" disabled={loading}>Anexar</button></form></div></td></tr>)}</tbody></table>{loadingTrainings?<div className="empty-state"><Clock3 size={28}/><strong>Carregando treinamentos...</strong></div>:trainings.length===0?<div className="empty-state"><ClipboardList size={28}/><strong>Nenhum treinamento cadastrado</strong><span>Cadastre a primeira capacitação para acompanhar o desenvolvimento da equipe.</span></div>:null}</div><div className="table-footer">O registro de treinamento organiza o histórico interno e não substitui certificados ou comprovações emitidas pela instituição responsável.</div></section></> : page === "Documentos" ? <><section className="panel"><div className="panel-heading"><div><h3>Arquivo funcional dos colaboradores</h3><p>Documentos privados, vinculados ao cadastro de cada pessoa.</p></div><label className="document-filter">Colaborador<select value={documentEmployeeFilter} onChange={e=>setDocumentEmployeeFilter(e.target.value)}><option value="">Todos os colaboradores</option>{employees.map(employee=><option key={employee.id} value={employee.id}>{employee.full_name} · {employee.employee_number}</option>)}</select></label></div><div className="panel-actions"><button className="secondary" onClick={loadEmployeeDocuments}><Activity size={15}/> Atualizar lista</button></div>{loadingDocuments ? <div className="empty-state"><FileText size={28}/><strong>Carregando documentos...</strong></div> : <div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>DOCUMENTO</th><th>CATEGORIA</th><th>EMISSÃO</th><th>VALIDADE</th><th>ARQUIVO</th><th>AÇÕES</th></tr></thead><tbody>{employeeDocuments.map(doc=><tr key={doc.id}><td><strong>{doc.employee_name}</strong><small>{doc.employee_number}</small></td><td>{doc.title}<small>{doc.description}</small></td><td>{({identity:"Identificação",address:"Comprovante de endereço",contract:"Contrato e admissão",education:"Formação e certificados",benefit:"Benefícios",occupational:"Saúde ocupacional",other:"Outros"} as Record<string,string>)[doc.category] || doc.category}</td><td>{doc.issued_at ? formatDate(doc.issued_at) : "—"}</td><td>{doc.expires_at ? formatDate(doc.expires_at) : "Sem validade"}</td><td>{doc.original_filename}<small>{(doc.file_size/1024).toFixed(0)} KB</small></td><td><div className="row-actions"><button className="secondary action-button" onClick={async()=>{try{const response=await fetch(doc.download_url,{headers:{Authorization:`Bearer ${token?.access}`}});if(!response.ok)throw new Error("Download não autorizado.");const blob=await response.blob();const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=doc.original_filename;a.click();URL.revokeObjectURL(url);}catch(err){setError(err instanceof Error?err.message:"Falha no download.");}}}>Baixar</button><button className="secondary action-button" onClick={()=>deleteEmployeeDocument(doc)}>Excluir</button></div></td></tr>)}</tbody></table>{employeeDocuments.length===0 && <div className="empty-state"><FileText size={28}/><strong>Nenhum documento encontrado</strong><span>Envie o primeiro arquivo para iniciar o prontuário documental.</span></div>}</div>}</section></> : page === "Notificações" ? <><section className="stats-grid"><article className="stat-card"><span className="stat-icon blue"><Bell/></span><small>AVISOS ATIVOS</small><strong>{hrNotifications.length}</strong><span className="stat-foot">Até 100 alertas mais recentes</span></article><article className="stat-card"><span className="stat-icon red"><AlertCircle/></span><small>NÃO LIDOS</small><strong>{notificationUnread}</strong><span className="stat-foot">Pendências que precisam de atenção</span></article><article className="stat-card"><span className="stat-icon green"><CheckCircle2/></span><small>JÁ CONFERIDOS</small><strong>{hrNotifications.filter(n=>n.is_read).length}</strong><span className="stat-foot">Avisos marcados como lidos</span></article></section><section className="panel"><div className="panel-heading"><div><h3>Central de notificações</h3><p>Alertas automáticos de férias, afastamentos, frequência e conferências mensais.</p></div><div className="panel-actions"><button type="button" className="secondary" onClick={loadHRNotifications} disabled={loadingNotifications}><Activity size={16}/> Atualizar</button><button type="button" className="primary" onClick={()=>markHRNotificationRead()} disabled={notificationUnread===0}>Marcar todos como lidos</button></div></div>{loadingNotifications ? <div className="empty-state"><Clock3 size={28}/><strong>Verificando pendências...</strong></div> : hrNotifications.length===0 ? <div className="empty-state"><CheckCircle2 size={30}/><strong>Nenhuma pendência encontrada</strong><span>O sistema não identificou alertas ativos para esta empresa.</span></div> : <div className="notification-list">{hrNotifications.map(item=><article className={item.is_read?"notification-card read":"notification-card unread"} key={item.id}><span className="notification-symbol">{item.category==="vacation_period"?<CalendarDays/>:item.category==="upcoming_leave"?<Users/>:item.category==="incomplete_punch"?<Clock3/>:<ClipboardList/>}</span><div className="notification-body"><div className="notification-title-row"><strong>{item.title}</strong><span className={item.is_read?"status-pill":"status-pill pending"}>{item.is_read?"LIDO":"NÃO LIDO"}</span></div><p>{item.message}</p><small>{item.employee_name ? item.employee_name+" · " : ""}{item.target_date ? "Data de referência: "+formatDate(item.target_date) : "Aviso administrativo"}</small></div><div className="row-actions"><button type="button" className="secondary action-button" onClick={()=>markHRNotificationRead(item.id)} disabled={item.is_read}> {item.is_read?"Já lida":"Marcar como lida"} </button><button type="button" className="danger action-button" onClick={()=>deleteHRNotification(item.id)}>Excluir</button></div></article>)}</div>}<div className="table-footer">Os alertas são atualizados quando esta central é aberta ou atualizada. Eles não substituem a conferência do RH.</div></section></> : page === "Auditoria" ? <><section className="stats-grid"><article className="stat-card"><span className="stat-icon blue"><ShieldCheck/></span><small>EVENTOS REGISTRADOS</small><strong>{auditCount}</strong><span className="stat-foot">Até 200 registros exibidos por consulta</span></article><article className="stat-card"><span className="stat-icon green"><Users/></span><small>COLABORADORES ENVOLVIDOS</small><strong>{new Set(auditEvents.filter(e=>e.employee_name).map(e=>e.employee_name)).size}</strong><span className="stat-foot">No resultado atual</span></article><article className="stat-card"><span className="stat-icon violet"><Clock3/></span><small>ÚLTIMO EVENTO</small><strong>{auditEvents.length?formatDateTime(auditEvents[0].created_at):"—"}</strong><span className="stat-foot">Data e hora registradas</span></article></section><section className="panel"><div className="panel-heading"><div><h3>Trilha de auditoria</h3><p>Histórico de operações relevantes realizadas na empresa, com responsável e horário.</p></div><button type="button" className="secondary" onClick={loadAuditEvents} disabled={loadingAudit}><Activity size={16}/> Atualizar</button></div><div className="report-filter-grid"><label>Pesquisar<input value={auditSearch} onChange={e=>setAuditSearch(e.target.value)} placeholder="Ação, colaborador ou usuário"/></label><label>De<input type="date" value={auditStart} onChange={e=>setAuditStart(e.target.value)}/></label><label>Até<input type="date" min={auditStart||undefined} value={auditEnd} onChange={e=>setAuditEnd(e.target.value)}/></label><button type="button" className="primary" onClick={loadAuditEvents} disabled={loadingAudit}>{loadingAudit?"Consultando...":"Aplicar filtros"}</button><button type="button" className="secondary" onClick={()=>{setAuditSearch("");setAuditStart("");setAuditEnd("");}}>Limpar filtros</button></div><div className="table-wrap"><table><thead><tr><th>DATA E HORA</th><th>OPERAÇÃO</th><th>COLABORADOR / REGISTRO</th><th>RESPONSÁVEL</th><th>IP</th></tr></thead><tbody>{auditEvents.map(event=><tr key={event.id}><td>{formatDateTime(event.created_at)}</td><td><strong>{event.description}</strong><small>{event.action.split(".").join(" · ")}</small></td><td>{event.employee_name || event.entity_type}{event.entity_id ? <small>Registro #{event.entity_id}</small> : null}</td><td>{event.actor_name}</td><td>{event.ip_address || "—"}</td></tr>)}</tbody></table>{loadingAudit && <div className="empty-state"><Clock3 size={28}/><strong>Carregando histórico...</strong></div>}{!loadingAudit && auditEvents.length===0 && <div className="empty-state"><ShieldCheck size={28}/><strong>Nenhum evento encontrado</strong><span>As operações relevantes aparecerão aqui quando forem realizadas.</span></div>}</div><div className="table-footer">Exibindo {auditEvents.length} de {auditCount} evento(s). A consulta retorna até 200 registros mais recentes.</div></section></> : <section className="panel placeholder"><span className="stat-icon blue"><ClipboardList/></span><h3>Módulo em preparação</h3><p>Esta área faz parte do planejamento do MARKYS RH e será liberada nas próximas etapas.</p></section>}</main><footer>© {new Date().getFullYear()} MARKYS RH <span>Desenvolvido por MARKYS</span></footer></div>
    {showDepartmentForm && <div className="modal-backdrop"><form className="modal compact-modal" onSubmit={e=>createStructure(e,"department")}><div className="modal-heading"><div><span className="eyebrow">ESTRUTURA ORGANIZACIONAL</span><h2>{editingDepartment ? "Editar departamento" : "Novo departamento"}</h2></div><button type="button" className="icon-button" onClick={()=>setShowDepartmentForm(false)}><X/></button></div><label>Nome do departamento<input name="name" required defaultValue={editingDepartment?.name || ""} placeholder="Ex.: Recursos Humanos"/></label><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShowDepartmentForm(false)}>Cancelar</button><button className="primary" disabled={loading}>{loading ? "Salvando..." : "Salvar departamento"}</button></div></form></div>}
    {showUnitForm && <div className="modal-backdrop"><form className="modal compact-modal" onSubmit={e=>createStructure(e,"unit")}><div className="modal-heading"><div><span className="eyebrow">ESTRUTURA ORGANIZACIONAL</span><h2>{editingUnit ? "Editar unidade" : "Nova unidade"}</h2></div><button type="button" className="icon-button" onClick={()=>setShowUnitForm(false)}><X/></button></div><label>Nome da unidade<input name="name" required defaultValue={editingUnit?.name || ""} placeholder="Ex.: Matriz"/></label><label>Código (opcional)<input name="code" defaultValue={editingUnit?.code || ""} placeholder="Ex.: UN-01"/></label><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShowUnitForm(false)}>Cancelar</button><button className="primary" disabled={loading}>{loading ? "Salvando..." : "Salvar unidade"}</button></div></form></div>}
    {showVacationPeriodForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowVacationPeriodForm(false);}}><form className="modal compact-modal" onSubmit={saveVacationPeriod}><div className="modal-heading"><div><span className="eyebrow">GESTÃO DE FÉRIAS</span><h2>Novo período aquisitivo</h2></div><button type="button" className="icon-button" onClick={()=>setShowVacationPeriodForm(false)}><X/></button></div><label>Colaborador<select name="employee" required defaultValue=""><option value="">Selecione o colaborador</option>{employees.filter(e=>e.is_active).map(e=><option key={e.id} value={e.id}>{e.full_name} · {e.employee_number}</option>)}</select></label><div className="form-grid"><label>Início do período<input name="acquisition_start" type="date" required/></label><label>Fim do período<input name="acquisition_end" type="date" required/></label><label>Dias de direito<input name="entitlement_days" type="number" min="1" max="365" defaultValue="30" required/></label></div><label>Observações administrativas<textarea name="notes" rows={2} placeholder="Informações internas sobre o período"/></label><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShowVacationPeriodForm(false)}>Cancelar</button><button className="primary" disabled={loading}>{loading?"Salvando...":"Salvar período"}</button></div></form></div>}
    {showLeaveForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget){setShowLeaveForm(false);setEditingLeave(null);}}}><form className="modal" onSubmit={saveLeave}><div className="modal-heading"><div><span className="eyebrow">GESTÃO DE PESSOAS</span><h2>{editingLeave ? "Editar registro" : "Novo registro"}</h2></div><button type="button" className="icon-button" onClick={()=>{setShowLeaveForm(false);setEditingLeave(null);}}><X/></button></div><div className="form-grid"><label>Colaborador<select name="employee" required defaultValue={editingLeave?.employee.toString() || ""}><option value="">Selecione o colaborador</option>{employees.filter(e=>e.is_active).map(e=><option key={e.id} value={e.id}>{e.full_name} · {e.employee_number}</option>)}</select></label><label>Tipo de registro<select name="kind" defaultValue={editingLeave?.kind || "vacation"}>{leaveKinds.map(k=><option key={k.value} value={k.value}>{k.label}</option>)}</select></label><label>Data inicial<input name="start_date" type="date" required defaultValue={editingLeave?.start_date || ""}/></label><label>Data final<input name="end_date" type="date" required min={editingLeave?.start_date || undefined} defaultValue={editingLeave?.end_date || ""}/></label><label>Situação<select name="status" defaultValue={editingLeave?.status || "requested"}>{leaveStatuses.map(x=><option key={x.value} value={x.value}>{x.label}</option>)}</select></label><label>Período aquisitivo (somente férias)<select name="vacation_period" defaultValue={editingLeave?.vacation_period?.toString() || ""}><option value="">Não vincular agora</option>{vacationPeriods.map(p=><option key={p.id} value={p.id}>{p.employee_name} · {formatDate(p.acquisition_start)} a {formatDate(p.acquisition_end)} · saldo {p.days_available} dia(s)</option>)}</select></label></div><p className="form-hint">Ao vincular um período, os dias aprovados ou solicitados serão reservados no saldo. O sistema valida se o período pertence ao mesmo colaborador.</p><label>Observações administrativas<textarea name="notes" rows={3} defaultValue={editingLeave?.notes || ""} placeholder="Observações administrativas. Não informe diagnóstico ou detalhes clínicos."/></label><div className="modal-actions"><button type="button" className="secondary" onClick={()=>{setShowLeaveForm(false);setEditingLeave(null);}}>Cancelar</button><button className="primary" disabled={loading}>{loading ? "Salvando..." : editingLeave ? "Salvar alterações" : "Salvar registro"}</button></div></form></div>}


    {showDocumentForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowDocumentForm(false);}}><form className="modal" onSubmit={saveEmployeeDocument}><div className="modal-heading"><div><span className="eyebrow">ARQUIVO FUNCIONAL</span><h2>Enviar documento</h2></div><button type="button" className="icon-button" onClick={()=>setShowDocumentForm(false)}><X/></button></div><div className="form-grid"><label>Colaborador<select name="employee" required defaultValue=""><option value="">Selecione</option>{employees.filter(e=>e.is_active).map(e=><option key={e.id} value={e.id}>{e.full_name} · {e.employee_number}</option>)}</select></label><label>Categoria<select name="category" defaultValue="other"><option value="identity">Identificação</option><option value="contract">Contrato e admissão</option><option value="education">Formação e certificados</option><option value="benefit">Benefícios</option><option value="occupational">Saúde ocupacional</option><option value="other">Outros</option></select></label><label>Título do documento<input name="title" required maxLength={180} placeholder="Ex.: Contrato de trabalho"/></label><label>Descrição<input name="description" maxLength={500} placeholder="Observação administrativa"/></label><label>Data de emissão<input name="issued_at" type="date"/></label><label>Data de validade<input name="expires_at" type="date"/></label><label className="document-upload">Arquivo (PDF, JPG ou PNG · até 10 MB)<input name="file" type="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" required/></label></div><p className="form-hint">Arquivos ficam privados e só podem ser acessados por proprietário, administrador ou RH da mesma empresa. Evite anexar informações clínicas detalhadas.</p><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShowDocumentForm(false)}>Cancelar</button><button className="primary" disabled={loading}>{loading?"Enviando...":"Enviar documento"}</button></div></form></div>}
    {showScheduleForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowScheduleForm(false);}}><form className="modal" onSubmit={saveWorkSchedule}><div className="modal-heading"><div><span className="eyebrow">CONFIGURAÇÃO DE JORNADA</span><h2>Nova escala de trabalho</h2></div><button type="button" className="icon-button" onClick={()=>setShowScheduleForm(false)}><X/></button></div><div className="form-grid"><label>Nome da escala<input name="name" required maxLength={120} placeholder="Ex.: Administrativo, Plantão 12x36"/></label><label>Tipo de escala<select name="schedule_type" defaultValue="fixed"><option value="fixed">Jornada fixa</option><option value="custom">Dias personalizados</option><option value="12x36">12x36</option></select></label><label>Início do turno<input name="start_time" type="time" required defaultValue="08:00"/></label><label>Fim do turno<input name="end_time" type="time" required defaultValue="17:00"/></label><label>Intervalo (minutos)<input name="break_minutes" type="number" min="0" max="360" defaultValue="60" required/></label><label>Jornada diária (minutos)<input name="daily_work_minutes" type="number" min="1" max="1440" defaultValue="480" required/></label><label>Tolerância (minutos)<input name="tolerance_minutes" type="number" min="0" max="120" defaultValue="10" required/></label><label>Dias da semana (para personalizada)<select name="weekdays" multiple size={4} defaultValue={[0,1,2,3,4].map(String)}><option value="0">Segunda-feira</option><option value="1">Terça-feira</option><option value="2">Quarta-feira</option><option value="3">Quinta-feira</option><option value="4">Sexta-feira</option><option value="5">Sábado</option><option value="6">Domingo</option></select><small>Use Ctrl para selecionar vários dias.</small></label><label>Dias trabalhados no ciclo 12x36<input name="cycle_work_days" type="number" min="1" max="15" defaultValue="1"/></label><label>Dias de descanso no ciclo 12x36<input name="cycle_rest_days" type="number" min="1" max="15" defaultValue="1"/></label></div><p className="form-hint">Na escala 12x36, informe também a data de referência ao vincular a escala ao colaborador. O ciclo começa como dia de trabalho nessa data.</p><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShowScheduleForm(false)}>Cancelar</button><button className="primary" disabled={loading}>{loading?"Salvando...":"Salvar escala"}</button></div></form></div>}
    {showAdjustmentForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowAdjustmentForm(false);}}><form className="modal compact-modal" onSubmit={saveTimeBankAdjustment}><div className="modal-heading"><div><span className="eyebrow">CONTROLE DE COMPENSAÇÕES</span><h2>Ajustar banco de horas</h2></div><button type="button" className="icon-button" onClick={()=>setShowAdjustmentForm(false)}><X/></button></div><label>Colaborador<select name="employee" required defaultValue=""><option value="">Selecione o colaborador</option>{employees.filter(e=>e.is_active).map(e=><option key={e.id} value={e.id}>{e.full_name} · {e.employee_number}</option>)}</select></label><label>Data do ajuste<input name="adjustment_date" type="date" required defaultValue={localDateKey()}/></label><label>Minutos a creditar ou debitar<input name="minutes" type="number" step="1" required placeholder="Ex.: 60 para crédito ou -30 para débito"/></label><label>Justificativa<input name="reason" required maxLength={240} placeholder="Informe o motivo e a autorização"/></label><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShowAdjustmentForm(false)}>Cancelar</button><button className="primary" disabled={loading}>{loading?"Salvando...":"Salvar ajuste"}</button></div></form></div>}
    {showTimeEntryForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowTimeEntryForm(false);}}><form className="modal compact-modal" onSubmit={saveTimeEntry}><div className="modal-heading"><div><span className="eyebrow">CONTROLE DE JORNADA</span><h2>Lançar registro de ponto</h2></div><button type="button" className="icon-button" onClick={()=>setShowTimeEntryForm(false)}><X/></button></div><label>Colaborador<select name="employee" required defaultValue=""><option value="">Selecione o colaborador</option>{employees.filter(e=>e.is_active).map(e=><option key={e.id} value={e.id}>{e.full_name} · {e.employee_number}</option>)}</select></label><label>Tipo de marcação<select name="event_type" required defaultValue="clock_in">{timeEventTypes.map(x=><option key={x.value} value={x.value}>{x.label}</option>)}</select></label><label>Data e hora<input name="occurred_at" type="datetime-local" required defaultValue={new Date(Date.now()-new Date().getTimezoneOffset()*60000).toISOString().slice(0,16)}/></label><label>Observação (opcional)<input name="notes" maxLength={240} placeholder="Ex.: ajuste autorizado pelo RH"/></label><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShowTimeEntryForm(false)}>Cancelar</button><button className="primary" disabled={loading}>{loading ? "Salvando..." : "Salvar marcação"}</button></div></form></div>}
    {leaveHistoryEmployee && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setLeaveHistoryEmployee(null);}}><section className="modal"><div className="modal-heading"><div><span className="eyebrow">GESTÃO DE PESSOAS</span><h2>Histórico de férias e afastamentos</h2><p className="muted">{leaveHistoryEmployee.full_name} · Matrícula {leaveHistoryEmployee.employee_number}</p></div><button type="button" className="icon-button" onClick={()=>setLeaveHistoryEmployee(null)}><X/></button></div>{loadingEmployeeLeaveHistory ? <div className="empty-state"><CalendarDays size={28}/><strong>Carregando histórico...</strong></div> : <div className="table-wrap"><table><thead><tr><th>TIPO</th><th>INÍCIO</th><th>TÉRMINO</th><th>DIAS</th><th>SITUAÇÃO</th><th>PERÍODO AQUISITIVO</th></tr></thead><tbody>{employeeLeaveHistory.map(item=><tr key={item.id}><td>{leaveKinds.find(k=>k.value===item.kind)?.label || "Outro"}</td><td>{formatDate(item.start_date)}</td><td>{formatDate(item.end_date)}</td><td>{item.duration_days}</td><td>{leaveStatuses.find(s=>s.value===item.status)?.label || item.status}</td><td>{item.vacation_period ? (vacationPeriods.find(p=>p.id===item.vacation_period)?.acquisition_start ? `${formatDate(vacationPeriods.find(p=>p.id===item.vacation_period)!.acquisition_start)} a ${formatDate(vacationPeriods.find(p=>p.id===item.vacation_period)!.acquisition_end)}` : "Vinculado") : "—"}</td></tr>)}</tbody></table>{employeeLeaveHistory.length===0 && <div className="empty-state"><CalendarDays size={28}/><strong>Nenhum histórico encontrado</strong><span>Férias e afastamentos deste colaborador aparecerão aqui.</span></div>}</div>}<div className="modal-actions"><button type="button" className="secondary" onClick={()=>setLeaveHistoryEmployee(null)}>Fechar</button></div></section></div>}
    {scheduleHistoryEmployee && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setScheduleHistoryEmployee(null);}}><section className="modal"><div className="modal-heading"><div><span className="eyebrow">GESTÃO DE JORNADAS</span><h2>Histórico de escalas</h2><p className="muted">{scheduleHistoryEmployee.full_name} · Matrícula {scheduleHistoryEmployee.employee_number}</p></div><button type="button" className="icon-button" onClick={()=>setScheduleHistoryEmployee(null)}><X/></button></div>{loadingScheduleHistory ? <div className="empty-state"><Clock3 size={28}/><strong>Carregando histórico...</strong></div> : <div className="table-wrap"><table><thead><tr><th>ESCALA</th><th>INÍCIO DA VIGÊNCIA</th><th>FIM DA VIGÊNCIA</th><th>REFERÊNCIA 12X36</th><th>REGISTRADO POR</th></tr></thead><tbody>{scheduleHistory.map(item=><tr key={item.id}><td><strong>{item.schedule_name || "Sem escala"}</strong></td><td>{formatDate(item.effective_from)}</td><td>{item.effective_to ? formatDate(item.effective_to) : <span className="status active-status">Vigente</span>}</td><td>{item.cycle_anchor ? formatDate(item.cycle_anchor) : "—"}</td><td>{item.assigned_by_name || "Sistema"}</td></tr>)}</tbody></table>{scheduleHistory.length===0 && <div className="empty-state"><Clock3 size={28}/><strong>Nenhuma alteração de escala registrada</strong><span>O histórico será preenchido quando uma escala for vinculada ou alterada.</span></div>}</div>}<div className="modal-actions"><button type="button" className="secondary" onClick={()=>setScheduleHistoryEmployee(null)}>Fechar</button></div></section></div>}


    {showSeparationForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowSeparationForm(false);}}><form className="modal" onSubmit={saveSeparation}><div className="modal-heading"><div><span className="eyebrow">GESTÃO DE PESSOAS</span><h2>Novo processo de desligamento</h2><p className="muted">O cadastro permanece ativo até a conclusão de todas as conferências.</p></div><button type="button" className="icon-button" onClick={()=>setShowSeparationForm(false)}><X/></button></div><div className="form-grid"><label>Colaborador<select name="employee" required defaultValue=""><option value="">Selecione</option>{employees.filter(x=>x.is_active).map(x=><option key={x.id} value={x.id}>{x.full_name} · {x.employee_number}</option>)}</select></label><label>Motivo<select name="reason" defaultValue="resignation"><option value="resignation">Pedido de demissão</option><option value="dismissal_without_cause">Dispensa sem justa causa</option><option value="dismissal_with_cause">Dispensa por justa causa</option><option value="agreement">Acordo entre as partes</option><option value="end_of_contract">Término de contrato</option><option value="other">Outro</option></select></label><label>Data da solicitação<input name="request_date" type="date" required defaultValue={localDateKey()}/></label><label>Último dia previsto<input name="planned_last_working_day" type="date"/></label></div><label>Observações<textarea name="notes" rows={3}/></label><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShowSeparationForm(false)}>Cancelar</button><button className="primary" disabled={loading}>Abrir processo</button></div></form></div>}
    {activeSeparation && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setActiveSeparation(null);}}><section className="modal"><div className="modal-heading"><div><span className="eyebrow">PROCESSO DE DESLIGAMENTO</span><h2>{activeSeparation.employee_name}</h2><p className="muted">Matrícula {activeSeparation.employee_number} · Responsável: {activeSeparation.responsible_name}</p></div><button className="icon-button" onClick={()=>setActiveSeparation(null)}><X/></button></div><label>Data efetiva do desligamento<input type="date" value={activeSeparation.termination_date||""} disabled={["completed","cancelled"].includes(activeSeparation.status)} onChange={e=>setActiveSeparation({...activeSeparation,termination_date:e.target.value||null})}/></label><div className="modal-actions"><button className="secondary" disabled={["completed","cancelled"].includes(activeSeparation.status)} onClick={()=>updateSeparation(activeSeparation,{termination_date:activeSeparation.termination_date})}>Salvar data</button><button className="secondary" disabled={["completed","cancelled"].includes(activeSeparation.status)} onClick={()=>updateSeparation(activeSeparation,{status:"in_review"})}>Enviar para conferência</button></div><h3>Checklist de devoluções e conferências</h3><div className="admission-checklist">{activeSeparation.checklist.map(item=><label key={item.key}><input type="checkbox" checked={item.done} disabled={["completed","cancelled"].includes(activeSeparation.status)} onChange={e=>{const checklist=activeSeparation.checklist.map(x=>x.key===item.key?{...x,done:e.target.checked}:x);setActiveSeparation({...activeSeparation,checklist});updateSeparation(activeSeparation,{checklist});}}/>{item.label}</label>)}</div><h3>Homologação do RH</h3><p className="muted">Confirme cada etapa após validar os documentos e as informações com as áreas responsáveis.</p><div className="admission-checklist">{(activeSeparation.homologation_checklist||[]).map(item=><label key={item.key}><input type="checkbox" checked={item.done} disabled={!!activeSeparation.approved_at || ["completed","cancelled"].includes(activeSeparation.status)} onChange={e=>{const homologation_checklist=activeSeparation.homologation_checklist.map(x=>x.key===item.key?{...x,done:e.target.checked}:x);setActiveSeparation({...activeSeparation,homologation_checklist});updateSeparation(activeSeparation,{homologation_checklist});}}/>{item.label}</label>)}</div><label>Observações da aprovação<textarea value={activeSeparation.approval_notes||""} disabled={!!activeSeparation.approved_at} onChange={e=>setActiveSeparation({...activeSeparation,approval_notes:e.target.value})} rows={2}/></label><div className="modal-actions">{activeSeparation.approved_at?<span className="status active-status">Homologado por {activeSeparation.approved_by_name} em {formatDateTime(activeSeparation.approved_at)}.</span>:<button type="button" className="primary" disabled={loading || activeSeparation.status!=="in_review" || !activeSeparation.termination_date || (activeSeparation.checklist||[]).some(x=>!x.done) || (activeSeparation.homologation_checklist||[]).some(x=>!x.done)} onClick={()=>approveSeparation(activeSeparation)}>Aprovar homologação final</button>}</div><h3>Homologação do desligamento</h3><p className="muted">A aprovação final depende da conferência documental, financeira, de benefícios e de acessos. Os cálculos rescisórios continuam sujeitos à validação profissional.</p><div className="admission-checklist">{(activeSeparation.homologation_checklist||[]).map(item=><label key={item.key}><input type="checkbox" checked={item.done} disabled={!!activeSeparation.approved_at || ["completed","cancelled"].includes(activeSeparation.status)} onChange={e=>{const homologation_checklist=(activeSeparation.homologation_checklist||[]).map(x=>x.key===item.key?{...x,done:e.target.checked}:x);setActiveSeparation({...activeSeparation,homologation_checklist});updateSeparation(activeSeparation,{homologation_checklist});}}/>{item.label}</label>)}</div>{activeSeparation.approved_at?<p className="status active-status">Homologação aprovada em {formatDateTime(activeSeparation.approved_at)}</p>:<div className="modal-actions"><button type="button" className="primary" disabled={loading || ["completed","cancelled"].includes(activeSeparation.status) || !(activeSeparation.homologation_checklist||[]).length || !(activeSeparation.homologation_checklist||[]).every(x=>x.done) || separationDocuments.length===0} onClick={()=>approveSeparationHomologation(activeSeparation)}>Aprovar homologação do RH</button></div>}<h3>Documentos rescisórios</h3><form className="admission-upload-form" onSubmit={uploadSeparationDocument}><div className="form-grid"><label>Nome do documento<input name="title" required placeholder="Ex.: Termo de rescisão"/></label><label>Data de emissão<input name="issued_at" type="date"/></label><label>Validade (se aplicável)<input name="expires_at" type="date"/></label><label className="full-width">Arquivo (PDF, JPG ou PNG · até 10 MB)<input name="file" type="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" required/></label></div><div className="modal-actions"><button className="primary" disabled={loading || ["completed","cancelled"].includes(activeSeparation.status)}>{loading?"Enviando...":"Anexar documento rescisório"}</button></div></form><div className="admission-documents-list">{loadingSeparationDocuments?<p>Carregando documentos...</p>:separationDocuments.length===0?<p>Nenhum documento rescisório anexado.</p>:<div className="table-wrap"><table><thead><tr><th>DOCUMENTO</th><th>ARQUIVO</th><th>DATA</th><th></th></tr></thead><tbody>{separationDocuments.map(doc=><tr key={doc.id}><td>{doc.title}</td><td>{doc.original_filename}</td><td>{formatDate(doc.created_at.slice(0,10))}</td><td><button type="button" className="secondary action-button" onClick={()=>downloadSeparationDocument(doc)}>Baixar</button></td></tr>)}</tbody></table></div>}</div><p className="muted">A conferência de verbas e cálculos rescisórios permanece manual.</p><h3>Histórico do processo</h3><div className="admission-history">{separationHistory.length===0?<p>Nenhuma movimentação registrada.</p>:<ol>{separationHistory.map(event=><li key={event.id}><span className="admission-history-dot"/><div><strong>{event.description}</strong><small>{event.actor_name} · {formatDateTime(event.created_at)}</small></div></li>)}</ol>}</div><div className="modal-actions">{activeSeparation.approved_at&&!separationSignature&&<button type="button" className="primary" disabled={loading} onClick={()=>signSeparationReport(activeSeparation)}>Assinar eletronicamente</button>}{separationSignature&&<span className="status active-status">Assinado por {separationSignature.signer_name} · {formatDateTime(separationSignature.signed_at)}{!separationSignature.integrity_valid?" · Integridade divergente":""}</span>}{activeSeparation.approved_at&&<button type="button" className="secondary" disabled={loading} onClick={()=>exportSeparationFinalReport(activeSeparation)}>Relatório final · PDF</button>}{activeSeparation.status!=="completed"&&activeSeparation.status!=="cancelled"&&<button className="primary" disabled={loading || !activeSeparation.approved_at} onClick={()=>completeSeparation(activeSeparation)}>Concluir e inativar colaborador</button>}<button className="secondary" onClick={()=>setActiveSeparation(null)}>Fechar</button></div></section></div>}

    {showAdmissionDocs && activeAdmissionDocs && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowAdmissionDocs(false);}}><section className="modal"><div className="modal-heading"><div><span className="eyebrow">DOCUMENTOS · ADMISSÃO</span><h2>{activeAdmissionDocs.full_name}</h2><p className="muted">Os arquivos anexados serão transferidos para o prontuário funcional quando a admissão for concluída.</p></div><button type="button" className="icon-button" onClick={()=>setShowAdmissionDocs(false)}><X/></button></div><form className="admission-upload-form" onSubmit={uploadAdmissionDocument}><div className="form-grid"><label>Categoria<select name="category" required defaultValue="identity"><option value="identity">Identificação</option><option value="address">Comprovante de endereço</option><option value="education">Formação e certificados</option><option value="contract">Contrato e admissão</option><option value="occupational">Saúde ocupacional</option><option value="benefit">Benefícios</option><option value="other">Outros</option></select></label><label>Nome do documento<input name="title" required placeholder="Ex.: RG frente e verso"/></label><label>Data de emissão<input name="issued_at" type="date"/></label><label>Validade<input name="expires_at" type="date"/></label><label className="full-width">Arquivo (PDF, JPG ou PNG · até 10 MB)<input name="file" type="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" required/></label></div><div className="modal-actions"><button className="primary" disabled={loading}>{loading?"Enviando...":"Anexar documento"}</button></div></form><div className="admission-documents-list"><h3>Arquivos recebidos</h3>{loadingAdmissionDocs?<p>Carregando arquivos...</p>:admissionDocuments.length===0?<p>Nenhum arquivo anexado até agora.</p>:<div className="table-wrap"><table><thead><tr><th>DOCUMENTO</th><th>CATEGORIA</th><th>ARQUIVO</th><th>DATA</th><th></th></tr></thead><tbody>{admissionDocuments.map(doc=><tr key={doc.id}><td>{doc.title}</td><td>{({identity:"Identificação",address:"Endereço",education:"Formação",contract:"Contrato",occupational:"Saúde ocupacional",benefit:"Benefícios",other:"Outros"} as Record<string,string>)[doc.category]||doc.category}</td><td>{doc.original_filename}</td><td>{formatDate(doc.created_at.slice(0,10))}</td><td><button type="button" className="secondary action-button" onClick={async()=>{try{const response=await fetch(doc.download_url,{headers:{Authorization:`Bearer ${token?.access}`}});if(!response.ok)throw new Error("Download não autorizado.");const blob=await response.blob();const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=doc.original_filename;a.click();URL.revokeObjectURL(url);}catch(err){setError(err instanceof Error?err.message:"Falha no download.");}}}>Baixar</button></td></tr>)}</tbody></table></div>}</div><div className="admission-history"><h3>Histórico do processo</h3>{admissionHistory.length===0?<p>Nenhuma movimentação registrada.</p>:<ol>{admissionHistory.map(event=><li key={event.id}><span className="admission-history-dot"/><div><strong>{event.description}</strong><small>{event.actor_name} · {formatDateTime(event.created_at)}</small></div></li>)}</ol>}</div><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShowAdmissionDocs(false)}>Fechar</button></div></section></div>}
    {showAdmissionForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget){setShowAdmissionForm(false);setEditingAdmission(null);}}}><form className="modal" onSubmit={saveAdmission}><div className="modal-heading"><div><span className="eyebrow">GESTÃO DE PESSOAS · ADMISSÃO</span><h2>{editingAdmission?"Editar processo de admissão":"Nova admissão"}</h2><p className="muted">Este cadastro não cria o colaborador ativo até a conclusão.</p></div><button type="button" className="icon-button" onClick={()=>{setShowAdmissionForm(false);setEditingAdmission(null);}}><X/></button></div><div className="form-grid"><label>Nome completo<input name="full_name" required defaultValue={editingAdmission?.full_name||""}/></label><label>CPF<input name="cpf" defaultValue={editingAdmission?.cpf||""} placeholder="Somente números ou formatado"/></label><label>E-mail<input name="email" type="email" defaultValue={editingAdmission?.email||""}/></label><label>Telefone<input name="phone" defaultValue={editingAdmission?.phone||""}/></label><label>Matrícula<input name="employee_number" defaultValue={editingAdmission?.employee_number||""}/></label><label>Cargo pretendido<input name="job_title" defaultValue={editingAdmission?.job_title||""}/></label><label>Departamento<select name="department" defaultValue={editingAdmission?.department?.toString()||""}><option value="">Sem departamento</option>{departments.filter(d=>d.is_active).map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label><label>Unidade<select name="unit" defaultValue={editingAdmission?.unit?.toString()||""}><option value="">Sem unidade</option>{units.filter(u=>u.is_active).map(u=><option key={u.id} value={u.id}>{u.name}</option>)}</select></label><label>Nascimento<input name="birth_date" type="date" defaultValue={editingAdmission?.birth_date||""}/></label><label>Data prevista de admissão<input name="planned_hire_date" type="date" defaultValue={editingAdmission?.planned_hire_date||""}/></label><label>Carga semanal<input name="weekly_hours" type="number" min="1" max="44" step="0.5" defaultValue={editingAdmission?.weekly_hours??40}/></label></div><div className="admission-checklist"><strong>Documentos que ainda precisam ser recebidos</strong><p>Marque os itens pendentes. Para concluir, todos devem ser recebidos e desmarcados.</p>{[{id:"identity",label:"Documento de identificação"},{id:"address",label:"Comprovante de endereço"},{id:"education",label:"Comprovantes de formação"},{id:"contract",label:"Contrato e formulários de admissão"},{id:"occupational",label:"Documentação de saúde ocupacional"},{id:"benefit",label:"Dados para benefícios"}].map(doc=><label key={doc.id}><input type="checkbox" name="required_documents" value={doc.id} defaultChecked={editingAdmission?.required_documents.includes(doc.id)||false}/>{doc.label}</label>)}</div><label>Observações<textarea name="notes" rows={3} defaultValue={editingAdmission?.notes||""}/></label><div className="modal-actions"><button type="button" className="secondary" onClick={()=>{setShowAdmissionForm(false);setEditingAdmission(null);}}>Cancelar</button><button className="primary" disabled={loading}>{loading?"Salvando...":"Salvar processo"}</button></div></form></div>}
    {showEmployeeForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget){setShowEmployeeForm(false);setEditingEmployee(null);}}}><form className="modal" onSubmit={createEmployee}><div className="modal-heading"><div><span className="eyebrow">GESTÃO DE PESSOAS</span><h2>{editingEmployee ? "Editar colaborador" : "Novo colaborador"}</h2></div><button type="button" className="icon-button" onClick={()=>{setShowEmployeeForm(false);setEditingEmployee(null);}}><X/></button></div><div className="form-grid"><label>Nome completo<input name="full_name" required defaultValue={editingEmployee?.full_name || ""} placeholder="Nome do colaborador"/></label><label>Matrícula<input name="employee_number" required defaultValue={editingEmployee?.employee_number || ""} placeholder="Ex.: 0001"/></label><label>CPF<input name="cpf" inputMode="numeric" maxLength={14} defaultValue={editingEmployee?.cpf && !editingEmployee.cpf.includes("*") ? editingEmployee.cpf : ""} placeholder="000.000.000-00"/></label><label>E-mail<input name="email" type="email" defaultValue={editingEmployee?.email || ""} placeholder="nome@empresa.com"/></label><label>Cargo<input name="job_title" required defaultValue={editingEmployee?.job_title || ""} placeholder="Cargo ou função"/></label><label>Departamento<select name="department" defaultValue={editingEmployee?.department?.toString() || ""}><option value="">Sem departamento</option>{departments.filter(d=>d.is_active).map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label><label>Unidade<select name="unit" defaultValue={editingEmployee?.unit?.toString() || ""}><option value="">Sem unidade</option>{units.filter(u=>u.is_active).map(u=><option key={u.id} value={u.id}>{u.name}</option>)}</select></label><label>Data de nascimento<input name="birth_date" type="date" defaultValue={editingEmployee?.birth_date || ""}/></label><label>Data de admissão<input name="hire_date" type="date" required defaultValue={editingEmployee?.hire_date || ""}/></label><label>Carga horária semanal<input name="weekly_hours" type="number" min="1" max="44" step="0.5" defaultValue={editingEmployee?.weekly_hours ?? "44"} required/></label><label>Entrada prevista<input name="work_start_time" type="time" defaultValue={editingEmployee?.work_start_time?.slice(0,5) || "08:00"} required/></label><label>Jornada diária (minutos)<input name="daily_work_minutes" type="number" min="60" max="720" defaultValue={editingEmployee?.daily_work_minutes ?? 480} required/></label><label>Tolerância de atraso (minutos)<input name="tolerance_minutes" type="number" min="0" max="60" defaultValue={editingEmployee?.tolerance_minutes ?? 10} required/></label><label>Escala de trabalho<select name="work_schedule" defaultValue={editingEmployee?.work_schedule?.toString() || ""}><option value="">Jornada padrão (segunda a sexta)</option>{workSchedules.filter(sc=>sc.is_active).map(sc=><option key={sc.id} value={sc.id}>{sc.name} · {sc.schedule_type==="12x36"?"12x36":sc.schedule_type==="custom"?"Personalizada":"Fixa"}</option>)}</select></label><label>Data de referência (somente 12x36)<input name="schedule_cycle_anchor" type="date" defaultValue={editingEmployee?.schedule_cycle_anchor || ""}/></label>{editingEmployee && <label>Situação<select name="is_active" defaultValue={editingEmployee.is_active ? "true" : "false"}><option value="true">Ativo</option><option value="false">Inativo</option></select></label>}</div><div className="modal-actions"><button type="button" className="secondary" onClick={()=>{setShowEmployeeForm(false);setEditingEmployee(null);}}>Cancelar</button><button className="primary" disabled={loading}>{loading ? "Salvando..." : editingEmployee ? "Salvar alterações" : "Salvar colaborador"}</button></div></form></div>}{monthlyDetailEmployee && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget){setMonthlyDetailEmployee(null);setMonthlyDetail(null);}}}><section className="modal attendance-detail-modal"><div className="modal-heading"><div><span className="eyebrow">CONTROLE DE JORNADA · ESPELHO INDIVIDUAL</span><h2>{monthlyDetailEmployee.full_name}</h2><p className="muted">Matrícula {monthlyDetailEmployee.employee_number} · Competência {monthlyMonth}</p></div><button type="button" className="icon-button" onClick={()=>{setMonthlyDetailEmployee(null);setMonthlyDetail(null);}}><X/></button></div>{loadingMonthlyDetail ? <div className="empty-state"><Clock3 size={28}/><strong>Carregando espelho...</strong></div> : monthlyDetail ? <><div className="stats-grid attendance-report-totals detail-totals"><article className="stat-card"><small>HORAS APURADAS</small><strong>{formatMinutes(monthlyDetail.totals.worked_minutes)}</strong><span className="stat-foot">{monthlyDetail.totals.complete_days} dias completos</span></article><article className="stat-card"><small>DIAS INCOMPLETOS</small><strong>{monthlyDetail.totals.incomplete_days}</strong><span className="stat-foot">Exigem conferência</span></article><article className="stat-card"><small>ATRASOS</small><strong>{formatMinutes(monthlyDetail.totals.delay_minutes)}</strong><span className="stat-foot">Após tolerância</span></article><article className="stat-card"><small>HORAS EXTRAS</small><strong>{formatMinutes(monthlyDetail.totals.overtime_minutes)}</strong><span className="stat-foot">Conforme jornada</span></article><article className="stat-card"><small>AJUSTES</small><strong>{monthlyDetail.totals.adjustment_minutes>=0?"+":"−"}{formatMinutes(Math.abs(monthlyDetail.totals.adjustment_minutes))}</strong><span className="stat-foot">Lançamentos manuais</span></article><article className="stat-card"><small>SALDO DO BANCO</small><strong>{monthlyDetail.totals.bank_balance_minutes>=0?"+":"−"}{formatMinutes(Math.abs(monthlyDetail.totals.bank_balance_minutes))}</strong><span className="stat-foot">Apuração + ajustes</span></article></div><div className="table-wrap attendance-detail-table"><table><thead><tr><th>DATA</th><th>ESCALA</th><th>ENTRADA</th><th>INÍCIO INTERVALO</th><th>FIM INTERVALO</th><th>SAÍDA</th><th>TRABALHADO</th><th>ATRASO</th><th>EXTRA</th><th>AJUSTE</th><th>SALDO</th><th>SITUAÇÃO</th></tr></thead><tbody>{monthlyDetail.days.map(day=><tr key={day.date}><td>{formatDate(day.date)}</td><td>{day.schedule_name}</td><td>{day.clock_in || "—"}</td><td>{day.break_start || "—"}</td><td>{day.break_end || "—"}</td><td>{day.clock_out || "—"}</td><td>{day.worked_minutes?formatMinutes(day.worked_minutes):"—"}</td><td>{day.delay_minutes?formatMinutes(day.delay_minutes):"—"}</td><td>{day.overtime_minutes?formatMinutes(day.overtime_minutes):"—"}</td><td>{day.adjustment_minutes?(day.adjustment_minutes>0?"+":"−")+formatMinutes(Math.abs(day.adjustment_minutes)):"—"}</td><td>{day.bank_balance_minutes?(day.bank_balance_minutes>0?"+":"−")+formatMinutes(Math.abs(day.bank_balance_minutes)):"—"}</td><td><span className={day.status==="Completo"?"status active-status":day.status==="Incompleto"?"status-pill warning":"status"}>{day.closed?day.status+" · Fechado":day.status}</span></td></tr>)}</tbody></table></div><div className="table-footer">{monthlyDetail.calculation_note}<span>Jornada prevista: {formatMinutes(monthlyDetail.totals.expected_minutes)}</span></div></> : <div className="empty-state"><Clock3 size={28}/><strong>Não foi possível carregar os dados</strong></div>}<div className="modal-actions">{monthlyReview?.reviewed ? <span className="status active-status">Conferido pelo RH · {monthlyReview.reviewed_by} · {formatDateTime(monthlyReview.reviewed_at || "")}</span> : <button type="button" className="primary" disabled={savingMonthlyReview || !monthlyDetail} onClick={confirmMonthlyAttendanceReview}>{savingMonthlyReview ? "Registrando..." : "Confirmar conferência RH"}</button>}<button type="button" className="primary" onClick={exportAttendanceDetailPdf}><Download size={16}/> Exportar PDF</button><button type="button" className="secondary" onClick={()=>{setMonthlyDetailEmployee(null);setMonthlyDetail(null);}}>Fechar espelho</button></div></section></div>}</div>;
}