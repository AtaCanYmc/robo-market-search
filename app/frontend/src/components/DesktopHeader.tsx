import React from 'react';
import { Menu, Search } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';

interface DesktopHeaderProps {
  activeTab: string;
  onQuickSearchFocus: () => void;
  apiOnline?: boolean | null;
  onOpenMenu: () => void;
  mobileOpen: boolean;
}
export const DesktopHeader: React.FC<DesktopHeaderProps> = ({
  activeTab,
  onQuickSearchFocus,
  onOpenMenu,
  mobileOpen,
}) => {
  const { t, lang } = useTheme();
  const titles: Record<string, string> = {
    search: t('navSearch'),
    batch: t('navBatch'),
    optimizer: t('navOptimizer'),
    agent: t('navAgent'),
    watchlist: t('navWatchlist'),
    'provider-health': t('navProviderHealth'),
  };
  return (
    <header className="app-header window-drag-region" data-tauri-drag-region>
      <div className="header-location">
        <button
          type="button"
          className="icon-button mobile-menu-trigger window-no-drag"
          onClick={onOpenMenu}
          aria-expanded={mobileOpen}
          aria-controls="workspace-navigation"
          aria-label={lang === 'tr' ? 'Menüyü aç' : 'Open menu'}
        >
          <Menu size={20} />
        </button>
        <span className="workspace-label">{lang === 'tr' ? 'Atölye' : 'Workshop'}</span>
        <span className="breadcrumb-slash" aria-hidden="true">
          /
        </span>
        <span className="current-view">{titles[activeTab]}</span>
      </div>
      <div className="header-actions">
        <button
          type="button"
          className="quick-search window-no-drag"
          onClick={onQuickSearchFocus}
          aria-label={t('quickSearchPlaceholder')}
        >
          <Search size={16} aria-hidden="true" />
          <span>{lang === 'tr' ? 'Parça ara' : 'Find a part'}</span>
          <kbd>Ctrl / ⌘ K</kbd>
        </button>
        <a
          className="header-source window-no-drag"
          href="https://github.com/AtaCanYmc/robo-market-search/tree/main/docs"
          target="_blank"
          rel="noreferrer"
        >
          {lang === 'tr' ? 'Rehber' : 'Guide'} <span aria-hidden="true">↗</span>
        </a>
      </div>
    </header>
  );
};
