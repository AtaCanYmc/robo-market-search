import React, { useEffect, useRef, useState } from 'react';
import {
  Search,
  Bell,
  Layers,
  ShoppingBag,
  Terminal,
  PanelLeftClose,
  PanelLeft,
  Sun,
  Moon,
  Activity,
  X,
} from 'lucide-react';
import { useTheme } from '../context/ThemeContext';

interface DesktopSidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  apiOnline?: boolean | null;
  onOpenServerModal?: () => void;
  attemptCount?: number;
  unreadCount?: number;
  mobileOpen: boolean;
  onMobileClose: () => void;
}

export const DesktopSidebar: React.FC<DesktopSidebarProps> = ({
  activeTab,
  setActiveTab,
  collapsed,
  onToggleCollapse,
  apiOnline,
  onOpenServerModal,
  unreadCount = 0,
  mobileOpen,
  onMobileClose,
}) => {
  const { theme, toggleTheme, lang, toggleLang, t } = useTheme();
  const [mobile, setMobile] = useState(() => matchMedia('(max-width: 760px)').matches);
  const ref = useRef<HTMLElement>(null);
  const compact = collapsed && !mobile;
  useEffect(() => {
    const media = matchMedia('(max-width: 760px)');
    const sync = () => setMobile(media.matches);
    media.addEventListener('change', sync);
    return () => media.removeEventListener('change', sync);
  }, []);
  useEffect(() => {
    if (!mobile || !mobileOpen) return;
    const previous = document.activeElement as HTMLElement | null;
    const panel = ref.current!;
    const controls = () => [...panel.querySelectorAll<HTMLElement>('button:not(:disabled), a[href]')];
    controls()[0]?.focus();
    const trap = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        onMobileClose();
      }
      if (event.key !== 'Tab') return;
      const items = controls();
      const first = items[0],
        last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last?.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first?.focus();
      }
    };
    panel.addEventListener('keydown', trap);
    return () => {
      panel.removeEventListener('keydown', trap);
      previous?.focus();
    };
  }, [mobile, mobileOpen, onMobileClose]);

  const navItems = [
    { id: 'search', label: t('navSearch'), icon: Search, number: '01' },
    { id: 'batch', label: t('navBatch'), icon: Layers, number: '02' },
    { id: 'optimizer', label: t('navOptimizer'), icon: ShoppingBag, number: '03' },
    { id: 'agent', label: t('navAgent'), icon: Terminal, number: '04' },
    { id: 'watchlist', label: t('navWatchlist'), icon: Bell, number: '05' },
    { id: 'provider-health', label: t('navProviderHealth'), icon: Activity, number: '06' },
  ];
  return (
    <aside
      ref={ref}
      id="workspace-navigation"
      className={`app-sidebar ${compact ? 'is-collapsed' : ''}`}
      hidden={mobile && !mobileOpen}
      role={mobile ? 'dialog' : undefined}
      aria-modal={mobile ? true : undefined}
      aria-label={lang === 'tr' ? 'Çalışma alanı menüsü' : 'Workspace menu'}
    >
      <div className="sidebar-brand" data-tauri-drag-region>
        {!compact && (
          <div className="app-wordmark">
            robo<span>/</span>market<small>search</small>
          </div>
        )}
        <button
          type="button"
          className="icon-button window-no-drag"
          onClick={mobile ? onMobileClose : onToggleCollapse}
          aria-label={
            mobile
              ? lang === 'tr'
                ? 'Menüyü kapat'
                : 'Close menu'
              : compact
              ? t('sidebarExpand')
              : t('sidebarCollapse')
          }
          aria-expanded={!compact}
          aria-controls="sidebar-views"
        >
          {mobile ? <X size={18} /> : compact ? <PanelLeft size={18} /> : <PanelLeftClose size={18} />}
        </button>
      </div>
      <nav
        id="sidebar-views"
        className="sidebar-views"
        aria-label={lang === 'tr' ? 'Çalışma araçları' : 'Workspace tools'}
      >
        {!compact && <p className="section-caption">{lang === 'tr' ? 'Çalışma alanı' : 'Workspace'}</p>}
        {navItems.map(({ id, label, icon: Icon, number }) => (
          <button
            key={id}
            type="button"
            className={`sidebar-item ${activeTab === id ? 'is-active' : ''}`}
            onClick={() => setActiveTab(id)}
            aria-label={label}
            aria-current={activeTab === id ? 'page' : undefined}
            title={compact ? label : undefined}
          >
            <Icon size={17} aria-hidden="true" />
            {!compact && (
              <>
                <span className="sidebar-item-label">{label}</span>
                <span className="sidebar-index">{number}</span>
              </>
            )}
            {id === 'watchlist' && unreadCount > 0 && <span className="unread-count">{unreadCount}</span>}
          </button>
        ))}
      </nav>
      {!compact && (
        <div className="sidebar-note">
          <span className="section-caption">
            {lang === 'tr' ? 'Parçadan projeye.' : 'From part to project.'}
          </span>
          <p>{lang === 'tr' ? 'Bul, karşılaştır. Projene devam et.' : 'Find, compare. Keep building.'}</p>
        </div>
      )}
      <div className="sidebar-bottom">
        <button
          className="sidebar-connection"
          type="button"
          onClick={onOpenServerModal}
          aria-label={`${t('systemStatus')}: ${t(
            apiOnline === true ? 'systemOnline' : apiOnline === false ? 'systemOffline' : 'connecting'
          )}`}
          title={t('serverModalReopenTooltip')}
        >
          <Activity size={17} aria-hidden="true" />
          {!compact && (
            <span>
              {t(apiOnline === true ? 'systemOnline' : apiOnline === false ? 'systemOffline' : 'connecting')}
            </span>
          )}
        </button>
        <div className="sidebar-utilities">
          <button
            className="utility-button"
            type="button"
            onClick={toggleLang}
            aria-label={lang === 'tr' ? 'Switch language to English' : 'Dili Türkçe yap'}
          >
            {lang.toUpperCase()}
          </button>
          <button
            className="icon-button"
            type="button"
            onClick={toggleTheme}
            aria-label={
              theme === 'dark'
                ? lang === 'tr'
                  ? 'Açık temaya geç'
                  : 'Use light theme'
                : lang === 'tr'
                ? 'Koyu temaya geç'
                : 'Use dark theme'
            }
          >
            {theme === 'dark' ? <Sun size={17} /> : <Moon size={17} />}
          </button>
          {!compact && <span className="sidebar-version">{t('appVersion')}</span>}
        </div>
      </div>
    </aside>
  );
};
