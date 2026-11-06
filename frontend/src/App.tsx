import { FormEvent, useEffect, useMemo, useState } from "react";
import { Activity, ArrowRight, Bell, Building2, CalendarDays, CheckCircle2, ChevronDown, CircleHelp, ClipboardList, FileText, LayoutDashboard, LogOut, Menu, Plus, Search, Settings, ShieldCheck, Users, X } from "lucide-react";

const API = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
type Company = { id: number; company: number; company_name: string; role: string };
type Employee = { id: number; employee_number: string; full_name: string; email: string; job_title: string; birth_date: string | null; hire_date: string; weekly_hours: string | number; is_active: boolean; department_name?: string; unit_name?: string };
type UserSession = { access: string; refresh: string };

async function request<T>(path: string, token?: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API}/api/${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers }
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = Object.values(data).flat().join(" ") || "Não foi possível concluir a operação.";
    throw new Error(String(message));
  }
  return data as T;
}

export default function App() {
  const [token, setToken] = useState<UserSession | null>(() => {
    const saved = localStorage.getItem("markys-rh-session");
    return saved ? JSON.parse(saved) as UserSession : null;
  });
  const [companies, setCompanies] = useState<Company[]>([]);
  const [companyId, setCompanyId] = useState<number | null>(null);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [page, setPage] = useState("Início");
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [search, setSearch] = useState("");
  const [showEmployeeForm, setShowEmployeeForm] = useState(false);
  const [mobileMenu, setMobileMenu] = useState(false);

  const activeCompany = companies.find(c => c.company === companyId);
  const visibleEmployees = useMemo(() => employees.filter(e => [e.full_name, e.employee_number, e.job_title].join(" ").toLowerCase().includes(search.toLowerCase())), [employees, search]);

  async function loadWorkspace(access: string) {
    const memberships = await request<Company[]>("me/companies/", access);
    setCompanies(memberships);
    if (memberships.length) {
      const id = memberships[0].company;
      setCompanyId(id);
      const rows = await request<Employee[]>(`companies/${id}/employees/`, access);
      setEmployees(rows);
    }
  }

  useEffect(() => {
    if (!token) return;
    loadWorkspace(token.access).catch(() => {
      localStorage.removeItem("markys-rh-session");
      setToken(null);
      setError("Sua sessão expirou. Entre novamente.");
    });
  }, [token?.access]);

  async function authenticate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setLoading(true);
    const form = new FormData(event.currentTarget);
    try {
      if (authMode === "register") {
        await request("auth/register-company/", undefined, { method: "POST", body: JSON.stringify({
          company_name: form.get("company_name"), document: form.get("document"), owner_name: form.get("owner_name"),
          email: form.get("email"), password: form.get("password"), password_confirm: form.get("password_confirm")
        }) });
      }
      const session = await request<UserSession>("auth/token/", undefined, { method: "POST", body: JSON.stringify({ username: form.get("email"), password: form.get("password") }) });
      localStorage.setItem("markys-rh-session", JSON.stringify(session)); setToken(session); setNotice(authMode === "register" ? "Empresa cadastrada com sucesso." : "Bem-vindo ao MARKYS RH.");
    } catch (err) { setError(err instanceof Error ? err.message : "Falha na autenticação."); }
    finally { setLoading(false); }
  }

  async function createEmployee(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (!token || !companyId) return;
    const form = new FormData(event.currentTarget);
    setLoading(true); setError("");
    try {
      await request(`companies/${companyId}/employees/`, token.access, { method: "POST", body: JSON.stringify({
        employee_number: form.get("employee_number"), full_name: form.get("full_name"), email: form.get("email"),
        job_title: form.get("job_title"), hire_date: form.get("hire_date"), birth_date: form.get("birth_date") || null,
        weekly_hours: form.get("weekly_hours")
      }) });
      const rows = await request<Employee[]>(`companies/${companyId}/employees/`, token.access);
      setEmployees(rows); setShowEmployeeForm(false); setNotice("Colaborador cadastrado com sucesso.");
    } catch (err) { setError(err instanceof Error ? err.message : "Não foi possível cadastrar."); }
    finally { setLoading(false); }
  }

  function logout() { localStorage.removeItem("markys-rh-session"); setToken(null); setCompanies([]); setEmployees([]); setCompanyId(null); setPage("Início"); }

  if (!token) return <main className="auth-shell"><section className="auth-brand"><div className="brand-mark"><Users size={25}/></div><span className="eyebrow">GESTÃO INTELIGENTE DE PESSOAS</span><h1>Seu RH mais simples.<br/><em>Sua empresa mais forte.</em></h1><p>Uma plataforma completa para organizar pessoas, rotinas e decisões em um só lugar.</p><div className="auth-points"><span><ShieldCheck size={17}/> Dados protegidos por empresa</span><span><CheckCircle2 size={17}/> Plano Starter com até 100 colaboradores</span></div><small>MARKYS RH · Recursos Humanos</small></section><section className="auth-panel"><form className="auth-card" onSubmit={authenticate}><div className="mini-brand"><span className="brand-mark"><Users size={20}/></span><strong>MARKYS <b>RH</b></strong></div><span className="eyebrow">{authMode === "login" ? "BEM-VINDO DE VOLTA" : "COMECE POR AQUI"}</span><h2>{authMode === "login" ? "Acesse sua conta" : "Cadastre sua empresa"}</h2><p className="muted">{authMode === "login" ? "Entre para acompanhar a gestão da sua equipe." : "Crie o acesso da sua empresa ao MARKYS RH."}</p>
      {authMode === "register" && <><label>Nome da empresa<input name="company_name" required placeholder="Ex.: Empresa Exemplo Ltda."/></label><label>CPF ou CNPJ<input name="document" required placeholder="Somente números ou com pontuação"/></label><label>Nome do responsável<input name="owner_name" required placeholder="Nome completo"/></label></>}
      <label>E-mail<input name="email" type="email" required placeholder="voce@empresa.com"/></label><label>Senha<input name="password" type="password" required minLength={8} placeholder="Mínimo de 8 caracteres"/></label>{authMode === "register" && <label>Confirme a senha<input name="password_confirm" type="password" required minLength={8} placeholder="Repita sua senha"/></label>}
      {error && <div className="alert error">{error}</div>}<button className="primary full" disabled={loading}>{loading ? "Aguarde..." : authMode === "login" ? "Entrar na plataforma" : "Criar minha conta"} <ArrowRight size={17}/></button><p className="switch-auth">{authMode === "login" ? "Ainda não tem uma conta?" : "Já possui uma conta?"} <button type="button" onClick={() => {setAuthMode(authMode === "login" ? "register" : "login");setError("");}}>{authMode === "login" ? "Cadastre sua empresa" : "Fazer login"}</button></p><small className="secure-note"><ShieldCheck size={14}/> Ambiente protegido · MARKYS</small></form></section></main>;

  const nav = [{name:"Início",icon:LayoutDashboard},{name:"Colaboradores",icon:Users},{name:"Departamentos",icon:Building2},{name:"Férias e afastamentos",icon:CalendarDays},{name:"Ponto e frequência",icon:Activity},{name:"Documentos",icon:FileText},{name:"Relatórios",icon:ClipboardList}];
  return <div className="app-shell"><aside className={mobileMenu ? "sidebar open" : "sidebar"}><div className="sidebar-brand"><span className="brand-mark"><Users size={21}/></span><span>MARKYS <b>RH</b><small>GESTÃO DE PESSOAS</small></span><button className="mobile-close" onClick={() => setMobileMenu(false)}><X/></button></div><div className="company-switch"><span className="company-icon"><Building2 size={18}/></span><span><small>EMPRESA ATUAL</small><strong>{activeCompany?.company_name || "Minha empresa"}</strong></span><ChevronDown size={15}/></div><span className="nav-caption">MENU PRINCIPAL</span><nav>{nav.map(item => <button key={item.name} className={page === item.name ? "nav-item active" : "nav-item"} onClick={() => {setPage(item.name);setMobileMenu(false);}}><item.icon size={18}/>{item.name}</button>)}</nav><div className="sidebar-bottom"><button className="nav-item"><Settings size={18}/> Configurações</button><button className="nav-item"><CircleHelp size={18}/> Ajuda e suporte</button><div className="plan-card"><span>SEU PLANO</span><strong>Starter</strong><div className="plan-track"><i style={{width:`${Math.min(100,employees.filter(e=>e.is_active).length)}%`}}/></div><small>{employees.filter(e=>e.is_active).length} de 100 colaboradores ativos</small></div><button className="profile" onClick={logout}><span className="avatar">RH</span><span><strong>Minha conta</strong><small>Sair da plataforma</small></span><LogOut size={17}/></button></div></aside><div className="main-area"><header className="topbar"><button className="menu-toggle" onClick={() => setMobileMenu(true)}><Menu/></button><div className="breadcrumb">MARKYS RH <span>/</span> {page}</div><div className="top-actions"><span className="online-dot">● Sistema online</span><button className="icon-button"><Bell size={19}/></button><span className="avatar">RH</span></div></header><main className="content"><div className="page-heading"><div><span className="eyebrow">PAINEL DE GESTÃO</span><h1>{page === "Início" ? "Visão geral" : page}</h1><p>Acompanhe as informações e atividades da sua empresa.</p></div>{page === "Colaboradores" && <button className="primary" onClick={() => setShowEmployeeForm(true)}><Plus size={17}/> Novo colaborador</button>}</div>{notice && <div className="alert success">{notice}<button onClick={() => setNotice("")}><X size={15}/></button></div>}{error && <div className="alert error">{error}<button onClick={() => setError("")}><X size={15}/></button></div>}
      {page === "Início" ? <><div className="welcome-card"><div><span className="eyebrow">BEM-VINDO AO MARKYS RH</span><h2>Gestão de pessoas com clareza e eficiência.</h2><p>Centralize as informações da equipe e acompanhe o crescimento da sua empresa.</p><button className="light-button" onClick={() => setPage("Colaboradores")}>Ver colaboradores <ArrowRight size={16}/></button></div><div className="welcome-art"><div className="art-circle"><Users size={66}/></div><span className="art-tag"><CheckCircle2 size={15}/> Tudo organizado</span></div></div><div className="stats-grid"><article className="stat-card"><span className="stat-icon blue"><Users/></span><small>COLABORADORES ATIVOS</small><strong>{employees.filter(e=>e.is_active).length}</strong><span className="stat-foot">de 100 disponíveis no Starter</span></article><article className="stat-card"><span className="stat-icon green"><Building2/></span><small>EMPRESA</small><strong className="stat-company">{activeCompany?.company_name || "—"}</strong><span className="stat-foot">Ambiente empresarial</span></article><article className="stat-card"><span className="stat-icon violet"><CalendarDays/></span><small>CADASTROS NA EQUIPE</small><strong>{employees.length}</strong><span className="stat-foot">Registros cadastrados</span></article></div><section className="panel"><div className="panel-heading"><div><h3>Comece a organizar seu RH</h3><p>Próximas etapas para configurar sua empresa.</p></div></div><div className="quick-grid"><button onClick={() => setPage("Colaboradores")}><Users/><span><strong>Cadastrar equipe</strong><small>Adicione seus colaboradores</small></span><ArrowRight/></button><button onClick={() => setPage("Departamentos")}><Building2/><span><strong>Organizar departamentos</strong><small>Estruture sua empresa</small></span><ArrowRight/></button><button onClick={() => setPage("Documentos")}><FileText/><span><strong>Documentos</strong><small>Centralize arquivos e registros</small></span><ArrowRight/></button></div></section></> : page === "Colaboradores" ? <section className="panel"><div className="panel-heading"><div><h3>Equipe cadastrada</h3><p>Gerencie os colaboradores vinculados à sua empresa.</p></div><div className="search-box"><Search size={17}/><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Buscar colaborador..."/></div></div><div className="table-wrap"><table><thead><tr><th>COLABORADOR</th><th>MATRÍCULA</th><th>CARGO</th><th>DEPARTAMENTO</th><th>STATUS</th></tr></thead><tbody>{visibleEmployees.map(e=><tr key={e.id}><td><div className="person-cell"><span className="avatar">{e.full_name.split(" ").slice(0,2).map(n=>n[0]).join("").toUpperCase()}</span><span><strong>{e.full_name}</strong><small>{e.email || "E-mail não informado"}</small></span></div></td><td>{e.employee_number || "—"}</td><td>{e.job_title || "—"}</td><td>{e.department_name || "—"}</td><td><span className={e.is_active ? "status active-status" : "status"}>{e.is_active ? "Ativo" : "Inativo"}</span></td></tr>)}</tbody></table>{visibleEmployees.length === 0 && <div className="empty-state"><Users size={30}/><strong>Nenhum colaborador encontrado</strong><span>Cadastre um novo colaborador ou ajuste sua busca.</span></div>}</div><div className="table-footer">Exibindo {visibleEmployees.length} de {employees.length} colaboradores <span>Limite Starter: 100 ativos</span></div></section> : <section className="panel placeholder"><span className="stat-icon blue"><ClipboardList/></span><h3>Módulo em preparação</h3><p>Esta área faz parte do planejamento do MARKYS RH e será liberada nas próximas etapas.</p></section>}</main><footer>© {new Date().getFullYear()} MARKYS RH <span>Desenvolvido por MARKYS</span></footer></div>
    {showEmployeeForm && <div className="modal-backdrop" onMouseDown={e=>{if(e.target===e.currentTarget)setShowEmployeeForm(false);}}><form className="modal" onSubmit={createEmployee}><div className="modal-heading"><div><span className="eyebrow">GESTÃO DE PESSOAS</span><h2>Novo colaborador</h2></div><button type="button" className="icon-button" onClick={()=>setShowEmployeeForm(false)}><X/></button></div><div className="form-grid"><label>Nome completo<input name="full_name" required placeholder="Nome do colaborador"/></label><label>Matrícula<input name="employee_number" required placeholder="Ex.: 0001"/></label><label>E-mail<input name="email" type="email" placeholder="nome@empresa.com"/></label><label>Cargo<input name="job_title" required placeholder="Cargo ou função"/></label><label>Data de nascimento<input name="birth_date" type="date"/></label><label>Data de admissão<input name="hire_date" type="date" required/></label><label>Carga horária semanal<input name="weekly_hours" type="number" min="1" max="44" step="0.5" defaultValue="44" required/></label></div><div className="modal-actions"><button type="button" className="secondary" onClick={()=>setShowEmployeeForm(false)}>Cancelar</button><button className="primary" disabled={loading}>{loading ? "Salvando..." : "Salvar colaborador"}</button></div></form></div>}</div>;
}