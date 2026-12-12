import React, { useState, useEffect, useRef } from 'react';
import { X, RefreshCw } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
export interface ServerStatusModalProps {
  isOpen: boolean;
  onClose: () => void;
  onRetry: () => void;
  isChecking: boolean;
  apiOnline: boolean | null;
  attemptCount: number;
  justConnected: boolean;
}
export const ServerStatusModal: React.FC<ServerStatusModalProps> = ({
  isOpen,
  onClose,
  onRetry,
  isChecking,
  apiOnline,
  attemptCount,
}) => {
  const { t, lang } = useTheme();
  const dialog = useRef<HTMLDialogElement>(null);
  const [copyStatus, setCopyStatus] = useState('');
  useEffect(() => {
    if (isOpen && !dialog.current?.open) dialog.current?.showModal();
    if (!isOpen && dialog.current?.open) dialog.current?.close();
  }, [isOpen]);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText('make run-api');
      setCopyStatus(lang === 'tr' ? 'Komut kopyalandı.' : 'Command copied.');
    } catch {
      setCopyStatus(
        lang === 'tr'
          ? 'Kopyalanamadı. Komutu seçip elle kopyalayabilirsiniz.'
          : 'Could not copy. Select the command and copy it manually.'
      );
    }
  };
  return (
    <dialog
      className="server-dialog"
      ref={dialog}
      aria-labelledby="server-dialog-title"
      aria-describedby="server-dialog-description"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
    >
      <div className="dialog-heading">
        <span className="section-caption">{lang === 'tr' ? 'Bağlantı durumu' : 'Connection status'}</span>
        <button
          type="button"
          className="icon-button"
          onClick={onClose}
          aria-label={lang === 'tr' ? 'Kapat' : 'Close'}
        >
          <X size={20} />
        </button>
      </div>
      <h2 id="server-dialog-title">
        {t(apiOnline === true ? 'systemOnline' : apiOnline === false ? 'systemOffline' : 'connecting')}
      </h2>
      <p id="server-dialog-description">
        {apiOnline === true
          ? lang === 'tr'
            ? 'Arama ve proje araçları API bağlantısına hazır.'
            : 'Search and project tools can connect to the API.'
          : lang === 'tr'
          ? 'API bağlantısı kurulamadı. Servisin çalıştığını kontrol edip yeniden deneyin. Bu pencereyi kapatarak çalışma alanını inceleyebilirsiniz.'
          : 'The API is unavailable. Check that the service is running and retry. You can close this window to explore the workspace.'}
      </p>
      {apiOnline !== true && (
        <>
          <label className="section-caption" htmlFor="server-command">
            {lang === 'tr'
              ? 'Yerel geliştirme / repo klasöründe çalıştır'
              : 'Local development / run in the repository'}
          </label>
          <div className="server-command">
            <input readOnly id="server-command" value="make run-api" />
            <button type="button" onClick={copy}>
              {lang === 'tr' ? 'Kopyala' : 'Copy'}
            </button>
          </div>
          <p role="status" className="copy-feedback">
            {copyStatus}
          </p>
          <p className="section-caption">
            {lang === 'tr' ? 'Bağlantı denemesi' : 'Connection attempt'}: {attemptCount}
          </p>
        </>
      )}
      <div className="dialog-actions">
        <button className="app-button" type="button" onClick={onClose}>
          {lang === 'tr' ? 'Çalışma alanına dön' : 'Return to workspace'}
        </button>
        <button className="app-button primary" type="button" disabled={isChecking} onClick={onRetry}>
          <RefreshCw size={16} className={isChecking ? 'animate-spin' : ''} aria-hidden="true" />
          {isChecking ? (lang === 'tr' ? 'Kontrol ediliyor' : 'Checking') : t('serverModalRetryNow')}
        </button>
      </div>
    </dialog>
  );
};
