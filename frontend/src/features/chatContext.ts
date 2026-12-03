import {
  modules,
  normalize,
  vcfRecordCount,
  type Draft,
  type Module,
  type Schema,
} from '../domain';
import type { ChatUiMessage, RunState } from '../state';

export interface StudioContextSnapshot {
  drafts: Record<Module, Draft>;
  runs: Record<Module, RunState>;
  resolved?: Schema['ResolveVariantResponse'];
  explorer: {
    symbol: string;
    window: number;
    stride: number;
    result?: Schema['ScanResponse'];
    selected: number;
  };
}

function activeModuleFromPath(pathname: string): Module | null {
  if (pathname === '/analyze' || pathname === '/analyze/') return 'classifier';
  const match = pathname.match(/^\/analyze\/([^/]+)/);
  if (!match) return null;
  const candidate = match[1] as Module;
  return modules.some((m) => m.id === candidate) ? candidate : 'classifier';
}

function summarizeDraft(module: Module, draft: Draft, resolved?: Schema['ResolveVariantResponse']) {
  if (module === 'generator') {
    return `Count=${draft.count}, length=${draft.length} bp${draft.seed ? `, seed_kmer=${draft.seed}` : ''}`;
  }
  if (module === 'vcf') {
    const count = vcfRecordCount(draft.sequence);
    return count > 0 ? `${count} VCF variant record(s) staged` : 'No VCF records staged yet';
  }
  const seq = normalize(draft.sequence);
  if (!seq) return 'No sequence staged yet';
  if (module === 'classifier') {
    return `${seq.length.toLocaleString()} bp DNA sequence (window start ${draft.windowStart || 1})`;
  }
  if (module === 'mutation') {
    const resolvedTag = resolved?.is_resolved
      ? `; resolved ${resolved.rsid || ''} (${resolved.gene_symbol || ''}, ${resolved.hgvs_p || resolved.hgvs_c || ''})`
      : '';
    return `${seq.length.toLocaleString()} bp reference; pos=${draft.position}, alt=${draft.alt}, coding=${draft.coding ? `yes (cds_start=${draft.cdsStart})` : 'no'}, foundation=${draft.foundation}${resolvedTag}`;
  }
  return `${seq.length.toLocaleString()} bp bacterial contig; min_identity=${draft.identity}%, reverse_strand=${draft.reverse}`;
}

function summarizeRun(module: Module, run: RunState): { summary?: string; badgeDetail?: string } {
  if (run.status !== 'success' || !run.data) return {};
  const data = run.data;
  if (module === 'classifier' && 'predicted_class' in data) {
    const motifs = (data.top_motifs || [])
      .slice(0, 3)
      .map((m) => String(m.tf_name || m.motif_id || m.name || ''))
      .filter(Boolean);
    const pct = `${(data.confidence * 100).toFixed(1)}%`;
    return {
      badgeDetail: `${data.predicted_class} (${pct})`,
      summary: `Predicted class=${data.predicted_class} (${pct}), GC=${data.gc_content.toFixed(1)}%, len=${data.sequence_length} bp${motifs.length ? `, top_motifs=${motifs.join(', ')}` : ''}. Interpretation: ${data.interpretation}`,
    };
  }
  if (module === 'mutation' && 'comparison_score' in data) {
    const codon = data.codon_info
      ? `, codon=${String(data.codon_info.wt_aa || '')}->${String(data.codon_info.mut_aa || '')} (${String(data.codon_info.consequence || '')})`
      : '';
    return {
      badgeDetail: `${data.verdict} (${data.comparison_score.toFixed(2)})`,
      summary: `Pos ${data.position} ${data.reference_base}>${data.alternate_base}, comparison_score=${data.comparison_score.toFixed(3)}, verdict=${data.verdict}, method=${data.score_method}, kmer_perturbation=${data.kmer_perturbation.toFixed(3)}${codon}. ${data.interpretation}`,
    };
  }
  if (module === 'generator' && 'sequences' in data) {
    return {
      badgeDetail: `${data.sequences.length} sequences`,
      summary: `Generated ${data.sequences.length} synthetic sequences (order=${data.generator_order}, mean_GC=${data.mean_gc_content.toFixed(1)}%).`,
    };
  }
  if (module === 'amr' && 'hits' in data) {
    const hits = data.hits
      .slice(0, 4)
      .map((h) => `${h.gene_symbol} (${h.identity_pct.toFixed(1)}%, ${h.drug_class})`);
    return {
      badgeDetail: `${data.total_hits} AMR hit(s)`,
      summary: `Total full-gene hits=${data.total_hits}, fragments=${(data.fragments ?? []).length}, top_identity=${data.top_identity_pct.toFixed(1)}%${hits.length ? `; hits: ${hits.join('; ')}` : ''}. ${data.interpretation}`,
    };
  }
  if (module === 'vcf' && 'variants' in data) {
    const preview = data.variants
      .slice(0, 3)
      .map(
        (v) =>
          `${v.chromosome}:${v.position ?? '?'} ${v.ref_allele}>${v.alt_allele} (${v.status}${v.gene_symbol ? `, ${v.gene_symbol}` : ''})`,
      );
    return {
      badgeDetail: `${data.total_variants} VCF row(s)`,
      summary: `VCF total=${data.total_variants} (scored=${data.scored_count}, unsupported=${data.unsupported_count}, invalid=${data.invalid_count})${preview.length ? `; sample: ${preview.join('; ')}` : ''}.`,
    };
  }
  return {};
}

export function buildChatContext(
  pathname: string,
  state: StudioContextSnapshot,
): { context: Schema['ChatContext']; badgeLabel: string; hasContext: boolean } {
  const activeModule = activeModuleFromPath(pathname);

  if (activeModule) {
    const modMeta = modules.find((m) => m.id === activeModule)!;
    const draft = state.drafts[activeModule];
    const run = state.runs[activeModule];
    const seq =
      activeModule === 'generator' || activeModule === 'vcf' ? '' : normalize(draft.sequence);
    const { summary, badgeDetail } = summarizeRun(activeModule, run);
    const draftSummary = summarizeDraft(
      activeModule,
      draft,
      activeModule === 'mutation' ? state.resolved : undefined,
    );
    const seqPreview = seq
      ? `${seq.slice(0, 240)}${seq.length > 240 ? `… (${seq.length} bp total)` : ''}`
      : undefined;
    return {
      context: {
        route: pathname,
        active_module: modMeta.title,
        draft_summary: draftSummary,
        result_summary: summary,
        sequence_preview: seqPreview,
      },
      badgeLabel: badgeDetail ? `${modMeta.title} · ${badgeDetail}` : modMeta.title,
      hasContext: Boolean(
        summary || seq || (activeModule === 'vcf' && vcfRecordCount(draft.sequence) > 0),
      ),
    };
  }

  if (pathname.startsWith('/gene-explorer')) {
    const { symbol, window, stride, result } = state.explorer;
    const counts: Record<string, number> = {};
    if (result) {
      for (const w of result.windows) {
        counts[w.predicted_class] = (counts[w.predicted_class] || 0) + 1;
      }
    }
    const countStr = Object.entries(counts)
      .map(([k, v]) => `${k}: ${v}`)
      .join(', ');
    const explorerSummary = result
      ? `Gene=${symbol}, scanned ${result.total_length} bp in ${result.total_windows} windows (size=${window}, stride=${stride}); predicted classes: ${countStr}.`
      : `Viewing Gene Explorer for ${symbol} (window=${window} bp, stride=${stride} bp; scan not yet run).`;
    return {
      context: {
        route: pathname,
        active_module: 'Gene Explorer',
        explorer_summary: explorerSummary,
      },
      badgeLabel: `Gene Explorer · ${symbol}`,
      hasContext: true,
    };
  }

  return {
    context: {
      route: pathname,
      active_module: pathname.startsWith('/methods') ? 'Methods & Models' : 'Overview',
    },
    badgeLabel: pathname.startsWith('/methods') ? 'Methods & Models' : 'General genomics workspace',
    hasContext: false,
  };
}

export function getStarterPrompts(pathname: string, state: StudioContextSnapshot): string[] {
  const activeModule = activeModuleFromPath(pathname);
  const hasResult = activeModule ? state.runs[activeModule]?.status === 'success' : false;

  if (activeModule === 'classifier') {
    return hasResult
      ? [
          'Explain why this sequence received its predicted class and how the top motifs contribute.',
          'How do TATA-box, CCAAT-box, and SP1 GC-boxes work in human promoters?',
          'How does GenomeLens combine HyenaDNA, 1D-CNN, and PWMs?',
        ]
      : [
          'What motifs distinguish promoters, enhancers, and splice sites?',
          'How does Input×Gradient saliency attribution highlight key bases?',
          'What are the limitations of the Module 1 classifier?',
        ];
  }
  if (activeModule === 'mutation') {
    return hasResult
      ? [
          'Interpret my variant comparison score, Grantham distance, and codon consequence.',
          'What is the biological mechanism of HBB c.20A>T (p.Glu6Val)?',
          'Why does continuous coding sequence context change the variant analysis?',
        ]
      : [
          'Explain Grantham distance vs. BLOSUM62 for missense variants.',
          'Compare HBB sickle cell (p.Glu6Val), BRCA1 p.Cys61Gly, and TP53 p.Arg273His.',
          'How do DNABERT-2 and Nucleotide Transformer v2 score variant deltas?',
        ];
  }
  if (activeModule === 'generator') {
    return [
      'How does a variable-order Markov chain generate promoter-like DNA?',
      'Why does GC content matter when evaluating synthetic promoter sequences?',
      'What happens when I provide a TATAA or CCAAT seed k-mer?',
    ];
  }
  if (activeModule === 'amr') {
    return hasResult
      ? [
          'Explain the resistance mechanism and drug classes of my AMR hits.',
          'Why does GenomeLens separate full-gene hits (>=80% coverage) from fragments?',
          'How are reverse-strand coordinates reported in AMR screening?',
        ]
      : [
          'Compare mecA (MRSA), blaTEM-1, blaKPC-2, and mcr-1 resistance mechanisms.',
          'Why can sequence similarity alone not establish phenotypic susceptibility?',
          'How is AMR percent identity calculated in GenomeLens?',
        ];
  }
  if (activeModule === 'vcf') {
    return [
      'Why does GenomeLens mark unmapped VCF rows unsupported for genomic scoring?',
      'Explain the columns of a VCF 4.x record and the CLNSIG annotation.',
      'How should I interpret ClinVar annotations alongside exploratory scores?',
    ];
  }
  if (pathname.startsWith('/gene-explorer')) {
    const sym = state.explorer.symbol || 'HBB';
    return [
      `Tell me about the ${sym} gene structure, highlight variant, and disease biology.`,
      'How do sliding window size and stride affect the Gene Explorer landscape?',
      'How are AlphaFold 3D structures linked to the Gene Explorer loci?',
    ];
  }
  return [
    'What analyses can I run in GenomeLens 3.1 and what are their limits?',
    'Explain how TATA-box promoters, GT-AG splice sites, and enhancers differ.',
    'Compare MRSA mecA and carbapenemase blaKPC-2 resistance mechanisms.',
  ];
}

export function formatChatTranscript(messages: ChatUiMessage[]): string {
  const lines = [
    '# GenomeLens 3.1 AI Research Assistant Transcript',
    `Exported: ${new Date().toISOString()}`,
    '',
  ];
  for (const msg of messages) {
    lines.push(`## ${msg.role === 'user' ? 'User' : 'GenomeLens AI'}`);
    lines.push(msg.content);
    if (msg.citations && msg.citations.length > 0) {
      lines.push('', '**Sources:**');
      msg.citations.forEach((c, idx) => {
        lines.push(`- [${idx + 1}] ${c.title} (${c.category} — ${c.source})`);
      });
    }
    lines.push('');
  }
  return lines.join('\n');
}
