"""
GenomeLens - Module 1: Sequence Classifier
Multi-class regulatory sequence classification with Input*Grad Saliency Maps.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.components import (
    get_preset_examples,
    load_custom_css,
    render_colored_sequence,
    render_explanation_box,
    render_header,
)
from src.models.classifier import SequenceClassifierPredictor
from src.utils import calculate_gc_content, parse_fasta, validate_dna_sequence

st.set_page_config(page_title="Module 1: Sequence Classifier | GenomeLens", page_icon="1️⃣", layout="wide")
load_custom_css()

render_header(
    title="Module 1: Regulatory Sequence Classifier",
    subtitle="Classifies non-coding DNA into Promoter, Enhancer, Splice Site, or Genomic Background with saliency attribution.",
    badge_text="Module 1 • 1D-CNN + Saliency",
)


@st.cache_resource
def get_predictor():
    return SequenceClassifierPredictor()


predictor = get_predictor()

# Preset Example Selector
st.markdown("#### 🚀 Quick-Load Biological Presets")
presets = get_preset_examples()
col1, col2, col3 = st.columns(3)

if col1.button("📌 Load: Human HBB Promoter"):
    st.session_state["m1_input"] = presets["Human HBB Promoter (Beta-Globin)"]["sequence"]
if col2.button("📌 Load: Human Enhancer"):
    st.session_state["m1_input"] = presets["Human Enhancer (AP-1 / SP1 Clustered)"]["sequence"]
if col3.button("📌 Load: CFTR Splice Site"):
    st.session_state["m1_input"] = presets["CFTR Intron-Exon Splice Site (Acceptor Junction)"]["sequence"]

default_val = st.session_state.get("m1_input", presets["Human HBB Promoter (Beta-Globin)"]["sequence"])

# Input Zone
st.markdown("---")
input_seq = st.text_area("Input DNA Sequence (A, C, G, T, N) or paste FASTA:", value=default_val, height=140)

# Optional file uploader
uploaded_file = st.file_uploader("Or upload a FASTA file (.fasta, .fa, .txt):", type=["fasta", "fa", "txt"])
if uploaded_file is not None:
    content = uploaded_file.read().decode("utf-8")
    parsed = parse_fasta(content)
    if parsed:
        input_seq = parsed[0][1]
        st.info(f"Loaded record: {parsed[0][0]} ({len(input_seq)} bp)")

if input_seq:
    clean_seq = "".join(input_seq.split()).upper()
    # Strip FASTA header if user pasted with >
    if clean_seq.startswith(">"):
        clean_seq = "".join(clean_seq.split("\n")[1:])

    is_valid, err_msg, bad_indices = validate_dna_sequence(clean_seq)

    if not is_valid:
        st.error(f"❌ Input Error: {err_msg}")
    else:
        st.success(f"✅ Valid Sequence: {len(clean_seq)} bp | GC Content: {calculate_gc_content(clean_seq)}%")

        if st.button("⚡ Run Sequence Classification & Saliency", type="primary"):
            with st.spinner("Executing 1D-CNN feature extraction and computing saliency attributions..."):
                res = predictor.predict(clean_seq)
                saliency_scores, top_motifs = predictor.compute_saliency(clean_seq, target_class=res["predicted_class"])

            st.markdown("### 📊 Classification Results")
            m_col1, m_col2, m_col3 = st.columns([1.5, 1.5, 2])

            pred_class = res["predicted_class"].upper()
            confidence_pct = round(res["confidence"] * 100.0, 1)

            badge_class = f"badge-{res['predicted_class']}"
            m_col1.markdown(f"**Predicted Functional Class:**")
            m_col1.markdown(f'<span class="badge {badge_class}" style="font-size: 1.1rem;">{pred_class}</span>', unsafe_allow_html=True)
            m_col2.metric("Prediction Confidence", f"{confidence_pct}%")
            m_col3.metric("Sequence Length", f"{len(clean_seq)} bp")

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
            fig_probs.update_layout(yaxis_range=[0, 1.1], template="plotly_dark", height=320)
            st.plotly_chart(fig_probs, use_container_width=True)

            # Saliency Attribution Track
            st.markdown("### 🔍 Model Interpretability: Saliency Map")
            st.markdown(
                "Input × Gradient attribution values along the sequence. "
                "Higher peaks indicate nucleotide positions that strongly influenced the model's prediction."
            )

            positions = list(range(1, len(clean_seq) + 1))
            fig_saliency = go.Figure()
            fig_saliency.add_trace(
                go.Scatter(
                    x=positions,
                    y=saliency_scores,
                    mode="lines",
                    fill="tozeroy",
                    line=dict(color="#38bdf8", width=1.5),
                    fillcolor="rgba(56, 189, 248, 0.2)",
                    name="Importance",
                )
            )
            fig_saliency.update_layout(
                title=f"Regulatory Motif Attribution Track (Target: {pred_class})",
                xaxis_title="Nucleotide Position (bp)",
                yaxis_title="Normalized Attribution (0 to 1)",
                template="plotly_dark",
                height=300,
            )
            st.plotly_chart(fig_saliency, use_container_width=True)

            # Extracted Top Motifs Table
            if top_motifs:
                st.markdown("#### 🧬 Discovered High-Importance Motifs")
                motifs_df = pd.DataFrame(top_motifs)
                motifs_df.columns = ["Start (bp)", "End (bp)", "Motif 6-mer", "Mean Importance Score"]
                st.dataframe(motifs_df, use_container_width=True)

            # Plain-Language Explanation (PRD Requirement 6)
            explanation_map = {
                "promoter": (
                    "The neural network identified high-density core promoter motifs (such as a TATA-box or Initiator sequence) "
                    "flanked by GC-rich regulatory syntax, strongly indicating an active transcriptional initiation site."
                ),
                "enhancer": (
                    "The sequence exhibits clustered distal transcription factor binding sites (characteristic of AP-1 and SP1 complexes), "
                    "suggesting it acts as a long-range enhancer modulating chromatin looping."
                ),
                "splice_site": (
                    "The model detected conserved dinucleotide signals matching intron-exon splice junctions (donor or acceptor consensus), "
                    "indicating RNA splicing machinery affinity."
                ),
                "other": (
                    "The sequence lacks dense regulatory or splicing motifs, closely matching typical genomic background or intergenic non-coding DNA."
                ),
            }
            render_explanation_box(
                title="Biological Interpretation",
                content=explanation_map.get(res["predicted_class"], "Sequence analyzed."),
            )

            # Cross-Link and Downloads
            st.markdown("---")
            d_col1, d_col2 = st.columns([1, 1])

            # Export to CSV
            csv_data = pd.DataFrame([{
                "sequence": clean_seq,
                "predicted_class": res["predicted_class"],
                "confidence": res["confidence"],
                **res["probabilities"],
            }]).to_csv(index=False).encode("utf-8")

            d_col1.download_button(
                label="📥 Download Classification Report (CSV)",
                data=csv_data,
                file_name="genomelens_classification_report.csv",
                mime="text/csv",
            )

            # Send to Mutation Predictor
            if d_col2.button("➡️ Send Sequence to Mutation Effect Predictor"):
                st.session_state["m2_input_seq"] = clean_seq
                st.success("Sequence sent to Module 2! Navigate to '2 Mutation Predictor' in the sidebar.")
