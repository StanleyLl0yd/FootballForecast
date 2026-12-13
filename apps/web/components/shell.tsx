import Link from 'next/link';
import {ThemeToggle} from '@/components/theme-toggle';
import {LayoutDashboard,CalendarDays,ChartNoAxesCombined,Shield,FlaskConical,Star,CircleDot} from 'lucide-react';

const nav=[
  {href:'/dashboard',label:'Главная',icon:LayoutDashboard},
  {href:'/championship',label:'Чемпионат',icon:CalendarDays},
  {href:'/admin/analytics',label:'Прогнозы',icon:ChartNoAxesCombined},
  {href:'/admin/analytics?team=zenit',label:'Зенит',icon:Star},
  {href:'/models',label:'Модели и точность',icon:FlaskConical},
  {href:'/admin',label:'Администрирование',icon:Shield},
];

export function Shell({children}:{children:React.ReactNode}) {
  return <div className="application">
    <aside className="sidebar">
      <Link href="/dashboard" className="brand"><span className="logo-mark">F<span>F</span></span>
        <span><strong>FOOTBALL</strong><small>FORECAST</small></span></Link>
      <div className="workspace-label">ФУТБОЛЬНАЯ АНАЛИТИКА</div>
      <nav className="navigation" aria-label="Основная навигация">{nav.map(({href,label,icon:Icon})=>
        <Link key={href} href={href}><Icon size={17} strokeWidth={1.8} aria-hidden="true"/><span>{label}</span></Link>)}
      </nav>
      <div className="sidebar-bottom"><span className="secure-label">Прогнозы доступны владельцу</span>
        <Link className="logout-button" href="/login">Вход через GitHub</Link></div>
    </aside>
    <div className="main-area"><header className="topbar">
      <span><CircleDot size={15} className="accent-dot"/> РПЛ · Сезон 2026/27</span>
      <span className="topbar-actions">Время МСК <ThemeToggle/></span></header>
      <main className="content">{children}</main>
    </div>
  </div>;
}
