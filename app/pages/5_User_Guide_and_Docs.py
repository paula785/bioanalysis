"""
GenomeLens - User Guide, Model Cards & Academic Documentation
"""

import streamlit as st
from app.components import load_custom_css, render_explanation_box, render_header

st.set_page_config(page_title="User Guide & Docs | GenomeLens", page_icon="📖", layout="wide")
load_custom_css()

render_header(
    title="GenomeLens: Documentation & Model Cards",
    subtitle="Comprehensive user manual, model specifications, training benchmarks, and open-source data citations.",
    badge_text="Docs • Academic Reference",
)

st.markdown("### 📚 Table of Contents")
st.markdown(
    """
    1. [Architecture & Workflow](#1-architecture--workflow)
    2. [Module Specifications & Model Cards](#2-module-specifications--model-cards)
    3. [Open-Source Datasets & Citations](#3-open-source-datasets--citations)
    4. [Limitations & Ethical Use Statement](#4-limitations--ethical-use-statement)
    5. [Examiner & Supervisor FAQ](#5-examiner--supervisor-faq)
    """
)

st.divider()

st.markdown("### 1. Architecture & Workflow")
st.markdown(
    """
    GenomeLens unifies four complementary sequence analysis pipelines in a single cohesive workspace:
    
    ```
    Raw DNA Sequence / FASTA
             │
             ├──► [Module 1] Sequence Classifier ──────► Predicted Class & Saliency Map
             │                     │
             │         (Cross-link sequence)
             │                     ▼
             ├──► [Module 2] Mutation Predictor ───────► Pathogenicity & Delta Diff
             │
             ├──► [Module 3] Generative DNA ───────────► Synthetic Promoters (Scored by M1)
             │
             └──► [Module 4] Resistance Detector ──────► AMR Gene Hits & Locus Coordinates
    ```
    """
)

st.divider()

st.markdown("### 2. Module Specifications & Model Cards")

col1, col2 = st.columns(2)

with col1:
    st.markdown(
        """
        <div class="glass-card">
            <h4>Module 1: Sequence Classifier</h4>
            <ul>
                <li><b>Architecture</b>: 3-Layer 1D Convolutional Neural Network + Global Adaptive Pooling</li>
                <li><b>Input</b>: 4-Channel One-Hot DNA Matrix $(4, L)$</li>
                <li><b>Classes</b>: Promoter, Enhancer, Splice Site, Genomic Background</li>
                <li><b>Interpretability</b>: Input × Gradient Saliency Attribution</li>
                <li><b>Inference Latency</b>: ~12 ms on CPU</li>
                <li><b>Parameter Count</b>: ~110,000 parameters</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="glass-card">
            <h4>Module 3: Generative DNA Engine</h4>
            <ul>
                <li><b>Architecture</b>: Order-5 Markov Chain & 1D Convolutional VAE</li>
                <li><b>Training Corpus</b>: Eukaryotic Human Promoter Sequences</li>
                <li><b>Evaluation Gate</b>: Module 1 Promoter Probability Filter ($\ge 80\%$)</li>
                <li><b>Fidelity Checks</b>: Jensen-Shannon Divergence & GC-content bounds</li>
                <li><b>Generation Speed</b>: <20 ms per sequence on CPU</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col2:
    st.markdown(
        """
        <div class="glass-card">
            <h4>Module 2: Mutation Effect Predictor</h4>
            <ul>
                <li><b>Architecture</b>: Siamese Dual-Tower 1D-CNN + Delta K-mer distance</li>
                <li><b>Input</b>: Reference sequence + 1-based variant coordinate + Alternate base</li>
                <li><b>Outputs</b>: Pathogenicity Score $[0, 1]$, Clinical Impact Verdict, $\Delta\text{GC}$</li>
                <li><b>Splitting Protocol</b>: Strict Gene-Level splitting (preventing variant leakage)</li>
                <li><b>Inference Latency</b>: ~8 ms on CPU</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="glass-card">
            <h4>Module 4: Resistance Detector (AMR)</h4>
            <ul>
                <li><b>Engine</b>: K-mer indexing ($k=15$) + Biopython Smith-Waterman Local Alignment</li>
                <li><b>Reference Models</b>: Curated NCBI AMRFinderPlus core antibiotic genes</li>
                <li><b>Target Drug Families</b>: Beta-lactams, Tetracyclines, Glycopeptides, Aminoglycosides</li>
                <li><b>Scan Speed</b>: <80 ms for typical 1,000 bp bacterial contig</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.divider()

st.markdown("### 3. Open-Source Datasets & Citations")
st.markdown(
    """
    Every dataset and algorithm utilized in GenomeLens is strictly open-source and legally compliant:
    
    1. **NCBI AMRFinderPlus Database**:
       - *Feldgarden et al. (2021)*. "AMRFinderPlus and the Reference Gene Catalog facilitate examination of the genomics of antimicrobial resistance." *Scientific Reports*.
       - **Licence**: Public Domain (United States Government Work).
    2. **NCBI ClinVar**:
       - *Landrum et al. (2020)*. "ClinVar: improvements to accessing data." *Nucleic Acids Research*.
       - **Licence**: Public Domain (NIH/NLM).
    3. **Genomic Benchmarks**:
       - *Gresova et al. (2022)*. "Genomic Benchmarks: A Collection of Datasets for Genomic Sequence Classification." *bioRxiv*.
       - **Licence**: Open Access.
    """
)

st.divider()

st.markdown("### 4. Limitations & Ethical Use Statement")
render_explanation_box(
    title="Non-Clinical Use Notice",
    content=(
        "<b>Educational and Demonstration Scope:</b> GenomeLens is strictly an academic, open-source software project. "
        "The models evaluate sequence syntax using computational heuristics and deep learning. "
        "They do not account for epigenetic chromatin accessibility, cell-type-specific transcription factor expression, or 3D protein folding. "
        "Consequently, predictions must never be interpreted as medical, clinical, or pharmacological advice."
    ),
)

st.divider()

st.markdown("### 5. Examiner & Supervisor FAQ")
st.markdown(
    """
    **Q: Can this software run completely offline without an internet connection?**  
    *A: Yes. All model weights, encoders, and reference databases are stored locally inside `src/` and `data/`. No external API calls are made during inference.*

    **Q: Why does Module 1 return a saliency map?**  
    *A: Deep learning models in biology are often criticized as 'black boxes'. The Input × Gradient saliency attribution mathematically pinpoints the exact nucleotides that influenced the prediction, highlighting biologically recognized motifs like TATA-boxes or splice sites.*

    **Q: How does Module 3 prevent generating dangerous sequences?**  
    *A: Generative modeling is strictly constrained to short human regulatory promoter sequences (100–500 bp). Whole-genome or viral pathogen synthesis is explicitly blocked by architectural constraints.*
    """
)
