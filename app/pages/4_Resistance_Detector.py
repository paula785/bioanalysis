"""
GenomeLens - Module 4: Antimicrobial Resistance (AMR) Detector
Scans bacterial DNA sequences for antibiotic resistance genes with Clinical Pharmacology & Therapeutic Guidance.
"""

import pandas as pd
import plotly.express as px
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
from src.models.amr_matcher import AntibioticResistanceDetector
from src.utils import calculate_gc_content, parse_fasta, sanitize_dna_sequence

st.set_page_config(page_title="Module 4: Resistance Detector | GenomeLens", page_icon="4️⃣", layout="wide")
load_custom_css()

render_header(
    title="Module 4: Antimicrobial Resistance (AMR) Detector",
    subtitle="Identifies acquired resistance genes, antibiotic drug families, and locus coordinates in bacterial contigs using NCBI AMRFinder reference models.",
    badge_text="Module 4 • AMR Surveillance + Clinical Pharmacology",
)


@st.cache_resource
def get_amr_detector():
    return AntibioticResistanceDetector()


detector = get_amr_detector()
presets = get_preset_examples()

# Preset Example Selector
st.markdown("#### 🚀 Quick-Load Bacterial Pathogen Presets")
col1, col2, col3 = st.columns(3)

if col1.button("📌 Load: blaTEM-1 (Ampicillin Resistance)", key="btn_m4_tem"):
    st.session_state["m4_input"] = presets["Bacterial AMR: blaTEM-1 (Ampicillin Resistance)"]["sequence"]
if col2.button("📌 Load: mecA (MRSA Methicillin Resistance)", key="btn_m4_mec"):
    mec_entry = next((r for r in detector.references if r["id"] == "mecA"), None)
    if mec_entry:
        st.session_state["m4_input"] = mec_entry["sequence"]
if col3.button("📌 Load: Housekeeping DNA (Negative Control)", key="btn_m4_ctrl"):
    st.session_state["m4_input"] = "ATGCGTACCGATCGATCGTACGATCGATCGATCGTACGATCGATC" * 6

default_seq = st.session_state.get(
    "m4_input",
    presets["Bacterial AMR: blaTEM-1 (Ampicillin Resistance)"]["sequence"],
)

st.markdown("---")
input_dna = st.text_area("Input Bacterial DNA Contig (or paste multi-line FASTA):", value=default_seq, height=130, key="txt_amr_seq")

# Optional file uploader
uploaded_file = st.file_uploader("Or upload a Bacterial FASTA (.fasta, .fna, .txt):", type=["fasta", "fna", "txt"])
if uploaded_file is not None:
    content = uploaded_file.read().decode("utf-8")
    parsed = parse_fasta(content)
    if parsed:
        input_dna = parsed[0][1]
        st.info(f"Loaded bacterial record: {parsed[0][0]} ({len(input_dna)} bp)")

# Scanner Controls
st.markdown("### ⚙️ Surveillance Thresholds")
c_col1, c_col2 = st.columns(2)
min_identity = c_col1.slider("Minimum Alignment Identity Threshold (%):", min_value=50.0, max_value=100.0, value=70.0, step=5.0)
check_rev = c_col2.checkbox("Scan Both Strands (Forward & Reverse Complement)", value=True)

if st.button("🛡️ Scan for Antimicrobial Resistance Elements", type="primary", key="btn_run_amr"):
    clean_dna = sanitize_dna_sequence(input_dna)
    seq_len = len(clean_dna)

    if seq_len < 20:
        st.error("Sequence is too short for AMR gene matching (minimum 20 bp required).")
    else:
        with st.spinner("Indexing k-mers and performing local sequence alignment against reference database..."):
            hits = detector.scan_sequence(clean_dna, k=15, min_identity=min_identity, check_reverse_strand=check_rev)

        st.markdown("### 📋 Surveillance Results")

        if not hits:
            st.markdown(
                """
                <div class="glass-card" style="border-left: 4px solid #10b981;">
                    <h4 style="color: #34d399; margin: 0;">✅ No Antimicrobial Resistance Genes Detected</h4>
                    <p style="color: #94a3b8; margin: 0.5rem 0 0 0;">
                        No significant matches against the AMRFinder reference database were found above the identity threshold.
                        The sequence appears free of known acquired beta-lactam, tetracycline, glycopeptide, or aminoglycoside resistance markers.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            kpi1, kpi2, kpi3 = st.columns(3)
            kpi1.metric("Resistance Genes Found", len(hits))
            classes_found = list(set(h["drug_class"].split("(")[0].strip() for h in hits))
            kpi2.metric("Targeted Drug Classes", len(classes_found), delta=", ".join(classes_found[:2]))
            kpi3.metric("Top Alignment Identity", f"{hits[0]['identity_pct']:.1f}%")

            # Table of Hits
            df_hits = pd.DataFrame(hits)
            st.dataframe(
                df_hits[["gene_symbol", "drug_class", "mechanism", "identity_pct", "strand", "match_start", "match_end"]],
                use_container_width=True,
            )

            # Linear Locus Map
            st.markdown("#### 🗺️ Genomic Locus Map")
            locus_df = pd.DataFrame([{
                "Gene": h["gene_symbol"],
                "Start": h["match_start"],
                "End": h["match_end"],
                "Length": h["match_end"] - h["match_start"],
                "Drug Class": h["drug_class"],
            } for h in hits])

            fig_locus = px.timeline(
                locus_df,
                x_start="Start",
                x_end="End",
                y="Gene",
                color="Drug Class",
                title=f"Resistance Gene Positions Along Contig ({seq_len} bp total)",
                template="plotly_dark",
            )
            fig_locus.update_yaxes(autorange="reversed")
            st.plotly_chart(fig_locus, use_container_width=True)

            # Dual-Strand view of matched resistance element
            top_hit = hits[0]
            matched_slice = clean_dna[top_hit["match_start"] - 1 : top_hit["match_end"]]
            with st.expander(f"🧬 View Dual-Strand DNA Base Pairing for {top_hit['gene_symbol']} (First 70 bp)", expanded=False):
                st.markdown(render_dual_strand_dna(matched_slice, max_display=70, start_pos=top_hit["match_start"]), unsafe_allow_html=True)

            # Plain Language Summary
            render_explanation_box(
                title="Clinical Resistance Interpretation",
                content=(
                    f"Identified <b>{len(hits)} resistance element(s)</b>. "
                    f"The top hit <b>{hits[0]['gene_symbol']}</b> matches at <b>{hits[0]['identity_pct']}% identity</b>, "
                    f"conferring resistance against <b>{hits[0]['drug_class']}</b> via <i>{hits[0]['mechanism']}</i>. "
                    "Bacteria carrying this marker are predicted to be insusceptible to standard first-line therapies within this drug class."
                ),
            )

            # Clinical Pharmacology & Therapeutic Guidance
            st.markdown("### 💊 Clinical Antibiotic Pharmacology & Therapeutic Guidance")
            st.markdown(
                """
                | Antibiotic Family | Susceptibility Impact | Clinical Action & Mechanism |
                | :--- | :--- | :--- |
                | **Standard Penicillins (Ampicillin, Amoxicillin)** | 🔴 **Resistant** | Ineffective. Beta-lactam ring hydrolyzed or PBP target altered. |
                | **Cephalosporins (Cefazolin, Ceftriaxone)** | 🔴 **Resistant (MRSA / ESBL)** | Inactive against MRSA (PBP2a refractory). Variable against classic blaTEM. |
                | **Beta-Lactam / Inhibitor (Pip-Tazo, Augmentin)** | 🟡 **Conditional** | Effective against TEM-1 if inhibitor susceptible; Ineffective against mecA. |
                | **Glycopeptides (Vancomycin)** | 🟢 **Susceptible (MRSA First-Line)** | Inhibits D-Ala-D-Ala cell wall transglycosylation. Requires AUC-guided TDM. |
                | **Lipopeptides (Daptomycin)** | 🟢 **Susceptible Alternative** | Depolarizes bacterial membrane; highly effective for bacteremia/endocarditis. |
                """
            )

            # Clinical Disease Dossier for Bacterial Resistance
            render_clinical_disease_dossier("mrsa_esbl")

            # Export CSV
            st.markdown("---")
            st.download_button(
                label="📥 Download AMR Surveillance Report (CSV)",
                data=df_hits.to_csv(index=False).encode("utf-8"),
                file_name="genomelens_amr_surveillance_report.csv",
                mime="text/csv",
            )
