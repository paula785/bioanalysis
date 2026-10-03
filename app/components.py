"""
GenomeLens - Reusable UI Components & Visualizations
Module: app.components
"""

from pathlib import Path
from typing import Dict, List, Optional
import plotly.graph_objects as go
import streamlit as st

STATIC_DIR = Path(__file__).resolve().parent / "static"
CSS_FILE = STATIC_DIR / "style.css"
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
HBB_FILE = DATA_DIR / "hbb_full_gene.txt"

# Canonical 1,605 bp Human HBB Genomic Sequence (GenBank U01317.1 / NG_000007.3)
# Chromosome 11: 5,225,466 - 5,227,070
HBB_FULL_GENE_SEQUENCE = (
    "AAGGACAGGTACGGCTGTCATCACTTAGACCTCACCCTGTGGAGCCACACCCTAGGGTTGGCCAATCTACTCCCAGGAG"
    "CAGGGAGGGCAGGAGCCAGGGCTGGGCATAAAAGTCAGGGCAGAGCCATCTATTGCTTACATTTGCTTCTGACACAACT"
    "GTGTTCACTAGCAACCTCAAACAGACACCATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGG"
    "CAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCCCTGGGCAGGTTGGTATCAAGGTTACAAGACAGGTTTAAGGAGACC"
    "AATAGAAACTGGGCATGTGGAGACAGAGAAGACTCTTGGGTTTCTGATAGGCACTGACTCTCTCTGCCTATTGGTCTAT"
    "TTTCCCACCCTTAGGCTGCTGGTGGTCTACCCTTGGACCCAGAGGTTCTTTGAGTCCTTTGGGGATCTGTCCACTCCTG"
    "ATGCTGTTATGGGCAACCCTAAGGTGAAGGCTCATGGCAAGAAAGTGCTCGGTGCCTTTAGTGATGGCCTGGCTCACCT"
    "GGACAACCTCAAGGGCACCTTTGCCACACTGAGTGAGCTGCACTGTGACAAGCTGCACGTGGATCCTGAGAACTTCAGG"
    "GTGAGTCTATGGGACCCTTGATGTTTTCTTTCCCCTTCTTTTCTATGGTTAAGTTCATGTCATAGGAAGGGGAGAAGTA"
    "ACAGGGTACAGTTTAGAATGGGAAACAGACGAATGATTGCATCAGTGTGGAAGTCTCAGGATCGTTTTAGTTTCTTTTA"
    "TTTGCTGTTCATAACAATTGTTTTCTTTTGTTTAATTCTTGCTTTCTTTTTTTTTCTTCTCCGCAATTTTTACTATTAT"
    "ACTTAATGCCTTAACATTGTGTATAACAAAAGGAAATATCTCTGAGATACATTAAGTAACTTAAAAAAAAACTTTACAC"
    "AGTCTGCCTAGTACATTACTATTTGGAATATATGTGTGCTTATTTGCATATTCATAATCTCCCTACTTTATTTTCTTTT"
    "ATTTTTAATTGATACATAATCATTATACATATTTATGGGTTAAAGTGTAATGTTTTAATATGTGTACACATATTGACCA"
    "AATCAGGGTAATTTTGCATTTGTAATTTTAAAAAATGCTTTCTTCTTTTAATATACTTTTTTGTTTATCTTATTTCTAA"
    "TACTTTCCCTAATCTCTTTCTTTCAGGGCAATAATGATACAATGTATCATGCCTCTTTGCACCATTCTAAAGAATAACA"
    "GTGATAATTTCTGGGTTAAGGCAATAGCAATATTTCTGCATATAAATATTTCTGCATATAAATTGTAACTGATGTAAGA"
    "GGTTTCATATTGCTAATAGCAGCTACAATCCAGCTACCATTCTGCTTTTATTTTATGGTTGGGATAAGGCTGGATTATT"
    "CTGAGTCCAAGCTAGGCCCTTTTGCTAATCATGTTCATACCTCTTATCTTCCTCCCACAGCTCCTGGGCAACGTGCTGG"
    "TCTGTGTGCTGGCCCATCACTTTGGCAAAGAATTCACCCCACCAGTGCAGGCTGCCTATCAGAAAGTGGTGGCTGGTGT"
    "GGCTAATGCCCTGGCCCACAAGTAT"
)

# Canonical Biological Features of the 1,605 bp Human HBB Gene
HBB_GENE_FEATURES = [
    {
        "name": "Core Promoter",
        "type": "promoter",
        "start": 1,
        "end": 137,
        "color": "#10b981",
        "desc": "Contains upstream CCAAT-box (pos 74) and TATA-box (pos 122: CATAAAA)",
    },
    {
        "name": "Exon 1",
        "type": "exon",
        "start": 138,
        "end": 280,
        "color": "#38bdf8",
        "desc": "5' UTR (138-186) + Codons 1-30. Includes Sickle Cell c.20A>T (pos 206)",
    },
    {
        "name": "Intron 1",
        "type": "intron",
        "start": 281,
        "end": 410,
        "color": "#64748b",
        "desc": "130 bp intervening sequence with canonical GT...AG splice boundaries",
    },
    {
        "name": "Exon 2",
        "type": "exon",
        "start": 411,
        "end": 633,
        "color": "#38bdf8",
        "desc": "223 bp coding sequence (Codons 31 to 104) encoding heme-binding core",
    },
    {
        "name": "Intron 2",
        "type": "intron",
        "start": 634,
        "end": 1483,
        "color": "#64748b",
        "desc": "850 bp intervening sequence with polypyrimidine tract and branch point",
    },
    {
        "name": "Exon 3",
        "type": "exon",
        "start": 1484,
        "end": 1605,
        "color": "#38bdf8",
        "desc": "Codons 105 to 146 plus stop codon and proximal 3' UTR",
    },
]

# Clinical Disease Intelligence Knowledge Base
DISEASE_KNOWLEDGE_BASE = {
    "sickle_cell": {
        "title": "Sickle Cell Disease (SCD) & Beta-Thalassemia",
        "gene": "HBB (Hemoglobin Subunit Beta)",
        "locus": "11p15.4",
        "omim": "#603902 (Sickle Cell) / #613985 (Beta-Thal)",
        "omim_url": "https://www.omim.org/entry/603902",
        "inheritance": "Autosomal Recessive",
        "key_variant": "c.20A>T (p.Glu6Val / historical HbS Glu7Val)",
        "pathophysiology": (
            "A point mutation (c.20A>T) at codon 6 of the HBB coding sequence replaces hydrophilic glutamic "
            "acid with hydrophobic valine on the outer surface of the beta-globin polypeptide chain. "
            "Under deoxygenated conditions, this exposed hydrophobic valine lodges into an hydrophobic receptor "
            "pocket on adjacent deoxygenated hemoglobin tetramers (Phe85 and Leu88 of beta-1 chain). "
            "This triggers rapid nucleation and polymerization of hemoglobin into rigid 14-strand helical fibers. "
            "The polymer network physically deforms erythrocytes into non-deformable sickle crescents with "
            "severely shortened lifespans (10-20 days vs 120 days normally)."
        ),
        "manifestations": (
            "• Recurrent, debilitating Vaso-Occlusive Crises (VOC) caused by microvascular capillary occlusion.<br/>"
            "• Acute Chest Syndrome (leading cause of mortality, fever, chest pain, and pulmonary infiltrates).<br/>"
            "• Chronic severe hemolytic anemia, jaundice, gallstones, and splenic infarction/functional asplenia.<br/>"
            "• Pediatric stroke risk, dactylitis (hand-foot syndrome), and chronic nephropathy."
        ),
        "therapeutics": (
            "• <b>Hydroxyurea</b>: Ribonucleotide reductase inhibitor inducing fetal hemoglobin (HbF, alpha2-gamma2), "
            "which prevents polymer formation.<br/>"
            "• <b>Voxelotor</b>: Allosteric HbS oxygen-affinity modulator stabilizing the oxygenated non-polymerizing state.<br/>"
            "• <b>Crizanlizumab</b>: Monoclonal antibody targeting P-selectin on vascular endothelium to prevent leukocyte-erythrocyte adhesion.<br/>"
            "• <b>Gene Editing (Casgevy / Exa-cel)</b>: Autologous CD34+ cell CRISPR-Cas9 disruption of the BCL11A erythroid enhancer "
            "to permanently reactivate endogenous fetal hemoglobin synthesis."
        ),
    },
    "brca1": {
        "title": "Hereditary Breast & Ovarian Cancer Syndrome (HBOC)",
        "gene": "BRCA1 (BRCA1 DNA Repair Associated)",
        "locus": "17q21.31",
        "omim": "#113705",
        "omim_url": "https://www.omim.org/entry/113705",
        "inheritance": "Autosomal Dominant (High Penetrance)",
        "key_variant": "c.181T>G (p.Cys61Gly) in N-terminal RING Domain",
        "pathophysiology": (
            "BRCA1 is an essential tumor suppressor and genomic caretaker coordinating error-free Homologous "
            "Recombination (HR) repair of double-strand DNA breaks. The N-terminal RING finger domain (residues 1-102) "
            "coordinates two zinc ions and forms an obligate heterodimer with BARD1, executing E3 ubiquitin ligase "
            "activity and recruiting downstream RAD51 recombinase to resected DNA ends. "
            "Missense mutations at zinc-binding cysteines (such as Cys61Gly) disrupt structural folding, abolish BARD1 "
            "dimerization, and incapacitate homologous recombination. Cells are forced to repair DNA breaks via "
            "hyper-mutagenic Non-Homologous End Joining (NHEJ), precipitating severe chromosomal instability and oncogenesis."
        ),
        "manifestations": (
            "• Cumulative lifetime female breast cancer risk up to 72% by age 80.<br/>"
            "• Frequently aggressive, high-grade invasive ductal carcinoma with Triple-Negative (ER-/PR-/HER2-) profile.<br/>"
            "• Cumulative lifetime ovarian, fallopian tube, and primary peritoneal cancer risk up to 44%.<br/>"
            "• Increased risk of contralateral breast tumors, pancreatic adenocarcinoma, and male breast cancer."
        ),
        "therapeutics": (
            "• <b>High-Risk Screening</b>: Annual contrast-enhanced breast MRI from age 25, alternating with mammography.<br/>"
            "• <b>Prophylactic Surgery</b>: Risk-reducing bilateral salpingo-oophorectomy (RRSO) between ages 35-40 (reduces mortality by >75%).<br/>"
            "• <b>PARP Inhibitors (Synthetic Lethality)</b>: Olaparib, Talazoparib, and Rucaparib. Tumor cells lacking functional HR "
            "cannot repair single-strand break traps created by PARP inhibition, triggering selective apoptosis of neoplastic cells.<br/>"
            "• <b>Platinum Chemotherapies</b>: Carboplatin/Cisplatin inducing DNA interstrand crosslinks requiring intact HR."
        ),
    },
    "cftr": {
        "title": "Cystic Fibrosis (CF)",
        "gene": "CFTR (ABC Transporter Anion Channel)",
        "locus": "7q31.2",
        "omim": "#219700",
        "omim_url": "https://www.omim.org/entry/219700",
        "inheritance": "Autosomal Recessive",
        "key_variant": "c.1521_1523delCTT (p.Phe508del) & Conserved Splice Site SNVs",
        "pathophysiology": (
            "CFTR functions as a cAMP-regulated ATP-binding cassette anion channel on the apical surface of epithelial cells, "
            "mediating transcellular transport of chloride (Cl-) and bicarbonate (HCO3-). Deleterious mutations—such as splice junction "
            "disruptions or Phe508del—cause misfolding, premature endoplasmic reticulum degradation (ERAD), or defective channel gating. "
            "The absence of apical chloride secretion accompanied by uninhibited sodium (Na+) hyperabsorption desiccates the airway "
            "periciliary liquid layer. Mucus becomes dehydrated, viscous, and elastic, immobilizing the mucociliary escalator."
        ),
        "manifestations": (
            "• Chronic obstructive pulmonary disease with persistent Pseudomonas aeruginosa / Burkholderia colonization.<br/>"
            "• Bronchiectasis, recurrent pneumonia, and respiratory insufficiency.<br/>"
            "• Exocrine pancreatic insufficiency causing severe nutrient malabsorption, failure to thrive, and CFRD.<br/>"
            "• Meconium ileus in ~20% of newborns; Congenital Bilateral Absence of Vas Deferens (CBAVD) in >98% of males."
        ),
        "therapeutics": (
            "• <b>Triple-Combination CFTR Modulators (Trikafta)</b>: Elexacaftor and Tezacaftor (correctors facilitating chaperone-assisted "
            "folding and membrane trafficking) plus Ivacaftor (potentiator increasing apical channel open-state probability).<br/>"
            "• <b>Mucolytics & Hydration</b>: Inhaled recombinant human DNase (dornase alfa) and 7% hypertonic saline.<br/>"
            "• <b>Pancreatic Enzyme Replacement Therapy (PERT)</b>: Pancrelipase capsules with every meal."
        ),
    },
    "mrsa_esbl": {
        "title": "Multidrug-Resistant Bacterial Pathogens (MRSA & ESBL Pathogens)",
        "gene": "mecA (MRSA) / blaTEM-1 & blaCTX-M (ESBL Enterobacteriaceae)",
        "locus": "SCCmec Genomic Island / Inc-type Plasmids",
        "omim": "WHO Global Priority 1 Critical Pathogen",
        "omim_url": "https://www.who.int/news/item/27-02-2017-who-publishes-list-of-bacteria-for-which-new-antibiotics-are-urgently-needed",
        "inheritance": "Horizontal Gene Transfer (Conjugative Plasmids & Transposons)",
        "key_variant": "Acquisition of mecA PBP2a / Extended-Spectrum Beta-Lactamases",
        "pathophysiology": (
            "1. <b>mecA Mechanism</b>: Encodes Penicillin-Binding Protein 2a (PBP2a), a 78 kDa transpeptidase whose active site "
            "is sterically refractory to beta-lactam binding. When classical native PBPs are inactivated by methicillin or oxacillin, "
            "PBP2a autonomously catalyzes peptidoglycan peptide cross-linking, sustaining bacterial cell wall assembly.<br/>"
            "2. <b>blaTEM-1 / ESBL Mechanism</b>: Class A serine beta-lactamases utilize an active-site Ser70 residue to execute nucleophilic "
            "cleavage of the high-energy four-membered beta-lactam ring, converting penicillins into biologically inactive penicilloic acid."
        ),
        "manifestations": (
            "• Refractory hospital-acquired pneumonia (HAP/VAP) and ventilator-associated infections.<br/>"
            "• Catheter-associated bloodstream bacteremia, acute endocarditis, and septic shock.<br/>"
            "• Complicated urinary tract infections (cUTI) resistant to aminopenicillins, cephalosporins, and monobactams."
        ),
        "therapeutics": (
            "• <b>MRSA First-Line Regimens</b>: Glycopeptides (Vancomycin with AUC-guided dosing), Lipopeptides (Daptomycin), "
            "or Oxazolidinones (Linezolid).<br/>"
            "• <b>ESBL Regimens</b>: Carbapenems (Meropenem, Imipenem-Cilastatin) or advanced beta-lactamase inhibitor combinations "
            "(Ceftolozane-Tazobactam, Ceftazidime-Avibactam)."
        ),
    },
}


def load_custom_css():
    """Injects custom glassmorphic CSS into the Streamlit app."""
    if CSS_FILE.exists():
        css = CSS_FILE.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_header(title: str, subtitle: str, badge_text: str = "v1.0 • Open Source"):
    """Renders a standard hero banner with title and academic badge."""
    load_custom_css()
    st.markdown(
        f"""
        <div class="hero-banner">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.25rem;">
                <span class="badge badge-enhancer">{badge_text}</span>
                <span style="font-size: 0.85rem; color: #94a3b8;">Academic Computational Biology Studio</span>
            </div>
            <div class="hero-title">{title}</div>
            <div style="color: #cbd5e1; font-size: 1.05rem; line-height: 1.5;">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_colored_sequence(sequence: str, max_display_len: int = 500) -> str:
    """
    Renders a DNA sequence string with color-coded nucleotides.
    A=Green, C=Blue, G=Amber, T=Red.
    """
    seq = sequence[:max_display_len].upper()
    html_parts = []
    for char in seq:
        if char == "A":
            html_parts.append('<span class="nuc-tag nuc-a">A</span>')
        elif char == "C":
            html_parts.append('<span class="nuc-tag nuc-c">C</span>')
        elif char == "G":
            html_parts.append('<span class="nuc-tag nuc-g">G</span>')
        elif char == "T":
            html_parts.append('<span class="nuc-tag nuc-t">T</span>')
        else:
            html_parts.append(f'<span class="nuc-tag" style="color: #94a3b8;">{char}</span>')

    if len(sequence) > max_display_len:
        html_parts.append(f'<span style="color: #64748b;"> ... (+{len(sequence) - max_display_len} bases)</span>')

    return f'<div class="sequence-box">{"".join(html_parts)}</div>'


def render_dual_strand_dna(sequence: str, max_display: int = 80, start_pos: int = 1) -> str:
    """
    Renders an interactive, color-coded dual-strand DNA helix with hydrogen bond indicators.
    Watson-Crick base pairing: A=T (2 H-bonds) and C≡G (3 H-bonds).
    """
    seq = sequence[:max_display].upper()
    comp_map = {"A": "T", "T": "A", "C": "G", "G": "C", "N": "N"}

    pair_cols = []
    for i, base in enumerate(seq):
        pos = start_pos + i
        comp_base = comp_map.get(base, "N")

        if base in ("A", "T"):
            bond_sym = "="
            bond_class = "h-bond-2"
            bond_desc = "2 H-bonds"
        elif base in ("C", "G"):
            bond_sym = "≡"
            bond_class = "h-bond-3"
            bond_desc = "3 H-bonds"
        else:
            bond_sym = "·"
            bond_class = ""
            bond_desc = "unpaired"

        pos_label = str(pos) if (pos == 1 or pos % 10 == 0) else ""

        col_html = f"""
        <div class="dna-pair-col" title="Position {pos}: {base}{bond_sym}{comp_base} ({bond_desc})">
            <span style="font-size: 0.65rem; color: #64748b; height: 12px; margin-bottom: 2px;">{pos_label}</span>
            <span class="nuc-tag nuc-{base.lower()}">{base}</span>
            <span class="h-bond {bond_class}">{bond_sym}</span>
            <span class="nuc-tag nuc-{comp_base.lower()}">{comp_base}</span>
        </div>
        """
        pair_cols.append(col_html)

    suffix_note = f"<span style='color: #64748b; font-size: 0.85rem; padding-left: 10px;'>... +{len(sequence) - max_display} bp</span>" if len(sequence) > max_display else ""

    return f"""
    <div class="dna-helix-container">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.6rem;">
            <div style="display: flex; align-items: center; gap: 0.5rem;">
                <span class="dna-strand-label" style="color: #38bdf8;">5' Strand</span>
                <span style="font-size: 0.8rem; color: #94a3b8;">Sense / Coding Strand (5' → 3')</span>
            </div>
            <span style="font-size: 0.75rem; color: #64748b;">Watson-Crick Pairing (A=T, C≡G)</span>
        </div>
        <div style="display: flex; flex-direction: row; align-items: center; overflow-x: auto; padding-bottom: 8px;">
            {"".join(pair_cols)}
            {suffix_note}
        </div>
        <div style="display: flex; align-items: center; gap: 0.5rem; margin-top: 0.6rem;">
            <span class="dna-strand-label" style="color: #a855f7;">3' Strand</span>
            <span style="font-size: 0.8rem; color: #94a3b8;">Antisense / Complementary Strand (3' ← 5')</span>
        </div>
    </div>
    """


def render_gene_architecture_track(
    gene_symbol: str,
    total_len: int,
    features: List[Dict],
    highlight_pos: Optional[int] = None,
    highlight_label: Optional[str] = None,
) -> go.Figure:
    """
    Renders an interactive Plotly horizontal gene architecture track.
    Displays Core Promoter, Exons, Introns, and variant markers with hover coordinates.
    """
    fig = go.Figure()

    # Base backbone line representing the genomic DNA locus
    fig.add_trace(
        go.Scatter(
            x=[1, total_len],
            y=[0, 0],
            mode="lines",
            line=dict(color="#334155", width=3),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    for feat in features:
        name = feat["name"]
        f_type = feat.get("type", "exon")
        start = feat["start"]
        end = feat["end"]
        length = end - start + 1
        color = feat.get("color", "#38bdf8")
        desc = feat.get("desc", "")

        # Height and opacity depending on feature type
        if f_type in ("exon", "promoter"):
            y_val = 0.35
            line_width = 1.5
        else:
            y_val = 0.12
            line_width = 1.0

        # Create rectangle block for the feature
        mid_x = (start + end) / 2
        fig.add_trace(
            go.Scatter(
                x=[start, end, end, start, start],
                y=[-y_val, -y_val, y_val, y_val, -y_val],
                fill="toself",
                fillcolor=color,
                line=dict(color="#ffffff", width=line_width),
                mode="lines",
                name=name,
                customdata=[[name, start, end, length, desc]],
                hovertemplate="<b>%{customdata[0]}</b><br>Region: %{customdata[1]} – %{customdata[2]} bp (%{customdata[3]} bp)<br>%{customdata[4]}<extra></extra>",
            )
        )

        # Label text on exons and promoters
        if f_type in ("exon", "promoter"):
            fig.add_annotation(
                x=mid_x,
                y=0,
                text=f"<b>{name}</b>",
                showarrow=False,
                font=dict(size=10, color="#ffffff"),
            )

    # Optional highlight variant marker (e.g. Sickle Cell or BRCA1 variant)
    if highlight_pos is not None:
        label = highlight_label or f"Variant (pos {highlight_pos})"
        fig.add_trace(
            go.Scatter(
                x=[highlight_pos, highlight_pos],
                y=[-0.6, 0.6],
                mode="lines+markers",
                line=dict(color="#ef4444", width=3, dash="dot"),
                marker=dict(size=10, color="#ef4444", symbol="diamond"),
                name=label,
                hovertemplate=f"<b>{label}</b><br>Genomic Position: {highlight_pos} bp<extra></extra>",
            )
        )
        fig.add_annotation(
            x=highlight_pos,
            y=0.75,
            text=f"📍 <b>{label}</b>",
            showarrow=True,
            arrowhead=2,
            arrowsize=1,
            arrowwidth=2,
            arrowcolor="#ef4444",
            font=dict(size=11, color="#f87171"),
            bgcolor="rgba(15, 23, 42, 0.9)",
            bordercolor="#ef4444",
            borderwidth=1,
        )

    fig.update_layout(
        title=f"<b>{gene_symbol}</b> Gene Architecture (Total: {total_len:,} bp)",
        xaxis_title="Genomic Position (bp)",
        yaxis_visible=False,
        yaxis_range=[-0.9, 1.1],
        xaxis_range=[0, total_len + 20],
        template="plotly_dark",
        height=260,
        margin=dict(l=20, r=20, t=50, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    return fig


def render_clinical_disease_dossier(disease_key: str):
    """
    Renders a comprehensive, medically accurate clinical disease dossier card.
    """
    info = DISEASE_KNOWLEDGE_BASE.get(disease_key)
    if not info:
        return

    st.markdown(
        f"""
        <div class="disease-card">
            <div class="disease-header">
                <div>
                    <span class="disease-title">🧬 {info['title']}</span>
                    <div style="font-size: 0.9rem; color: #94a3b8; margin-top: 0.25rem;">
                        Target Gene: <b>{info['gene']}</b> • Chromosomal Locus: <b>{info['locus']}</b> • Mode: <b>{info['inheritance']}</b>
                    </div>
                </div>
                <a href="{info['omim_url']}" target="_blank" style="text-decoration: none;">
                    <span class="disease-badge-omim">OMIM {info['omim']} ↗</span>
                </a>
            </div>
            <div style="display: grid; grid-template-columns: 1fr; gap: 0.75rem; font-size: 0.95rem; line-height: 1.6; color: #cbd5e1;">
                <div>
                    <b style="color: #fb7185;">🔬 Molecular Pathophysiology:</b><br/>
                    {info['pathophysiology']}
                </div>
                <div style="margin-top: 0.4rem;">
                    <b style="color: #38bdf8;">🩺 Clinical Manifestations & Phenotype:</b><br/>
                    {info['manifestations']}
                </div>
                <div style="margin-top: 0.4rem;">
                    <b style="color: #34d399;">💊 Therapeutic Approaches & Clinical Management:</b><br/>
                    {info['therapeutics']}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_explanation_box(title: str, content: str):
    """
    Renders a standardized plain-language biological interpretation card (PRD Req 6).
    """
    st.markdown(
        f"""
        <div class="explanation-card">
            <div class="explanation-title">
                <span>💡</span> {title}
            </div>
            <div style="color: #cbd5e1; font-size: 0.95rem; line-height: 1.6;">
                {content}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def get_preset_examples() -> Dict[str, Dict[str, any]]:
    """
    Returns curated, verified biological sequences for 1-click zero-friction demos.
    """
    return {
        "Human HBB Promoter (Beta-Globin)": {
            "module": "classifier",
            "type": "Promoter",
            "description": "Human hemoglobin subunit beta (HBB) core promoter region with canonical TATA-box (TATAAA) and CCAAT-box.",
            "sequence": (
                "ACATTTGCTTCTGACACAACTGTGTTCACTAGCAACCTCAAACAGACACCATGGTGCATCTGACTCCTGAGGAGAAGTCT"
                "GCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCCCTGGGCAGGTTGGTATCAAGGTTAC"
                "AAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATGTGGAGACAGAGAAGACTCTTGGGTTTCTGATAGGCACTGACT"
                "CTCTCTGCCTATTGGTCTATTTTCCCACCCTTAGGCTGCTGGTGGTCTACCCTTGGACCCAGAGGTTCTTTGAGTCCTT"
            ),
        },
        "Human Enhancer (AP-1 / SP1 Clustered)": {
            "module": "classifier",
            "type": "Enhancer",
            "description": "Distal regulatory enhancer containing tandem AP-1 (TGAGTCA) and SP1 (GGGCGG) transcription factor binding motifs.",
            "sequence": (
                "CCACTGGTTGAGTCACCCATCTCTGACTCATGAGGTTCAAGTGAGTCACTTGGAAGTAGGTCATGGGCGGGGCCTGGCA"
                "ACTGAGTCAGACACTTGAGGTCAGGAGTTCGAGACCAGCCTGGCCAACATGGTGAAACCCTGTCTCTACTAAAAATACAA"
                "AAATTAGCTGGGCGTGGTGGCACGCGCCTGTAATCCCAGCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCAG"
                "GAGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCCAGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAAA"
            ),
        },
        "CFTR Intron-Exon Splice Site (Acceptor Junction)": {
            "module": "classifier",
            "type": "Splice Site",
            "description": "Human CFTR gene intron 8 to exon 9 boundary featuring polypyrimidine tract and canonical AG acceptor dinucleotide.",
            "sequence": (
                "ACTTCTTGCTCGTTGTTTTTTTTTTTTTTTTTTTAGATTAGGAGGCTTGTAAAGTGTTAGGCTTAGAGTTTCTACTTTA"
                "TTAGTATTATCTATTAGATAGTTTATATTAGAAATTTTACCAGGAATATTTTTAGTATTACTTAAGATTTAACTTATAA"
                "AAGTAAATTTACTTTAAATTTAATATTTTTTATTTTAGTTACTTTAGGAATTACTTTAGTTTTTTAGGAATTAGTTAAA"
                "TAACTTACTTTTTAAAGCTAAATTAAGATTTAGTTTTACTTTAGTATTAGAATTTAGGAAATTTAGTAAATAGGAATTA"
            ),
        },
        "BRCA1 Pathogenic Missense SNV (c.181T>G, p.Cys61Gly)": {
            "module": "mutation",
            "type": "Pathogenic Variant",
            "description": "Famous ClinVar Pathogenic variant (ClinVar VCV000017646) disrupting the RING finger zinc-binding domain of BRCA1.",
            "position": 181,
            "ref_base": "T",
            "alt_base": "G",
            "disease_key": "brca1",
            "sequence": (
                "ATGGATTTATCTGCTCTTCGCGTTGAAGAAGTACAAAATGTCATTAATGCTATGCAGAAAATCTTAGAGTGTCCCATCT"
                "GTCTGGAGTTGATCAAGGAACCTGTCTCCACAAAGTGTGACCACATATTTTGCAAATTTTGCATGCTGAAACTTCTCAA"
                "CCAGAAGAAAGGGCCTTCACAGTGTCCTTTATGTAAGAATGATATAACCAAAAGGAGCCTACAAGAAAGTACGAGATTT"
            ),
        },
        "HBB Sickle Cell Variant (c.20A>T, p.Glu6Val)": {
            "module": "mutation",
            "type": "Pathogenic Variant",
            "description": "Canonical sickle cell anemia variant in Exon 1 of Human HBB causing HbS polymerization (ClinVar VCV000015148).",
            "position": 20,
            "ref_base": "A",
            "alt_base": "T",
            "disease_key": "sickle_cell",
            "sequence": (
                "ATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGA"
                "GGCCCTGGGCAGGTTGGTATCAAGGTTACAAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATGTGGAGACAGAGAAG"
                "ACTCTTGGGTTTCTGATAGGCACTGACTCTCTCTGCCTATTGGTCTATTTTCCCACCCTTAGGCTGCTGGTGGTCTACCC"
            ),
        },
        "Bacterial AMR: blaTEM-1 (Ampicillin Resistance)": {
            "module": "resistance",
            "type": "Beta-Lactamase Gene",
            "description": "Gram-negative bacterial contig carrying the classic Class A beta-lactamase blaTEM-1 conferring ampicillin resistance.",
            "disease_key": "mrsa_esbl",
            "sequence": (
                "ATGAAGTATTCAACATTTCCGTGTCGCCCTTATTCCCTTTTTTGCGGCATTTTGCCTTCCTGTTTTTGCTCACCCAGAA"
                "ACGCTGGTGAAAGTAAAAGATGCTGAAGATCAGTTGGGTGCACGAGTGGGTTACATCGAACTGGATCTCAACAGCGGTA"
                "AGATCCTTGAGAGTTTTCGCCCCGAAGAACGTTTTCCAATGATGAGCACTTTTAAAGTTCTGCTATGTGGCGCGGTATT"
                "ATCCCGTGTTGACGCCGGGCAAGAGCAACTCGGTCGCCGCATACACTATTCTCAGAATGACTTGGTTGAGTACTCACCA"
                "GTCACAGAAAAGCATCTTACGGATGGCATGACAGTAAGAGAATTATGCAGTGCTGCCATAACCATGAGTGATAACACTG"
                "CGGCCAACTTACTTCTGACAACGATCGGAGGACCGAAGGAGCTAACCGCTTTTTTGCACAACATGGGGGATCATGTAAC"
            ),
        },
        "Human HBB Full Gene (1,605 bp Complete Architecture)": {
            "module": "full_gene",
            "type": "Full Genomic Locus",
            "description": "Complete 1,605 bp human hemoglobin subunit beta (HBB) genomic locus with core promoter, 3 exons, and 2 introns.",
            "disease_key": "sickle_cell",
            "sequence": HBB_FULL_GENE_SEQUENCE,
        },
    }


def get_full_gene_examples() -> Dict[str, Dict[str, any]]:
    """
    Returns full-length genomic loci with structural gene feature annotations.
    """
    return {
        "Human HBB (Beta-Globin, 1,605 bp)": {
            "symbol": "HBB",
            "name": "Hemoglobin Subunit Beta",
            "organism": "Homo sapiens",
            "chromosome": "11p15.4",
            "total_len": 1605,
            "sequence": HBB_FULL_GENE_SEQUENCE,
            "features": HBB_GENE_FEATURES,
            "disease_key": "sickle_cell",
            "highlight_pos": 206,
            "highlight_label": "c.20A>T (Sickle Cell Variant)",
        }
    }
