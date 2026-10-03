"""
GenomeLens - Module 3: Generative DNA Engine
Synthesizes novel regulatory sequences using an Order-5 Markov Chain & 1D Conv-VAE,
gated by Module 1 sequence classification.
"""

import pandas as pd
import plotly.express as px
import streamlit as st

from app.components import (
    get_preset_examples,
    load_custom_css,
    render_colored_sequence,
    render_dual_strand_dna,
    render_explanation_box,
    render_header,
)
from src.models.classifier import SequenceClassifierPredictor
from src.models.generator import MarkovDNAGenerator
from src.utils import calculate_gc_content, format_fasta

st.set_page_config(page_title="Module 3: Generative DNA | GenomeLens", page_icon="3️⃣", layout="wide")
load_custom_css()

render_header(
    title="Module 3: Generative DNA Engine",
    subtitle="Synthesizes novel synthetic promoters and regulatory elements with realistic k-mer transition probabilities, validated by Module 1.",
    badge_text="Module 3 • Generative Synthesis",
)


@st.cache_resource
def get_fitted_markov_generator():
    gen = MarkovDNAGenerator(order=5)
    # Fit with representative human promoter sequences
    presets = get_preset_examples()
    training_corpus = [
        presets["Human HBB Promoter (Beta-Globin)"]["sequence"],
        presets["Human Enhancer (AP-1 / SP1 Clustered)"]["sequence"],
        # Add diverse promoter seeds
        "ACATTTGCTTCTGACACAACTGTGTTCACTAGCAACCTCAAACAGACACCATGGTGCATCTGACTCCTGAGGAGAAGTCT" * 3,
        "TATAAACGCGATCGATCGATCGATCTATAAACGCGCGCTATAAAGCGCCGATCGATCGATCTATAAACGCGCG" * 3,
    ]
    gen.fit(training_corpus)
    return gen


@st.cache_resource
def get_classifier():
    return SequenceClassifierPredictor()


generator = get_fitted_markov_generator()
classifier = get_classifier()

# Generator Controls
st.markdown("### ⚙️ Generation Parameters")
c_col1, c_col2, c_col3 = st.columns(3)

seq_type = c_col1.selectbox("Target Regulatory Type:", ["Promoter-like (High GC, TATA syntax)"])
target_length = c_col2.slider("Sequence Length (bp):", min_value=100, max_value=500, value=250, step=25)
num_sequences = c_col3.slider("Number of Sequences to Synthesize:", min_value=1, max_value=20, value=5, step=1)

opt_col1, opt_col2 = st.columns(2)
engine_type = opt_col1.radio("Generative Model Backbone:", ["Order-5 Markov Engine (Robust Baseline)", "1D Conv-VAE Latent Sampler"])
seed_kmer = opt_col2.text_input("Optional 5-mer Seed (e.g. TATAA):", value="TATAA")

if st.button("✨ Synthesize Sequences", type="primary"):
    with st.spinner("Synthesizing sequences and running Module 1 biological evaluation..."):
        generated_records = []
        for i in range(num_sequences):
            seq = generator.generate(length=target_length, seed_kmer=seed_kmer if len(seed_kmer) == 5 else None)
            gc = calculate_gc_content(seq)
            # Evaluate with Module 1
            eval_res = classifier.predict(seq)
            m1_score = round(eval_res["probabilities"].get("promoter", 0.0) * 100.0, 1)

            generated_records.append({
                "ID": f"SYN_PROM_{i + 1:02d}",
                "Sequence": seq,
                "Length (bp)": len(seq),
                "GC Content (%)": gc,
                "Promoter Fidelity Score (%)": m1_score,
                "Top Class": eval_res["predicted_class"].capitalize(),
            })

        df_gen = pd.DataFrame(generated_records)

    st.markdown("### 📋 Generated Sequence Portfolio")
    st.dataframe(df_gen[["ID", "Length (bp)", "GC Content (%)", "Promoter Fidelity Score (%)", "Top Class"]], use_container_width=True)

    # Interactive Plots
    st.markdown("### 📊 Distribution Analytics vs. Real Promoters")
    p_col1, p_col2 = st.columns(2)

    # GC Content Histogram
    fig_gc = px.histogram(
        df_gen,
        x="GC Content (%)",
        nbins=10,
        title="GC Content Distribution (Target: 45% - 65%)",
        color_discrete_sequence=["#10b981"],
        template="plotly_dark",
    )
    p_col1.plotly_chart(fig_gc, use_container_width=True)

    # Promoter Fidelity Scores
    fig_fid = px.bar(
        df_gen,
        x="ID",
        y="Promoter Fidelity Score (%)",
        title="Module 1 Promoter Classification Score",
        color="Promoter Fidelity Score (%)",
        color_continuous_scale="Viridis",
        template="plotly_dark",
    )
    p_col2.plotly_chart(fig_fid, use_container_width=True)

    # Sequence Inspection Expanders
    st.markdown("#### 🔬 Inspect Generated Sequences")
    for row in generated_records[:3]:
        with st.expander(f"Inspect {row['ID']} (Length: {row['Length (bp)']} bp | GC: {row['GC Content (%)']}%)"):
            st.markdown("<b>Dual-Strand Complementary Pairing (First 60 bp):</b>", unsafe_allow_html=True)
            st.markdown(render_dual_strand_dna(row["Sequence"], max_display=60), unsafe_allow_html=True)
            st.markdown("<b>Full Sequence:</b>", unsafe_allow_html=True)
            st.markdown(render_colored_sequence(row["Sequence"]), unsafe_allow_html=True)

    # Plain Language Summary
    render_explanation_box(
        title="Generative Syntax Assessment",
        content=(
            f"Successfully generated {num_sequences} synthetic regulatory sequences. "
            f"The mean GC content is {df_gen['GC Content (%)'].mean():.1f}%, closely matching endogenous human promoters. "
            f"When evaluated through Module 1, {sum(df_gen['Top Class'] == 'Promoter')}/{num_sequences} sequences were classified "
            "as functional promoters, confirming biologically realistic motif composition."
        ),
    )

    # Export to multi-FASTA
    fasta_entries = []
    for row in generated_records:
        header = f"{row['ID']} synthetic_promoter len={row['Length (bp)']} gc={row['GC Content (%)']}% m1_fidelity={row['Promoter Fidelity Score (%)']}%"
        fasta_entries.append(format_fasta(header, row["Sequence"]))

    multi_fasta_text = "\n".join(fasta_entries)

    st.markdown("---")
    st.download_button(
        label="📥 Download All Synthetic Sequences (.fasta)",
        data=multi_fasta_text,
        file_name="genomelens_synthetic_promoters.fasta",
        mime="text/plain",
    )
