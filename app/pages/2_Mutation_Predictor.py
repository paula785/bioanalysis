"""
GenomeLens - Module 2: Mutation Effect Predictor
Evaluates Single Nucleotide Variants (SNVs) against wildtype context using Siamese Neural Representation.
"""

import pandas as pd
import streamlit as st

from app.components import (
    get_preset_examples,
    load_custom_css,
    render_explanation_box,
    render_header,
)
from src.models.mutation_predictor import MutationEffectPredictor
from src.utils import calculate_gc_content, sanitize_dna_sequence, validate_dna_sequence

st.set_page_config(page_title="Module 2: Mutation Effect Predictor | GenomeLens", page_icon="2️⃣", layout="wide")
load_custom_css()

render_header(
    title="Module 2: Mutation Effect Predictor",
    subtitle="Predicts whether a single nucleotide variant (SNV) is pathogenic or benign using dual-tower representation and k-mer shift analysis.",
    badge_text="Module 2 • Siamese Representation",
)


@st.cache_resource
def get_mutation_predictor():
    return MutationEffectPredictor()


predictor = get_mutation_predictor()

# Preset Example Selector
st.markdown("#### 🚀 Quick-Load Clinical Presets")
presets = get_preset_examples()
col1, col2 = st.columns(2)

if col1.button("📌 Load: BRCA1 Pathogenic SNV (c.181T>G)"):
    ex = presets["BRCA1 Pathogenic Missense SNV (c.181T>G, p.Cys61Gly)"]
    st.session_state["m2_input_seq"] = ex["sequence"]
    st.session_state["m2_pos"] = ex["position"]
    st.session_state["m2_alt"] = ex["alt_base"]

if col2.button("📌 Load: Benign Regulatory Variant"):
    # Neutral variant in non-critical position
    ex = presets["Human HBB Promoter (Beta-Globin)"]
    st.session_state["m2_input_seq"] = ex["sequence"]
    st.session_state["m2_pos"] = 15
    st.session_state["m2_alt"] = "C"

# Retrieve sequence from session state (or default to BRCA1 example)
default_seq = st.session_state.get(
    "m2_input_seq",
    presets["BRCA1 Pathogenic Missense SNV (c.181T>G, p.Cys61Gly)"]["sequence"],
)

st.markdown("---")
ref_seq = st.text_area("Wild-Type Reference Sequence:", value=default_seq, height=120)
clean_ref = sanitize_dna_sequence(ref_seq)

if clean_ref:
    seq_len = len(clean_ref)
    st.info(f"Reference sequence length: {seq_len} bp | GC Content: {calculate_gc_content(clean_ref)}%")

    # Mutation Controls
    st.markdown("### 🎯 Specify Mutation (1-Based Coordinates)")
    ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([2, 1.5, 2])

    default_pos = min(seq_len, max(1, st.session_state.get("m2_pos", 61)))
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

    if st.button("⚡ Predict Mutation Effect", type="primary"):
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

        # Pathogenicity Bar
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

        # Plain Language Explanation
        render_explanation_box(
            title="Biochemical Interpretation",
            content=(
                f"The substitution of <b>{res['reference_base']}</b> with <b>{res['alternate_base']}</b> at position "
                f"<b>{selected_pos}</b> alters the local nucleotide spectrum by a distance of {res['kmer_perturbation']:.4f}. "
                f"{'This perturbation is predicted to severely disrupt core regulatory binding or coding integrity.' if res['is_harmful'] else 'The mutation appears chemically conservative with low deleterious risk.'}"
            ),
        )

        # Download Report
        st.markdown("---")
        report_df = pd.DataFrame([res])
        st.download_button(
            label="📥 Download Variant Assessment (CSV)",
            data=report_df.to_csv(index=False).encode("utf-8"),
            file_name=f"mutation_assessment_pos{selected_pos}_{res['reference_base']}to{res['alternate_base']}.csv",
            mime="text/csv",
        )
