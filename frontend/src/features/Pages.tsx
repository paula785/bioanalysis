import { useEffect, useState, type CSSProperties } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  ArrowUpRight,
  BookOpenCheck,
  Cpu,
  Database,
  Dna,
  FileSearch,
  FlaskConical,
  GitBranch,
  GraduationCap,
  HardDrive,
  Layers3,
  Lock,
  Microscope,
  ScanLine,
  ShieldCheck,
  Sparkles,
  Workflow,
} from 'lucide-react';
import { api } from '../api/client';
import { defaultLimits, modules, type Schema } from '../domain';
import { useStudio } from '../state';
import { Badge, Notice, Panel } from '../components/ui';
import styles from './studio.module.css';

const icons = [ScanLine, GitBranch, Sparkles, ShieldCheck, FileSearch];
const engineNames: Record<string, string> = {
  classifier: 'Regulatory classifier',
  mutation: 'Variant comparison',
  generator: 'Markov generator',
  amr: 'AMR reference matcher',
  foundation: 'Nucleotide Transformer',
  dnabert2: 'DNABERT-2',
};

export function Overview() {
  const { readiness, runs } = useStudio();
  const complete = Object.values(runs).filter((run) => run.data).length;
  return (
    <>
      <div className={styles.headingRow}>
        <div className="page-heading">
          <span className="eyebrow">
            <FlaskConical size={13} /> YOUR LOCAL RESEARCH WORKSPACE
          </span>
          <h1>A clearer view of your sequence.</h1>
          <p>
            Explore DNA patterns, compare variants, and inspect the evidence in one connected
            studio.
          </p>
        </div>
        <div className={styles.introBadge}>
          <Badge tone="teal">Research & education</Badge>
        </div>
      </div>
      <section className={styles.hero}>
        <div>
          <span className="eyebrow">FROM SEQUENCE TO INSIGHT</span>
          <h2>
            Start with a question.
            <br />
            Explore it, base by base.
          </h2>
          <p>
            Choose a tool, try an example, or bring your own sequence. Every result includes its
            method, source, and limits.
          </p>
          <Link to="/analyze/classifier" className="button primary">
            Open analysis studio <ArrowRight size={14} />
          </Link>
        </div>
        <div className={styles.heroArt} aria-hidden="true">
          {['AT', 'CG', 'GC', 'TA', 'CG', 'AT', 'TA'].map((pair, i) => (
            <div
              key={i}
              className={styles.basePair}
              style={
                {
                  '--width': `${50 + Math.sin(i) * 35}px`,
                  '--shift': `${Math.cos(i) * 27}px`,
                } as CSSProperties
              }
            >
              <span>{pair[0]}</span>
              <i />
              <span>{pair[1]}</span>
            </div>
          ))}
        </div>
      </section>
      <div className={styles.sectionLabel}>
        <h2>Choose your workflow</h2>
        <span>05 RESEARCH TOOLS</span>
      </div>
      <div className={styles.toolGrid}>
        {modules.map((module, i) => {
          const Icon = icons[i];
          return (
            <Link className={styles.toolCard} key={module.id} to={`/analyze/${module.id}`}>
              <div className={styles.toolIcon}>
                <Icon size={23} strokeWidth={1.4} />
                <span>MODULE {module.number}</span>
              </div>
              <h3>{module.title}</h3>
              <p>{module.description}</p>
              <span>
                Open workspace <ArrowUpRight size={12} />
              </span>
            </Link>
          );
        })}
        <Link className={styles.toolCard} to="/gene-explorer">
          <div className={styles.toolIcon}>
            <Layers3 size={23} strokeWidth={1.4} />
            <span>EXPLORE</span>
          </div>
          <h3>Gene landscape</h3>
          <p>Inspect illustrative gene features and compare model scores across sliding windows.</p>
          <span>
            Explore the catalog <ArrowUpRight size={12} />
          </span>
        </Link>
      </div>
      <div className={styles.overviewBottom}>
        <Panel>
          <h2>A dependable way to explore</h2>
          {[
            [
              'Bring your sequence',
              'Paste DNA or select a FASTA record. Validation keeps changes explicit.',
            ],
            [
              'Run a focused analysis',
              'Choose settings and run when ready. Results stay available as you navigate.',
            ],
            [
              'Inspect and take it with you',
              'Review scores alongside evidence, then export JSON, CSV, or generated FASTA.',
            ],
          ].map(([title, text], i) => (
            <div className={styles.listNumber} key={title}>
              <span>{i + 1}</span>
              <div>
                <strong>{title}</strong>
                <p>{text}</p>
              </div>
            </div>
          ))}
          <p className={styles.formNote}>
            {complete
              ? `${complete} workflow result(s) available in this session.`
              : 'Start with an example to see the complete workflow.'}
          </p>
        </Panel>
        <Panel>
          <div className={styles.sectionLabel}>
            <h2>Local engines</h2>
            <Badge>CPU / local</Badge>
          </div>
          <div className={styles.engineList}>
            {Object.entries(readiness?.capabilities || {}).map(([key, capability]) => (
              <div className={styles.engine} key={key}>
                <span>{engineNames[key] || key}</span>
                <Badge
                  tone={
                    capability.state === 'ready'
                      ? 'teal'
                      : capability.state === 'not_loaded'
                        ? 'neutral'
                        : 'amber'
                  }
                >
                  {capability.state === 'ready'
                    ? 'Ready'
                    : capability.state === 'not_loaded'
                      ? 'On demand'
                      : 'Unavailable'}
                </Badge>
              </div>
            ))}
          </div>
          <Link to="/methods" className="button quiet small">
            Explore methods and limitations <ArrowRight size={12} />
          </Link>
        </Panel>
      </div>
    </>
  );
}

export function Methods({ learning = false }: { learning?: boolean }) {
  const [card, setCard] = useState<Schema['ModelCardResponse']>();
  const [error, setError] = useState('');
  useEffect(() => {
    let active = true;
    api
      .card()
      .then((data) => {
        if (active) setCard(data);
      })
      .catch((err) => {
        if (active) setError(String(err));
      });
    return () => {
      active = false;
    };
  }, []);
  return (
    <>
      <div className="page-heading">
        <span className="eyebrow">EVIDENCE & TRANSPARENCY</span>
        <h1>
          {learning ? 'Understand what you are exploring.' : 'Methods, models, and their limits.'}
        </h1>
        <p>
          Read the method behind each tool. Recorded training metrics describe synthetic examples;
          they do not establish clinical or experimental validity.
        </p>
      </div>
      {error && <Notice error>{error}</Notice>}
      <div className={styles.pageGrid}>
        {[
          [
            'Sequence classification',
            'A three-block 1D convolutional network assigns scores to promoter, enhancer, splice-site, and background classes. Input × gradient attribution shows which bases influenced this particular network.',
            'Scores are uncalibrated. The recorded evaluation uses synthetic motif examples and a 300 bp input window. Saliency is model sensitivity, not evidence of a functional binding site.',
          ],
          [
            'Variant comparison',
            'A Siamese CNN compares local reference and alternate windows. Optional codon rules are applied only under an explicitly supplied coding frame.',
            'The combined heuristic has not been independently benchmarked. A supplied coding frame assumes a continuous coding sequence; genomic introns require a verified transcript mapping.',
          ],
          [
            'Synthetic sequence generation',
            'An order-5 Markov model samples next-base transitions from a predominantly synthetic promoter-grammar corpus. Optional classification adds a promoter score.',
            'Generated sequences have no experimentally demonstrated activity. Classifier agreement measures the classifier’s output, not promoter fidelity.',
          ],
          [
            'AMR reference screening',
            'K-mer seeds nominate local alignments. Identity counts exact matches over alignment columns, including gaps. Gene-level hits require at least 80% reference coverage.',
            'The bundled five-record collection is illustrative. Fragments are reported separately. A hit or absence of hits does not establish antimicrobial susceptibility.',
          ],
          [
            'VCF inspection',
            'Records retain their original coordinates and complete alleles. The inspector distinguishes invalid, unsupported, and scored rows. Input annotations remain separate from predictions.',
            'No verified assembly/transcript mappings are bundled. Imported records can be inspected and exported, but receive no invented genomic consequences.',
          ],
          [
            'Foundation representations',
            'DNABERT-2 and Nucleotide Transformer extract pretrained sequence embeddings. Optional cosine distance compares reference and alternate representations.',
            'Embedding distance is exploratory and is not a pathogenicity probability. Each model asset carries its own license and setup requirements.',
          ],
        ].map(([title, description, limitation]) => (
          <Panel key={title} className={styles.prose}>
            <h2>{title}</h2>
            <p>{description}</p>
            <Notice>{limitation}</Notice>
          </Panel>
        ))}
      </div>
      {card && (
        <>
          <h2 style={{ marginTop: 28 }}>Recorded model evidence</h2>
          {card.warnings.map((warning) => (
            <Notice key={warning}>{warning}</Notice>
          ))}
          <div className={styles.pageGrid}>
            {Object.entries(card.datasets).map(([key, description]) => (
              <Panel key={key} className={styles.prose}>
                <h3>{key.replaceAll('_', ' ')}</h3>
                <p>{description}</p>
              </Panel>
            ))}
          </div>
          <Panel className={styles.modelCard}>
            <details>
              <summary>Inspect recorded metrics and model metadata</summary>
              <pre>
                {JSON.stringify(
                  { metrics: card.metrics, foundation_models: card.pretrained_foundation_models },
                  null,
                  2,
                )}
              </pre>
            </details>
          </Panel>
        </>
      )}
    </>
  );
}

const audienceCards = [
  {
    eyebrow: 'LEARN & EXPERIMENT',
    title: 'Bioinformatics, Biology & CS Students',
    description:
      'Understand how 1D-CNNs, Input × Gradient saliency, codon/Grantham distances, Markov chains, and transformer embeddings work on real or illustrative DNA without cloud GPUs.',
    to: '/analyze/classifier',
    linkLabel: 'Open 01 Classify',
    icon: GraduationCap,
  },
  {
    eyebrow: 'AUDIT & TEACH',
    title: 'Educators, Supervisors & Academic Reviewers',
    description:
      'A transparent teaching and capstone workspace where every result discloses its scoring method, dataset provenance, and scientific limits.',
    to: '/methods',
    linkLabel: 'Inspect methods & limits',
    icon: BookOpenCheck,
  },
  {
    eyebrow: 'EXTEND & VERIFY',
    title: 'Computational Biology & ML Prototypers',
    description:
      'Reference local-first architecture pairing PyTorch, Biopython, and Hugging Face foundation models (DNABERT-2, Nucleotide Transformer) with an OpenAPI-typed React client and SHA-256 asset-manifest.json verification.',
    href: '/api/docs',
    linkLabel: 'Explore API reference',
    icon: Cpu,
  },
  {
    eyebrow: 'INSPECT LOCALLY',
    title: 'Local Sequence & Variant Explorers',
    description:
      'Fast, in-memory sequence and variant inspection with session-only privacy and support for arbitrary-length inputs.',
    to: '/gene-explorer',
    linkLabel: 'Open Gene Explorer',
    icon: Microscope,
  },
];

const supportedFormats = [
  {
    extensions: ['.fasta', '.fa', '.fna'],
    type: 'FASTA (single & multi-record)',
    handling:
      'Parses record headers and uppercase bases while preserving non-ACGTN characters for explicit review; multi-record files prompt you to pick a record.',
    scope: 'Modules 01, 02, 04',
  },
  {
    extensions: ['.fastq', '.fq'],
    type: 'FASTQ sequencing reads',
    handling:
      'Parses 4-line @header, sequence, +, and quality blocks, extracting nucleotide reads cleanly into local sequence inputs.',
    scope: 'Modules 01, 02, 04',
  },
  {
    extensions: ['.gb', '.gbk', '.genbank'],
    type: 'GenBank flat files',
    handling:
      'Reads single or multi-record LOCUS / DEFINITION entries and extracts sequence bases from ORIGIN ... // blocks.',
    scope: 'Modules 01, 02, 04',
  },
  {
    extensions: ['.vcf'],
    type: 'VCF 4.x variant records',
    handling:
      'Preserves original coordinates and full REF/ALT alleles verbatim, keeping input annotations separate from SNV scoring.',
    scope: 'Module 05 Inspect VCF',
  },
  {
    extensions: ['.gz', '.bgz', '.zip'],
    type: 'Compressed DNA / VCF archives',
    handling:
      'Decompressed directly in browser memory via native Gzip/BGZF and Deflate-raw ZIP streams with decompressed size guards.',
    scope: 'Sequence & VCF uploads',
  },
  {
    extensions: ['.pdb'],
    type: '3D structure (AlphaFold fetch)',
    handling:
      'Fetched on demand from AlphaFold DB for reference genes and rendered locally in the interactive 3D structure viewer (not uploaded via sequence input).',
    scope: 'Fetched on demand · Module 02 & Gene Explorer',
  },
];

const workflowNodes = [
  {
    step: 'MODULE 01',
    title: '01 Classify',
    to: '/analyze/classifier',
    connection: 'Core regulatory scorer',
    description:
      'Assigns promoter, enhancer, splice-site, and background scores with Input × Gradient base saliency; also cross-scores Module 03 outputs and Gene Explorer windows.',
    icon: ScanLine,
  },
  {
    step: 'MODULE 02',
    title: '02 Compare',
    to: '/analyze/mutation',
    connection: 'SNV · Codons · 3D .pdb',
    description:
      'Compares reference vs. alternate alleles using a Siamese CNN, optional reading-frame codon/Grantham shifts, optional DNABERT-2 / Nucleotide Transformer cosine distances, and Ensembl rsID lookup.',
    icon: GitBranch,
  },
  {
    step: 'MODULE 03',
    title: '03 Generate',
    to: '/analyze/generator',
    connection: 'Cross-scored by Module 01',
    description:
      'Samples synthetic sequences from an order-5 Markov promoter model (with optional 5-mer seed), automatically cross-scores each sequence with Module 01, and exports FASTA.',
    icon: Sparkles,
  },
  {
    step: 'MODULE 04',
    title: '04 Screen',
    to: '/analyze/amr',
    connection: 'AMR reference matching',
    description:
      'Seeds k-mer local alignments against bundled illustrative resistance genes, separating ≥80% coverage gene-level hits from partial contig fragments.',
    icon: ShieldCheck,
  },
  {
    step: 'MODULE 05',
    title: '05 Inspect VCF',
    to: '/analyze/vcf',
    connection: 'Multi-batch variant triage',
    description:
      'Inspects VCF 4.x files in header-preserving batches, distinguishing invalid, unsupported, and SNV-scored rows without inventing genomic consequences.',
    icon: FileSearch,
  },
  {
    step: 'EXPLORE',
    title: 'Gene Explorer',
    to: '/gene-explorer',
    connection: 'Windowed Module 01 scan',
    description:
      'Navigates illustrative gene feature tracks (HBB, TP53, BRCA1, CFTR, APOE), scans sliding windows through Module 01, and loads on-demand AlphaFold 3D structures.',
    icon: Layers3,
  },
];

export function About() {
  const { readiness, connectionError } = useStudio();
  const capabilities = Object.entries(readiness?.capabilities || {});
  const readyCount = capabilities.filter(([, cap]) => cap.state === 'ready').length;
  const onDemandCount = capabilities.filter(([, cap]) => cap.state === 'not_loaded').length;
  const unavailableCount = capabilities.filter(([, cap]) => cap.state === 'unavailable').length;
  const limits = { ...defaultLimits, ...readiness?.limits };

  return (
    <>
      <div className={styles.headingRow}>
        <div className="page-heading">
          <span className="eyebrow">
            <Dna size={13} aria-hidden="true" /> ABOUT THE STUDIO
          </span>
          <h1>Built for careful exploration.</h1>
          <p>
            A connected, local-first computational biology workspace for learning, hypothesis
            exploration, and transparent sequence analysis.
          </p>
        </div>
        <div className={styles.introBadge}>
          <Badge tone="teal">MIT · Research &amp; education</Badge>
        </div>
      </div>

      <div className={styles.aboutStack}>
        <Panel className={styles.prose}>
          <div className={styles.aboutIdentityGrid}>
            <div>
              <div className={styles.aboutLogo}>
                <Dna size={32} aria-hidden="true" />
                <strong>GenomeLens</strong>
                <Badge tone="teal">v3.1.0</Badge>
                <Badge>MIT License</Badge>
              </div>
              <p>
                GenomeLens brings sequence models, evidence attribution, variant inspection, and
                biological illustrations into one local studio. It supports classroom exploration,
                capstone validation, and reproducible JSON, CSV, and FASTA exports.
              </p>
              <p>
                Source code is MIT licensed. Pretrained models (including DNABERT-2 and Nucleotide
                Transformer) and external datasets retain their own licenses—consult{' '}
                <code>asset-manifest.json</code> and model cards before redistributing assets.
              </p>
              <div className={styles.aboutActions}>
                <a
                  className="button primary"
                  href="https://github.com/paula785/bioanalysis"
                  target="_blank"
                  rel="noreferrer"
                >
                  View on GitHub <ArrowUpRight size={14} aria-hidden="true" />
                </a>
                <Link className="button secondary" to="/methods">
                  Read methods &amp; models <ArrowRight size={14} aria-hidden="true" />
                </Link>
                <a className="button secondary" href="/api/docs" target="_blank" rel="noreferrer">
                  API reference <ArrowUpRight size={14} aria-hidden="true" />
                </a>
              </div>
            </div>

            <div className={styles.aboutReadinessCard}>
              <div className={styles.aboutReadinessTop}>
                <h2>Live engine readiness</h2>
                {connectionError ? (
                  <Badge tone="red">API unavailable</Badge>
                ) : readiness ? (
                  <Badge tone="teal">
                    {readyCount} ready · {onDemandCount} on demand
                  </Badge>
                ) : (
                  <Badge>Connecting…</Badge>
                )}
              </div>

              <div className={styles.aboutReadinessStats}>
                <div className={`${styles.aboutStatBox} ${styles.aboutStatReady}`}>
                  <span>Ready</span>
                  <strong>{readiness ? readyCount : '—'}</strong>
                  <small>Loaded locally</small>
                </div>
                <div className={styles.aboutStatBox}>
                  <span>On demand</span>
                  <strong>{readiness ? onDemandCount : '—'}</strong>
                  <small>Load on run</small>
                </div>
                <div className={styles.aboutStatBox}>
                  <span>Unavailable</span>
                  <strong>{readiness ? unavailableCount : '—'}</strong>
                  <small>Unverified asset</small>
                </div>
              </div>

              {capabilities.length > 0 ? (
                <div className={styles.aboutEnginePills}>
                  {capabilities.map(([key, capability]) => (
                    <div className={styles.aboutEngineRow} key={key}>
                      <span>{engineNames[key] || key}</span>
                      <Badge
                        tone={
                          capability.state === 'ready'
                            ? 'teal'
                            : capability.state === 'not_loaded'
                              ? 'neutral'
                              : 'amber'
                        }
                      >
                        {capability.state === 'ready'
                          ? 'Ready'
                          : capability.state === 'not_loaded'
                            ? 'On demand'
                            : 'Unavailable'}
                      </Badge>
                    </div>
                  ))}
                </div>
              ) : (
                <Notice error={Boolean(connectionError)}>
                  {connectionError
                    ? `${connectionError} Start the local API server to inspect live engine states.`
                    : 'Checking local inference capabilities…'}
                </Notice>
              )}

              <p className={styles.aboutReadinessFoot}>
                {readiness
                  ? `Coordinate system: ${readiness.coordinate_system} · ${capabilities.length} tracked capabilities.`
                  : '1-based inclusive coordinates reported per capability.'}
              </p>
            </div>
          </div>
        </Panel>

        <section aria-labelledby="about-audience-heading">
          <div className={styles.aboutSectionHeader}>
            <h2 id="about-audience-heading">Who GenomeLens is built for</h2>
            <span>04 AUDIENCES</span>
          </div>
          <div className={styles.aboutAudienceGrid}>
            {audienceCards.map(
              ({ eyebrow, title, description, to, href, linkLabel, icon: Icon }) => (
                <Panel className={styles.aboutAudienceCard} key={title}>
                  <div className={styles.aboutCardTop}>
                    <span className={styles.aboutCardIcon}>
                      <Icon size={18} strokeWidth={1.6} aria-hidden="true" />
                    </span>
                    <span className={styles.aboutCardEyebrow}>{eyebrow}</span>
                  </div>
                  <h3>{title}</h3>
                  <p>{description}</p>
                  {to ? (
                    <Link className={styles.aboutCardLink} to={to}>
                      {linkLabel} <ArrowRight size={13} aria-hidden="true" />
                    </Link>
                  ) : (
                    <a
                      className={styles.aboutCardLink}
                      href={href}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {linkLabel} <ArrowUpRight size={13} aria-hidden="true" />
                    </a>
                  )}
                </Panel>
              ),
            )}
          </div>
        </section>

        <section aria-labelledby="about-formats-heading">
          <div className={styles.aboutSectionHeader}>
            <h2 id="about-formats-heading">Supported DNA formats &amp; large-sequence handling</h2>
            <span>FORMAT &amp; SCALE</span>
          </div>
          <Panel className={styles.prose}>
            <p>
              Upload, drop, or paste plain or compressed sequence and variant files directly in the
              browser. Archives are expanded client-side in memory before parsing and never modify
              your original files.
            </p>
            <div
              className="table-wrap"
              role="region"
              aria-label="Supported biological file formats"
              tabIndex={0}
            >
              <table>
                <caption>Supported biological formats and client-side handling</caption>
                <thead>
                  <tr>
                    <th scope="col">Format</th>
                    <th scope="col">Input type</th>
                    <th scope="col">How GenomeLens handles it</th>
                    <th scope="col">Workspace</th>
                  </tr>
                </thead>
                <tbody>
                  {supportedFormats.map((item) => (
                    <tr key={item.type}>
                      <td>
                        <div className={styles.extGroup}>
                          {item.extensions.map((ext) => (
                            <code className={styles.extCode} key={ext}>
                              {ext}
                            </code>
                          ))}
                        </div>
                      </td>
                      <td>
                        <strong>{item.type}</strong>
                      </td>
                      <td>{item.handling}</td>
                      <td>{item.scope}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className={styles.aboutChunkBox}>
              <div className={styles.aboutChunkHeader}>
                <HardDrive size={16} aria-hidden="true" />
                <h3>Any-size input support</h3>
              </div>
              <p>
                Inputs larger than a single inference window are accepted without silent truncation
                using deterministic windowing, centering, and multi-batch routing:
              </p>
              <div className={styles.aboutChunkGrid}>
                <div className={styles.aboutChunkItem}>
                  <div className={styles.aboutChunkTitle}>
                    <strong>01 Classify · Slider windowing</strong>
                    <Badge tone="teal">{limits.classify.toLocaleString()} bp window</Badge>
                  </div>
                  <p>
                    Long sequences expose a sliding window selector so you can move across full
                    records and score any region within the per-run limit.
                  </p>
                </div>
                <div className={styles.aboutChunkItem}>
                  <div className={styles.aboutChunkTitle}>
                    <strong>02 Compare · Frame-preserving centering</strong>
                    <Badge tone="teal">{limits.mutation.toLocaleString()} bp context</Badge>
                  </div>
                  <p>
                    Oversized reference sequences (100,000+ bp) automatically center around the
                    variant site while shifting <code>cds_start</code> by an exact multiple of 3 to
                    preserve codon reading frames.
                  </p>
                </div>
                <div className={styles.aboutChunkItem}>
                  <div className={styles.aboutChunkTitle}>
                    <strong>04 Screen · Overlapping contig chunks</strong>
                    <Badge tone="teal">{limits.amr.toLocaleString()} bp chunks</Badge>
                  </div>
                  <p>
                    Long contigs are split into overlapping chunks with merged hit coordinates,
                    preserving separate gene-level hits and partial reference fragments.
                  </p>
                </div>
                <div className={styles.aboutChunkItem}>
                  <div className={styles.aboutChunkTitle}>
                    <strong>05 Inspect VCF · Multi-batch inspection</strong>
                    <Badge tone="teal">{limits.vcf_records.toLocaleString()} rows / batch</Badge>
                  </div>
                  <p>
                    Large VCF files exceeding per-request record or byte limits are split into
                    header-preserving batches and aggregated seamlessly in one results table.
                  </p>
                </div>
              </div>
            </div>
          </Panel>
        </section>

        <section aria-labelledby="about-connects-heading">
          <div className={styles.aboutSectionHeader}>
            <h2 id="about-connects-heading">How the studio connects</h2>
            <span>06 CONNECTED TOOLS</span>
          </div>
          <div className={styles.aboutFlowStrip} aria-label="Workspace data flow">
            <span className={styles.aboutFlowNode}>
              <Database size={13} aria-hidden="true" /> Input (.fasta, .fastq, .gbk, .vcf, .gz/.zip)
            </span>
            <ArrowRight size={13} aria-hidden="true" />
            <span className={styles.aboutFlowNode}>
              <Workflow size={13} aria-hidden="true" /> Browser validation &amp; windowing
            </span>
            <ArrowRight size={13} aria-hidden="true" />
            <span className={styles.aboutFlowNode}>
              <FlaskConical size={13} aria-hidden="true" /> Modules 01–05 &amp; Gene Explorer
            </span>
            <ArrowRight size={13} aria-hidden="true" />
            <span className={styles.aboutFlowNode}>
              <ShieldCheck size={13} aria-hidden="true" /> Provenance + JSON / CSV / FASTA export
            </span>
          </div>
          <div className={styles.aboutWorkflowGrid}>
            {workflowNodes.map(({ step, title, to, connection, description, icon: Icon }) => (
              <Link className={styles.aboutWorkflowCard} key={title} to={to}>
                <div className={styles.aboutWorkflowTop}>
                  <span className={styles.aboutWorkflowIcon}>
                    <Icon size={19} strokeWidth={1.5} aria-hidden="true" />
                    <span>{step}</span>
                  </span>
                  <Badge tone="neutral">{connection}</Badge>
                </div>
                <h3>{title}</h3>
                <p>{description}</p>
                <span className={styles.aboutWorkflowAction}>
                  Open workspace <ArrowUpRight size={12} aria-hidden="true" />
                </span>
              </Link>
            ))}
          </div>
        </section>

        <section aria-labelledby="about-trust-heading">
          <div className={styles.aboutSectionHeader}>
            <h2 id="about-trust-heading">Privacy, data boundaries &amp; interpretation limits</h2>
            <span>TRUST &amp; GOVERNANCE</span>
          </div>
          <div className={styles.pageGrid}>
            <Panel className={styles.prose}>
              <div className={styles.aboutPanelHeading}>
                <Lock size={17} aria-hidden="true" />
                <h3>Your data in this workspace</h3>
              </div>
              <ul>
                <li>
                  <strong>Browser-memory-only sequences:</strong> Sequence inputs, parsed records,
                  and run outputs remain only in active session memory while this tab is open.
                </li>
                <li>
                  <strong>Appearance-only localStorage:</strong> Only your light or dark theme
                  preference is stored automatically in browser storage.
                </li>
                <li>
                  <strong>Explicit exports:</strong> JSON, CSV, and FASTA downloads happen strictly
                  when you select a copy or download action.
                </li>
                <li>
                  <strong>Optional external lookups:</strong> Resolving a variant identifier queries
                  Ensembl only when no local example matches; loading a 3D reference structure
                  contacts AlphaFold DB on demand.
                </li>
                <li>
                  <strong>Zero sequence logging:</strong> API logs capture operation name, timing,
                  status, and a request ID without raw DNA sequences or VCF contents.
                </li>
              </ul>
            </Panel>

            <Panel className={styles.prose}>
              <div className={styles.aboutPanelHeading}>
                <ShieldCheck size={17} aria-hidden="true" />
                <h3>Interpretation limits &amp; reproducibility</h3>
              </div>
              <p>
                The baseline classifiers and Markov generator use synthetic training examples.
                Catalog gene features, motif matrices, and cached records are illustrative unless
                independently verified. Outputs support computational biology research and
                education; they do not establish clinical or experimental validity or support
                diagnosis or treatment decisions.
              </p>
              <p>
                The studio pairs an OpenAPI-typed React interface with a local FastAPI inference
                server. Each capability reports live readiness alongside SHA-256 checksum
                verification via <code>asset-manifest.json</code>.
              </p>
              <div className={styles.aboutActions}>
                <Link className="button secondary" to="/methods">
                  Read methods &amp; models <ArrowRight size={13} aria-hidden="true" />
                </Link>
                <a className="button quiet" href="/api/docs" target="_blank" rel="noreferrer">
                  Explore the API reference <ArrowUpRight size={12} aria-hidden="true" />
                </a>
              </div>
            </Panel>
          </div>
        </section>
      </div>
    </>
  );
}
