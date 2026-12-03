import { useId, useMemo, useRef, useState, type ReactNode } from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import { ArrowDownToLine, Check, Copy, FileUp, FlaskConical, Info, X } from 'lucide-react';
import {
  csv,
  defaultLimits,
  download,
  invalidPositions,
  normalize,
  parseSequenceRecords,
  readUploadedFile,
  sequenceComposition,
  sliceForClassification,
  vcfRecordCount,
  type Results,
} from '../domain';
import styles from './ui.module.css';

export function Panel({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <section className={`${styles.panel} ${className}`}>{children}</section>;
}
export function Badge({
  children,
  tone = 'neutral',
}: {
  children: ReactNode;
  tone?: 'neutral' | 'teal' | 'amber' | 'red';
}) {
  return <span className={`${styles.badge} ${styles[tone]}`}>{children}</span>;
}
export function Notice({ children, error = false }: { children: ReactNode; error?: boolean }) {
  return (
    <div
      className={`${styles.notice} ${error ? styles.error : ''}`}
      role={error ? 'alert' : 'status'}
    >
      <Info size={16} />
      <div>{children}</div>
    </div>
  );
}
export function Empty({
  title = 'Ready when you are',
  children,
}: {
  title?: string;
  children?: ReactNode;
}) {
  return (
    <div className={styles.empty}>
      <span className={styles.emptyIcon}>
        <FlaskConical size={27} strokeWidth={1.4} />
      </span>
      <h3>{title}</h3>
      <p>
        {children ||
          'Add a sequence or choose an example. Your results and the evidence behind them will appear here.'}
      </p>
      <div className={styles.emptySteps}>
        <span>01 Input</span>
        <span>02 Analyze</span>
        <span>03 Explore</span>
      </div>
    </div>
  );
}
export function CopyButton({ text, label = 'Copy' }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState('');
  return (
    <>
      <button
        type="button"
        className="button secondary small"
        onClick={() => {
          void navigator.clipboard
            .writeText(text)
            .then(() => {
              setCopied(true);
              setTimeout(() => setCopied(false), 1800);
            })
            .catch(() => setError('Clipboard unavailable. Use Export JSON instead.'));
        }}
      >
        {copied ? <Check size={14} /> : <Copy size={14} />} {copied ? 'Copied' : label}
      </button>
      {error && <span role="status">{error}</span>}
    </>
  );
}
export function ExportControls({
  result,
  name,
  metadata,
}: {
  result: Results | Record<string, unknown>;
  name: string;
  metadata?: Record<string, unknown>;
}) {
  const json = JSON.stringify({ ...result, ...metadata }, null, 2);
  let rows: Record<string, unknown>[] = [result];
  if ('variants' in result && Array.isArray(result.variants)) rows = result.variants;
  else if ('sequences' in result && Array.isArray(result.sequences)) rows = result.sequences;
  else if ('hits' in result && Array.isArray(result.hits))
    rows = [
      ...result.hits,
      ...('fragments' in result && Array.isArray(result.fragments) ? result.fragments : []),
    ];
  else if ('windows' in result && Array.isArray(result.windows)) rows = result.windows;
  return (
    <div className={styles.exports}>
      <CopyButton text={json} label="Copy JSON" />
      <button
        className="button secondary small"
        type="button"
        onClick={() => download(`genomelens-${name}.json`, json)}
      >
        <ArrowDownToLine size={14} /> JSON
      </button>
      <button
        className="button secondary small"
        type="button"
        onClick={() => {
          const exported = rows.map((row) => ({
            ...row,
            model_version: result.model_version,
            provenance: result.provenance,
            warnings: result.warnings,
            completed_at: metadata?.completed_at,
          }));
          download(`genomelens-${name}.csv`, csv(exported), 'text/csv');
        }}
      >
        CSV
      </button>
    </div>
  );
}
export function Modal({
  open,
  onOpenChange,
  title,
  description,
  children,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description: string;
  children: ReactNode;
}) {
  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className={styles.overlay} />
        <Dialog.Content className={styles.dialog}>
          <Dialog.Title>{title}</Dialog.Title>
          <Dialog.Description className={styles.dialogDescription}>
            {description}
          </Dialog.Description>
          <Dialog.Close className={styles.close} aria-label="Close dialog">
            <X size={20} />
          </Dialog.Close>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function SequenceInput({
  value,
  onChange,
  max,
  label = 'DNA sequence',
  vcf = false,
  limits = defaultLimits,
  inputError,
  windowStart = 1,
  onWindowChange,
}: {
  value: string;
  onChange: (value: string) => void;
  max: number;
  label?: string;
  vcf?: boolean;
  limits?: typeof defaultLimits;
  inputError?: string;
  windowStart?: number;
  onWindowChange?: (start: number) => void;
}) {
  const id = useId();
  const fileInput = useRef<HTMLInputElement>(null);
  const [fileError, setFileError] = useState('');
  const [records, setRecords] = useState<{ name: string; sequence: string }[]>([]);
  const [recordIndex, setRecordIndex] = useState(0);
  const [replaceOpen, setReplaceOpen] = useState(false);
  const [showFullEditor, setShowFullEditor] = useState(false);
  const sequence = useMemo(() => (vcf ? '' : normalize(value)), [vcf, value]);
  const bad = useMemo(() => (vcf ? [] : invalidPositions(value)), [vcf, value]);
  const composition = useMemo(
    () => (!vcf && sequence.length > 0 ? sequenceComposition(sequence) : null),
    [vcf, sequence],
  );
  const gc = composition ? composition.gcPct : 0;
  const VIRTUAL_THRESHOLD = 100_000;
  const VIRTUAL_PREVIEW_LEN = 10_000;
  const isLargeSequence = !vcf && sequence.length > VIRTUAL_THRESHOLD;
  const isVirtualized = isLargeSequence && !showFullEditor;
  const virtualStart = Math.max(
    1,
    Math.min(Math.max(1, sequence.length - VIRTUAL_PREVIEW_LEN + 1), windowStart || 1),
  );
  const displayedText = isVirtualized
    ? sequence.slice(virtualStart - 1, virtualStart - 1 + VIRTUAL_PREVIEW_LEN)
    : value;
  const maxWindowStart = Math.max(1, sequence.length - max + 1);
  const activeWindow =
    !vcf && onWindowChange && sequence.length > max
      ? sliceForClassification(sequence, windowStart || 1, max)
      : null;

  async function load(file?: File) {
    if (!file) return;
    setFileError('');
    try {
      const { text, name } = await readUploadedFile(file);
      if (vcf) {
        if (vcfRecordCount(text) === 0) {
          setFileError(
            'Safe upload blocked: File does not contain valid 8-column VCF variant records.',
          );
          return;
        }
        onChange(text);
        return;
      }
      if (/\.vcf$/i.test(name)) {
        setFileError(
          'Safe upload blocked: VCF variant files can only be uploaded in the VCF batch module.',
        );
        return;
      }
      const parsed = parseSequenceRecords(text, name);
      if (parsed.length > 1) {
        setRecords(parsed);
        setRecordIndex(0);
      } else if (parsed.length === 1) {
        onChange(parsed[0].sequence);
        onWindowChange?.(1);
      } else {
        setFileError('No sequence records found.');
      }
    } catch (error) {
      setFileError(
        error instanceof Error && error.message
          ? error.message
          : 'This file could not be read. Try a plain text or supported archive file.',
      );
    }
  }

  function paste(text: string) {
    const trimmed = text.trimStart();
    const looksStructured =
      trimmed.startsWith('>') ||
      (/\bLOCUS\b/.test(text) && /\bORIGIN\b/.test(text)) ||
      (trimmed.startsWith('@') && text.includes('\n+'));
    if (!vcf && looksStructured) {
      const parsed = parseSequenceRecords(text);
      if (parsed.length > 1) {
        setRecords(parsed);
        setRecordIndex(0);
      } else if (parsed.length === 1) {
        onChange(parsed[0].sequence);
        onWindowChange?.(1);
      } else {
        onChange(text);
      }
    } else {
      onChange(text);
    }
  }
  return (
    <div className={styles.sequenceInput}>
      <div className={styles.labelRow}>
        <label htmlFor={id}>{label}</label>
        <span>{vcf ? 'VCF 4.x' : 'A · C · G · T · N'}</span>
      </div>
      <textarea
        id={id}
        spellCheck={false}
        value={displayedText}
        readOnly={isVirtualized}
        rows={vcf ? 13 : 9}
        aria-describedby={`${id}-help`}
        aria-invalid={Boolean(inputError || (!vcf && bad.length > 0)) || undefined}
        placeholder={
          vcf ? 'Paste eight-column VCF records…' : 'Paste DNA here, or choose an example above…'
        }
        onChange={(e) => {
          if (!isVirtualized) paste(e.target.value);
        }}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          void load(e.dataTransfer.files[0]);
        }}
      />
      <div className={styles.inputStats}>
        <span>
          {vcf ? `${vcfRecordCount(value)} records` : `${sequence.length.toLocaleString()} bp`}
        </span>
        {!vcf && <span>{gc.toFixed(1)}% GC</span>}
        <span className={styles.max}>
          {vcf
            ? `${limits.vcf_records.toLocaleString()} records / batch · ${(limits.body_bytes / 1048576).toFixed(0)} MiB request max`
            : `${max.toLocaleString()} bp window · any size`}
        </span>
      </div>
      <div className={styles.inputActions}>
        <input
          ref={fileInput}
          className="sr-only"
          type="file"
          aria-label="Upload sequence file"
          accept={
            vcf
              ? '.vcf,.txt,.gz,.bgz,.zip'
              : '.fa,.fasta,.fna,.fastq,.fq,.gb,.gbk,.genbank,.txt,.gz,.bgz,.zip'
          }
          onChange={(e) => {
            void load(e.target.files?.[0]);
            e.target.value = '';
          }}
        />
        <button
          type="button"
          className="button secondary small"
          onClick={() => fileInput.current?.click()}
        >
          <FileUp size={14} /> Choose file
        </button>
        {!vcf && (
          <>
            <button
              type="button"
              className="button quiet small"
              onClick={() => onChange(normalize(value))}
            >
              Format
            </button>
            {bad.length > 0 && (
              <button
                type="button"
                className="button quiet small"
                onClick={() => setReplaceOpen(true)}
              >
                Review invalid bases
              </button>
            )}
            {isLargeSequence && (
              <button
                type="button"
                className="button quiet small"
                onClick={() => setShowFullEditor((prev) => !prev)}
              >
                {showFullEditor ? 'Use virtualized preview' : 'Edit full sequence text'}
              </button>
            )}
          </>
        )}
      </div>
      {isVirtualized && (
        <Notice>
          Showing a 10,000 bp virtualized preview (bases {virtualStart.toLocaleString()}–
          {(virtualStart + displayedText.length - 1).toLocaleString()} of{' '}
          {sequence.length.toLocaleString()} bp) so large genomes stay responsive.
        </Notice>
      )}
      {composition && (
        <div className={styles.compositionPanel} aria-label="Sequence composition summary">
          <div
            className={styles.compositionBar}
            role="img"
            aria-label={`Base composition: A ${composition.aPct.toFixed(1)}%, C ${composition.cPct.toFixed(1)}%, G ${composition.gPct.toFixed(1)}%, T ${composition.tPct.toFixed(1)}%, N ${composition.nPct.toFixed(1)}%`}
          >
            {[
              { key: 'A', pct: composition.aPct, className: styles.segA },
              { key: 'C', pct: composition.cPct, className: styles.segC },
              { key: 'G', pct: composition.gPct, className: styles.segG },
              { key: 'T', pct: composition.tPct, className: styles.segT },
              { key: 'N', pct: composition.nPct, className: styles.segN },
            ].map(
              (seg) =>
                seg.pct > 0 && (
                  <span
                    key={seg.key}
                    className={`${styles.compositionSeg} ${seg.className}`}
                    style={{ width: `${seg.pct}%` }}
                    title={`${seg.key}: ${seg.pct.toFixed(1)}%`}
                  />
                ),
            )}
          </div>
          <div className={styles.compositionLegend}>
            <span>
              <i className={`${styles.legendDot} ${styles.segA}`} /> A {composition.aPct.toFixed(1)}
              %
            </span>
            <span>
              <i className={`${styles.legendDot} ${styles.segC}`} /> C {composition.cPct.toFixed(1)}
              %
            </span>
            <span>
              <i className={`${styles.legendDot} ${styles.segG}`} /> G {composition.gPct.toFixed(1)}
              %
            </span>
            <span>
              <i className={`${styles.legendDot} ${styles.segT}`} /> T {composition.tPct.toFixed(1)}
              %
            </span>
            <span>
              <i className={`${styles.legendDot} ${styles.segN}`} /> N {composition.nPct.toFixed(1)}
              %
            </span>
            <span className={styles.legendSummary}>
              GC {composition.gcPct.toFixed(1)}% · AT {composition.atPct.toFixed(1)}%
            </span>
          </div>
          {composition.topKmers.length > 0 && (
            <div className={styles.kmerRow}>
              <span className={styles.kmerLabel}>Top 3-mers</span>
              {composition.topKmers.map((item) => (
                <span key={item.kmer} className={styles.kmerChip}>
                  <strong>{item.kmer}</strong> {item.pct.toFixed(1)}%
                </span>
              ))}
            </div>
          )}
        </div>
      )}
      <p id={`${id}-help`} className={styles.help}>
        {vcf
          ? 'Records retain their original coordinates and full alleles. Supports plain VCF, .gz, or .zip files of any size.'
          : 'Paste or drop a FASTA, FASTQ, GenBank, text, or .gz/.zip file of any size. Formatting removes whitespace; invalid bases are never silently changed.'}
      </p>
      {!vcf && bad.length > 0 && (
        <Notice error>
          {bad.length} invalid character(s). First positions: {bad.slice(0, 8).join(', ')}.
        </Notice>
      )}
      {!vcf && sequence.length > max && (
        <Notice>
          This sequence ({sequence.length.toLocaleString()} bp) is larger than a single{' '}
          {max.toLocaleString()} bp analysis window and will be processed automatically (active
          windowing, frame-aligned centering, or overlapping contig chunks).
        </Notice>
      )}
      {activeWindow && (
        <div className={styles.windowSelector}>
          <div className={styles.windowHeader}>
            <label htmlFor={`${id}-window-start`}>
              Active window: {activeWindow.start.toLocaleString()}–
              {activeWindow.end.toLocaleString()} bp
            </label>
            <button
              type="button"
              className="button quiet small"
              onClick={() => {
                onChange(activeWindow.sequence);
                onWindowChange?.(1);
              }}
            >
              Crop to window
            </button>
          </div>
          <div className={styles.windowControls}>
            <input
              id={`${id}-window-start`}
              type="range"
              min={1}
              max={maxWindowStart}
              value={activeWindow.start}
              onChange={(e) => onWindowChange?.(Number(e.target.value))}
            />
            <input
              type="number"
              aria-label="Active window start position"
              min={1}
              max={maxWindowStart}
              value={activeWindow.start}
              onChange={(e) => {
                const parsed = Number(e.target.value);
                onWindowChange?.(
                  Number.isFinite(parsed)
                    ? Math.min(Math.max(1, Math.floor(parsed)), maxWindowStart)
                    : 1,
                );
              }}
            />
          </div>
        </div>
      )}
      {!vcf && sequence.length > 0 && sequence.length < limits.min_sequence && (
        <Notice error>Add at least {limits.min_sequence} bases to run an analysis.</Notice>
      )}
      {!vcf && /^N+$/.test(sequence) && (
        <Notice error>
          This sequence contains only unknown bases. Add known nucleotide context before analyzing.
        </Notice>
      )}
      {inputError && <Notice error>{inputError}</Notice>}
      {fileError && <Notice error>{fileError}</Notice>}
      <Modal
        open={records.length > 1}
        onOpenChange={(open) => {
          if (!open) setRecords([]);
        }}
        title="Choose a sequence record"
        description="This file contains multiple records. Select one to analyze; records will stay separate."
      >
        <label htmlFor={`${id}-record`}>Record</label>
        <select
          id={`${id}-record`}
          value={recordIndex}
          onChange={(e) => setRecordIndex(Number(e.target.value))}
        >
          {records.map((record, index) => (
            <option key={index} value={index}>
              {record.name} · {record.sequence.length.toLocaleString()} bp
            </option>
          ))}
        </select>
        <button
          className="button primary"
          type="button"
          onClick={() => {
            if (records[recordIndex]) {
              onChange(records[recordIndex].sequence);
              onWindowChange?.(1);
            }
            setRecords([]);
          }}
        >
          Use selected record
        </button>
      </Modal>
      <Modal
        open={replaceOpen}
        onOpenChange={setReplaceOpen}
        title="Replace invalid bases?"
        description={`${bad.length} characters would become N (unknown). Coordinates are preserved; no characters will be deleted.`}
      >
        <div className={styles.preview}>
          <code>
            {sequence.replace(/[^ACGTN]/g, 'N').slice(0, 200)}
            {sequence.length > 200 ? '…' : ''}
          </code>
        </div>
        <button
          className="button primary"
          type="button"
          onClick={() => {
            onChange(sequence.replace(/[^ACGTN]/g, 'N'));
            setReplaceOpen(false);
          }}
        >
          Replace {bad.length} characters with N
        </button>
      </Modal>
    </div>
  );
}
