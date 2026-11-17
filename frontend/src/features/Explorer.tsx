import { useEffect, useState } from 'react';
import { ArrowRight, GitBranch, LoaderCircle, Play } from 'lucide-react';
import { Link } from 'react-router-dom';
import { api } from '../api/client';
import { Badge, CopyButton, Empty, ExportControls, Notice, Panel } from '../components/ui';
import type { Schema } from '../domain';
import { useStudio } from '../state';
import { Metrics, SequenceEvidence } from './Results';
import { StructurePanel } from './StructurePanel';
import styles from './studio.module.css';

const colors = ['#087f73', '#6389af', '#8c7ead', '#8b9da6'];
const curves = ['promoter_prob', 'enhancer_prob', 'splice_prob', 'other_prob'] as const;
const accessions: Record<string, string> = {
  HBB: 'P68871',
  TP53: 'P04637',
  BRCA1: 'P38398',
  CFTR: 'P13569',
  APOE: 'P02649',
};

export function Explorer() {
  const { explorer, setExplorer, update, readiness } = useStudio();
  const [genes, setGenes] = useState<Schema['GeneDetail'][]>([]);
  const [feature, setFeature] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [loadError, setLoadError] = useState('');
  useEffect(() => {
    let active = true;
    api
      .genes()
      .then((data) => {
        if (active) setGenes(data.genes);
      })
      .catch((err) => {
        if (active) setLoadError(err instanceof Error ? err.message : 'Gene catalog unavailable.');
      });
    return () => {
      active = false;
    };
  }, []);
  const gene = genes.find((g) => g.symbol === explorer.symbol) || genes[0];
  const selectedFeature = gene?.features[Math.min(feature, (gene?.features.length || 1) - 1)];
  const result = explorer.result;
  const selected = result?.windows[Math.min(explorer.selected, result.windows.length - 1)];
  const fingerprint = `${gene?.symbol}:${explorer.window}:${explorer.stride}`;
  const stale = result && explorer.resultKey !== fingerprint;
  const windowCount = gene
    ? Math.max(0, Math.floor((gene.total_len - explorer.window) / explorer.stride) + 1)
    : 0;
  const invalid =
    !gene ||
    !Number.isInteger(explorer.window) ||
    !Number.isInteger(explorer.stride) ||
    explorer.window < 100 ||
    explorer.window > 600 ||
    explorer.stride < 10 ||
    explorer.stride > 200 ||
    windowCount < 1 ||
    windowCount > (readiness?.limits.scan_windows || 1000) ||
    gene.total_len > (readiness?.limits.scan || 50000);
  async function scan() {
    if (!gene || invalid) return;
    setBusy(true);
    setError('');
    try {
      const data = await api.scan({
        sequence: gene.sequence,
        window_size: explorer.window,
        stride: explorer.stride,
      });
      setExplorer((previous) => ({
        ...previous,
        result: data,
        resultKey: fingerprint,
        selected: 0,
      }));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Landscape scan failed.');
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className={styles.headingRow}>
        <div className="page-heading">
          <span className="eyebrow">
            <GitBranch size={13} /> GENE EXPLORER
          </span>
          <h1>See the sequence in context.</h1>
          <p>
            Inspect illustrative gene regions and explore how model scores change along a sequence.
          </p>
        </div>
        <div className={styles.introBadge}>
          <Badge tone="amber">Illustrative catalog</Badge>
        </div>
      </div>
      {loadError && <Notice error>{loadError}</Notice>}
      {gene && (
        <Panel>
          <div className={styles.explorerTop}>
            <div>
              <h2>
                {gene.symbol} <span className="muted">/ {gene.name}</span>
              </h2>
              <p className={styles.formNote}>
                {gene.organism} · Displayed reference label: {gene.coordinates}
              </p>
            </div>
            <div className="field">
              <label htmlFor="gene-symbol">Catalog gene</label>
              <select
                id="gene-symbol"
                value={gene.symbol}
                disabled={busy}
                onChange={(e) => {
                  setExplorer((previous) => ({
                    ...previous,
                    symbol: e.target.value,
                    result: undefined,
                    resultKey: undefined,
                    selected: 0,
                  }));
                  setFeature(0);
                }}
              >
                {genes.map((g) => (
                  <option key={g.symbol} value={g.symbol}>
                    {g.symbol} · {g.total_len.toLocaleString()} bp
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className={styles.geneSummary}>
            <Badge>{gene.total_len.toLocaleString()} bp</Badge>
            <Badge>{gene.features.length} displayed features</Badge>
            <Badge>Coordinates: 1-based inclusive</Badge>
          </div>
          <Notice>{gene.provenance}</Notice>
          <div className={styles.track} aria-label="Illustrative gene features">
            {gene.features.map((f, i) => (
              <button
                type="button"
                key={i}
                className={styles.trackButton}
                aria-pressed={i === feature}
                aria-label={`${f.name}, bases ${f.start} to ${f.end}`}
                title={`${f.name}: ${f.start}–${f.end}`}
                onClick={() => setFeature(i)}
                style={{
                  position: 'absolute',
                  left: `${((f.start - 1) / gene.total_len) * 100}%`,
                  width: `${Math.min(100, ((f.end - f.start + 1) / gene.total_len) * 100)}%`,
                }}
              />
            ))}
          </div>
          <div className={styles.trackLabels}>
            <span>1 bp</span>
            <span>{gene.total_len.toLocaleString()} bp</span>
          </div>
          <div className="field">
            <label htmlFor="gene-feature">Inspect a feature</label>
            <select
              id="gene-feature"
              value={feature}
              onChange={(e) => setFeature(Number(e.target.value))}
            >
              {gene.features.map((f, i) => (
                <option key={i} value={i}>
                  {f.name} · {f.start}–{f.end} bp
                </option>
              ))}
            </select>
          </div>
          {selectedFeature && (
            <div className={styles.featureDescription}>
              <h3>
                {selectedFeature.name} · {selectedFeature.start}–{selectedFeature.end}
              </h3>
              <p>{selectedFeature.desc}</p>
              <SequenceEvidence sequence={gene.sequence} position={selectedFeature.start} />
              <div className={styles.generatedHeader}>
                <CopyButton
                  text={gene.sequence.slice(selectedFeature.start - 1, selectedFeature.end)}
                  label="Copy feature"
                />
                <Link
                  to="/analyze/classifier"
                  className="button quiet small"
                  onClick={() =>
                    update('classifier', {
                      sequence: gene.sequence.slice(selectedFeature.start - 1, selectedFeature.end),
                    })
                  }
                >
                  Classify this region <ArrowRight size={12} />
                </Link>
              </div>
            </div>
          )}
          {accessions[gene.symbol] && (
            <StructurePanel
              key={gene.symbol}
              accession={accessions[gene.symbol]}
              gene={gene.symbol}
            />
          )}
        </Panel>
      )}
      <div className={styles.overviewBottom}>
        <Panel>
          <h2>Scan a regulatory landscape</h2>
          <p className={styles.formNote}>
            Slide a classifier window across this catalog sequence. Choose a window in the result
            table to inspect its bases.
          </p>
          <div className={styles.scanControls}>
            <div className="field">
              <label htmlFor="scan-window">Window · bp</label>
              <input
                id="scan-window"
                type="number"
                min="100"
                max="600"
                value={explorer.window}
                disabled={busy}
                onChange={(e) =>
                  setExplorer((previous) => ({ ...previous, window: Number(e.target.value) }))
                }
              />
            </div>
            <div className="field">
              <label htmlFor="scan-stride">Stride · bp</label>
              <input
                id="scan-stride"
                type="number"
                min="10"
                max="200"
                value={explorer.stride}
                disabled={busy}
                onChange={(e) =>
                  setExplorer((previous) => ({ ...previous, stride: Number(e.target.value) }))
                }
              />
            </div>
            <button
              type="button"
              className="button primary"
              disabled={
                busy || invalid || readiness?.capabilities.classifier?.state === 'unavailable'
              }
              onClick={() => void scan()}
            >
              {busy ? <LoaderCircle size={14} className="spinner" /> : <Play size={13} />}{' '}
              {busy ? 'Scanning…' : 'Scan landscape'}
            </button>
          </div>
          <p className={styles.formNote}>
            {windowCount} windows · maximum 1,000 windows / 50,000 bases.
          </p>
          {invalid && gene && (
            <Notice error>
              Use a 100–600 bp window and a 10–200 bp stride within the published limits.
            </Notice>
          )}
          {error && <Notice error>{error}</Notice>}
          {busy && (
            <div role="status" className={styles.status}>
              Scanning locally…
            </div>
          )}
          {stale && <Notice>Settings changed. Run the scan again to update this landscape.</Notice>}
          {result && (
            <>
              <Metrics
                items={[
                  { title: 'Windows', value: result.total_windows },
                  { title: 'Window length', value: `${result.window_size} bp` },
                  { title: 'Stride', value: `${result.stride} bp` },
                ]}
              />
              <svg
                className={styles.scanChart}
                viewBox="0 0 600 160"
                preserveAspectRatio="none"
                role="img"
                aria-label="Class scores across sequence windows. Exact values and keyboard-accessible inspection are in the table below."
              >
                {curves.map((curve, i) => (
                  <polyline
                    key={curve}
                    points={result.windows
                      .map(
                        (w, j) =>
                          `${15 + (j / Math.max(1, result.windows.length - 1)) * 570},${145 - w[curve] * 130}`,
                      )
                      .join(' ')}
                    fill="none"
                    stroke={colors[i]}
                    strokeWidth="2"
                  />
                ))}
                {selected && (
                  <line
                    x1={15 + (explorer.selected / Math.max(1, result.windows.length - 1)) * 570}
                    x2={15 + (explorer.selected / Math.max(1, result.windows.length - 1)) * 570}
                    y1="10"
                    y2="150"
                    stroke="var(--text)"
                    strokeDasharray="3 4"
                  />
                )}
              </svg>
              <div className={styles.legend}>
                {['Promoter', 'Enhancer', 'Splice site', 'Background'].map((label, i) => (
                  <span key={label}>
                    <i style={{ background: colors[i] }} />
                    {label}
                  </span>
                ))}
              </div>
              <div className="table-wrap">
                <table>
                  <caption>Windows · select a range to inspect the sequence</caption>
                  <thead>
                    <tr>
                      <th>Input range</th>
                      <th>Class</th>
                      <th>Promoter</th>
                      <th>Enhancer</th>
                      <th>Splice</th>
                      <th>Background</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.windows.map((w, i) => (
                      <tr
                        key={w.window_idx}
                        className={i === explorer.selected ? styles.selection : ''}
                      >
                        <td>
                          <button
                            className={styles.tableSelect}
                            onClick={() =>
                              setExplorer((previous) => ({ ...previous, selected: i }))
                            }
                            aria-pressed={i === explorer.selected}
                          >
                            {w.start_bp}–{w.end_bp}
                          </button>
                        </td>
                        <td>{w.predicted_class.replace('_', ' ')}</td>
                        {curves.map((curve) => (
                          <td key={curve}>{(w[curve] * 100).toFixed(1)}%</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <ExportControls result={result} name="landscape" />
              <details>
                <summary>Scan limitations</summary>
                {result.warnings?.map((warning) => (
                  <p className={styles.formNote} key={warning}>
                    {warning}
                  </p>
                ))}
              </details>
            </>
          )}
        </Panel>
        <Panel>
          {selected && gene ? (
            <>
              <h2>Selected window</h2>
              <Badge tone="teal">
                Bases {selected.start_bp}–{selected.end_bp}
              </Badge>
              <p className={styles.interpretation}>
                Highest class score: {selected.predicted_class.replace('_', ' ')} ·{' '}
                {(selected.confidence * 100).toFixed(1)}%.
              </p>
              <SequenceEvidence
                sequence={gene.sequence.slice(selected.start_bp - 1, selected.end_bp)}
                start={selected.start_bp}
                position={selected.center_bp}
              />
              <pre>{gene.sequence.slice(selected.start_bp - 1, selected.end_bp)}</pre>
              <CopyButton
                text={gene.sequence.slice(selected.start_bp - 1, selected.end_bp)}
                label="Copy window"
              />
              <Notice>
                Exploratory model scores do not verify the illustrative gene features above.
              </Notice>
            </>
          ) : (
            <Empty title="Explore the landscape">
              Run a scan, then select a window to inspect its sequence and class scores.
            </Empty>
          )}
        </Panel>
      </div>
    </>
  );
}
