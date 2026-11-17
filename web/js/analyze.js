/**
 * GenomeLens - Analysis Studio Controller
 * Module: web/js/analyze.js
 * Research-grade Central Dogma, 3D AlphaFold, JASPAR, & Multi-Omics Resolver Controller
 */

import { initTheme, showToast } from '/static/js/app.js';
import { GenomeLensAPI } from '/static/js/api.js';
import { renderBarChart, renderSaliencyPlot, renderSequenceLogo } from '/static/js/charts.js';
import { renderDualStrandHelix } from '/static/js/helix.js';

initTheme();

let presets = {};
let generatedFastaData = '';
let currentResolvedVariant = null;
let viewer3D = null;

// ==========================================
// Tab Switching
// ==========================================
document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));

    btn.classList.add('active');
    const targetId = btn.getAttribute('data-tab');
    const target = document.getElementById(targetId);
    if (target) target.classList.add('active');
  });
});

// ==========================================
// 3D AlphaFold Structural Biology Viewer
// ==========================================
function loadAlphaFoldStructure(uniprotId, residue, label) {
  const container = document.getElementById('mut-3dmol-viewer');
  const section = document.getElementById('mut-3d-section');
  const labelEl = document.getElementById('mut-3d-label');
  if (!container || !section) return;

  section.style.display = 'block';
  if (labelEl) labelEl.textContent = label || `AlphaFold 3D (UniProt: ${uniprotId})`;

  if (!window.$3Dmol) {
    container.innerHTML = `
      <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; color: var(--text-muted); text-align: center; padding: 1.5rem;">
        <span style="font-size: 2.5rem; margin-bottom: 0.5rem;">🧬</span>
        <b style="color: var(--primary); font-size: 1.05rem;">AlphaFold Model Available</b>
        <p style="font-size: 0.85rem; margin-top: 0.25rem;">UniProt: ${uniprotId} • Highlight Residue: ${residue || 'N/A'}</p>
        <a href="https://alphafold.ebi.ac.uk/entry/${uniprotId}" target="_blank" class="btn btn-secondary btn-sm" style="margin-top: 0.75rem;">Open AlphaFold EBI Viewer ↗</a>
      </div>
    `;
    return;
  }

  container.innerHTML = '<div style="display: flex; align-items: center; justify-content: center; height: 100%; color: var(--text-muted); font-size: 0.9rem;">Fetching AlphaFold PDB structure...</div>';

  GenomeLensAPI.getStructure(uniprotId)
    .then(meta => {
      const proxyUrl = `/api/structure/pdb/${uniprotId}`;
      return fetch(proxyUrl)
        .then(res => {
          if (res.ok) return res.text();
          const remoteUrl = meta.pdb_url || `https://alphafold.ebi.ac.uk/files/AF-${uniprotId}-F1-model_v6.pdb`;
          return fetch(remoteUrl).then(r => {
            if (!r.ok) throw new Error(`HTTP ${r.status}`);
            return r.text();
          });
        });
    })
    .then(pdbData => {
      container.innerHTML = '';
      viewer3D = window.$3Dmol.createViewer(container, { backgroundColor: '#0b1120' });
      viewer3D.addModel(pdbData, 'pdb');
      viewer3D.setStyle({}, { cartoon: { color: 'spectrum' } });

      if (residue) {
        viewer3D.addStyle({ resi: residue }, { sphere: { color: '#ef4444', radius: 1.7 } });
        viewer3D.addLabel(`Variant: Pos ${residue}`, {
          fontSize: 12,
          fontColor: 'white',
          backgroundColor: '#ef4444',
          backgroundOpacity: 0.85,
          position: { resi: residue }
        });
      }

      viewer3D.zoomTo();
      viewer3D.render();
    })
    .catch(err => {
      container.innerHTML = `
        <div style="display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; color: var(--text-muted); text-align: center; padding: 1.5rem;">
          <span style="font-size: 2.2rem; margin-bottom: 0.5rem;">🔮</span>
          <b style="color: var(--text-main);">AlphaFold Model: AF-${uniprotId}-F1</b>
          <p style="font-size: 0.85rem; margin: 0.5rem 0;">Direct 3D rendering unavailable (${err.message})</p>
          <a href="https://alphafold.ebi.ac.uk/entry/${uniprotId}" target="_blank" class="btn btn-secondary btn-sm">Inspect on AlphaFold DB ↗</a>
        </div>
      `;
    });
}

// ==========================================
// Universal Multi-Omics Variant Resolver
// ==========================================
async function handleResolveVariant(queryId) {
  const query = (queryId || document.getElementById('rs-query-input')?.value || '').trim();
  if (!query) {
    showToast('Please enter an rsID or HGVS variant.', 'error');
    return;
  }

  const resolveBtn = document.getElementById('btn-resolve-variant');
  if (resolveBtn) {
    resolveBtn.disabled = true;
    resolveBtn.textContent = 'Resolving...';
  }

  try {
    const res = await GenomeLensAPI.resolveVariant(query);
    currentResolvedVariant = res;

    // Populate mutation inputs
    if (res.reference_sequence) {
      document.getElementById('mut-ref-input').value = res.reference_sequence;
    }
    if (res.position) {
      document.getElementById('mut-pos').value = res.position;
    }
    if (res.alternate_base) {
      document.getElementById('mut-alt-base').value = res.alternate_base;
    }
    updateMutWtBase();

    // Populate gnomAD and clinical badge
    const gnomadEl = document.getElementById('mut-gnomad-badge');
    if (gnomadEl) {
      const freqText = res.gnomad_frequency !== null && res.gnomad_frequency !== undefined
        ? `gnomAD Exome MAF: ${(res.gnomad_frequency * 100).toFixed(4)}%`
        : 'gnomAD: Novel / Ultra-Rare (< 0.001%)';
      const clinText = res.clinical_significance ? ` • ClinVar: <b>${res.clinical_significance}</b>` : '';
      const geneText = res.gene ? ` • Gene: <b>${res.gene}</b>` : '';
      gnomadEl.innerHTML = `<span style="color: var(--primary); font-weight: 700;">${res.identifier}</span> — ${freqText}${clinText}${geneText}`;
    }

    const rsInput = document.getElementById('rs-query-input');
    if (rsInput) rsInput.value = res.identifier;

    // Automatically trigger mutation evaluation for smooth UX
    showToast(`Resolved ${res.identifier} (${res.gene || 'Human SNV'})!`, 'success');
  } catch (err) {
    showToast(`Resolution error: ${err.message}`, 'error');
  } finally {
    if (resolveBtn) {
      resolveBtn.disabled = false;
      resolveBtn.textContent = 'Resolve 🔍';
    }
  }
}

// ==========================================
// Sequence Utilities & Live Stats
// ==========================================
function updateClsStats() {
  const el = document.getElementById('cls-input');
  if (!el) return;
  const val = el.value.replace(/[^A-Za-z]/g, '').toUpperCase();
  document.getElementById('cls-len-badge').textContent = `${val.length} bp`;
  const gcEl = document.getElementById('cls-gc-badge');
  if (gcEl) {
    if (val.length > 0) {
      const gcCount = (val.match(/[GCgc]/g) || []).length;
      gcEl.textContent = `GC: ${((gcCount / val.length) * 100).toFixed(1)}%`;
    } else {
      gcEl.textContent = 'GC: 0.0%';
    }
  }
}

function setupDragAndDrop(textareaId, onUpdate) {
  const el = document.getElementById(textareaId);
  if (!el) return;

  ['dragenter', 'dragover'].forEach(name => {
    el.addEventListener(name, (e) => {
      e.preventDefault();
      e.stopPropagation();
      el.style.borderColor = 'var(--primary)';
      el.style.backgroundColor = 'var(--bg-card-subtle)';
    });
  });

  ['dragleave', 'drop'].forEach(name => {
    el.addEventListener(name, (e) => {
      e.preventDefault();
      e.stopPropagation();
      el.style.borderColor = '';
      el.style.backgroundColor = '';
    });
  });

  el.addEventListener('drop', (e) => {
    const file = e.dataTransfer.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => {
      const content = event.target.result;
      const lines = content.split('\n').filter(l => !l.startsWith('>'));
      const cleaned = lines.join('').replace(/[^A-Za-z]/g, '').toUpperCase();
      el.value = cleaned;
      if (onUpdate) onUpdate(cleaned);
      showToast(`Loaded ${file.name} (${cleaned.length} bp)`, 'success');
    };
    reader.readAsText(file);
  });
}

// ==========================================
// Load Presets from API & Wire Dropdowns
// ==========================================
async function loadPresets() {
  try {
    const data = await GenomeLensAPI.getExamples();
    presets = data.presets || {};

    // Module 1 Dropdown
    document.getElementById('cls-preset-dropdown')?.addEventListener('change', (e) => {
      const key = e.target.value;
      if (key && presets[key]) {
        const p = presets[key];
        document.getElementById('cls-input').value = p.sequence;
        updateClsStats();
        showToast(`Loaded: ${key}`, 'info');
      }
    });

    // Module 2 Dropdown
    document.getElementById('mut-preset-dropdown')?.addEventListener('change', (e) => {
      const key = e.target.value;
      if (key && presets[key]) {
        const p = presets[key];
        document.getElementById('mut-ref-input').value = p.sequence;
        document.getElementById('mut-pos').value = p.position || 1;
        document.getElementById('mut-alt-base').value = p.alt_base || 'T';
        updateMutWtBase();
        showToast(`Loaded: ${key}`, 'info');
      }
    });

    // Clean & Rev-Comp
    document.getElementById('btn-clean-cls')?.addEventListener('click', () => {
      const el = document.getElementById('cls-input');
      el.value = el.value.replace(/[^A-Za-z]/g, '').toUpperCase();
      updateClsStats();
      showToast('Sequence cleaned and formatted', 'success');
    });

    document.getElementById('btn-revcomp-cls')?.addEventListener('click', () => {
      const el = document.getElementById('cls-input');
      const val = el.value.replace(/[^A-Za-z]/g, '').toUpperCase();
      const comp = { 'A': 'T', 'T': 'A', 'C': 'G', 'G': 'C', 'N': 'N' };
      const rev = val.split('').reverse().map(b => comp[b] || 'N').join('');
      el.value = rev;
      updateClsStats();
      showToast('Reverse complement computed', 'info');
    });

    // Drag-and-drop
    setupDragAndDrop('cls-input', () => updateClsStats());
    setupDragAndDrop('mut-ref-input', () => updateMutWtBase());
    setupDragAndDrop('amr-input');

    // Setup VCF Modal
    setupVcfModal();

    // Module 4 Presets
    document.getElementById('btn-load-amr-tem')?.addEventListener('click', () => {
      const p = presets['Bacterial AMR: blaTEM-1 (Ampicillin Resistance)'];
      if (p) document.getElementById('amr-input').value = p.sequence;
    });

    document.getElementById('btn-load-amr-mec')?.addEventListener('click', () => {
      const p = presets['Bacterial AMR: mecA (MRSA Methicillin Resistance)'];
      if (p) document.getElementById('amr-input').value = p.sequence;
    });

    document.getElementById('btn-load-amr-clean')?.addEventListener('click', () => {
      document.getElementById('amr-input').value = 'ATGCGTACCGATCGATCGTACGATCGATCGATCGTACGATCGATC'.repeat(6);
    });

    // Initialize defaults
    const defProm = presets['Human HBB Promoter (Beta-Globin)'];
    if (defProm) {
      document.getElementById('cls-input').value = defProm.sequence;
      updateClsStats();
    }

    const defMut = presets['BRCA1 Pathogenic Missense SNV (c.181T>G, p.Cys61Gly)'];
    if (defMut) {
      document.getElementById('mut-ref-input').value = defMut.sequence;
      document.getElementById('mut-pos').value = defMut.position || 181;
      document.getElementById('mut-alt-base').value = defMut.alt_base || 'G';
      updateMutWtBase();
      currentResolvedVariant = { gene: 'BRCA1', uniprot_id: 'P38398', codon_position: 61 };
    }

    const defAmr = presets['Bacterial AMR: blaTEM-1 (Ampicillin Resistance)'];
    if (defAmr) {
      document.getElementById('amr-input').value = defAmr.sequence;
    }
  } catch (err) {
    console.error('Error loading presets:', err);
  }
}

// ==========================================
// Setup VCF Modal Handler
// ==========================================
function setupVcfModal() {
  const overlay = document.getElementById('vcf-modal-overlay');
  const btnOpen = document.getElementById('btn-open-vcf-modal');
  const btnClose = document.getElementById('btn-close-vcf-modal');
  const btnSample = document.getElementById('btn-load-sample-vcf');
  const btnRun = document.getElementById('btn-run-vcf-batch');
  const input = document.getElementById('vcf-raw-input');

  const sampleVcf = `##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n11\t20\trs334\tA\tT\t99\tPASS\tGENE=HBB;CLNSIG=Pathogenic\n17\t181\trs28897700\tT\tG\t95\tPASS\tGENE=BRCA1;CLNSIG=Pathogenic\n17\t209\trs28934578\tG\tA\t90\tPASS\tGENE=TP53;CLNSIG=Pathogenic\n7\t63\trs113993960\tG\tT\t85\tPASS\tGENE=CFTR;CLNSIG=Pathogenic\n19\t78\trs429358\tT\tC\t92\tPASS\tGENE=APOE;CLNSIG=Risk\n11\t27\trsBenign\tG\tA\t90\tPASS\tGENE=HBB;CLNSIG=Benign`;

  btnOpen?.addEventListener('click', () => {
    overlay.style.display = 'flex';
    if (!input.value.trim()) input.value = sampleVcf;
  });

  btnClose?.addEventListener('click', () => {
    overlay.style.display = 'none';
  });

  overlay?.addEventListener('click', (e) => {
    if (e.target === overlay) overlay.style.display = 'none';
  });

  btnSample?.addEventListener('click', () => {
    input.value = sampleVcf;
    showToast('Loaded sample clinical exome VCF (6 variants)', 'info');
  });

  btnRun?.addEventListener('click', async () => {
    const text = input.value.trim();
    if (!text) {
      showToast('Please paste VCF records.', 'error');
      return;
    }
    btnRun.disabled = true;
    btnRun.textContent = 'Evaluating Clinical Batch...';

    try {
      const res = await GenomeLensAPI.batchVcf(text);
      document.getElementById('vcf-batch-results').style.display = 'block';
      document.getElementById('vcf-stat-total').textContent = res.total_variants;
      document.getElementById('vcf-stat-pathogenic').textContent = res.pathogenic_count;
      document.getElementById('vcf-stat-benign').textContent = res.benign_count;
      document.getElementById('vcf-stat-vus').textContent = res.vus_count;

      const tbody = document.querySelector('#vcf-variants-table tbody');
      tbody.innerHTML = '';
      res.variants.forEach(v => {
        const badgeClass = v.verdict.includes('Pathogenic') ? 'badge-pathogenic' : (v.verdict.includes('Benign') ? 'badge-benign' : 'badge-vus');
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td><b>${v.variant_id}</b></td>
          <td>${v.chromosome}:${v.position}</td>
          <td><span class="badge badge-promoter">${v.gene_symbol}</span></td>
          <td><code>${v.hgvs_c}</code><br/><small style="color:var(--text-muted);">${v.hgvs_p}</small></td>
          <td>${v.mutation_type}</td>
          <td>${v.grantham_distance} (${v.grantham_class})</td>
          <td><span class="badge ${badgeClass}">${v.verdict} (${(v.pathogenicity_score * 100).toFixed(0)}%)</span></td>
          <td><button class="btn btn-secondary btn-sm vcf-3d-btn" data-uniprot="${v.uniprot_id}" data-gene="${v.gene_symbol}">3D View 🔬</button></td>
        `;
        tbody.appendChild(tr);
      });

      tbody.querySelectorAll('.vcf-3d-btn').forEach(btn => {
        btn.addEventListener('click', () => {
          const uId = btn.getAttribute('data-uniprot');
          overlay.style.display = 'none';
          document.querySelector('[data-tab="mutation"]').click();
          load3DStructure(uId);
          showToast(`Loaded AlphaFold 3D model for ${btn.getAttribute('data-gene')}`, 'success');
        });
      });

      showToast(`Evaluated ${res.total_variants} clinical variants!`, 'success');
    } catch (err) {
      showToast(`VCF Batch failed: ${err.message}`, 'error');
    } finally {
      btnRun.disabled = false;
      btnRun.textContent = 'Run Multi-Variant Clinical Assessment 🚀';
    }
  });
}


// Resolver event listeners
document.getElementById('btn-resolve-variant')?.addEventListener('click', () => handleResolveVariant());
document.getElementById('rs-query-input')?.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') handleResolveVariant();
});
document.getElementById('btn-quick-rs334')?.addEventListener('click', () => handleResolveVariant('rs334'));
document.getElementById('btn-quick-rs28897700')?.addEventListener('click', () => handleResolveVariant('rs28897700'));
document.getElementById('btn-quick-rs183188')?.addEventListener('click', () => handleResolveVariant('rs183188'));

// ==========================================
// Module 1: Sequence Classifier
// ==========================================
const clsInput = document.getElementById('cls-input');
clsInput?.addEventListener('input', () => {
  const clean = clsInput.value.replace(/[^A-Za-z]/g, '');
  document.getElementById('cls-len-badge').textContent = `${clean.length} bp entered`;
});

document.getElementById('btn-run-classify')?.addEventListener('click', async () => {
  const seq = clsInput.value.trim();
  if (!seq) {
    showToast('Please enter a DNA sequence.', 'error');
    return;
  }

  const btn = document.getElementById('btn-run-classify');
  btn.disabled = true;
  btn.textContent = 'Computing Saliency...';

  try {
    const res = await GenomeLensAPI.classify(seq, true);
    document.getElementById('cls-results').style.display = 'block';

    document.getElementById('cls-pred-class').textContent = res.predicted_class.toUpperCase();
    document.getElementById('cls-pred-conf').textContent = `${(res.confidence * 100).toFixed(1)}%`;
    document.getElementById('cls-gc-content').textContent = `${res.gc_content.toFixed(1)}%`;
    document.getElementById('cls-interpretation').textContent = res.interpretation;

    // Charts
    renderBarChart(document.getElementById('cls-bar-chart'), res.probabilities);
    if (res.saliency_scores) {
      renderSaliencyPlot(document.getElementById('cls-saliency-chart'), res.saliency_scores);
    }

    // Motifs table & Sequence Logo
    const tableBody = document.querySelector('#cls-motifs-table tbody');
    if (res.top_motifs && res.top_motifs.length) {
      document.getElementById('cls-motifs-section').style.display = 'block';
      tableBody.innerHTML = res.top_motifs.map(m => {
        const motifCode = m.motif_sequence || m.motif || '---';
        const scoreVal = typeof m.mean_importance === 'number' ? m.mean_importance.toFixed(4) : (typeof m.mean_saliency === 'number' ? m.mean_saliency.toFixed(4) : '0.0000');
        const jMatch = m.jaspar_match
          ? `<span class="badge" style="background: rgba(16, 185, 129, 0.2); color: var(--accent-emerald); font-weight: 700;">${m.jaspar_match.tf_name} (${m.jaspar_match.match_pct}%)</span>`
          : '<span style="color: var(--text-muted); font-size: 0.85rem;">Genomic Background</span>';
        return `
          <tr>
            <td>${m.start}</td>
            <td>${m.end}</td>
            <td><code style="color: var(--primary); font-weight: 700;">${motifCode}</code></td>
            <td>${scoreVal}</td>
            <td>${jMatch}</td>
          </tr>
        `;
      }).join('');

      // Top JASPAR match for Sequence Logo rendering
      const topJaspar = res.top_motifs.find(m => m.jaspar_match && m.jaspar_match.logo_data);
      const logoCard = document.getElementById('cls-logo-card');
      const logoContainer = document.getElementById('cls-logo-container');
      if (topJaspar && logoCard && logoContainer) {
        logoCard.style.display = 'block';
        const label = `${topJaspar.jaspar_match.tf_name} (${topJaspar.jaspar_match.family}) — Consensus: ${topJaspar.jaspar_match.consensus}`;
        logoCard.querySelector('div').textContent = `📊 JASPAR TF Sequence Logo: ${label}`;
        renderSequenceLogo(logoContainer, topJaspar.jaspar_match.logo_data);
      } else if (logoCard) {
        logoCard.style.display = 'none';
      }
    } else {
      document.getElementById('cls-motifs-section').style.display = 'none';
    }

    showToast('Classification complete!', 'success');
    document.getElementById('cls-results').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Run Classification & Saliency ⚡';
  }
});

// ==========================================
// Module 2: Mutation Predictor
// ==========================================
function updateMutWtBase() {
  const ref = (document.getElementById('mut-ref-input')?.value || '').replace(/[^A-Za-z]/g, '').toUpperCase();
  const pos = parseInt(document.getElementById('mut-pos')?.value || '1', 10);
  const wtBaseDiv = document.getElementById('mut-wt-base');
  if (ref && pos >= 1 && pos <= ref.length) {
    wtBaseDiv.textContent = ref[pos - 1];
  } else {
    wtBaseDiv.textContent = '?';
  }
}

document.getElementById('mut-ref-input')?.addEventListener('input', updateMutWtBase);
document.getElementById('mut-pos')?.addEventListener('input', updateMutWtBase);

document.getElementById('btn-run-mutation')?.addEventListener('click', async () => {
  const ref = document.getElementById('mut-ref-input').value.trim();
  const pos = parseInt(document.getElementById('mut-pos').value, 10);
  const alt = document.getElementById('mut-alt-base').value;

  if (!ref) {
    showToast('Please enter reference sequence.', 'error');
    return;
  }

  const btn = document.getElementById('btn-run-mutation');
  btn.disabled = true;
  btn.textContent = 'Executing Siamese Net...';

  try {
    const res = await GenomeLensAPI.predictMutation(ref, pos, alt);
    document.getElementById('mut-results').style.display = 'block';

    const verdictEl = document.getElementById('mut-verdict');
    verdictEl.textContent = res.verdict;
    verdictEl.style.color = res.is_harmful ? 'var(--accent-rose)' : (res.verdict.includes('Benign') ? 'var(--accent-emerald)' : 'var(--accent-amber)');

    document.getElementById('mut-score').textContent = `${(res.pathogenicity_score * 100).toFixed(1)}%`;
    document.getElementById('mut-kmer').textContent = res.kmer_perturbation.toFixed(4);

    const fill = document.getElementById('mut-progress-fill');
    fill.style.width = `${res.pathogenicity_score * 100}%`;
    fill.style.background = res.is_harmful ? 'var(--accent-rose)' : (res.verdict.includes('Benign') ? 'var(--accent-emerald)' : 'var(--accent-amber)');

    document.getElementById('mut-wt-flank').textContent = res.flanking_window_wt;
    document.getElementById('mut-mut-flank').textContent = res.flanking_window_mut;
    document.getElementById('mut-interpretation').textContent = res.interpretation;

    // Central Dogma & Codon Consequence
    const codonCard = document.getElementById('mut-codon-card');
    if (res.codon_info && codonCard) {
      codonCard.style.display = 'block';
      const cInfo = res.codon_info;
      const typeBadge = document.getElementById('mut-variant-type-badge');
      if (typeBadge) {
        typeBadge.textContent = cInfo.variant_type || 'Coding SNV';
        typeBadge.style.background = res.is_harmful ? 'rgba(239, 68, 68, 0.2)' : 'rgba(16, 185, 129, 0.2)';
        typeBadge.style.color = res.is_harmful ? 'var(--accent-rose)' : 'var(--accent-emerald)';
      }
      const codonSwapEl = document.getElementById('mut-codon-swap');
      if (codonSwapEl) {
        const refC = cInfo.codon_ref || cInfo.ref_codon || '---';
        const mutC = cInfo.codon_mut || cInfo.mut_codon || '---';
        codonSwapEl.textContent = `${refC} ➔ ${mutC}`;
      }
      const aaSwapEl = document.getElementById('mut-aa-swap');
      if (aaSwapEl) {
        aaSwapEl.textContent = cInfo.hgvs_protein || (cInfo.aa_ref_name ? `${cInfo.aa_ref_name} ➔ ${cInfo.aa_mut_name}` : '---');
      }
      const granthamEl = document.getElementById('mut-grantham');
      if (granthamEl) {
        granthamEl.textContent = `${cInfo.grantham_score} (${cInfo.grantham_category || 'Neutral'})`;
      }
      const blosumEl = document.getElementById('mut-blosum');
      if (blosumEl) {
        const bScore = cInfo.blosum62_score || 0;
        const bText = bScore < 0 ? 'Disruptive' : (bScore === 0 ? 'Neutral' : 'Conserved');
        blosumEl.textContent = `${bScore > 0 ? '+' : ''}${bScore} (${bText})`;
      }

      // Update gnomad and clinical badge with variant metadata
      const gnomadEl = document.getElementById('mut-gnomad-badge');
      if (gnomadEl && currentResolvedVariant) {
        const varId = currentResolvedVariant.identifier || currentResolvedVariant.gene || `Variant Pos ${pos}`;
        const freqText = currentResolvedVariant.gnomad_frequency !== null && currentResolvedVariant.gnomad_frequency !== undefined
          ? `gnomAD Exome MAF: ${(currentResolvedVariant.gnomad_frequency * 100).toFixed(4)}%`
          : 'gnomAD: Curated Benchmark Control';
        const clinText = currentResolvedVariant.clinical_significance ? ` • ClinVar: <b>${currentResolvedVariant.clinical_significance}</b>` : '';
        const geneText = currentResolvedVariant.gene ? ` • Gene: <b>${currentResolvedVariant.gene}</b>` : '';
        gnomadEl.innerHTML = `<span style="color: var(--primary); font-weight: 700;">${varId}</span> — ${freqText}${clinText}${geneText}`;
      }
    }

    // 3D AlphaFold Structural Modeling
    let targetUniprot = null;
    let targetResidue = res.codon_info?.codon_number || 1;
    let targetLabel = '';

    if (currentResolvedVariant && currentResolvedVariant.uniprot_id) {
      targetUniprot = currentResolvedVariant.uniprot_id;
      targetResidue = currentResolvedVariant.codon_position || res.codon_info?.codon_number || 1;
      targetLabel = `${currentResolvedVariant.gene || 'Protein'} (UniProt: ${targetUniprot})`;
    } else {
      const refUpper = ref.toUpperCase();
      if (refUpper.includes('CACCTGACTCCTGA') || pos === 20 || pos === 7) {
        targetUniprot = 'P68871';
        targetResidue = 7;
        targetLabel = 'HBB Beta-Globin (Sickle Variant Residue Glu7/Val7)';
      } else if (refUpper.includes('GCGTGCTTG') || pos === 181 || pos === 61) {
        targetUniprot = 'P38398';
        targetResidue = 61;
        targetLabel = 'BRCA1 RING Domain (Zinc-binding Residue Cys61)';
      } else if (refUpper.includes('ATCATCTTTGGTGTT') || pos === 1521 || pos === 508) {
        targetUniprot = 'P13569';
        targetResidue = 508;
        targetLabel = 'CFTR ABC Transporter (Residue Phe508)';
      }
    }

    if (targetUniprot) {
      loadAlphaFoldStructure(targetUniprot, targetResidue, targetLabel);
    }

    // Disease dossier link
    const dBox = document.getElementById('mut-disease-link-box');
    if (dBox) dBox.style.display = 'block';

    showToast('Variant evaluation complete!', 'success');
    document.getElementById('mut-results').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Predict Mutation Impact ⚡';
  }
});

// ==========================================
// Module 3: Generative DNA
// ==========================================
document.getElementById('btn-run-generate')?.addEventListener('click', async () => {
  const count = document.getElementById('gen-count').value;
  const length = document.getElementById('gen-length').value;
  const seed = document.getElementById('gen-seed').value;

  const btn = document.getElementById('btn-run-generate');
  btn.disabled = true;
  btn.textContent = 'Synthesizing Promoters...';

  try {
    const res = await GenomeLensAPI.generatePromoters(count, length, seed);
    document.getElementById('gen-results').style.display = 'block';

    const list = document.getElementById('gen-sequences-list');
    list.innerHTML = '';

    const fastaLines = [];

    res.sequences.forEach(s => {
      fastaLines.push(`>${s.id} len=${s.length} gc=${s.gc_content}% fidelity=${s.promoter_fidelity_pct}%\n${s.sequence}`);

      const item = document.createElement('div');
      item.className = 'card';
      item.style.background = 'var(--bg-card-subtle)';
      item.style.padding = '1.25rem';
      item.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
          <div>
            <b>${s.id}</b>
            <span style="font-size: 0.85rem; color: var(--text-muted); margin-left: 0.5rem;">(${s.length} bp • ${s.gc_content}% GC)</span>
          </div>
          <span class="badge badge-promoter">Fidelity: ${s.promoter_fidelity_pct}% (${s.predicted_class})</span>
        </div>
        <div class="gen-helix-container" style="margin-top: 0.5rem;"></div>
      `;
      list.appendChild(item);

      renderDualStrandHelix(item.querySelector('.gen-helix-container'), s.sequence, { maxDisplay: 60 });
    });

    generatedFastaData = fastaLines.join('\n');
    showToast(`Generated ${res.sequences.length} synthetic promoters!`, 'success');
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Synthesize Promoters ✨';
  }
});

document.getElementById('btn-download-fasta')?.addEventListener('click', () => {
  if (!generatedFastaData) return;
  const blob = new Blob([generatedFastaData], { type: 'text/plain' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'genomelens_synthetic_promoters.fasta';
  a.click();
});

// ==========================================
// Module 4: AMR Resistance Detector
// ==========================================
document.getElementById('btn-run-amr')?.addEventListener('click', async () => {
  const seq = document.getElementById('amr-input').value.trim();
  const minId = document.getElementById('amr-min-id').value;
  const checkRev = document.getElementById('amr-rev-check').checked;

  if (!seq) {
    showToast('Please enter bacterial sequence.', 'error');
    return;
  }

  const btn = document.getElementById('btn-run-amr');
  btn.disabled = true;
  btn.textContent = 'Scanning Database...';

  try {
    const res = await GenomeLensAPI.scanAmr(seq, minId, checkRev);
    document.getElementById('amr-results').style.display = 'block';

    document.getElementById('amr-hits-count').textContent = res.total_hits;
    document.getElementById('amr-top-identity').textContent = `${res.top_identity_pct}%`;
    document.getElementById('amr-interpretation').textContent = res.interpretation;

    const tbody = document.querySelector('#amr-hits-table tbody');
    if (res.hits && res.hits.length) {
      tbody.innerHTML = res.hits.map(h => `
        <tr>
          <td><b style="color: var(--primary);">${h.gene_symbol}</b></td>
          <td>${h.drug_class}</td>
          <td>${h.mechanism}</td>
          <td><b>${h.identity_pct}%</b></td>
          <td>${h.strand}</td>
          <td>${h.match_start} – ${h.match_end} bp</td>
        </tr>
      `).join('');
    } else {
      tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted);">No resistance markers detected above ${minId}% threshold.</td></tr>`;
    }

    showToast('AMR scan complete!', 'success');
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = 'Scan Contig for AMR 🛡️';
  }
});

loadPresets();
