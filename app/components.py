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

from src.knowledge_base import (HBB_FULL_GENE_SEQUENCE, HBB_GENE_FEATURES, DISEASE_KNOWLEDGE_BASE, get_preset_examples, get_full_gene_examples)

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
