import { useState } from 'react';
import { ArrowDownToLine } from 'lucide-react';
import { Badge, CopyButton, ExportControls, Notice } from '../components/ui';
import { download, normalize, type Module, type Results, type Schema } from '../domain';
import styles from './studio.module.css';

function Metric({ title, value, hint }: { title: string; value: string | number; hint?: string }) {
  return (
    <div className={styles.metric}>
      <span>{title}</span>
      <strong>{value}</strong>
      {hint && <small>{hint}</small>}
    </div>
  );
}
export function Metrics({
  items,
}: {
  items: { title: string; value: string | number; hint?: string }[];
}) {
  return (
    <div className={styles.metrics}>
      {items.map((item) => (
        <Metric key={item.title} {...item} />
      ))}
    </div>
  );
}

export function SequenceEvidence({
  sequence,
  position = 1,
  start = 1,
}: {
  sequence: string;
  position?: number;
  start?: number;
}) {
  const seq = normalize(sequence);
  const index = Math.max(0, position - start);
  const left = Math.max(0, index - 30),
    right = Math.min(seq.length, index + 31);
  return (
    <div>
      <div className={styles.sectionLabel}>
        <h3>Sequence context</h3>
        <span>
          {start + left}–{start + right - 1} BP
        </span>
      </div>
      <div className={styles.sequence}>
        <span>{seq.slice(left, index)}</span>
        <mark>{seq[index] || ''}</mark>
        <span>{seq.slice(index + 1, right)}</span>
      </div>
    </div>
  );
}

function Classification({
  result,
  sequence,
}: {
  result: Schema['ClassifyResponse'];
  sequence: string;
}) {
  const [position, setPosition] = useState(1);
  const scores = result.saliency_scores || [];
  const displayed = Array.from({ length: Math.min(240, scores.length) }, (_, i) => {
    const from = Math.floor((i * scores.length) / Math.min(240, scores.length));
    const to = Math.max(
      from + 1,
      Math.floor(((i + 1) * scores.length) / Math.min(240, scores.length)),
    );
    return Math.max(...scores.slice(from, to));
  });
  return (
    <>
      <Metrics
        items={[
          {
            title: 'Predicted class',
            value: result.predicted_class.replace('_', ' '),
            hint: 'Synthetic-trained CNN',
          },
          {
            title: 'Model score',
            value: `${(100 * result.confidence).toFixed(1)}%`,
            hint: 'Uncalibrated output',
          },
          {
            title: 'Sequence',
            value: `${result.sequence_length} bp`,
            hint: `${result.gc_content.toFixed(1)}% GC`,
          },
        ]}
      />
      <div className={styles.sectionLabel}>
        <h3>Class scores</h3>
        <span>MODEL OUTPUT</span>
      </div>
      <div className={styles.bars}>
        {Object.entries(result.probabilities).map(([key, value]) => (
          <div className={styles.barRow} key={key}>
            <span>{key.replace('_', ' ')}</span>
            <div className={styles.barTrack}>
              <span className={styles.barFill} style={{ width: `${value * 100}%` }} />
            </div>
            <strong>{(value * 100).toFixed(1)}%</strong>
          </div>
        ))}
      </div>
      {scores.length > 0 && (
        <>
          <div className={styles.sectionLabel}>
            <h3>Which bases influenced the model?</h3>
            <span>INPUT × GRADIENT</span>
          </div>
          <svg
            className={styles.saliency}
            viewBox="0 0 600 90"
            preserveAspectRatio="none"
            role="img"
            aria-label="Saliency across the sequence. Use the base selector and motif table below to inspect exact positions."
          >
            {displayed.map((value, i) => (
              <rect
                key={i}
                x={(i * 600) / displayed.length}
                y={78 - value * 65}
                width={Math.max(1, 600 / displayed.length - 1)}
                height={Math.max(1, value * 65)}
                fill="var(--teal)"
                opacity=".75"
              />
            ))}
            <line
              x1={(position / scores.length) * 600}
              x2={(position / scores.length) * 600}
              y1="3"
              y2="85"
              stroke="var(--blue)"
              strokeWidth="2"
            />
          </svg>
          <div className={styles.rangeField}>
            <label htmlFor="saliency-base">Inspect base</label>
            <input
              id="saliency-base"
              type="range"
              min="1"
              max={scores.length}
              value={position}
              onChange={(e) => setPosition(Number(e.target.value))}
            />
            <output htmlFor="saliency-base">{position} bp</output>
          </div>
          <p className={styles.formNote}>
            Base {position}: normalized attribution {(scores[position - 1] || 0).toFixed(3)}. Chart
            bins show the strongest attribution in each interval.
          </p>
          <SequenceEvidence sequence={sequence} position={position} />
        </>
      )}
      {!!result.top_motifs?.length && (
        <div className="table-wrap">
          <table>
            <caption>High-attribution regions · coordinates are 1-based inclusive</caption>
            <thead>
              <tr>
                <th>Region</th>
                <th>Sequence</th>
                <th>Attribution</th>
                <th>Inspect</th>
              </tr>
            </thead>
            <tbody>
              {result.top_motifs.map((motif, i) => (
                <tr key={i}>
                  <td>
                    {String(motif.start)}–{String(motif.end)}
                  </td>
                  <td className="mono">{String(motif.motif_sequence || '')}</td>
                  <td>{Number(motif.mean_importance || 0).toFixed(3)}</td>
                  <td>
                    <button
                      type="button"
                      className={styles.tableSelect}
                      onClick={() => setPosition(Number(motif.start))}
                    >
                      Base {String(motif.start)}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className={styles.interpretation}>{result.interpretation}</p>
    </>
  );
}

function Mutation({ result }: { result: Schema['MutationResponse'] }) {
  const codon = result.codon_info;
  return (
    <>
      <Metrics
        items={[
          {
            title: 'Base change',
            value: `${result.reference_base} → ${result.alternate_base}`,
            hint: `Position ${result.position}`,
          },
          {
            title: 'Comparison score',
            value: result.comparison_score.toFixed(3),
            hint: 'Uncalibrated · 0 to 1',
          },
          {
            title: 'GC change',
            value: `${result.delta_gc > 0 ? '+' : ''}${result.delta_gc.toFixed(2)}%`,
            hint: 'Percentage points',
          },
        ]}
      />
      <Badge>{result.verdict}</Badge>
      <p className={styles.formNote}>
        Method: {result.score_method.replaceAll('_', ' ')}
        {result.raw_model_score != null &&
          ` · Raw model output ${result.raw_model_score.toFixed(3)}`}
      </p>
      <p className={styles.interpretation}>{result.interpretation}</p>
      <div className={styles.sectionLabel}>
        <h3>Reference context</h3>
        <span>BASE {result.position}</span>
      </div>
      <div className={styles.sequence}>{result.flanking_window_wt}</div>
      <div className={styles.sectionLabel}>
        <h3>Alternate context</h3>
        <span>3-MER SHIFT {result.kmer_perturbation.toFixed(4)}</span>
      </div>
      <div className={styles.sequence}>{result.flanking_window_mut}</div>
      <p className={styles.formNote}>
        CNN input window: bases {result.scored_window_start}–{result.scored_window_end}. Variant
        coordinates remain relative to your full input.
      </p>
      {codon ? (
        <details open>
          <summary>Consequence under your supplied coding frame</summary>
          <div className="table-wrap">
            <table>
              <tbody>
                {[
                  ['Type', codon.variant_type],
                  ['Codon', `${codon.codon_ref} → ${codon.codon_mut}`],
                  ['Protein', codon.hgvs_protein],
                  ['Grantham distance', codon.grantham_score],
                  ['BLOSUM62', codon.blosum62_score],
                ].map(([label, value]) => (
                  <tr key={String(label)}>
                    <th scope="row">{String(label)}</th>
                    <td>{String(value ?? 'Unavailable')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Notice>
            Derived from the continuous coding frame you supplied. This does not establish a
            verified transcript or clinical consequence.
          </Notice>
        </details>
      ) : (
        <Notice>No coding frame was supplied. Protein consequences are unavailable.</Notice>
      )}
      {result.foundation_delta != null && (
        <Notice>
          Foundation embedding cosine distance: {result.foundation_delta.toFixed(5)}. This is an
          exploratory representation shift.
        </Notice>
      )}
    </>
  );
}

function Generated({ result }: { result: Schema['GenerateResponse'] }) {
  return (
    <>
      <Metrics
        items={[
          { title: 'Sequences', value: result.sequences.length },
          { title: 'Mean GC', value: `${result.mean_gc_content.toFixed(1)}%` },
          { title: 'Generator', value: `Order ${result.generator_order}`, hint: 'Markov chain' },
        ]}
      />
      <button
        type="button"
        className="button secondary small"
        onClick={() =>
          download(
            'genomelens-generated.fasta',
            result.sequences
              .map((s) => `>${s.id}\n${s.sequence.match(/.{1,80}/g)?.join('\n')}`)
              .join('\n'),
            'text/plain',
          )
        }
      >
        <ArrowDownToLine size={14} /> Download FASTA
      </button>
      {result.sequences.map((record) => (
        <div className={styles.generated} key={record.id}>
          <div className={styles.generatedHeader}>
            <strong>{record.id}</strong>
            <span>
              {record.length} bp · {record.gc_content.toFixed(1)}% GC
            </span>
          </div>
          <div className={styles.sequence}>{record.sequence}</div>
          <div className={styles.generatedHeader}>
            <span>
              Promoter model score:{' '}
              {record.promoter_fidelity_pct == null
                ? 'Unavailable'
                : `${record.promoter_fidelity_pct.toFixed(1)}%`}
            </span>
            <CopyButton text={record.sequence} />
          </div>
        </div>
      ))}
    </>
  );
}

function MatchTable({ hits, title }: { hits: Schema['AmrHit'][]; title: string }) {
  return (
    <div className="table-wrap">
      <table>
        <caption>{title}</caption>
        <thead>
          <tr>
            <th>Reference</th>
            <th>Identity</th>
            <th>Ref. coverage</th>
            <th>Query coverage</th>
            <th>Input range</th>
          </tr>
        </thead>
        <tbody>
          {hits.map((hit, i) => (
            <tr key={`${hit.gene_id}-${hit.strand}-${i}`}>
              <td>
                <strong>{hit.gene_symbol}</strong>
                <br />
                <span className="muted">{hit.drug_class}</span>
              </td>
              <td>{hit.identity_pct.toFixed(1)}%</td>
              <td>{hit.reference_coverage_pct.toFixed(1)}%</td>
              <td>{hit.query_coverage_pct.toFixed(1)}%</td>
              <td>
                {hit.match_start}–{hit.match_end}
                <br />
                <span className="muted">
                  Strand {hit.strand} · {hit.aligned_length} columns
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Amr({ result }: { result: Schema['AmrResponse'] }) {
  return (
    <>
      <Metrics
        items={[
          { title: 'Gene-level hits', value: result.total_hits, hint: '≥80% reference coverage' },
          {
            title: 'Fragments',
            value: result.fragments?.length || 0,
            hint: 'Below coverage threshold',
          },
          {
            title: 'Top gene identity',
            value: result.total_hits ? `${result.top_identity_pct.toFixed(1)}%` : '—',
            hint: 'Exact matches / columns',
          },
        ]}
      />
      <p className={styles.interpretation}>{result.interpretation}</p>
      {result.hits.length > 0 ? (
        <MatchTable hits={result.hits} title="Gene-level matches" />
      ) : (
        <Notice>No gene-level match meets the selected identity and coverage thresholds.</Notice>
      )}
      {!!result.fragments?.length && (
        <MatchTable
          hits={result.fragments}
          title="Partial reference fragments · not gene-level hits"
        />
      )}
      <p className={styles.formNote}>Coordinates: {result.coordinate_system}.</p>
    </>
  );
}

function Vcf({ result }: { result: Schema['VcfBatchResponse'] }) {
  const [filter, setFilter] = useState('all');
  const rows = result.variants.filter((row) => filter === 'all' || row.status === filter);
  return (
    <>
      <Metrics
        items={[
          { title: 'Scored', value: result.scored_count },
          {
            title: 'Unsupported',
            value: result.unsupported_count,
            hint: 'Retained for inspection',
          },
          { title: 'Invalid', value: result.invalid_count, hint: 'Review input fields' },
        ]}
      />
      <Notice>
        No verified genomic/transcript mappings are bundled. Unsupported records retain their
        original alleles and coordinates.
      </Notice>
      <div className="field">
        <label htmlFor="vcf-status">Filter records</label>
        <select id="vcf-status" value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="all">All records ({result.total_variants})</option>
          <option value="scored">Scored</option>
          <option value="unsupported">Unsupported</option>
          <option value="invalid">Invalid</option>
        </select>
      </div>
      {rows.length ? (
        <div className="table-wrap">
          <table>
            <caption>Variant records · input annotation is separate from model output</caption>
            <thead>
              <tr>
                <th>Variant / locus</th>
                <th>REF → ALT</th>
                <th>Status</th>
                <th>Reason / annotation</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row, i) => (
                <tr key={`${row.line_number}-${i}`}>
                  <td>
                    <strong>{row.variant_id}</strong>
                    <br />
                    <span className="mono">
                      {row.chromosome}:{row.position ?? '?'}
                    </span>
                    <br />
                    <span className="muted">Line {row.line_number}</span>
                  </td>
                  <td className="mono">
                    {row.ref_allele} → {row.alt_allele}
                  </td>
                  <td>
                    <Badge
                      tone={
                        row.status === 'scored'
                          ? 'teal'
                          : row.status === 'invalid'
                            ? 'red'
                            : 'amber'
                      }
                    >
                      {row.status}
                    </Badge>
                    {row.comparison_score != null && <p>Score {row.comparison_score.toFixed(3)}</p>}
                  </td>
                  <td>
                    {row.reason}
                    {row.database_annotation && (
                      <p className="muted">Input annotation: {row.database_annotation}</p>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <Notice>No records have this status.</Notice>
      )}
    </>
  );
}

export function ResultView({
  module,
  result,
  sequence,
  inputSnapshot,
  completed,
}: {
  module: Module;
  result: Results;
  sequence: string;
  inputSnapshot?: string;
  completed?: string;
}) {
  return (
    <>
      {'probabilities' in result && <Classification result={result} sequence={sequence} />}
      {'comparison_score' in result && <Mutation result={result} />}
      {'sequences' in result && <Generated result={result} />}
      {'hits' in result && <Amr result={result} />}
      {'variants' in result && <Vcf result={result} />}
      <details>
        <summary>Method, provenance & limitations</summary>
        <p className={styles.formNote}>
          {result.provenance} · v{result.model_version}
        </p>
        <ul className={styles.evidenceList}>
          {result.warnings?.map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
      </details>
      <div className={styles.resultFooter}>
        <ExportControls
          result={result}
          name={module}
          metadata={{
            input_snapshot: inputSnapshot ? JSON.parse(inputSnapshot) : undefined,
            completed_at: completed,
          }}
        />
        <span className={styles.resultMeta}>
          JSON includes the analyzed input. CSV includes results, provenance, and warnings.
        </span>
      </div>
    </>
  );
}
