"""
GenomeLens - Module 1: Sequence Classifier
Multi-class regulatory sequence classification with Input*Grad Saliency Maps & Full-Gene Landscape Scanning.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.components import (
    HBB_FULL_GENE_SEQUENCE,
    HBB_GENE_FEATURES,
    get_preset_examples,
    load_custom_css,
    render_colored_sequence,
    render_dual_strand_dna,
    render_explanation_box,
    render_gene_architecture_track,
    render_header,
)
from src.models.classifier import SequenceClassifierPredictor
from src.utils import calculate_gc_content, parse_fasta, validate_dna_sequence

st.set_page_config(page_title="Module 1: Sequence Classifier | GenomeLens", page_icon="1️⃣", layout="wide")
load_custom_css()

render_header(
    title="Module 1: Regulatory Sequence Classifier",
    subtitle="Classifies non-coding DNA into Promoter, Enhancer, Splice Site, or Genomic Background with saliency attribution and full-gene landscape scanning.",
    badge_text="Module 1 • 1D-CNN + Saliency + Landscape",
)


@st.cache_resource
def get_predictor():
    return SequenceClassifierPredictor()


predictor = get_predictor()
presets = get_preset_examples()

# Analysis Mode Selector (Tabs)
tab_single, tab_full_gene = st.tabs([
    "🎯 Single Window Analysis (300 bp + Saliency)",
    "🧬 Full-Gene Sliding Window Scanner (1,000–2,000+ bp Landscape)",
])

# ==========================================
# TAB 1: Single Window Analysis + Saliency
# ==========================================
with tab_single:
    st.markdown("#### 🚀 Quick-Load Single-Window Biological Presets")
    c1, c2, c3 = st.columns(3)
    if c1.button("📌 Load: Human HBB Promoter (300 bp)", key="btn_m1_hbb"):
        st.session_state["m1_single_input"] = presets["Human HBB Promoter (Beta-Globin)"]["sequence"]
    if c2.button("📌 Load: Human Enhancer (AP-1 / SP1)", key="btn_m1_enh"):
        st.session_state["m1_single_input"] = presets["Human Enhancer (AP-1 / SP1 Clustered)"]["sequence"]
    if c3.button("📌 Load: CFTR Splice Site Junction", key="btn_m1_splice"):
        st.session_state["m1_single_input"] = presets["CFTR Intron-Exon Splice Site (Acceptor Junction)"]["sequence"]

    default_single = st.session_state.get(
        "m1_single_input",
        presets["Human HBB Promoter (Beta-Globin)"]["sequence"],
    )

    st.markdown("---")
    input_single = st.text_area(
        "Input DNA Sequence (A, C, G, T, N) or paste FASTA record:",
        value=default_single,
        height=130,
        key="txt_single_seq",
    )

    if input_single:
        clean_s = "".join(input_single.split()).upper()
        if clean_s.startswith(">"):
            clean_s = "".join(clean_s.split("\n")[1:])

        is_valid, err_msg, bad_indices = validate_dna_sequence(clean_s)

        if not is_valid:
            st.error(f"❌ Input Error: {err_msg}")
        else:
            st.success(f"✅ Sequence Verified: {len(clean_s)} bp | GC Content: {calculate_gc_content(clean_s)}%")

            # Dual strand display
            with st.expander("🧬 View Complementary Dual-Strand DNA Helix (Watson-Crick Pairing)", expanded=False):
                st.markdown(render_dual_strand_dna(clean_s, max_display=70), unsafe_allow_html=True)

            if st.button("⚡ Run Sequence Classification & Saliency", type="primary", key="btn_run_single"):
                with st.spinner("Executing 1D-CNN feature extraction and computing saliency attributions..."):
                    res = predictor.predict(clean_s)
                    saliency_scores, top_motifs = predictor.compute_saliency(clean_s, target_class=res["predicted_class"])

                st.markdown("### 📊 Classification Results")
                m_col1, m_col2, m_col3 = st.columns([1.5, 1.5, 2])

                pred_class = res["predicted_class"].upper()
                confidence_pct = round(res["confidence"] * 100.0, 1)

                badge_class = f"badge-{res['predicted_class']}"
                m_col1.markdown("**Predicted Functional Class:**")
                m_col1.markdown(f'<span class="badge {badge_class}" style="font-size: 1.1rem;">{pred_class}</span>', unsafe_allow_html=True)
                m_col2.metric("Prediction Confidence", f"{confidence_pct}%")
                m_col3.metric("Sequence Length", f"{len(clean_s)} bp")

                # Probability Distribution Chart
                probs_df = pd.DataFrame({
                    "Class": [c.capitalize() for c in res["probabilities"].keys()],
                    "Probability": list(res["probabilities"].values()),
                })
                fig_probs = px.bar(
                    probs_df,
                    x="Class",
                    y="Probability",
                    text="Probability",
                    color="Class",
                    title="Class Probability Distribution",
                    color_discrete_map={
                        "Promoter": "#10b981",
                        "Enhancer": "#38bdf8",
                        "Splice_site": "#a855f7",
                        "Other": "#94a3b8",
                    },
                )
                fig_probs.update_traces(texttemplate="%{text:.2%}", textposition="outside")
                fig_probs.update_layout(yaxis_range=[0, 1.1], template="plotly_dark", height=300)
                st.plotly_chart(fig_probs, use_container_width=True)

                # Saliency Attribution Track
                st.markdown("### 🔍 Model Interpretability: Saliency Map")
                st.markdown(
                    "Input × Gradient attribution values along the sequence. "
                    "Peaks indicate specific nucleotide positions that dictated the model's regulatory classification."
                )

                positions = list(range(1, len(clean_s) + 1))
                fig_saliency = go.Figure()
                fig_saliency.add_trace(
                    go.Scatter(
                        x=positions,
                        y=saliency_scores,
                        mode="lines",
                        fill="tozeroy",
                        line=dict(color="#38bdf8", width=1.5),
                        fillcolor="rgba(56, 189, 248, 0.2)",
                        name="Attribution Score",
                    )
                )
                fig_saliency.update_layout(
                    title=f"Regulatory Motif Attribution Track (Target: {pred_class})",
                    xaxis_title="Nucleotide Position (bp)",
                    yaxis_title="Normalized Attribution (0 to 1)",
                    template="plotly_dark",
                    height=280,
                )
                st.plotly_chart(fig_saliency, use_container_width=True)

                # Discovered Top Motifs
                if top_motifs:
                    st.markdown("#### 🧬 Discovered High-Attribution Motifs")
                    motifs_df = pd.DataFrame(top_motifs)
                    motifs_df.columns = ["Start (bp)", "End (bp)", "Motif 6-mer", "Mean Importance Score"]
                    st.dataframe(motifs_df, use_container_width=True)

                # Plain-Language Interpretation
                explanation_map = {
                    "promoter": (
                        "The neural network detected core promoter signals (matching canonical TATA-box or Initiator motifs) "
                        "flanked by GC-rich regulatory grammar, characteristic of active transcription start sites."
                    ),
                    "enhancer": (
                        "The sequence exhibits clustered transcription factor binding sites (characteristic of AP-1/SP1 complexes), "
                        "indicating distal regulatory enhancer activity that modulates chromatin looping."
                    ),
                    "splice_site": (
                        "The model identified conserved dinucleotide signals matching intron-exon splice junctions (donor or acceptor consensus), "
                        "suggesting strong affinity for spliceosome assembly."
                    ),
                    "other": (
                        "The sequence lacks dense regulatory or splicing motifs, closely matching typical genomic background or intergenic DNA."
                    ),
                }
                render_explanation_box(
                    title="Biological Interpretation",
                    content=explanation_map.get(res["predicted_class"], "Sequence analyzed."),
                )

                # Export CSV
                st.markdown("---")
                csv_data = pd.DataFrame([{
                    "sequence": clean_s,
                    "predicted_class": res["predicted_class"],
                    "confidence": res["confidence"],
                    **res["probabilities"],
                }]).to_csv(index=False).encode("utf-8")

                st.download_button(
                    label="📥 Download Single-Window Classification Report (CSV)",
                    data=csv_data,
                    file_name="genomelens_classification_report.csv",
                    mime="text/csv",
                )


# ==========================================
# TAB 2: Full-Gene Sliding Window Scanner
# ==========================================
with tab_full_gene:
    st.markdown("#### 🧬 Genome-Wide Sliding Window Landscape Scanner")
    st.markdown(
        "Analyze full-length genes (1,000–3,000+ bp) to generate continuous functional probability landscapes. "
        "The model slides a 300 bp window with a defined stride across the entire sequence, revealing where promoters peak and where splicing transitions occur."
    )

    f_col1, f_col2 = st.columns([2, 1])
    if f_col1.button("📌 Load: Full Human HBB Gene (1,605 bp Complete Architecture)", key="btn_load_full_hbb"):
        st.session_state["m1_full_seq"] = HBB_FULL_GENE_SEQUENCE

    default_full = st.session_state.get("m1_full_seq", HBB_FULL_GENE_SEQUENCE)

    input_full = st.text_area(
        "Full Gene DNA Sequence (1,000–3,000 bp):",
        value=default_full,
        height=140,
        key="txt_full_seq",
    )

    # Scanner parameters
    p_col1, p_col2 = st.columns(2)
    window_size = p_col1.slider("Window Size (bp):", min_value=200, max_value=400, value=300, step=50)
    stride_size = p_col2.slider("Stride Step (bp):", min_value=25, max_value=100, value=50, step=25)

    if input_full:
        clean_full = "".join(input_full.split()).upper()
        if clean_full.startswith(">"):
            clean_full = "".join(clean_full.split("\n")[1:])

        is_valid_f, err_msg_f, _ = validate_dna_sequence(clean_full)

        if not is_valid_f:
            st.error(f"❌ Input Error: {err_msg_f}")
        elif len(clean_full) < window_size:
            st.warning(f"Sequence length ({len(clean_full)} bp) is shorter than the window size ({window_size} bp). Use Tab 1 for single-window analysis.")
        else:
            total_windows = (len(clean_full) - window_size) // stride_size + 1
            st.info(f"Target Sequence: **{len(clean_full):,} bp** • Total Windows to Scan: **{total_windows}** (Window: {window_size} bp, Stride: {stride_size} bp)")

            if st.button("🚀 Execute Genome Landscape Scan", type="primary", key="btn_run_scan"):
                progress_bar = st.progress(0, text="Scanning genomic landscape...")
                windows_data = []

                for idx, start_pos in enumerate(range(0, len(clean_full) - window_size + 1, stride_size)):
                    subseq = clean_full[start_pos : start_pos + window_size]
                    res = predictor.predict(subseq)
                    center_pos = start_pos + window_size // 2

                    windows_data.append({
                        "window_idx": idx + 1,
                        "start_bp": start_pos + 1,
                        "center_bp": center_pos,
                        "end_bp": start_pos + window_size,
                        "predicted_class": res["predicted_class"],
                        "confidence": res["confidence"],
                        "promoter_prob": res["probabilities"]["promoter"],
                        "enhancer_prob": res["probabilities"]["enhancer"],
                        "splice_prob": res["probabilities"]["splice_site"],
                        "other_prob": res["probabilities"]["other"],
                    })
                    progress_bar.progress((idx + 1) / total_windows, text=f"Scanned window {idx + 1} of {total_windows}...")

                progress_bar.empty()
                scan_df = pd.DataFrame(windows_data)

                st.markdown("### 📈 Functional Regulatory Probability Landscape")
                st.markdown(
                    "Continuous class probability landscape across the sequence. "
                    "Notice how the promoter probability peaks near the 5' region where the TATA-box resides, while splice site affinity shifts across boundaries."
                )

                fig_landscape = go.Figure()
                fig_landscape.add_trace(
                    go.Scatter(
                        x=scan_df["center_bp"],
                        y=scan_df["promoter_prob"],
                        mode="lines+markers",
                        name="Promoter Probability",
                        line=dict(color="#10b981", width=2.5),
                        marker=dict(size=4),
                    )
                )
                fig_landscape.add_trace(
                    go.Scatter(
                        x=scan_df["center_bp"],
                        y=scan_df["splice_prob"],
                        mode="lines+markers",
                        name="Splice Site Probability",
                        line=dict(color="#a855f7", width=2.5),
                        marker=dict(size=4),
                    )
                )
                fig_landscape.add_trace(
                    go.Scatter(
                        x=scan_df["center_bp"],
                        y=scan_df["enhancer_prob"],
                        mode="lines",
                        name="Enhancer Probability",
                        line=dict(color="#38bdf8", width=1.5, dash="dot"),
                    )
                )
                fig_landscape.add_trace(
                    go.Scatter(
                        x=scan_df["center_bp"],
                        y=scan_df["other_prob"],
                        mode="lines",
                        name="Genomic Background",
                        line=dict(color="#94a3b8", width=1.5, dash="dash"),
                    )
                )

                fig_landscape.update_layout(
                    title=f"Regulatory Landscape Across {len(clean_full):,} bp Sequence",
                    xaxis_title="Genomic Position (Center of 300 bp Window, bp)",
                    yaxis_title="Predicted Probability (0 to 1)",
                    yaxis_range=[0, 1.05],
                    template="plotly_dark",
                    height=380,
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                )
                st.plotly_chart(fig_landscape, use_container_width=True)

                # If this matches Human HBB, also render the gene architecture track right below it for perfect visual correlation!
                if len(clean_full) == len(HBB_FULL_GENE_SEQUENCE) or "HBB" in input_full:
                    st.markdown("#### 🗺️ Correlated Genomic Feature Architecture")
                    fig_arch = render_gene_architecture_track(
                        gene_symbol="Human HBB",
                        total_len=len(clean_full),
                        features=HBB_GENE_FEATURES,
                        highlight_pos=206,
                        highlight_label="Sickle Cell Variant (pos 206)",
                    )
                    st.plotly_chart(fig_arch, use_container_width=True)

                # High-Confidence Peaks Summary
                st.markdown("#### 🏆 Discovered Functional Peaks")
                peaks_df = scan_df.sort_values(by="confidence", ascending=False).head(5)
                st.dataframe(
                    peaks_df[["window_idx", "start_bp", "end_bp", "predicted_class", "confidence", "promoter_prob", "splice_prob"]],
                    use_container_width=True,
                )

                # Export Landscape Scan
                st.download_button(
                    label="📥 Download Full-Gene Landscape Data (CSV)",
                    data=scan_df.to_csv(index=False).encode("utf-8"),
                    file_name="genomelens_full_gene_landscape.csv",
                    mime="text/csv",
                )
