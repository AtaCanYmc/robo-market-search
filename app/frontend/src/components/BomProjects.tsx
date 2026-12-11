import { useEffect, useState } from 'react';
import { useTheme } from '../context/ThemeContext';
import {
  BOM_PROJECT_NAME_LIMIT,
  compareBomVersions,
  newBomId,
  readBomProjects,
  saveBomVersion,
} from '../cart/projects';
import type { BomProject, BomVersion, CartRow } from '../cart/projects';

const input = 'min-w-0 rounded border border-slate-300 bg-white p-1.5 dark:border-slate-700 dark:bg-[#0B0F17]';
const button = 'rounded border border-slate-300 px-2.5 py-1.5 font-semibold disabled:opacity-50 dark:border-slate-700';

export function BomProjects({ rows, canSave, onOpen }: {
  rows: CartRow[];
  canSave: boolean;
  onOpen: (rows: CartRow[]) => void;
}) {
  const { t, lang } = useTheme();
  const [projects, setProjects] = useState<BomProject[]>([]);
  const [active, setActive] = useState<{ projectId: string; versionId: string } | null>(null);
  const [projectId, setProjectId] = useState('');
  const [beforeId, setBeforeId] = useState('');
  const [afterId, setAfterId] = useState('');
  const [newName, setNewName] = useState('');
  const [feedback, setFeedback] = useState<'saved' | 'opened' | 'error' | null>(null);
  const [unreadable, setUnreadable] = useState(0);
  const project = projects.find(({ id }) => id === projectId);
  const activeProject = projects.find(({ id }) => id === active?.projectId);
  const activeVersion = activeProject?.versions.find(({ id }) => id === active?.versionId);
  const before = project?.versions.find(({ id }) => id === beforeId);
  const after = project?.versions.find(({ id }) => id === afterId);
  const differences = before && after ? compareBomVersions(before.rows, after.rows) : null;

  const refresh = () => {
    const data = readBomProjects(localStorage);
    setProjects(data.projects);
    setUnreadable(data.unreadable);
    return data.projects;
  };

  useEffect(() => {
    const load = () => {
      try {
        refresh();
      } catch {
        setFeedback('error');
      }
    };
    load();
    window.addEventListener('storage', load);
    return () => window.removeEventListener('storage', load);
  }, []);

  function selectProject(id: string, records = projects) {
    const versions = records.find((entry) => entry.id === id)?.versions ?? [];
    setProjectId(id);
    setAfterId(versions[versions.length - 1]?.id ?? '');
    setBeforeId(versions[versions.length - 2]?.id ?? versions[0]?.id ?? '');
  }

  function save(target: Pick<BomProject, 'id' | 'name'>) {
    try {
      const versionId = saveBomVersion(localStorage, target, rows);
      const records = refresh();
      setActive({ projectId: target.id, versionId });
      selectProject(target.id, records);
      setNewName('');
      setFeedback('saved');
    } catch {
      setFeedback('error');
    }
  }

  function versionLabel(version: BomVersion, versions: BomVersion[]) {
    const number = versions.findIndex(({ id }) => id === version.id) + 1;
    return `v${number} · ${new Date(version.createdAt).toLocaleString(lang)}`;
  }

  const formatRow = ({ row, index }: { row: CartRow; index: number }) => (
    <>
      {index + 1}. {row.query} · {row.quantity} {t('cartQuantity')}
      {row.exact_mpn && <span className="block">{t('altSelected')}{row.originalQuery && ` · ${row.originalQuery}`}</span>}
    </>
  );
  const kinds = {
    added: t('bomProjectAdded'),
    removed: t('bomProjectRemoved'),
    changed: t('bomProjectChanged'),
    moved: t('bomProjectMoved'),
  };

  return (
    <details className="rounded border border-slate-200 p-3 dark:border-slate-700">
      <summary className="cursor-pointer font-semibold">{t('bomProjects')}</summary>
      <div className="mt-3 space-y-3">
        <form className="flex flex-wrap items-end gap-2" onSubmit={(event) => {
          event.preventDefault();
          if (canSave && newName.trim()) save({ id: newBomId(), name: newName });
        }}>
          <label className="grid min-w-0 flex-1 gap-1">
            {t('bomProjectName')}
            <input className={input} maxLength={BOM_PROJECT_NAME_LIMIT} value={newName} onChange={(event) => setNewName(event.target.value)} />
          </label>
          <button type="submit" className={button} disabled={!canSave || !newName.trim()}>{t('bomProjectCreate')}</button>
        </form>
        {activeProject && (
          <div className="flex flex-wrap items-center gap-2">
            <span>
              {t('bomProjectActive')} · {activeProject.name}
              {activeVersion && ` · ${versionLabel(activeVersion, activeProject.versions)}`}
            </span>
            <button type="button" className={button} disabled={!canSave} onClick={() => save(activeProject)}>{t('bomProjectSaveVersion')}</button>
          </div>
        )}
        {feedback === 'saved' && <p role="status">{t('bomProjectSaved')}</p>}
        {feedback === 'opened' && <p role="status">{t('bomProjectOpened')}</p>}
        {feedback === 'error' && <p role="alert">{t('bomProjectError')}</p>}
        {unreadable > 0 && <p role="alert">{t('bomProjectUnreadable')}</p>}
        {projects.length > 0 && (
          <label className="grid gap-1">
            {t('bomProjectSavedList')}
            <select className={input} value={projectId} onChange={(event) => selectProject(event.target.value)}>
              <option value="">{t('bomProjectPick')}</option>
              {projects.map(({ id, name }) => <option value={id} key={id}>{name}</option>)}
            </select>
          </label>
        )}
        {project && (
          <>
            <div className="grid gap-2 sm:grid-cols-2">
              <label className="grid min-w-0 gap-1">
                {t('bomProjectBefore')}
                <select className={input} value={beforeId} onChange={(event) => setBeforeId(event.target.value)}>
                  {project.versions.map((version) => <option key={version.id} value={version.id}>{versionLabel(version, project.versions)}</option>)}
                </select>
              </label>
              <label className="grid min-w-0 gap-1">
                {t('bomProjectAfter')}
                <select className={input} value={afterId} onChange={(event) => setAfterId(event.target.value)}>
                  {project.versions.map((version) => <option key={version.id} value={version.id}>{versionLabel(version, project.versions)}</option>)}
                </select>
              </label>
            </div>
            <button type="button" disabled={!after} className={button} onClick={() => {
              if (!after) return;
              onOpen(after.rows.map((row) => ({ ...row })));
              setActive({ projectId: project.id, versionId: after.id });
              setFeedback('opened');
            }}>{t('bomProjectOpen')}</button>
            {differences && (
              <div className="overflow-auto" aria-live="polite">
                {differences.length === 0 ? <p>{t('bomProjectNoDiff')}</p> : (
                  <table className="w-full table-fixed text-left">
                    <caption className="pb-1 text-left font-semibold">{t('bomProjectDiff')}</caption>
                    <thead><tr>
                      <th scope="col" className="w-20">{t('bomProjectChange')}</th>
                      <th scope="col">{t('bomProjectBefore')}</th>
                      <th scope="col">{t('bomProjectAfter')}</th>
                    </tr></thead>
                    <tbody>
                      {differences.map((entry) => (
                        <tr key={'after' in entry ? entry.after.row.id : entry.before.row.id} className="border-t border-slate-200 dark:border-slate-700">
                          <td className="py-1 align-top">{kinds[entry.kind]}</td>
                          <td className="break-words py-1 pr-2 align-top">{'before' in entry ? formatRow(entry.before) : '–'}</td>
                          <td className="break-words py-1 align-top">{'after' in entry ? formatRow(entry.after) : '–'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </details>
  );
}
