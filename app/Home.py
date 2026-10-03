"""
GenomeLens - DNA Sequence Intelligence Platform
Main Dashboard Landing Page
"""

import streamlit as st
from app.components import (
    DISEASE_KNOWLEDGE_BASE,
    HBB_FULL_GENE_SEQUENCE,
    HBB_GENE_FEATURES,
    get_full_gene_examples,
    get_preset_examples,
    load_custom_css,
    render_clinical_disease_dossier,
    render_colored_sequence,
    render_dual_strand_dna,
    render_explanation_box,
    render_gene_architecture_track,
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
        "An open-source deep learning and computational biology studio for sequence classification, "
        "variant pathogenicity prediction, regulatory DNA design, and antimicrobial resistance surveillance."
    ),
    badge_text="v1.1 • Clinical & Architectural Edition",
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
        - **Compute**: Local Windows CPU (<25ms)
        - **Engine**: PyTorch 2.7 / Biopython
        """
    )
    st.divider()
    st.markdown("### 📚 Clinical Knowledge Base")
    st.markdown(
        """
        - [OMIM: Sickle Cell (#603902)](https://www.omim.org/entry/603902)
        - [OMIM: BRCA1 HBOC (#113705)](https://www.omim.org/entry/113705)
        - [OMIM: Cystic Fibrosis (#219700)](https://www.omim.org/entry/219700)
        - [NCBI AMRFinderPlus DB](https://www.ncbi.nlm.nih.gov/pathogens/antimicrobial-resistance/AMRFinder/)
        - [ClinVar Benchmark Controls](https://www.ncbi.nlm.nih.gov/clinvar/)
        """
    )

# Dashboard Core Tabs
tab_sandbox, tab_gene_explorer, tab_diseases = st.tabs([
    "🔬 Single Sequence Sandbox",
    "🧬 Full Gene Architecture Explorer (1,605 bp HBB)",
    "🩺 Clinical Disease Knowledge Base",
])

# ==========================================
# TAB 1: Single Sequence Sandbox
# ==========================================
with tab_sandbox:
    st.markdown("#### Real-Time Sequence Inspector & Dual-Strand Helix")
    st.markdown("Paste any sequence snippet or choose a pre-loaded biological sequence to inspect nucleotide composition and complementary base-pairing:")

    preset_options = ["None (Custom Input)"] + list(get_preset_examples().keys())
    selected_preset = st.selectbox("Select a verified biological preset:", preset_options, key="sb_preset")

    default_text = ""
    if selected_preset != "None (Custom Input)":
        default_text = get_preset_examples()[selected_preset]["sequence"]

    input_seq = st.text_area(
        "DNA Sequence (A, C, G, T, N):",
        value=default_text,
        height=100,
        placeholder="e.g. ATGCGATCGATCGATCGATCGATCGATC...",
        key="sb_input",
    )

    if input_seq:
        clean_seq = "".join(input_seq.split()).upper()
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

            st.markdown("##### 🧬 Complementary Dual-Strand DNA Helix (Watson-Crick Base-Pairing)")
            st.markdown(
                "Illustrates the $5' \\to 3'$ sense strand paired to the $3' \\leftarrow 5'$ template strand with "
                "color-coded bases and hydrogen bond connectors (<span style='color: #f59e0b;'>=</span> 2 H-bonds for A-T, "
                "<span style='color: #38bdf8;'>≡</span> 3 H-bonds for C-G):",
                unsafe_allow_html=True,
            )
            st.markdown(render_dual_strand_dna(clean_seq, max_display=70, start_pos=1), unsafe_allow_html=True)

            with st.expander("Show Full Single-Strand Color Track"):
                st.markdown(render_colored_sequence(clean_seq, max_display_len=600), unsafe_allow_html=True)


# ==========================================
# TAB 2: Full Gene Architecture Explorer
# ==========================================
with tab_gene_explorer:
    st.markdown("#### Complete Human *HBB* (Hemoglobin Subunit Beta) Locus")
    st.markdown(
        "Full 1,605 bp authentic genomic locus (*Homo sapiens* Chromosome 11p15.4, GenBank U01317.1). "
        "Explore how regulatory promoters, exons, and intervening introns are organized along the chromosome."
    )

    # Gene Overview Card
    st.markdown(
        """
        <div class="glass-card" style="border-left: 4px solid #38bdf8;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <h3 style="margin: 0; color: #38bdf8;">Gene: HBB (Human Beta-Globin)</h3>
                    <p style="margin: 0.3rem 0 0 0; color: #94a3b8; font-size: 0.95rem;">
                        Genomic Length: <b>1,605 bp</b> • Chromosome: <b>11p15.4</b> • Architecture: <b>Core Promoter + 3 Exons + 2 Introns</b>
                    </p>
                </div>
                <span class="badge badge-promoter" style="font-size: 0.9rem;">Reference GenBank U01317.1</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Interactive Plotly Architecture Track
    fig_hbb = render_gene_architecture_track(
        gene_symbol="Human HBB",
        total_len=1605,
        features=HBB_GENE_FEATURES,
        highlight_pos=206,
        highlight_label="Sickle Cell Variant (c.20A>T)",
    )
    st.plotly_chart(fig_hbb, use_container_width=True)

    # Feature inspection and slice viewer
    st.markdown("##### 🔍 Regional Structure & Dual-Strand Helix Inspection")
    f_col1, f_col2 = st.columns([1, 2])

    feature_names = [f["name"] for f in HBB_GENE_FEATURES]
    selected_feat_name = f_col1.selectbox("Select Gene Feature to Inspect:", feature_names, index=1)
    selected_feat = next(f for f in HBB_GENE_FEATURES if f["name"] == selected_feat_name)

    feat_start = selected_feat["start"]
    feat_end = selected_feat["end"]
    feat_seq = HBB_FULL_GENE_SEQUENCE[feat_start - 1 : feat_end]

    with f_col2:
        st.markdown(
            f"""
            <div style="padding: 0.5rem 0.75rem; background: rgba(30, 41, 59, 0.5); border-radius: 8px; border: 1px solid rgba(255,255,255,0.08);">
                <b>Feature:</b> {selected_feat['name']} ({selected_feat['type'].upper()})<br/>
                <b>Coordinates:</b> Positions {feat_start:,} to {feat_end:,} bp ({len(feat_seq)} bp total)<br/>
                <b>Annotation:</b> {selected_feat['desc']}
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(f"**Dual-Strand Base Pairing in {selected_feat['name']} (First 75 bp):**")
    st.markdown(render_dual_strand_dna(feat_seq, max_display=75, start_pos=feat_start), unsafe_allow_html=True)

    # Quick dispatch buttons
    st.markdown("##### 🚀 Dispatch to Deep Learning Modules")
    d1, d2 = st.columns(2)
    if d1.button("⚡ Send Entire 1,605 bp Gene to Module 1 for Landscape Scanning"):
        st.session_state["m1_full_seq"] = HBB_FULL_GENE_SEQUENCE
        st.session_state["m1_tab_choice"] = 1
        st.success("Loaded 1,605 bp HBB sequence into Module 1! Navigate to '1 Sequence Classifier' to view the regulatory probability landscape.")

    if d2.button("⚡ Send Exon 1 with Sickle Cell Variant to Module 2"):
        st.session_state["m2_input_seq"] = feat_seq if selected_feat["name"] == "Exon 1" else HBB_GENE_FEATURES[1]["desc"]
        st.session_state["m2_pos"] = 20
        st.session_state["m2_alt"] = "T"
        st.success("Loaded Exon 1 and Sickle Cell position into Module 2! Navigate to '2 Mutation Predictor'.")


# ==========================================
# TAB 3: Clinical Disease Knowledge Base
# ==========================================
with tab_diseases:
    st.markdown("#### Clinical Genetics & Pathophysiology Dossiers")
    st.markdown("In-depth clinical background for diseases modeled by GenomeLens:")

    disease_choice = st.radio(
        "Select Clinical Disease to Review:",
        options=[
            ("sickle_cell", "🩸 Sickle Cell Disease & Beta-Thalassemia (HBB)"),
            ("brca1", "🎗️ Hereditary Breast & Ovarian Cancer Syndrome (BRCA1)"),
            ("cftr", "🫁 Cystic Fibrosis (CFTR)"),
            ("mrsa_esbl", "🛡️ Hospital-Acquired MRSA & ESBL Pathogens (mecA / blaTEM-1)"),
        ],
        format_func=lambda x: x[1],
        horizontal=True,
    )

    render_clinical_disease_dossier(disease_choice[0])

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
                Includes <b>Input × Gradient Saliency Heatmaps</b> and <b>Genome-Wide Sliding Window Landscape Scanning</b> across full genes.
            </p>
            <span class="badge badge-promoter">1D-CNN</span>
            <span class="badge badge-enhancer">Saliency Attribution</span>
            <span class="badge badge-splice">Full-Gene Scanner</span>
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
                Produces continuous pathogenicity scores, clinical verdicts, side-by-side nucleotide diffs, and <b>OMIM Clinical Dossiers</b>.
            </p>
            <span class="badge badge-pathogenic">Siamese Net</span>
            <span class="badge badge-vus">ClinVar Benchmark</span>
            <span class="badge badge-enhancer">OMIM Integration</span>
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
                Reports identified gene symbols, targeted WHO antibiotic drug families, match identity %, locus coordinates, and <b>Clinical Pharmacology</b>.
            </p>
            <span class="badge badge-enhancer">Smith-Waterman</span>
            <span class="badge badge-benign">NCBI Database</span>
            <span class="badge badge-pathogenic">WHO Priority 1</span>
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
