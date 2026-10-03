"""
GenomeLens - Module 2: Mutation Effect Predictor
Evaluates Single Nucleotide Variants (SNVs) against wildtype context using Siamese Neural Representation and Clinical Disease Intelligence.
"""

import pandas as pd
import streamlit as st

from app.components import (
    DISEASE_KNOWLEDGE_BASE,
    get_preset_examples,
    load_custom_css,
    render_clinical_disease_dossier,
    render_dual_strand_dna,
    render_explanation_box,
    render_header,
)
from src.models.mutation_predictor import MutationEffectPredictor
from src.utils import calculate_gc_content, sanitize_dna_sequence, validate_dna_sequence

st.set_page_config(page_title="Module 2: Mutation Effect Predictor | GenomeLens", page_icon="2️⃣", layout="wide")
load_custom_css()

render_header(
    title="Module 2: Mutation Effect Predictor",
    subtitle="Predicts whether a single nucleotide variant (SNV) is pathogenic or benign using dual-tower Siamese representation and OMIM clinical dossiers.",
    badge_text="Module 2 • Siamese Representation + Clinical Dossier",
)


@st.cache_resource
def get_mutation_predictor():
    return MutationEffectPredictor()


predictor = get_mutation_predictor()
presets = get_preset_examples()

# Preset Example Selector
st.markdown("#### 🚀 Quick-Load Clinical Disease Presets")
col1, col2, col3 = st.columns(3)

if col1.button("📌 Load: BRCA1 (c.181T>G, HBOC)", key="btn_m2_brca1"):
    ex = presets["BRCA1 Pathogenic Missense SNV (c.181T>G, p.Cys61Gly)"]
    st.session_state["m2_input_seq"] = ex["sequence"]
    st.session_state["m2_pos"] = ex["position"]
    st.session_state["m2_alt"] = ex["alt_base"]
    st.session_state["m2_disease"] = "brca1"

if col2.button("📌 Load: HBB Sickle Cell (c.20A>T)", key="btn_m2_sickle"):
    ex = presets["HBB Sickle Cell Variant (c.20A>T, p.Glu6Val)"]
    st.session_state["m2_input_seq"] = ex["sequence"]
    st.session_state["m2_pos"] = ex["position"]
    st.session_state["m2_alt"] = ex["alt_base"]
    st.session_state["m2_disease"] = "sickle_cell"

if col3.button("📌 Load: Benign Regulatory Variant", key="btn_m2_benign"):
    ex = presets["Human HBB Promoter (Beta-Globin)"]
    st.session_state["m2_input_seq"] = ex["sequence"]
    st.session_state["m2_pos"] = 15
    st.session_state["m2_alt"] = "C"
    st.session_state["m2_disease"] = None

# Retrieve sequence from session state
default_seq = st.session_state.get(
    "m2_input_seq",
    presets["BRCA1 Pathogenic Missense SNV (c.181T>G, p.Cys61Gly)"]["sequence"],
)

st.markdown("---")
ref_seq = st.text_area("Wild-Type Reference Sequence:", value=default_seq, height=120, key="txt_wt_seq")
clean_ref = sanitize_dna_sequence(ref_seq)

if clean_ref:
    seq_len = len(clean_ref)
    st.info(f"Reference sequence length: **{seq_len} bp** | GC Content: **{calculate_gc_content(clean_ref)}%**")

    # Mutation Controls
    st.markdown("### 🎯 Specify Mutation (1-Based Coordinates)")
    ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([2, 1.5, 2])

    default_pos = min(seq_len, max(1, st.session_state.get("m2_pos", 181 if seq_len >= 181 else 20)))
    selected_pos = ctrl_col1.number_input(
        "Variant Position (1-based index):",
        min_value=1,
        max_value=seq_len,
        value=default_pos,
        step=1,
    )

    ref_base_at_pos = clean_ref[selected_pos - 1]
    ctrl_col2.markdown("**Wild-Type Base:**")
    ctrl_col2.markdown(f"<span class='badge badge-enhancer' style='font-size: 1.2rem;'>{ref_base_at_pos}</span>", unsafe_allow_html=True)

    alt_options = [b for b in ["A", "C", "G", "T"] if b != ref_base_at_pos]
    default_alt_idx = 0
    if "m2_alt" in st.session_state and st.session_state["m2_alt"] in alt_options:
        default_alt_idx = alt_options.index(st.session_state["m2_alt"])

    alt_base = ctrl_col3.selectbox("Alternate (Mutated) Base:", alt_options, index=default_alt_idx)

    # Local Helix Visualization around mutation locus
    with st.expander("🧬 View Local Dual-Strand DNA Helix around Variant Site (±25 bp)", expanded=False):
        start_slice = max(0, selected_pos - 26)
        end_slice = min(seq_len, selected_pos + 25)
        local_seq = clean_ref[start_slice:end_slice]
        st.markdown(render_dual_strand_dna(local_seq, max_display=60, start_pos=start_slice + 1), unsafe_allow_html=True)

    if st.button("⚡ Predict Mutation Effect & Pathogenicity", type="primary", key="btn_run_mut"):
        with st.spinner("Executing Siamese dual-tower representation and delta featurization..."):
            res = predictor.predict_mutation(clean_ref, position_1based=selected_pos, alternate_base=alt_base)

        st.markdown("### 📊 Variant Assessment Results")

        score = res["pathogenicity_score"]
        verdict = res["verdict"]

        if res["is_harmful"]:
            badge_type = "badge-pathogenic"
        elif "Benign" in verdict:
            badge_type = "badge-benign"
        else:
            badge_type = "badge-vus"

        v_col1, v_col2, v_col3 = st.columns([1.5, 1.5, 2])
        v_col1.markdown("**Clinical Impact Verdict:**")
        v_col1.markdown(f'<span class="badge {badge_type}" style="font-size: 1.1rem;">{verdict}</span>', unsafe_allow_html=True)
        v_col2.metric("Pathogenicity Score", f"{score:.3f}", delta=f"{res['delta_gc']:+.1f}% GC")
        v_col3.metric("K-mer Perturbation", f"{res['kmer_perturbation']:.4f}")

        # Pathogenicity Progress Bar
        st.progress(score, text=f"Pathogenicity Risk: {score * 100:.1f}%")

        # Side-by-side Visual Diff
        st.markdown("#### 🔬 Flanking Context Diff (±10 bp window)")
        diff_col1, diff_col2 = st.columns(2)

        wt_win = res["flanking_window_wt"]
        mut_win = res["flanking_window_mut"]

        diff_col1.markdown(
            f"""
            <div class="glass-card">
                <b>Wild-Type (Reference):</b><br/>
                <code style="font-size: 1.1rem; color: #38bdf8;">{wt_win}</code>
            </div>
            """,
            unsafe_allow_html=True,
        )

        diff_col2.markdown(
            f"""
            <div class="glass-card">
                <b>Mutated (Variant):</b><br/>
                <code style="font-size: 1.1rem; color: #f43f5e;">{mut_win}</code>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Plain Language Biochemical Interpretation
        render_explanation_box(
            title="Biochemical Interpretation",
            content=(
                f"The substitution of <b>{res['reference_base']}</b> with <b>{res['alternate_base']}</b> at position "
                f"<b>{selected_pos}</b> alters the local nucleotide spectrum by a distance of {res['kmer_perturbation']:.4f}. "
                f"{'This perturbation is predicted to severely disrupt core regulatory binding or structural coding integrity.' if res['is_harmful'] else 'The mutation appears chemically conservative with low deleterious risk.'}"
            ),
        )

        # Automatic Clinical Disease Dossier Association
        st.markdown("### 🩺 Clinical Disease Association & OMIM Dossier")
        disease_key = st.session_state.get("m2_disease")

        # Auto-detect if not set
        if not disease_key:
            if "ATGGTGCACCTGACTCCTGAGGAGAAG" in clean_ref or selected_pos == 20:
                disease_key = "sickle_cell"
            elif "ATGGATTTATCTGCTCTTCGCGTT" in clean_ref or selected_pos == 181:
                disease_key = "brca1"

        if disease_key and disease_key in DISEASE_KNOWLEDGE_BASE:
            render_clinical_disease_dossier(disease_key)
        else:
            with st.expander("Explore Associated Clinical Disease Dossiers (Sickle Cell, BRCA1, CFTR)", expanded=True):
                choice = st.selectbox(
                    "Select Disease Profile:",
                    ["sickle_cell", "brca1", "cftr"],
                    format_func=lambda x: DISEASE_KNOWLEDGE_BASE[x]["title"],
                )
                render_clinical_disease_dossier(choice)

        # Download Report
        st.markdown("---")
        report_df = pd.DataFrame([res])
        st.download_button(
            label="📥 Download Variant Assessment (CSV)",
            data=report_df.to_csv(index=False).encode("utf-8"),
            file_name=f"mutation_assessment_pos{selected_pos}_{res['reference_base']}to{res['alternate_base']}.csv",
            mime="text/csv",
        )
