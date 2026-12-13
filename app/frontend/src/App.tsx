import React, { useState, useEffect, useCallback, useRef } from 'react';
import { DesktopSidebar } from './components/DesktopSidebar';
import { DesktopHeader } from './components/DesktopHeader';
import { DesktopStatusBar } from './components/DesktopStatusBar';
import { SearchTab } from './components/SearchTab';
import { BatchSearchTab } from './components/BatchSearchTab';
import { CartOptimizerTab } from './components/CartOptimizerTab';
import { AgentTab } from './components/AgentTab';
import { ProviderHealthTab } from './components/ProviderHealthTab';
import { WatchlistTab } from './components/WatchlistTab';
import { ServerStatusModal } from './components/ServerStatusModal';
import { ProviderCatalogProvider } from './context/ProviderContext';
import { ThemeProvider, useTheme } from './context/ThemeContext';
import { api, watchApi } from './services/api';
import type { WatchNotification } from './types';

const MainContent: React.FC = () => {
  const [activeTab, setActiveTab] = useState('search');
  const [notifications, setNotifications] = useState<WatchNotification[]>([]);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(
    () => localStorage.getItem('ROBO_SIDEBAR_COLLAPSED') === 'true'
  );
  const [mobileOpen, setMobileOpen] = useState(false);
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isChecking, setIsChecking] = useState(false);
  const [attemptCount, setAttemptCount] = useState(0);
  const previousHealth = useRef<boolean | null>(null);
  const healthPending = useRef(false);
  const healthController = useRef<AbortController | null>(null);
  const contentRef = useRef<HTMLElement>(null);
  const { t, lang } = useTheme();
  const closeMobile = useCallback(() => setMobileOpen(false), []);
  const navigate = useCallback((tab: string) => {
    setActiveTab(tab);
    setMobileOpen(false);
    requestAnimationFrame(() => {
      contentRef.current?.scrollTo(0, 0);
      contentRef.current?.focus();
    });
  }, []);

  useEffect(() => {
    let active = true;
    const load = () =>
      void watchApi
        .notifications()
        .then((items) => {
          if (active) setNotifications(items);
        })
        .catch(() => {});
    load();
    const timer = window.setInterval(load, 30_000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [activeTab]);

  const readNotification = async (id: number) => {
    await watchApi.read(id);
    setNotifications((items) => items.map((item) => (item.id === id ? { ...item, is_read: true } : item)));
  };
  const unreadCount = notifications.filter((item) => !item.is_read).length;
  const toggleSidebar = useCallback(() => {
    if (matchMedia('(max-width: 760px)').matches) {
      setMobileOpen((prev) => !prev);
      return;
    }
    setSidebarCollapsed((prev) => {
      localStorage.setItem('ROBO_SIDEBAR_COLLAPSED', String(!prev));
      return !prev;
    });
  }, []);
  const handleQuickSearchFocus = useCallback(() => {
    setActiveTab('search');
    setMobileOpen(false);
    requestAnimationFrame(() => window.dispatchEvent(new CustomEvent('robo:focus-search')));
  }, []);

  const checkHealth = useCallback(async () => {
    if (healthPending.current) return;
    healthPending.current = true;
    setIsChecking(true);
    const controller = new AbortController();
    healthController.current = controller;
    const timeout = window.setTimeout(() => controller.abort(), 10000);
    try {
      await api.checkHealth(controller.signal);
      if (previousHealth.current !== true) window.dispatchEvent(new Event('robo:api-online'));
      previousHealth.current = true;
      setApiOnline(true);
    } catch {
      if (!controller.signal.aborted || healthController.current === controller) {
        if (previousHealth.current !== false) setIsModalOpen(true);
        previousHealth.current = false;
        setApiOnline(false);
        setAttemptCount((prev) => prev + 1);
      }
    } finally {
      clearTimeout(timeout);
      if (healthController.current === controller) {
        healthPending.current = false;
        setIsChecking(false);
      }
    }
  }, []);
  useEffect(() => {
    void checkHealth();
    return () => {
      healthController.current?.abort();
      healthController.current = null;
      healthPending.current = false;
    };
  }, [checkHealth]);
  useEffect(() => {
    if (apiOnline !== false) return;
    const timer = window.setInterval(() => void checkHealth(), 5000);
    return () => clearInterval(timer);
  }, [apiOnline, checkHealth]);
  useEffect(() => {
    const handle = (event: KeyboardEvent) => {
      if (!(event.metaKey || event.ctrlKey) || document.querySelector('dialog[open]')) return;
      const views: Record<string, string> = {
        '1': 'search',
        '2': 'batch',
        '3': 'optimizer',
        '4': 'agent',
        '5': 'watchlist',
        '6': 'provider-health',
      };
      if (views[event.key]) {
        event.preventDefault();
        navigate(views[event.key]);
      } else if (event.key.toLowerCase() === 'b') {
        event.preventDefault();
        toggleSidebar();
      } else if (event.key.toLowerCase() === 'k') {
        event.preventDefault();
        handleQuickSearchFocus();
      }
    };
    window.addEventListener('keydown', handle);
    return () => window.removeEventListener('keydown', handle);
  }, [navigate, toggleSidebar, handleQuickSearchFocus]);

  return (
    <div className="app-shell">
      <a className="app-skip-link" href="#workspace-main">
        {lang === 'tr' ? 'İçeriğe geç' : 'Skip to content'}
      </a>
      {mobileOpen && (
        <button
          className="mobile-nav-backdrop"
          type="button"
          onClick={closeMobile}
          tabIndex={-1}
          aria-label={lang === 'tr' ? 'Menüyü kapat' : 'Close menu'}
        />
      )}
      <DesktopSidebar
        activeTab={activeTab}
        setActiveTab={navigate}
        collapsed={sidebarCollapsed}
        onToggleCollapse={toggleSidebar}
        apiOnline={apiOnline}
        onOpenServerModal={() => {
          setMobileOpen(false);
          setIsModalOpen(true);
        }}
        unreadCount={unreadCount}
        mobileOpen={mobileOpen}
        onMobileClose={closeMobile}
      />
      <div className="app-frame" inert={mobileOpen ? true : undefined}>
        <DesktopHeader
          activeTab={activeTab}
          onQuickSearchFocus={handleQuickSearchFocus}
          onOpenMenu={() => setMobileOpen(true)}
          mobileOpen={mobileOpen}
        />
        <main ref={contentRef} id="workspace-main" tabIndex={-1} className="app-workspace selectable-text">
          <div className="workspace-content" data-view={activeTab}>
            {activeTab === 'search' && <SearchTab />}
            {activeTab === 'batch' && <BatchSearchTab />}
            {activeTab === 'optimizer' && <CartOptimizerTab />}
            {activeTab === 'agent' && <AgentTab />}
            {activeTab === 'provider-health' && <ProviderHealthTab />}
            {activeTab === 'watchlist' && (
              <WatchlistTab notifications={notifications} onRead={readNotification} />
            )}
            {activeTab !== 'watchlist' && unreadCount > 0 && (
              <button className="notification-link" type="button" onClick={() => navigate('watchlist')}>
                <span role="status">
                  {t('watchUnread')} · {unreadCount}
                </span>
              </button>
            )}
          </div>
        </main>
        <DesktopStatusBar apiOnline={apiOnline} onOpenServerModal={() => setIsModalOpen(true)} />
      </div>
      <ServerStatusModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onRetry={checkHealth}
        isChecking={isChecking}
        apiOnline={apiOnline}
        attemptCount={attemptCount}
        justConnected={false}
      />
    </div>
  );
};
export const App: React.FC = () => (
  <ThemeProvider>
    <ProviderCatalogProvider><MainContent /></ProviderCatalogProvider>
  </ThemeProvider>
);
export default App;
