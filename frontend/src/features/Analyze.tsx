import { useEffect, useMemo } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowRight,
  Beaker,
  CircleCheck,
  LoaderCircle,
  Play,
  Search,
  ShieldCheck,
} from 'lucide-react';
import { Badge, Empty, Notice, Panel, SequenceInput } from '../components/ui';
import {
  defaultLimits,
  draftFingerprint,
  invalidPositions,
  modules,
  normalize,
  sliceForClassification,
  vcfInputError,
  vcfRecordCount,
  type Module,
} from '../domain';
import { useStudio } from '../state';
import { ResultView } from './Results';
import { StructurePanel } from './StructurePanel';
import styles from './studio.module.css';

export const sampleVcf =
  '##fileformat=VCFv4.2\n##reference=GRCh38\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n11\t5227002\trs334\tT\tA\t99\tPASS\tGENE=HBB;CLNSIG=Pathogenic\n7\t117559590\texample-deletion\tCTT\tC\t99\tPASS\tGENE=CFTR\n1\t99999999\tnovel-example\tA\tG\t50\tPASS\t.';
const presetModules = {
  classifier: 'classifier',
  mutation: 'mutation',
  generator: 'generative',
  amr: 'resistance',
  vcf: '',
};
const accessions: Record<string, string> = {
  HBB: 'P68871',
  BRCA1: 'P38398',
  TP53: 'P04637',
  CFTR: 'P13569',
  APOE: 'P02649',
};

export function Analyze() {
  const params = useParams();
  const module = (
    modules.some((m) => m.id === params.module) ? params.module : 'classifier'
  ) as Module;
  const info = modules.find((m) => m.id === module)!;
  const {
    drafts,
    runs,
    readiness,
    examples,
    update,
    run,
    cancelRun,
    resolved,
    resolving,
    resolveMessage,
    resolve,
    cancelResolution,
  } = useStudio();
  useEffect(() => {
    if (module === 'mutation') return cancelResolution;
  }, [module, cancelResolution]);
  const draft = drafts[module],
    result = runs[module];
  const limits = useMemo(() => ({ ...defaultLimits, ...readiness?.limits }), [readiness?.limits]);
  const vcfRecords = useMemo(
    () => (module === 'vcf' ? vcfRecordCount(draft.sequence) : 0),
    [module, draft.sequence],
  );
  const vcfError = useMemo(
    () => (module === 'vcf' && draft.sequence ? vcfInputError(draft.sequence, limits) : ''),
    [module, draft.sequence, limits],
  );
  const sequence = useMemo(
    () => (module === 'vcf' ? '' : normalize(draft.sequence)),
    [module, draft.sequence],
  );
  const badCount = useMemo(
    () =>
      module === 'vcf' || module === 'generator' ? 0 : invalidPositions(draft.sequence).length,
    [module, draft.sequence],
  );
  const capability = readiness?.capabilities[module];
  const max =
    module === 'amr'
      ? limits.amr
      : module === 'mutation'
        ? draft.foundation
          ? limits.foundation_compare
          : limits.mutation
        : limits.classify;
  const invalid =
    module === 'generator'
      ? !Number.isInteger(draft.count) ||
        !Number.isInteger(draft.length) ||
        draft.count < 1 ||
        draft.count > 20 ||
        draft.length < 100 ||
        draft.length > 500 ||
        (!!draft.seed && !/^[ACGT]{5}$/i.test(draft.seed))
      : module === 'vcf'
        ? !draft.sequence.trim() || vcfRecords === 0
        : sequence.length < limits.min_sequence ||
          badCount > 0 ||
          /^N+$/.test(sequence) ||
          (module === 'mutation' &&
            (!Number.isInteger(draft.position) ||
              draft.position < 1 ||
              draft.position > sequence.length ||
              sequence[draft.position - 1] === 'N' ||
              (draft.coding &&
                (!Number.isInteger(draft.cdsStart) ||
                  draft.cdsStart < 1 ||
                  draft.cdsStart > sequence.length))));
  const busy = result.status === 'running' || result.status === 'validating';
  const stale = useMemo(
    () => Boolean(result.data && result.fingerprint !== draftFingerprint(draft)),
    [result.data, result.fingerprint, draft],
  );
  const resultSequence = useMemo(() => {
    const rawSeq = result.snapshot?.sequence ?? draft.sequence;
    if (module !== 'classifier') return rawSeq;
    const normalizedResult = normalize(rawSeq);
    if (normalizedResult.length <= limits.classify) return rawSeq;
    return sliceForClassification(
      normalizedResult,
      result.snapshot?.windowStart ?? 1,
      limits.classify,
    ).sequence;
  }, [module, result.snapshot, draft.sequence, limits.classify]);
  const resultSnapshotJson = useMemo(
    () => (result.snapshot ? JSON.stringify(result.snapshot) : result.fingerprint),
    [result.snapshot, result.fingerprint],
  );
  const presets = Object.entries(examples?.presets || {}).filter(
    ([, preset]) => preset.module === presetModules[module],
  );
  return (
    <>
      <div className={styles.headingRow}>
        <div className="page-heading">
          <span className="eyebrow">
            <Beaker size={13} /> ANALYSIS WORKSPACE
          </span>
          <h1>Explore your sequence.</h1>
          <p>Choose a focused tool. Inspect the output alongside its evidence and limitations.</p>
        </div>
        <div className={styles.introBadge}>
          <Badge tone="teal">
            <ShieldCheck size={11} /> Local inference
          </Badge>
        </div>
      </div>
      <nav className={styles.moduleNav} aria-label="Analysis tools">
        {modules.map((m) => (
          <Link
            to={`/analyze/${m.id}`}
            key={m.id}
            className={`${styles.moduleLink} ${module === m.id ? styles.active : ''}`}
            aria-current={module === m.id ? 'page' : undefined}
          >
            <span>{m.number}</span>
            {m.short}
          </Link>
        ))}
      </nav>
      <div className={styles.workflow} aria-label="Analysis workflow">
        {['Input', 'Validate', 'Analyze', 'Inspect', 'Export'].map((step, i) => (
          <span key={step}>
            <b>{i + 1}</b>
            {step}
            {i < 4 && <ArrowRight size={10} />}
          </span>
        ))}
      </div>
      <div className={styles.workspaceGrid}>
        <Panel>
          <div className={styles.inputHeader}>
            <h2>{info.title}</h2>
            <span className={styles.stepLabel}>01 / INPUT</span>
          </div>
          <p className={styles.formNote}>{info.description}</p>
          {module !== 'generator' && module !== 'vcf' && (
            <div className={styles.presetField}>
              <label htmlFor="analysis-example">
                <Beaker size={13} /> Start with an illustrative example
              </label>
              <select
                id="analysis-example"
                value=""
                onChange={(event) => {
                  const preset = examples?.presets[event.target.value];
                  if (preset) {
                    update(module, {
                      sequence: preset.sequence,
                      position: preset.position || 1,
                      alt: preset.alt_base || 'T',
                      coding: false,
                      windowStart: 1,
                    });
                  }
                }}
              >
                <option value="">Choose an example…</option>
                {presets.map(([name, preset]) => (
                  <option key={name} value={name}>
                    {preset.category} · {name}
                  </option>
                ))}
              </select>
            </div>
          )}
          {module === 'mutation' && (
            <div className={styles.resolver}>
              <label htmlFor="variant-identifier">Resolve a variant identifier</label>
              <div className={styles.resolverRow}>
                <input
                  id="variant-identifier"
                  value={draft.query}
                  placeholder="e.g. rs334"
                  onChange={(e) => update(module, { query: e.target.value })}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault();
                      void resolve(draft.query);
                    }
                  }}
                />
                <button
                  type="button"
                  className="button secondary small"
                  disabled={resolving || !draft.query.trim()}
                  onClick={() => void resolve(draft.query)}
                >
                  {resolving ? (
                    <LoaderCircle size={13} className="spinner" />
                  ) : (
                    <Search size={13} />
                  )}{' '}
                  Resolve
                </button>
              </div>
              <p>Uses local examples first. Other rsIDs request an Ensembl reference context.</p>
              {resolveMessage && <Notice error>{resolveMessage}</Notice>}
              {resolved && (
                <div className={styles.resolverRecord}>
                  <strong>
                    {resolved.rsid} · {resolved.gene_symbol || 'Genomic variant'}
                  </strong>
                  <span>
                    Input annotation: {resolved.clinical_significance || 'Unavailable'}.{' '}
                    {resolved.source}.
                  </span>
                </div>
              )}
            </div>
          )}
          {module === 'generator' ? (
            <>
              <div className="form-grid">
                <div className="field">
                  <label htmlFor="generate-count">Number of sequences</label>
                  <input
                    id="generate-count"
                    type="number"
                    min="1"
                    max="20"
                    value={draft.count}
                    onChange={(e) => update(module, { count: Number(e.target.value) })}
                  />
                  <span className="field-help">1–20 samples</span>
                </div>
                <div className="field">
                  <label htmlFor="generate-length">Length per sequence</label>
                  <input
                    id="generate-length"
                    type="number"
                    min="100"
                    max="500"
                    value={draft.length}
                    onChange={(e) => update(module, { length: Number(e.target.value) })}
                  />
                  <span className="field-help">100–500 base pairs</span>
                </div>
              </div>
              <div className={styles.settings}>
                <div className="field">
                  <label htmlFor="generate-seed">Starting 5-mer · optional</label>
                  <input
                    id="generate-seed"
                    maxLength={5}
                    value={draft.seed}
                    placeholder="e.g. TATAA"
                    onChange={(e) => update(module, { seed: e.target.value.toUpperCase() })}
                  />
                  <span className="field-help">
                    Use exactly five A/C/G/T bases, or leave blank for a sampled start.
                  </span>
                </div>
                <Notice>
                  Samples follow local Markov statistics. Regulatory activity is unverified.
                </Notice>
              </div>
            </>
          ) : (
            <>
              <SequenceInput
                value={draft.sequence}
                onChange={(value) => update(module, { sequence: value })}
                max={max}
                label={
                  module === 'mutation'
                    ? 'Reference DNA sequence'
                    : module === 'amr'
                      ? 'Bacterial DNA sequence'
                      : module === 'vcf'
                        ? 'Variant records'
                        : 'DNA sequence'
                }
                vcf={module === 'vcf'}
                limits={limits}
                inputError={
                  module === 'vcf' && vcfRecords === 0 ? vcfError || undefined : undefined
                }
                windowStart={draft.windowStart || 1}
                onWindowChange={
                  module === 'classifier'
                    ? (windowStart) => update(module, { windowStart })
                    : undefined
                }
              />
              {module === 'vcf' && vcfError && vcfRecords > 0 && (
                <Notice>
                  Large VCF detected — records will be inspected in automatic batches.
                </Notice>
              )}
              {module === 'vcf' && (
                <button
                  type="button"
                  className="button quiet small"
                  onClick={() => update(module, { sequence: sampleVcf })}
                >
                  Load example VCF
                </button>
              )}
            </>
          )}
          {module === 'mutation' &&
            sequence.length > (draft.foundation ? limits.foundation_compare : limits.mutation) && (
              <Notice>
                The variant will be scored using a frame-aligned window centered around position{' '}
                {Number.isInteger(draft.position) ? draft.position.toLocaleString() : 1}.
              </Notice>
            )}
          {module === 'mutation' && sequence[draft.position - 1] === 'N' && (
            <Notice error>Choose a position with a known reference base.</Notice>
          )}
          {module === 'mutation' && (
            <div className={styles.settings}>
              <div className="form-grid">
                <div className="field">
                  <label htmlFor="mutation-position">Position · 1-based</label>
                  <input
                    id="mutation-position"
                    type="number"
                    min="1"
                    max={sequence.length || 1}
                    value={draft.position}
                    onChange={(e) => update(module, { position: Number(e.target.value) })}
                  />
                  <span className="field-help">
                    Reference base: {sequence[draft.position - 1] || '—'}
                  </span>
                </div>
                <div className="field">
                  <label htmlFor="mutation-alt">Alternate base</label>
                  <select
                    id="mutation-alt"
                    value={draft.alt}
                    onChange={(e) => update(module, { alt: e.target.value })}
                  >
                    {['A', 'C', 'G', 'T'].map((base) => (
                      <option key={base}>{base}</option>
                    ))}
                  </select>
                </div>
              </div>
              <label className="checkbox">
                <input
                  type="checkbox"
                  checked={draft.coding}
                  onChange={(e) => update(module, { coding: e.target.checked })}
                />{' '}
                This is a continuous coding sequence
              </label>
              {draft.coding && (
                <div className="field">
                  <label htmlFor="coding-start">Coding start in this sequence · 1-based</label>
                  <input
                    id="coding-start"
                    type="number"
                    min="1"
                    max={sequence.length || 1}
                    value={draft.cdsStart}
                    onChange={(e) => update(module, { cdsStart: Number(e.target.value) })}
                  />
                  <span className="field-help">
                    Codon interpretation assumes the supplied sequence has no unspliced introns.
                  </span>
                </div>
              )}
              <label className="checkbox">
                <input
                  type="checkbox"
                  checked={draft.foundation}
                  onChange={(e) => update(module, { foundation: e.target.checked })}
                  disabled={readiness?.capabilities.foundation?.state === 'unavailable'}
                />{' '}
                Include foundation embedding distance · {limits.foundation_compare.toLocaleString()}{' '}
                bp window
              </label>
            </div>
          )}
          {module === 'amr' && (
            <div className={styles.settings}>
              <div className="field">
                <label htmlFor="amr-identity">Minimum alignment identity · %</label>
                <input
                  id="amr-identity"
                  type="number"
                  min="50"
                  max="100"
                  value={draft.identity}
                  onChange={(e) => update(module, { identity: Number(e.target.value) })}
                />
              </div>
              <label className="checkbox">
                <input
                  type="checkbox"
                  checked={draft.reverse}
                  onChange={(e) => update(module, { reverse: e.target.checked })}
                />{' '}
                Search both strands
              </label>
              <p className={styles.formNote}>
                Gene-level hits also require 80% reference coverage. Shorter matches are reported as
                fragments.
              </p>
            </div>
          )}
          {capability?.state === 'unavailable' && (
            <Notice error>
              {capability.message}. Read setup instructions in Methods & Models.
            </Notice>
          )}
          <div className={styles.runRow}>
            <button
              className="button primary"
              type="button"
              disabled={
                busy ||
                invalid ||
                capability?.state === 'unavailable' ||
                (module === 'amr' && (draft.identity < 50 || draft.identity > 100))
              }
              onClick={() => void run(module)}
            >
              {busy ? <LoaderCircle className="spinner" size={15} /> : <Play size={14} />}{' '}
              {busy
                ? result.status === 'validating'
                  ? 'Validating input…'
                  : 'Running analysis…'
                : module === 'vcf'
                  ? 'Inspect VCF'
                  : module === 'generator'
                    ? 'Generate sequences'
                    : 'Run analysis'}
            </button>
            <p className={styles.runHint}>
              {invalid
                ? 'Add valid input and review the limits above to continue.'
                : 'Inputs stay in this browser session. Run only when ready.'}
            </p>
          </div>
        </Panel>
        <Panel>
          <div className={styles.resultHeader}>
            <h2>Results & evidence</h2>
            <div>
              {result.status === 'success' && (
                <Badge tone="teal">
                  <CircleCheck size={11} /> Complete
                </Badge>
              )}
              <span className={styles.stepLabel}>02 / INSPECT</span>
            </div>
          </div>
          <div aria-live="polite" aria-atomic="true">
            {busy && (
              <div className={styles.status}>
                <LoaderCircle size={17} className="spinner" />
                <span>
                  {result.progress?.label ||
                    (result.status === 'validating'
                      ? 'Checking your input…'
                      : 'Analyzing locally. This may take a moment.')}
                </span>
                <button
                  type="button"
                  className="button secondary small"
                  onClick={() => cancelRun(module)}
                >
                  Cancel
                </button>
              </div>
            )}
            {result.status === 'success' && (
              <span className="sr-only">
                Analysis complete. Results and evidence are ready below.
              </span>
            )}
          </div>
          {result.error && (
            <Notice error>
              {result.error}
              {result.requestId && (
                <div>
                  Request ID: <code>{result.requestId}</code>
                </div>
              )}
              <button
                className="text-button"
                type="button"
                disabled={busy || invalid}
                onClick={() => void run(module)}
              >
                Retry analysis
              </button>
            </Notice>
          )}
          {stale && (
            <Notice>
              Your inputs or settings have changed. These results belong to the previous run;
              analyze again to update them.
            </Notice>
          )}
          {result.data ? (
            <ResultView
              key={result.completed}
              module={module}
              result={result.data}
              sequence={resultSequence}
              inputSnapshot={resultSnapshotJson}
              completed={result.completed}
            />
          ) : (
            !busy &&
            !result.error && (
              <Empty
                title={
                  module === 'vcf'
                    ? 'Your variant records, clearly explained'
                    : 'See the evidence behind the output'
                }
              >
                {module === 'vcf'
                  ? 'Import a VCF to inspect full alleles, original coordinates, and scoring status for every record.'
                  : 'Choose an example or add your own input, then run an analysis. Scores, sequence context, and limitations will appear here.'}
              </Empty>
            )
          )}
          {module === 'mutation' &&
            result.data &&
            !stale &&
            resolved?.gene_symbol &&
            accessions[resolved.gene_symbol] && (
              <StructurePanel
                accession={accessions[resolved.gene_symbol]}
                gene={resolved.gene_symbol}
              />
            )}
        </Panel>
      </div>
    </>
  );
}
