"""
GenomeLens - DNA Sequence Intelligence Platform
Main Dashboard Landing Page
"""

import streamlit as st
from app.components import (
    get_preset_examples,
    load_custom_css,
    render_colored_sequence,
    render_explanation_box,
    render_header,
)
from src.utils import compute_sequence_stats, validate_dna_sequence

st.set_page_config(
    page_title="GenomeLens | DNA Sequence Intelligence",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

load_custom_css()

# Header Banner
render_header(
    title="GenomeLens: Genomic Sequence Intelligence",
    subtitle=(
        "An open-source deep learning and bioinformatics platform for sequence classification, "
        "variant effect prediction, regulatory sequence design, and antimicrobial resistance detection."
    ),
    badge_text="v1.0 • Open Source & MIT Licensed",
)

# Sidebar System Health Status
with st.sidebar:
    st.image("https://img.shields.io/badge/Status-Operational-10b981?style=for-the-badge&logo=github", use_container_width=True)
    st.markdown("### 🧬 Platform Status")
    st.markdown(
        """
        - **Module 1**: Sequence Classifier `Ready ✅`
        - **Module 2**: Mutation Predictor `Ready ✅`
        - **Module 3**: Generative DNA `Ready ✅`
        - **Module 4**: Resistance Detector `Ready ✅`
        - **Compute**: Local CPU Inference (<50ms)
        - **Engine**: PyTorch 2.7 / Biopython
        """
    )
    st.divider()
    st.markdown("### 📚 Quick Links")
    st.markdown(
        """
        - [GitHub Repository](https://github.com/paula785/bioanalysis)
        - [NCBI AMRFinderPlus DB](https://www.ncbi.nlm.nih.gov/pathogens/antimicrobial-resistance/AMRFinder/)
        - [ClinVar Database](https://www.ncbi.nlm.nih.gov/clinvar/)
        """
    )

# Quick Sandbox Inspector
st.markdown("### 🔬 Quick Sequence Inspector")
st.markdown("Paste any raw sequence or FASTA snippet below to inspect length, nucleotide composition, and GC content in real-time:")

preset_options = ["None (Custom Input)"] + list(get_preset_examples().keys())
selected_preset = st.selectbox("Or choose a pre-loaded biological sequence:", preset_options)

default_text = ""
if selected_preset != "None (Custom Input)":
    default_text = get_preset_examples()[selected_preset]["sequence"]

input_seq = st.text_area(
    "DNA Sequence (A, C, G, T, N):",
    value=default_text,
    height=120,
    placeholder="e.g. ATGCGATCGATCGATCGATCGATCGATC...",
)

if input_seq:
    clean_seq = "".join(input_seq.split())
    is_valid, msg, bad_indices = validate_dna_sequence(clean_seq)

    if not is_valid:
        st.error(f"⚠️ Validation Warning: {msg}")
    else:
        stats = compute_sequence_stats(clean_seq)

        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Sequence Length", f"{stats['length']} bp")
        col2.metric("GC Content", f"{stats['gc_content']}%")
        col3.metric("Adenine (A)", f"{stats['a_pct']}%")
        col4.metric("Cytosine (C)", f"{stats['c_pct']}%")
        col5.metric("Guanine (G)", f"{stats['g_pct']}%")

        st.markdown("#### Color-Coded Nucleotide Track")
        st.markdown(render_colored_sequence(clean_seq, max_display_len=400), unsafe_allow_html=True)

st.divider()

# The 4 Modules Overview
st.markdown("### 🚀 The Four Analysis Modules")

col_a, col_b = st.columns(2)

with col_a:
    st.markdown(
        """
        <div class="glass-card">
            <h4>1️⃣ Sequence Classifier</h4>
            <p style="color: #94a3b8; font-size: 0.95rem;">
                Identifies functional regulatory roles of non-coding DNA: <b>Promoters, Enhancers, Splice Sites</b>, or <b>Genomic Background</b>.
                Includes <b>Input × Gradient Saliency Heatmaps</b> that highlight transcription factor motifs (TATA-box, AP-1, CpG islands).
            </p>
            <span class="badge badge-promoter">1D-CNN</span>
            <span class="badge badge-enhancer">Saliency Attribution</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="glass-card">
            <h4>3️⃣ Generative DNA Engine</h4>
            <p style="color: #94a3b8; font-size: 0.95rem;">
                Synthesizes novel regulatory sequences using an <b>Order-5 Markov Chain</b> and a <b>1D Conv-VAE</b>.
                All generated sequences are automatically verified by Module 1 and benchmarked for realistic GC-content and k-mer syntax.
            </p>
            <span class="badge badge-promoter">Markov Chain</span>
            <span class="badge badge-splice">Conv-VAE</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_b:
    st.markdown(
        """
        <div class="glass-card">
            <h4>2️⃣ Mutation Effect Predictor</h4>
            <p style="color: #94a3b8; font-size: 0.95rem;">
                Evaluates Single Nucleotide Variants (SNVs) against wild-type context using a <b>Siamese Dual-Tower Neural Network</b> and k-mer divergence.
                Produces a continuous pathogenicity score, clinical verdict, and side-by-side nucleotide diff viewer.
            </p>
            <span class="badge badge-pathogenic">Siamese Net</span>
            <span class="badge badge-vus">ClinVar Benchmark</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="glass-card">
            <h4>4️⃣ Resistance Detector (AMR)</h4>
            <p style="color: #94a3b8; font-size: 0.95rem;">
                Scans bacterial contigs against official <b>NCBI AMRFinderPlus / ResFinder</b> reference genes.
                Reports identified gene symbols, targeted WHO antibiotic drug families, match identity %, and genomic locus coordinates.
            </p>
            <span class="badge badge-enhancer">Smith-Waterman</span>
            <span class="badge badge-benign">NCBI Database</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

render_explanation_box(
    title="Academic & Non-Clinical Disclaimer",
    content=(
        "GenomeLens is developed for educational, computational biology, and research demonstration purposes. "
        "Predictions generated by deep learning models are computational estimates and should not be used as clinical diagnostic advice."
    ),
)
