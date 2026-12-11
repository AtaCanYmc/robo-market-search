import { useState } from 'react';
import { useTheme } from '../context/ThemeContext';
import type { CartLine } from '../types';
import {
  BOM_MAX_BYTES,
  BomError,
  mapBomRows,
  parseDelimitedBom,
  parseKiCadXml,
  suggestBomMapping,
} from '../cart/bom';
import type { BomMapping, BomTable } from '../cart/bom';

export function BomImport({ onImport }: { onImport: (items: CartLine[]) => void }) {
  const { t } = useTheme();
  const [table, setTable] = useState<BomTable | null>(null);
  const [mapping, setMapping] = useState<BomMapping>({ query: null, quantity: null });
  const [fileError, setFileError] = useState<BomError | null>(null);
  const [reading, setReading] = useState(false);
  const [importedCount, setImportedCount] = useState(0);
  const preview = table ? mapBomRows(table, mapping) : null;
  const sameColumn = mapping.query !== null && mapping.query === mapping.quantity;
  const fileErrorLabels = {
    empty: t('bomEmpty'),
    format: t('bomFormatError'),
    read: t('bomReadError'),
    size: t('bomSizeError'),
    tooMany: t('bomTooMany'),
  };

  async function readFile(file: File) {
    setFileError(null);
    setTable(null);
    setImportedCount(0);
    setReading(true);
    try {
      if (file.size > BOM_MAX_BYTES) throw new BomError('size');
      const text = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer());
      const data = file.name.toLowerCase().endsWith('.xml') ? parseKiCadXml(text) : parseDelimitedBom(text);
      setMapping(suggestBomMapping(data.headers));
      setTable(data);
    } catch (error) {
      setFileError(error instanceof BomError ? error : new BomError('read'));
    } finally {
      setReading(false);
    }
  }

  return (
    <div className="space-y-2 rounded border border-slate-200 p-3 dark:border-slate-700">
      <label className="block space-y-1">
        <span className="block font-semibold">{t('bomImport')}</span>
        <input
          className="block w-full text-xs"
          type="file"
          accept=".csv,.tsv,.xml,text/csv,text/tab-separated-values,application/xml"
          disabled={reading}
          onChange={(event) => {
            const file = event.currentTarget.files?.[0];
            event.currentTarget.value = '';
            if (file) void readFile(file);
          }}
          aria-describedby="cart-bom-formats"
        />
      </label>
      <p id="cart-bom-formats" className="text-slate-600 dark:text-slate-400">{t('bomFormats')}</p>
      {fileError && (
        <p role="alert" className="text-red-700 dark:text-red-300">
          {fileError.line !== undefined && `${t('bomRow')} ${fileError.line} · `}
          {fileErrorLabels[fileError.reason]}
        </p>
      )}
      {importedCount > 0 && <p role="status">{importedCount} {t('bomImported')}</p>}
      {table && preview && (
        <>
          <div className="grid gap-2 sm:grid-cols-2">
            {(['query', 'quantity'] as const).map((field) => (
              <label key={field} className="grid min-w-0 gap-1">
                {field === 'query' ? t('bomNameColumn') : t('bomQuantityColumn')}
                <select
                  className="min-w-0 rounded border border-slate-300 bg-white p-1.5 dark:border-slate-700 dark:bg-[#0B0F17]"
                  value={mapping[field] ?? ''}
                  onChange={(event) => setMapping({
                    ...mapping,
                    [field]: event.target.value === '' ? null : Number(event.target.value),
                  })}
                >
                  <option value="">{field === 'query' ? t('bomChooseColumn') : t('bomOnePerRow')}</option>
                  {table.headers.map((header, index) => (
                    <option key={index} value={index}>{index + 1}. {header}</option>
                  ))}
                </select>
              </label>
            ))}
          </div>
          {sameColumn && <p role="alert" className="text-red-700 dark:text-red-300">{t('bomSameColumn')}</p>}
          {preview.errors.length > 0 && (
            <ul role="alert" className="max-h-28 list-disc overflow-y-auto pl-5 text-red-700 dark:text-red-300">
              {preview.errors.map(({ line, reason }) => (
                <li key={line}>{t('bomRow')} {line} · {t(reason === 'name' ? 'bomBadName' : 'bomBadQuantity')}</li>
              ))}
            </ul>
          )}
          {preview.items.length > 0 && (
            <div className="max-h-36 overflow-auto">
              <table className="w-full table-fixed text-left">
                <caption className="pb-1 text-left font-medium">{t('bomPreview')}</caption>
                <thead>
                  <tr><th scope="col">{t('bomNameColumn')}</th><th scope="col" className="w-16">{t('cartQuantity')}</th></tr>
                </thead>
                <tbody>
                  {preview.items.map(({ query, quantity }, index) => (
                    <tr key={index}>
                      <td className="break-words pr-2">{query}</td>
                      <td>{quantity}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <button
            className="rounded border border-blue-600 px-3 py-2 font-semibold text-blue-700 disabled:opacity-50 dark:text-blue-300"
            type="button"
            disabled={preview.items.length === 0 || preview.errors.length > 0}
            onClick={() => {
              onImport(preview.items);
              setTable(null);
              setImportedCount(preview.items.length);
            }}
          >
            {t('bomReplaceCart')}
          </button>
        </>
      )}
    </div>
  );
}
