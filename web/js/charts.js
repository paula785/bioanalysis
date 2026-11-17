/**
 * GenomeLens - Zero-Dependency SVG Scientific Charting Engine
 * Module: web/js/charts.js
 * Provides clean, interactive, high-performance SVG charts with zero CDN dependencies.
 */

// Helper to create SVG elements
function createSvg(width, height) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.setAttribute('width', '100%');
  svg.setAttribute('height', height);
  svg.style.overflow = 'visible';
  return svg;
}

/**
 * Renders a Bar Chart for Class Probabilities
 */
export function renderBarChart(container, data, options = {}) {
  const width = options.width || 600;
  const height = options.height || 220;
  const margin = { top: 20, right: 30, bottom: 40, left: 90 };
  const chartWidth = width - margin.left - margin.right;
  const chartHeight = height - margin.top - margin.bottom;

  container.innerHTML = '';
  const svg = createSvg(width, height);

  const colors = {
    promoter: '#10b981',
    enhancer: '#0284c7',
    splice_site: '#8b5cf6',
    other: '#94a3b8',
  };

  const keys = Object.keys(data);
  const barHeight = chartHeight / keys.length - 8;

  keys.forEach((key, idx) => {
    const val = data[key] || 0;
    const y = margin.top + idx * (barHeight + 8);
    const bWidth = Math.max(2, val * chartWidth);
    const color = colors[key.toLowerCase()] || '#0284c7';

    // Label
    const textLabel = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    textLabel.setAttribute('x', margin.left - 10);
    textLabel.setAttribute('y', y + barHeight / 2 + 4);
    textLabel.setAttribute('text-anchor', 'end');
    textLabel.setAttribute('fill', 'var(--text-muted)');
    textLabel.setAttribute('font-size', '12px');
    textLabel.setAttribute('font-weight', '600');
    textLabel.textContent = key.replace('_', ' ').toUpperCase();
    svg.appendChild(textLabel);

    // Background track
    const bgBar = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
    bgBar.setAttribute('x', margin.left);
    bgBar.setAttribute('y', y);
    bgBar.setAttribute('width', chartWidth);
    bgBar.setAttribute('height', barHeight);
    bgBar.setAttribute('fill', 'var(--bg-card-subtle)');
    bgBar.setAttribute('rx', 4);
    svg.appendChild(bgBar);

    // Value bar
    const bar = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
    bar.setAttribute('x', margin.left);
    bar.setAttribute('y', y);
    bar.setAttribute('width', bWidth);
    bar.setAttribute('height', barHeight);
    bar.setAttribute('fill', color);
    bar.setAttribute('rx', 4);
    svg.appendChild(bar);

    // Percentage value text
    const textVal = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    textVal.setAttribute('x', margin.left + bWidth + 8);
    textVal.setAttribute('y', y + barHeight / 2 + 4);
    textVal.setAttribute('fill', 'var(--text-main)');
    textVal.setAttribute('font-size', '12px');
    textVal.setAttribute('font-weight', '700');
    textVal.textContent = `${(val * 100).toFixed(1)}%`;
    svg.appendChild(textVal);
  });

  container.appendChild(svg);
}

/**
 * Renders an Input*Grad Saliency Attribution Area Chart
 */
export function renderSaliencyPlot(container, scores, options = {}) {
  const width = options.width || 800;
  const height = options.height || 200;
  const margin = { top: 20, right: 20, bottom: 35, left: 45 };
  const chartWidth = width - margin.left - margin.right;
  const chartHeight = height - margin.top - margin.bottom;

  container.innerHTML = '';
  const svg = createSvg(width, height);

  if (!scores || !scores.length) return;

  const maxVal = Math.max(...scores, 0.01);
  const n = scores.length;

  const points = [];
  scores.forEach((val, i) => {
    const x = margin.left + (i / (n - 1)) * chartWidth;
    const y = margin.top + chartHeight - (val / maxVal) * chartHeight;
    points.push(`${x},${y}`);
  });

  // Area path
  const areaPoints = [
    `${margin.left},${margin.top + chartHeight}`,
    ...points,
    `${margin.left + chartWidth},${margin.top + chartHeight}`,
  ].join(' ');

  const area = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
  area.setAttribute('points', areaPoints);
  area.setAttribute('fill', 'rgba(2, 132, 199, 0.2)');
  svg.appendChild(area);

  // Line path
  const line = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
  line.setAttribute('points', points.join(' '));
  line.setAttribute('fill', 'none');
  line.setAttribute('stroke', '#0284c7');
  line.setAttribute('stroke-width', '1.5');
  svg.appendChild(line);

  // Axes
  const axis = document.createElementNS('http://www.w3.org/2000/svg', 'line');
  axis.setAttribute('x1', margin.left);
  axis.setAttribute('y1', margin.top + chartHeight);
  axis.setAttribute('x2', margin.left + chartWidth);
  axis.setAttribute('y2', margin.top + chartHeight);
  axis.setAttribute('stroke', 'var(--border-color)');
  axis.setAttribute('stroke-width', '1');
  svg.appendChild(axis);

  // Labels
  const startLbl = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  startLbl.setAttribute('x', margin.left);
  startLbl.setAttribute('y', margin.top + chartHeight + 18);
  startLbl.setAttribute('font-size', '11px');
  startLbl.setAttribute('fill', 'var(--text-muted)');
  startLbl.textContent = 'Pos 1';
  svg.appendChild(startLbl);

  const endLbl = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  endLbl.setAttribute('x', margin.left + chartWidth);
  endLbl.setAttribute('y', margin.top + chartHeight + 18);
  endLbl.setAttribute('text-anchor', 'end');
  endLbl.setAttribute('font-size', '11px');
  endLbl.setAttribute('fill', 'var(--text-muted)');
  endLbl.textContent = `Pos ${n}`;
  svg.appendChild(endLbl);

  container.appendChild(svg);
}

/**
 * Renders Genome-Wide Functional Probability Landscape Multi-Line Chart
 */
export function renderLandscapePlot(container, windows, options = {}) {
  const width = options.width || 800;
  const height = options.height || 260;
  const margin = { top: 25, right: 30, bottom: 40, left: 50 };
  const chartWidth = width - margin.left - margin.right;
  const chartHeight = height - margin.top - margin.bottom;

  container.innerHTML = '';
  const svg = createSvg(width, height);

  if (!windows || !windows.length) return;

  const minX = windows[0].center_bp;
  const maxX = windows[windows.length - 1].center_bp;
  const rangeX = Math.max(1, maxX - minX);

  const series = [
    { key: 'promoter_prob', label: 'Promoter', color: '#10b981', width: 2.5 },
    { key: 'splice_prob', label: 'Splice Site', color: '#8b5cf6', width: 2.5 },
    { key: 'enhancer_prob', label: 'Enhancer', color: '#0284c7', width: 1.5, dash: '4,4' },
    { key: 'other_prob', label: 'Background', color: '#94a3b8', width: 1.5, dash: '2,2' },
  ];

  // Grid lines
  for (let p = 0; p <= 1; p += 0.25) {
    const y = margin.top + chartHeight - p * chartHeight;
    const gridLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    gridLine.setAttribute('x1', margin.left);
    gridLine.setAttribute('y1', y);
    gridLine.setAttribute('x2', margin.left + chartWidth);
    gridLine.setAttribute('y2', y);
    gridLine.setAttribute('stroke', 'var(--border-color)');
    gridLine.setAttribute('stroke-dasharray', '3,3');
    svg.appendChild(gridLine);

    const lbl = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    lbl.setAttribute('x', margin.left - 8);
    lbl.setAttribute('y', y + 4);
    lbl.setAttribute('text-anchor', 'end');
    lbl.setAttribute('font-size', '10px');
    lbl.setAttribute('fill', 'var(--text-muted)');
    lbl.textContent = `${Math.round(p * 100)}%`;
    svg.appendChild(lbl);
  }

  // Draw series lines
  series.forEach(s => {
    const pts = windows.map(w => {
      const x = margin.left + ((w.center_bp - minX) / rangeX) * chartWidth;
      const y = margin.top + chartHeight - (w[s.key] || 0) * chartHeight;
      return `${x},${y}`;
    });

    const path = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
    path.setAttribute('points', pts.join(' '));
    path.setAttribute('fill', 'none');
    path.setAttribute('stroke', s.color);
    path.setAttribute('stroke-width', s.width);
    if (s.dash) path.setAttribute('stroke-dasharray', s.dash);
    svg.appendChild(path);
  });

  container.appendChild(svg);
}

/**
 * Renders Horizontal Gene Architecture Ribbon
 */
export function renderGeneTrack(container, totalLen, features, highlightPos = null, highlightLabel = '') {
  const width = 800;
  const height = 150;
  const margin = { top: 35, right: 30, bottom: 35, left: 30 };
  const chartWidth = width - margin.left - margin.right;

  container.innerHTML = '';
  const svg = createSvg(width, height);

  // Backbone
  const backbone = document.createElementNS('http://www.w3.org/2000/svg', 'line');
  backbone.setAttribute('x1', margin.left);
  backbone.setAttribute('y1', 75);
  backbone.setAttribute('x2', margin.left + chartWidth);
  backbone.setAttribute('y2', 75);
  backbone.setAttribute('stroke', 'var(--border-color)');
  backbone.setAttribute('stroke-width', '4');
  svg.appendChild(backbone);

  features.forEach(f => {
    const x1 = margin.left + (f.start / totalLen) * chartWidth;
    const x2 = margin.left + (f.end / totalLen) * chartWidth;
    const fWidth = Math.max(4, x2 - x1);
    const isExonOrPromoter = f.type === 'exon' || f.type === 'promoter';
    const bHeight = isExonOrPromoter ? 26 : 8;
    const y = 75 - bHeight / 2;

    const block = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
    block.setAttribute('x', x1);
    block.setAttribute('y', y);
    block.setAttribute('width', fWidth);
    block.setAttribute('height', bHeight);
    block.setAttribute('fill', f.color || '#0284c7');
    block.setAttribute('rx', 4);
    block.innerHTML = `<title>${f.name} (${f.start}-${f.end} bp)\n${f.desc || ''}</title>`;
    svg.appendChild(block);

    if (isExonOrPromoter && fWidth > 35) {
      const lbl = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      lbl.setAttribute('x', x1 + fWidth / 2);
      lbl.setAttribute('y', 75 + 4);
      lbl.setAttribute('text-anchor', 'middle');
      lbl.setAttribute('font-size', '10px');
      lbl.setAttribute('font-weight', '700');
      lbl.setAttribute('fill', '#ffffff');
      lbl.textContent = f.name;
      svg.appendChild(lbl);
    }
  });

  // Variant pin
  if (highlightPos) {
    const vx = margin.left + (highlightPos / totalLen) * chartWidth;
    const pinLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    pinLine.setAttribute('x1', vx);
    pinLine.setAttribute('y1', 30);
    pinLine.setAttribute('x2', vx);
    pinLine.setAttribute('y2', 75);
    pinLine.setAttribute('stroke', '#ef4444');
    pinLine.setAttribute('stroke-width', '2');
    pinLine.setAttribute('stroke-dasharray', '3,3');
    svg.appendChild(pinLine);

    const pinHead = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    pinHead.setAttribute('cx', vx);
    pinHead.setAttribute('cy', 30);
    pinHead.setAttribute('r', 5);
    pinHead.setAttribute('fill', '#ef4444');
    svg.appendChild(pinHead);

    const pinText = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    pinText.setAttribute('x', vx);
    pinText.setAttribute('y', 20);
    pinText.setAttribute('text-anchor', 'middle');
    pinText.setAttribute('font-size', '11px');
    pinText.setAttribute('font-weight', '700');
    pinText.setAttribute('fill', '#ef4444');
    pinText.textContent = highlightLabel || `Variant (${highlightPos} bp)`;
    svg.appendChild(pinText);
  }

  container.appendChild(svg);
}

/**
 * Renders an SVG Sequence Logo for Transcription Factor Binding Motifs
 */
export function renderSequenceLogo(container, logoData, options = {}) {
  const width = options.width || 380;
  const height = options.height || 140;
  const margin = { top: 15, right: 15, bottom: 25, left: 35 };
  const chartWidth = width - margin.left - margin.right;
  const chartHeight = height - margin.top - margin.bottom;

  container.innerHTML = '';
  const svg = createSvg(width, height);

  if (!logoData || !logoData.length) return;

  const n = logoData.length;
  const colWidth = chartWidth / n;

  // Colors for canonical nucleotides
  const baseColors = {
    A: '#10b981', // Emerald green
    C: '#0284c7', // Sky blue
    G: '#f59e0b', // Amber orange
    T: '#ef4444', // Red
  };

  // Y-axis: 0.0 to 2.0 bits
  const yAxisLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
  yAxisLine.setAttribute('x1', margin.left);
  yAxisLine.setAttribute('y1', margin.top);
  yAxisLine.setAttribute('x2', margin.left);
  yAxisLine.setAttribute('y2', margin.top + chartHeight);
  yAxisLine.setAttribute('stroke', 'var(--border-color)');
  yAxisLine.setAttribute('stroke-width', '1');
  svg.appendChild(yAxisLine);

  const xAxisLine = document.createElementNS('http://www.w3.org/2000/svg', 'line');
  xAxisLine.setAttribute('x1', margin.left);
  xAxisLine.setAttribute('y1', margin.top + chartHeight);
  xAxisLine.setAttribute('x2', margin.left + chartWidth);
  xAxisLine.setAttribute('y2', margin.top + chartHeight);
  xAxisLine.setAttribute('stroke', 'var(--border-color)');
  xAxisLine.setAttribute('stroke-width', '1');
  svg.appendChild(xAxisLine);

  // Y-axis tick marks
  [0, 1.0, 2.0].forEach((bit) => {
    const y = margin.top + chartHeight - (bit / 2.0) * chartHeight;
    const tick = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    tick.setAttribute('x', margin.left - 6);
    tick.setAttribute('y', y + 3);
    tick.setAttribute('text-anchor', 'end');
    tick.setAttribute('font-size', '9px');
    tick.setAttribute('fill', 'var(--text-muted)');
    tick.textContent = bit.toFixed(1);
    svg.appendChild(tick);
  });

  // Render each position column
  logoData.forEach((col, i) => {
    const x = margin.left + i * colWidth;

    // Position label
    const posLabel = document.createElementNS('http://www.w3.org/2000/svg', 'text');
    posLabel.setAttribute('x', x + colWidth / 2);
    posLabel.setAttribute('y', margin.top + chartHeight + 14);
    posLabel.setAttribute('text-anchor', 'middle');
    posLabel.setAttribute('font-size', '10px');
    posLabel.setAttribute('fill', 'var(--text-muted)');
    posLabel.textContent = i + 1;
    svg.appendChild(posLabel);

    // Sort bases by bit height ascending so largest base stacks on top
    const sortedBases = ['A', 'C', 'G', 'T']
      .map((b) => ({ base: b, height: col[b] || 0 }))
      .sort((a, b) => a.height - b.height);

    let currY = margin.top + chartHeight;

    sortedBases.forEach((item) => {
      if (item.height < 0.03) return; // skip negligible bits

      const charHeightPx = Math.max(4, (item.height / 2.0) * chartHeight);
      const topY = currY - charHeightPx;

      // Group with text
      const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      text.setAttribute('x', x + colWidth / 2);
      text.setAttribute('y', currY - 1);
      text.setAttribute('text-anchor', 'middle');
      text.setAttribute('fill', baseColors[item.base] || '#ffffff');
      text.setAttribute('font-family', 'ui-monospace, SFMono-Regular, Menlo, monospace');
      text.setAttribute('font-weight', '900');
      text.setAttribute('font-size', `${Math.max(8, charHeightPx * 1.15)}px`);
      // Scale vertically to match exact bit height
      text.textContent = item.base;

      svg.appendChild(text);
      currY = topY;
    });
  });

  container.appendChild(svg);
}
