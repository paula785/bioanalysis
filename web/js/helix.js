/**
 * GenomeLens - Dynamic Watson-Crick Dual-Strand Helix Visualizer
 * Module: web/js/helix.js
 */

const COMPLEMENT_MAP = {
  A: 'T',
  T: 'A',
  C: 'G',
  G: 'C',
  N: 'N',
};

export function renderDualStrandHelix(container, sequence, options = {}) {
  const maxDisplay = options.maxDisplay || 75;
  const startPos = options.startPos || 1;
  const seq = (sequence || '').toUpperCase().slice(0, maxDisplay);

  if (!seq) {
    container.innerHTML = '<div style="color: var(--text-muted); font-size: 0.9rem; padding: 1rem;">No sequence provided.</div>';
    return;
  }

  const cols = [];
  for (let i = 0; i < seq.length; i++) {
    const topBase = seq[i];
    const botBase = COMPLEMENT_MAP[topBase] || 'N';
    const pos = startPos + i;

    let bondSym = '·';
    let bondClass = '';
    let bondDesc = 'unpaired';

    if (topBase === 'A' || topBase === 'T') {
      bondSym = '=';
      bondClass = 'h-bond-2';
      bondDesc = '2 H-bonds';
    } else if (topBase === 'C' || topBase === 'G') {
      bondSym = '≡';
      bondClass = 'h-bond-3';
      bondDesc = '3 H-bonds';
    }

    const posLabel = (pos === 1 || pos % 10 === 0) ? pos : '';

    cols.push(`
      <div class="dna-pair-col" title="Pos ${pos}: ${topBase}${bondSym}${botBase} (${bondDesc})">
        <span class="dna-pos-label">${posLabel}</span>
        <span class="nuc-chip nuc-${topBase.toLowerCase()}">${topBase}</span>
        <span class="h-bond ${bondClass}">${bondSym}</span>
        <span class="nuc-chip nuc-${botBase.toLowerCase()}">${botBase}</span>
      </div>
    `);
  }

  const suffix = sequence.length > maxDisplay
    ? `<span style="color: var(--text-muted); font-size: 0.85rem; padding-left: 12px; align-self: center;">... (+${sequence.length - maxDisplay} bp)</span>`
    : '';

  container.innerHTML = `
    <div class="dna-helix-container">
      <div class="dna-strand-meta">
        <div style="display: flex; align-items: center; gap: 0.5rem;">
          <span style="color: var(--primary); font-weight: 700;">5' STRAND</span>
          <span>(Sense / Coding Strand: 5' → 3')</span>
        </div>
        <span>Watson-Crick Pairing (A=T, C≡G)</span>
      </div>
      <div class="dna-pairs-wrapper">
        ${cols.join('')}
        ${suffix}
      </div>
      <div class="dna-strand-meta" style="margin-top: 0.5rem; margin-bottom: 0;">
        <div style="display: flex; align-items: center; gap: 0.5rem;">
          <span style="color: var(--accent-purple); font-weight: 700;">3' STRAND</span>
          <span>(Antisense / Template Strand: 3' ← 5')</span>
        </div>
      </div>
    </div>
  `;
}
