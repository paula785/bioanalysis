import { useEffect, useState } from 'react';
import { NavLink, Route, Routes, useLocation, Link } from 'react-router-dom';
import {
  Activity,
  ArrowUpRight,
  BookOpen,
  ChevronLeft,
  Dna,
  FlaskConical,
  GitBranch,
  Home,
  Info,
  Menu,
  Moon,
  Sun,
} from 'lucide-react';
import { Modal, Notice } from './components/ui';
import { useStudio } from './state';
import { Analyze } from './features/Analyze';
import { AiChat } from './features/AiChat';
import { Explorer } from './features/Explorer';
import { About, Methods, Overview } from './features/Pages';
import styles from './App.module.css';

const navigation = [
  { to: '/', title: 'Overview', icon: Home },
  { to: '/analyze', title: 'Analyze', icon: FlaskConical },
  { to: '/gene-explorer', title: 'Gene Explorer', icon: GitBranch },
  { to: '/methods', title: 'Methods & Models', icon: BookOpen },
  { to: '/about', title: 'About', icon: Info },
];

function Navigation({ close, collapsed = false }: { close?: () => void; collapsed?: boolean }) {
  return (
    <nav aria-label="Main navigation" className={styles.navigation}>
      {navigation.map(({ to, title, icon: Icon }) => (
        <NavLink
          to={to}
          end={to === '/'}
          key={to}
          onClick={close}
          title={collapsed ? title : undefined}
          className={({ isActive }) => `${styles.navLink} ${isActive ? styles.active : ''}`}
        >
          <Icon size={18} aria-hidden="true" />
          <span className={collapsed ? 'sr-only' : ''}>{title}</span>
        </NavLink>
      ))}
    </nav>
  );
}

export function App() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem('genomeLensTheme') === 'dark' ? 'dark' : 'light';
    } catch {
      return 'light';
    }
  });
  const { readiness, connectionError, refresh } = useStudio();
  const location = useLocation();
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem('genomeLensTheme', theme);
    } catch {
      /* Preferences are optional. */
    }
  }, [theme]);
  useEffect(() => {
    document.getElementById('main')?.focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  }, [location.pathname]);
  const ready = readiness
    ? Object.values(readiness.capabilities).filter((c) => c.state === 'ready').length
    : 0;
  const current =
    navigation.find((item) => item.to !== '/' && location.pathname.startsWith(item.to))?.title ||
    'Overview';
  return (
    <div className={`${styles.app} ${collapsed ? styles.collapsed : ''}`}>
      <a className="skip-link" href="#main">
        Skip to workspace
      </a>
      <aside className={styles.sidebar} aria-label="Studio sidebar">
        <Link to="/" className={styles.brand}>
          <span className={styles.brandMark}>
            <Dna size={25} />
          </span>
          <span className={collapsed ? 'sr-only' : styles.brandName}>
            GenomeLens<small>RESEARCH STUDIO</small>
          </span>
        </Link>
        <div className={styles.sidebarLabel}>{collapsed ? 'LAB' : 'WORKSPACE'}</div>
        <Navigation collapsed={collapsed} />
        <div className={styles.sidebarBottom}>
          {!collapsed && (
            <div className={styles.localCard}>
              <span className={styles.dot} />
              <strong>Local workspace</strong>
              <p>Your sequences stay in this session. Export only when you choose.</p>
              <span className={styles.version}>VERSION 3.1</span>
            </div>
          )}
          <button
            className={styles.collapseButton}
            onClick={() => setCollapsed(!collapsed)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-expanded={!collapsed}
          >
            <ChevronLeft className={collapsed ? styles.rotated : ''} size={16} />
            {!collapsed && 'Collapse sidebar'}
          </button>
        </div>
      </aside>
      <div className={styles.workspace}>
        <header className={styles.topbar}>
          <div className={styles.breadcrumb}>
            <button
              className={`icon-button ${styles.mobileMenu}`}
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={20} />
            </button>
            <span>Workspace</span>
            <span className={styles.divider}>/</span>
            <strong>{current}</strong>
          </div>
          <div className={styles.topActions}>
            <span className={styles.systemStatus}>
              <span className={`${styles.dot} ${connectionError ? styles.offline : ''}`} />
              {connectionError
                ? 'API unavailable'
                : readiness
                  ? `${ready} engines ready`
                  : 'Connecting'}
            </span>
            <button
              className="icon-button"
              onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}
              aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
            >
              {theme === 'light' ? <Moon size={17} /> : <Sun size={17} />}
            </button>
            <a className={styles.docsLink} href="/api/docs" target="_blank" rel="noreferrer">
              API docs <ArrowUpRight size={13} />
            </a>
          </div>
        </header>
        <main id="main" tabIndex={-1} className={styles.main}>
          {connectionError && (
            <Notice error>
              {connectionError}{' '}
              <button className="text-button" onClick={() => void refresh()}>
                Reconnect
              </button>
            </Notice>
          )}
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/analyze" element={<Analyze />} />
            <Route path="/analyze/:module" element={<Analyze />} />
            <Route path="/gene-explorer" element={<Explorer />} />
            <Route path="/methods" element={<Methods />} />
            <Route path="/learn" element={<Methods learning />} />
            <Route path="/about" element={<About />} />
            <Route
              path="*"
              element={
                <div className="page-heading">
                  <h1>Workspace not found</h1>
                  <p>Choose a tool from the navigation.</p>
                  <Link className="button primary" to="/">
                    Return to overview
                  </Link>
                </div>
              }
            />
          </Routes>
        </main>
        <footer className={styles.footer}>
          <span>
            <Activity size={12} /> Built for exploration. Research use only.
          </span>
          <span>
            GenomeLens <span className={styles.footerDivider}>/</span> v3.1.0
          </span>
        </footer>
      </div>
      <AiChat />
      <Modal
        open={mobileOpen}
        onOpenChange={setMobileOpen}
        title="GenomeLens"
        description="Navigate your research workspace."
      >
        <Navigation close={() => setMobileOpen(false)} />
      </Modal>
    </div>
  );
}
