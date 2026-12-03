import { describe, expect, it } from 'vitest';
import { emptyDraft, type Module } from '../domain';
import type { RunState } from '../state';
import { buildChatContext, formatChatTranscript, getStarterPrompts } from './chatContext';

function makeState() {
  const modules: Module[] = ['classifier', 'mutation', 'generator', 'amr', 'vcf'];
  const drafts = Object.fromEntries(modules.map((m) => [m, emptyDraft()])) as Record<
    Module,
    ReturnType<typeof emptyDraft>
  >;
  const runs = Object.fromEntries(
    modules.map((m) => [m, { status: 'idle' } as RunState]),
  ) as Record<Module, RunState>;
  return {
    drafts,
    runs,
    explorer: { symbol: 'HBB', window: 300, stride: 50, selected: 0 },
  };
}

describe('chatContext helpers', () => {
  it('summarizes classifier results and sequence preview', () => {
    const state = makeState();
    state.drafts.classifier.sequence = 'TATAAA'.repeat(50);
    state.runs.classifier = {
      status: 'success',
      data: {
        predicted_class: 'promoter',
        confidence: 0.942,
        probabilities: { promoter: 0.942, enhancer: 0.03, splice_site: 0.018, other: 0.01 },
        sequence_length: 300,
        gc_content: 16.7,
        top_motifs: [{ tf_name: 'TBP', score: 9.2 }],
        interpretation: 'Strong TATA motif signal.',
        warnings: [],
        model_version: '3.1.0',
        provenance: 'test',
      },
    };

    const { context, badgeLabel, hasContext } = buildChatContext('/analyze/classifier', state);
    expect(hasContext).toBe(true);
    expect(badgeLabel).toBe('Sequence classifier · promoter (94.2%)');
    expect(context.active_module).toBe('Sequence classifier');
    expect(context.result_summary).toContain('TBP');
    expect(context.sequence_preview).toContain('300 bp total');

    const prompts = getStarterPrompts('/analyze/classifier', state);
    expect(prompts).toHaveLength(3);
    expect(prompts[0]).toContain('predicted class');
  });

  it('summarizes Gene Explorer context and formats Markdown transcript', () => {
    const state = makeState();
    state.explorer.symbol = 'TP53';
    const { badgeLabel, context } = buildChatContext('/gene-explorer', state);
    expect(badgeLabel).toBe('Gene Explorer · TP53');
    expect(context.explorer_summary).toContain('TP53');

    const md = formatChatTranscript([
      {
        id: '1',
        role: 'user',
        content: 'What does TP53 do?',
        createdAt: '2026-11-28T12:00:00Z',
      },
      {
        id: '2',
        role: 'assistant',
        content: 'TP53 encodes tumor suppressor p53 [1].',
        createdAt: '2026-11-28T12:00:02Z',
        citations: [
          {
            id: 'gene:TP53',
            title: 'TP53 — Tumor Protein P53',
            category: 'Gene Catalog',
            source: 'GenomeLens Gene Explorer (17p13.1)',
            snippet: 'Tumor suppressor locus.',
            score: 0.95,
          },
        ],
      },
    ]);
    expect(md).toContain('# GenomeLens 3.1 AI Research Assistant Transcript');
    expect(md).toContain('[1] TP53 — Tumor Protein P53');
  });
});
