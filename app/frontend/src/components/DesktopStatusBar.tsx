import React from 'react';
import { useTheme } from '../context/ThemeContext';
interface DesktopStatusBarProps {
  apiOnline?: boolean | null;
  attemptCount?: number;
  onOpenServerModal?: () => void;
}
export const DesktopStatusBar: React.FC<DesktopStatusBarProps> = ({ apiOnline, onOpenServerModal }) => {
  const { t, lang } = useTheme();
  return (
    <footer className="app-statusbar">
      <button type="button" onClick={onOpenServerModal}>
        <span className={`connection-mark ${apiOnline === true ? 'online' : ''}`} aria-hidden="true" />
        {t(apiOnline === true ? 'systemOnline' : apiOnline === false ? 'systemOffline' : 'connecting')}
      </button>
      <span className="statusbar-note">
        {lang === 'tr'
          ? 'Fiyat, stok ve kargoyu mağazada doğrulayın.'
          : 'Confirm price, stock and shipping at the store.'}
      </span>
      <span className="statusbar-shortcut">Ctrl / ⌘ K</span>
    </footer>
  );
};
