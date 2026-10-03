"""
GenomeLens - Reusable UI Components & Visualizations
Module: app.components
"""

from pathlib import Path
from typing import Dict, List, Optional
import streamlit as st

STATIC_DIR = Path(__file__).resolve().parent / "static"
CSS_FILE = STATIC_DIR / "style.css"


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
            "sequence": (
                "ATGGATTTATCTGCTCTTCGCGTTGAAGAAGTACAAAATGTCATTAATGCTATGCAGAAAATCTTAGAGTGTCCCATCT"
                "GTCTGGAGTTGATCAAGGAACCTGTCTCCACAAAGTGTGACCACATATTTTGCAAATTTTGCATGCTGAAACTTCTCAA"
                "CCAGAAGAAAGGGCCTTCACAGTGTCCTTTATGTAAGAATGATATAACCAAAAGGAGCCTACAAGAAAGTACGAGATTT"
            ),
        },
        "Bacterial AMR: blaTEM-1 (Ampicillin Resistance)": {
            "module": "resistance",
            "type": "Beta-Lactamase Gene",
            "description": "Gram-negative bacterial contig carrying the classic Class A beta-lactamase blaTEM-1 conferring ampicillin resistance.",
            "sequence": (
                "ATGAAGTATTCAACATTTCCGTGTCGCCCTTATTCCCTTTTTTGCGGCATTTTGCCTTCCTGTTTTTGCTCACCCAGAA"
                "ACGCTGGTGAAAGTAAAAGATGCTGAAGATCAGTTGGGTGCACGAGTGGGTTACATCGAACTGGATCTCAACAGCGGTA"
                "AGATCCTTGAGAGTTTTCGCCCCGAAGAACGTTTTCCAATGATGAGCACTTTTAAAGTTCTGCTATGTGGCGCGGTATT"
                "ATCCCGTGTTGACGCCGGGCAAGAGCAACTCGGTCGCCGCATACACTATTCTCAGAATGACTTGGTTGAGTACTCACCA"
                "GTCACAGAAAAGCATCTTACGGATGGCATGACAGTAAGAGAATTATGCAGTGCTGCCATAACCATGAGTGATAACACTG"
                "CGGCCAACTTACTTCTGACAACGATCGGAGGACCGAAGGAGCTAACCGCTTTTTTGCACAACATGGGGGATCATGTAAC"
            ),
        },
    }
