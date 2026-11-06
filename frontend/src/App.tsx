import { useState } from 'react'
import { Activity, Bell, Building2, CalendarDays, ChevronDown, CircleHelp, FileText, LayoutDashboard, Menu, Settings, ShieldCheck, Users, Wallet, X } from 'lucide-react'

type NavItem = { label: string; icon: typeof LayoutDashboard; group: string }
const navigation: NavItem[] = [
  { label: 'Visão geral', icon: LayoutDashboard, group: 'PRINCIPAL' },
  { label: 'Empresas e unidades', icon: Building2, group: 'PLATAFORMA' },
  { label: 'Colaboradores', icon: Users, group: 'GESTÃO DE PESSOAS' },
  { label: 'Férias e afastamentos', icon: CalendarDays, group: 'GESTÃO DE PESSOAS' },
  { label: 'Ponto e frequência', icon: Activity, group: 'GESTÃO DE PESSOAS' },
  { label: 'Remuneração e benefícios', icon: Wallet, group: 'GESTÃO DE PESSOAS' },
  { label: 'Documentos', icon: FileText, group: 'GESTÃO DE PESSOAS' },
  { label: 'Configurações', icon: Settings, group: 'SISTEMA' },
]

export default function App() {
  const [active, setActive] = useState('Visão geral')
  const [menuOpen, setMenuOpen] = useState(false)
  const groups = [...new Set(navigation.map(item => item.group))]
  return (
    <div className="app-shell">
      <aside className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
        <div className="brand"><div className="brand-mark">M</div><div><strong>MARKYS <span>RH</span></strong><small>GESTÃO DE PESSOAS</small></div><button className="mobile-close" onClick={() => setMenuOpen(false)} aria-label="Fechar menu"><X size={19}/></button></div>
        <div className="workspace"><div className="workspace-icon"><ShieldCheck size={18}/></div><div><small>AMBIENTE</small><strong>Administração MARKYS</strong></div><ChevronDown size={15}/></div>
        <nav>{groups.map(group => <div className="nav-group" key={group}><p>{group}</p>{navigation.filter(item => item.group === group).map(item => { const Icon = item.icon; return <button key={item.label} className={`nav-item ${active === item.label ? 'active' : ''}`} onClick={() => { setActive(item.label); setMenuOpen(false) }}><Icon size={18}/><span>{item.label}</span></button> })}</div>)}</nav>
        <div className="sidebar-bottom"><div className="help-card"><CircleHelp size={19}/><div><strong>Precisa de ajuda?</strong><small>Acesse nossa central de suporte.</small></div></div><div className="profile"><div className="avatar">DM</div><div><strong>Administrador</strong><small>Plataforma MARKYS</small></div><ChevronDown size={16}/></div></div>
      </aside>
      {menuOpen && <button className="mobile-backdrop" onClick={() => setMenuOpen(false)} aria-label="Fechar menu"/>}
      <main className="main-area">
        <header className="topbar"><button className="menu-toggle" onClick={() => setMenuOpen(true)} aria-label="Abrir menu"><Menu/></button><div className="breadcrumb">Plataforma <span>/</span> <strong>{active}</strong></div><div className="top-actions"><span className="status"><i/> Ambiente de desenvolvimento</span><button className="icon-button" aria-label="Notificações"><Bell size={19}/><i/></button><div className="top-avatar">DM</div></div></header>
        <section className="page-content"><div className="welcome-row"><div><div className="eyebrow">QUINTA-FEIRA, 05 DE NOVEMBRO</div><h1>{active === 'Visão geral' ? 'Visão geral' : active}</h1><p>Acompanhe e gerencie sua operação de Recursos Humanos.</p></div><div className="date-chip"><CalendarDays size={17}/> Novembro de 2026</div></div>
          <div className="hero-card"><div className="hero-copy"><div className="hero-tag"><span/> PLATAFORMA DE GESTÃO DE PESSOAS</div><h2>Bem-vindo ao <em>MARKYS RH</em></h2><p>Sua gestão de pessoas começa aqui. Organize empresas, equipes e processos em um só lugar.</p><button onClick={() => setActive('Empresas e unidades')}>Conhecer plataforma <span>→</span></button></div><div className="hero-art"><div className="art-orbit orbit-one"/><div className="art-orbit orbit-two"/><div className="art-card card-main"><Users size={24}/><strong>Gestão integrada</strong><small>Pessoas no centro de tudo</small></div><div className="art-card card-mini"><Activity size={20}/><span>Visão inteligente</span></div><div className="art-dot dot-one"/><div className="art-dot dot-two"/></div></div>
          <div className="section-heading"><div><h3>Central de gestão</h3><p>Acesse os principais recursos da plataforma.</p></div><span>CONFIGURAÇÃO INICIAL</span></div>
          <div className="quick-grid"><button className="quick-card" onClick={() => setActive('Empresas e unidades')}><div className="quick-icon blue"><Building2/></div><strong>Empresas e unidades</strong><p>Cadastre e organize as empresas clientes.</p><span>Configurar <b>→</b></span></button><button className="quick-card" onClick={() => setActive('Colaboradores')}><div className="quick-icon green"><Users/></div><strong>Colaboradores</strong><p>Estruture os cadastros e vínculos de pessoas.</p><span>Explorar <b>→</b></span></button><button className="quick-card" onClick={() => setActive('Configurações')}><div className="quick-icon violet"><Settings/></div><strong>Configurações</strong><p>Prepare os parâmetros da plataforma.</p><span>Ajustar <b>→</b></span></button></div>
          <footer>© 2026 MARKYS RH <span>•</span> Gestão inteligente de Recursos Humanos</footer>
        </section>
      </main>
    </div>
  )
}
