"""
GenomeLens - Central Dogma, Codon Translation & Biochemical Consequence Engine
Module: src.translation
Provides standard genetic code translation, ORF analysis, Grantham distance,
and BLOSUM62 scoring for clinical variant interpretation.
"""

from typing import Any, Dict, List, Optional, Tuple

# Standard Genetic Code (RNA/DNA to 1-letter Amino Acid)
# '*' denotes Stop Codon (TAA, TAG, TGA)
CODON_TABLE: Dict[str, str] = {
    # Phenylalanine & Leucine
    "TTT": "F",
    "TTC": "F",
    "TTA": "L",
    "TTG": "L",
    # Serine
    "TCT": "S",
    "TCC": "S",
    "TCA": "S",
    "TCG": "S",
    # Tyrosine & Stop
    "TAT": "Y",
    "TAC": "Y",
    "TAA": "*",
    "TAG": "*",
    # Cysteine, Stop & Tryptophan
    "TGT": "C",
    "TGC": "C",
    "TGA": "*",
    "TGG": "W",
    # Leucine
    "CTT": "L",
    "CTC": "L",
    "CTA": "L",
    "CTG": "L",
    # Proline
    "CCT": "P",
    "CCC": "P",
    "CCA": "P",
    "CCG": "P",
    # Histidine & Glutamine
    "CAT": "H",
    "CAC": "H",
    "CAA": "Q",
    "CAG": "Q",
    # Arginine
    "CGT": "R",
    "CGC": "R",
    "CGA": "R",
    "CGG": "R",
    # Isoleucine & Methionine (Start)
    "ATT": "I",
    "ATC": "I",
    "ATA": "I",
    "ATG": "M",
    # Threonine
    "ACT": "T",
    "ACC": "T",
    "ACA": "T",
    "ACG": "T",
    # Asparagine & Lysine
    "AAT": "N",
    "AAC": "N",
    "AAA": "K",
    "AAG": "K",
    # Serine & Arginine
    "AGT": "S",
    "AGC": "S",
    "AGA": "R",
    "AGG": "R",
    # Valine
    "GTT": "V",
    "GTC": "V",
    "GTA": "V",
    "GTG": "V",
    # Alanine
    "GCT": "A",
    "GCC": "A",
    "GCA": "A",
    "GCG": "A",
    # Aspartate & Glutamate
    "GAT": "D",
    "GAC": "D",
    "GAA": "E",
    "GAG": "E",
    # Glycine
    "GGT": "G",
    "GGC": "G",
    "GGA": "G",
    "GGG": "G",
}

# Amino Acid Metadata
AA_NAMES: Dict[str, Dict[str, str]] = {
    "A": {"name": "Alanine", "abbr3": "Ala", "chem": "Aliphatic / Hydrophobic"},
    "R": {"name": "Arginine", "abbr3": "Arg", "chem": "Basic / Positively Charged"},
    "N": {"name": "Asparagine", "abbr3": "Asn", "chem": "Amide / Polar Neutral"},
    "D": {"name": "Aspartate", "abbr3": "Asp", "chem": "Acidic / Negatively Charged"},
    "C": {"name": "Cysteine", "abbr3": "Cys", "chem": "Thiol / Zinc-Coordinating"},
    "Q": {"name": "Glutamine", "abbr3": "Gln", "chem": "Amide / Polar Neutral"},
    "E": {"name": "Glutamate", "abbr3": "Glu", "chem": "Acidic / Negatively Charged"},
    "G": {"name": "Glycine", "abbr3": "Gly", "chem": "Small / Flexible Nonpolar"},
    "H": {"name": "Histidine", "abbr3": "His", "chem": "Aromatic / Partially Basic"},
    "I": {"name": "Isoleucine", "abbr3": "Ile", "chem": "Aliphatic / Hydrophobic"},
    "L": {"name": "Leucine", "abbr3": "Leu", "chem": "Aliphatic / Hydrophobic"},
    "K": {"name": "Lysine", "abbr3": "Lys", "chem": "Basic / Positively Charged"},
    "M": {"name": "Methionine", "abbr3": "Met", "chem": "Sulfur-containing Nonpolar"},
    "F": {"name": "Phenylalanine", "abbr3": "Phe", "chem": "Aromatic / Hydrophobic"},
    "P": {"name": "Proline", "abbr3": "Pro", "chem": "Cyclic Imino / Rigid"},
    "S": {"name": "Serine", "abbr3": "Ser", "chem": "Hydroxyl / Polar Neutral"},
    "T": {"name": "Threonine", "abbr3": "Thr", "chem": "Hydroxyl / Polar Neutral"},
    "W": {"name": "Tryptophan", "abbr3": "Trp", "chem": "Aromatic / Bulky Bicyclic"},
    "Y": {"name": "Tyrosine", "abbr3": "Tyr", "chem": "Aromatic / Phenolic Polar"},
    "V": {"name": "Valine", "abbr3": "Val", "chem": "Aliphatic / Hydrophobic"},
    "*": {"name": "Stop Codon", "abbr3": "Ter", "chem": "Translational Termination"},
    "?": {"name": "Unknown", "abbr3": "Unk", "chem": "Indeterminate"},
}

# Grantham (1974) Chemical Distance Matrix
# Quantifies composition, polarity, and molecular volume difference (Scale: 5 to 215)
# Reference: Science 185 (4154): 862–864
_GRANTHAM_DATA = {
    ("S", "R"): 110,
    ("S", "L"): 145,
    ("S", "P"): 74,
    ("S", "T"): 58,
    ("S", "A"): 99,
    ("S", "V"): 124,
    ("S", "G"): 56,
    ("S", "I"): 142,
    ("S", "F"): 155,
    ("S", "Y"): 144,
    ("S", "C"): 112,
    ("S", "H"): 89,
    ("S", "Q"): 68,
    ("S", "N"): 46,
    ("S", "K"): 121,
    ("S", "D"): 65,
    ("S", "E"): 80,
    ("S", "M"): 135,
    ("S", "W"): 177,
    ("R", "L"): 102,
    ("R", "P"): 103,
    ("R", "T"): 71,
    ("R", "A"): 112,
    ("R", "V"): 96,
    ("R", "G"): 125,
    ("R", "I"): 97,
    ("R", "F"): 97,
    ("R", "Y"): 77,
    ("R", "C"): 180,
    ("R", "H"): 29,
    ("R", "Q"): 43,
    ("R", "N"): 86,
    ("R", "K"): 26,
    ("R", "D"): 96,
    ("R", "E"): 54,
    ("R", "M"): 91,
    ("R", "W"): 101,
    ("L", "P"): 98,
    ("L", "T"): 92,
    ("L", "A"): 96,
    ("L", "V"): 32,
    ("L", "G"): 138,
    ("L", "I"): 5,
    ("L", "F"): 22,
    ("L", "Y"): 36,
    ("L", "C"): 198,
    ("L", "H"): 99,
    ("L", "Q"): 113,
    ("L", "N"): 153,
    ("L", "K"): 107,
    ("L", "D"): 181,
    ("L", "E"): 107,
    ("L", "M"): 15,
    ("L", "W"): 61,
    ("P", "T"): 38,
    ("P", "A"): 27,
    ("P", "V"): 68,
    ("P", "G"): 42,
    ("P", "I"): 95,
    ("P", "F"): 114,
    ("P", "Y"): 110,
    ("P", "C"): 169,
    ("P", "H"): 77,
    ("P", "Q"): 76,
    ("P", "N"): 91,
    ("P", "K"): 103,
    ("P", "D"): 45,
    ("P", "E"): 71,
    ("P", "M"): 87,
    ("P", "W"): 147,
    ("T", "A"): 58,
    ("T", "V"): 69,
    ("T", "G"): 89,
    ("T", "I"): 89,
    ("T", "F"): 103,
    ("T", "Y"): 92,
    ("T", "C"): 149,
    ("T", "H"): 47,
    ("T", "Q"): 42,
    ("T", "N"): 65,
    ("T", "K"): 78,
    ("T", "D"): 85,
    ("T", "E"): 65,
    ("T", "M"): 81,
    ("T", "W"): 128,
    ("A", "V"): 64,
    ("A", "G"): 60,
    ("A", "I"): 94,
    ("A", "F"): 113,
    ("A", "Y"): 112,
    ("A", "C"): 195,
    ("A", "H"): 86,
    ("A", "Q"): 91,
    ("A", "N"): 111,
    ("A", "K"): 106,
    ("A", "D"): 126,
    ("A", "E"): 107,
    ("A", "M"): 84,
    ("A", "W"): 148,
    ("V", "G"): 109,
    ("V", "I"): 29,
    ("V", "F"): 50,
    ("V", "Y"): 55,
    ("V", "C"): 192,
    ("V", "H"): 84,
    ("V", "Q"): 96,
    ("V", "N"): 133,
    ("V", "K"): 97,
    ("V", "D"): 152,
    ("V", "E"): 121,
    ("V", "M"): 21,
    ("V", "W"): 88,
    ("G", "I"): 135,
    ("G", "F"): 153,
    ("G", "Y"): 147,
    ("G", "C"): 159,
    ("G", "H"): 98,
    ("G", "Q"): 87,
    ("G", "N"): 80,
    ("G", "K"): 127,
    ("G", "D"): 94,
    ("G", "E"): 98,
    ("G", "M"): 127,
    ("G", "W"): 184,
    ("I", "F"): 21,
    ("I", "Y"): 33,
    ("I", "C"): 198,
    ("I", "H"): 94,
    ("I", "Q"): 109,
    ("I", "N"): 149,
    ("I", "K"): 102,
    ("I", "D"): 168,
    ("I", "E"): 134,
    ("I", "M"): 10,
    ("I", "W"): 61,
    ("F", "Y"): 22,
    ("F", "C"): 205,
    ("F", "H"): 100,
    ("F", "Q"): 116,
    ("F", "N"): 158,
    ("F", "K"): 102,
    ("F", "D"): 177,
    ("F", "E"): 140,
    ("F", "M"): 28,
    ("F", "W"): 40,
    ("Y", "C"): 194,
    ("Y", "H"): 83,
    ("Y", "Q"): 99,
    ("Y", "N"): 143,
    ("Y", "K"): 110,
    ("Y", "D"): 160,
    ("Y", "E"): 122,
    ("Y", "M"): 36,
    ("Y", "W"): 37,
    ("C", "H"): 174,
    ("C", "Q"): 154,
    ("C", "N"): 139,
    ("C", "K"): 202,
    ("C", "D"): 154,
    ("C", "E"): 170,
    ("C", "M"): 196,
    ("C", "W"): 215,
    ("H", "Q"): 24,
    ("H", "N"): 68,
    ("H", "K"): 32,
    ("H", "D"): 81,
    ("H", "E"): 40,
    ("H", "M"): 87,
    ("H", "W"): 115,
    ("Q", "N"): 46,
    ("Q", "K"): 53,
    ("Q", "D"): 61,
    ("Q", "E"): 29,
    ("Q", "M"): 101,
    ("Q", "W"): 130,
    ("N", "K"): 95,
    ("N", "D"): 23,
    ("N", "E"): 42,
    ("N", "M"): 142,
    ("N", "W"): 174,
    ("K", "D"): 101,
    ("K", "E"): 56,
    ("K", "M"): 95,
    ("K", "W"): 110,
    ("D", "E"): 45,
    ("D", "M"): 160,
    ("D", "W"): 181,
    ("E", "M"): 126,
    ("E", "W"): 152,
    ("M", "W"): 67,
}

# Pre-populate symmetric Grantham lookup
GRANTHAM_MATRIX: Dict[Tuple[str, str], int] = {}
for (a1, a2), score in _GRANTHAM_DATA.items():
    GRANTHAM_MATRIX[(a1, a2)] = score
    GRANTHAM_MATRIX[(a2, a1)] = score
for aa in "ARNDCQEGHILKMFPSTWYV":
    GRANTHAM_MATRIX[(aa, aa)] = 0


# BLOSUM62 Evolutionary Substitution Matrix
# Positive: conservative / common in evolution. Negative: radical / purged by selection.
_BLOSUM62_DIAG = {
    "A": 4,
    "R": 5,
    "N": 6,
    "D": 6,
    "C": 9,
    "Q": 5,
    "E": 5,
    "G": 6,
    "H": 8,
    "I": 4,
    "L": 4,
    "K": 5,
    "M": 5,
    "F": 6,
    "P": 7,
    "S": 4,
    "T": 5,
    "W": 11,
    "Y": 7,
    "V": 4,
}
_BLOSUM62_PAIRS = {
    ("C", "S"): -1,
    ("C", "A"): 0,
    ("C", "V"): -1,
    ("C", "I"): -1,
    ("C", "L"): -1,
    ("C", "M"): -1,
    ("C", "F"): -2,
    ("C", "Y"): -2,
    ("C", "W"): -2,
    ("C", "H"): -3,
    ("C", "K"): -3,
    ("C", "R"): -3,
    ("C", "Q"): -3,
    ("C", "E"): -4,
    ("C", "N"): -3,
    ("C", "D"): -3,
    ("C", "G"): -3,
    ("C", "P"): -3,
    ("C", "T"): -1,
    ("E", "V"): -2,
    ("E", "D"): 2,
    ("E", "K"): 1,
    ("E", "R"): 0,
    ("E", "Q"): 2,
    ("E", "A"): -1,
    ("E", "G"): -2,
    ("E", "S"): 0,
    ("E", "T"): -1,
    ("E", "I"): -3,
    ("E", "L"): -3,
    ("E", "M"): -2,
    ("E", "F"): -3,
    ("E", "W"): -3,
    ("E", "Y"): -2,
    ("E", "H"): 0,
    ("E", "P"): -1,
    ("E", "N"): 0,
    ("D", "V"): -3,
    ("D", "N"): 1,
    ("D", "K"): -1,
    ("D", "R"): -2,
    ("K", "R"): 2,
    ("K", "Q"): 1,
    ("K", "N"): 0,
    ("I", "V"): 3,
    ("I", "L"): 2,
    ("L", "M"): 2,
    ("L", "V"): 1,
    ("F", "Y"): 3,
    ("F", "W"): 1,
    ("Y", "W"): 2,
}
BLOSUM62: Dict[Tuple[str, str], int] = {}
for (a1, a2), s in _BLOSUM62_PAIRS.items():
    BLOSUM62[(a1, a2)] = s
    BLOSUM62[(a2, a1)] = s
for aa, s in _BLOSUM62_DIAG.items():
    BLOSUM62[(aa, aa)] = s


def translate_codon(codon: str) -> str:
    """Translates a 3-letter DNA codon into a 1-letter amino acid symbol."""
    return CODON_TABLE.get(codon.upper(), "?")


def translate_sequence(dna_seq: str, frame: int = 1) -> str:
    """
    Translates an entire DNA sequence starting from a given 1-based reading frame (1, 2, or 3).
    """
    seq = dna_seq.strip().upper()
    start_idx = frame - 1
    aa_list = []
    for i in range(start_idx, len(seq) - 2, 3):
        codon = seq[i : i + 3]
        if len(codon) == 3:
            aa_list.append(translate_codon(codon))
    return "".join(aa_list)


def get_grantham_distance(aa_ref: str, aa_mut: str) -> Tuple[int, str]:
    """
    Computes Grantham chemical distance (0-215) and categorical verdict.
    Categories:
      - Conservative: < 60
      - Moderately Conservative: 60 - 99
      - Moderately Radical: 100 - 149
      - Radical: >= 150
    """
    r, m = aa_ref.upper(), aa_mut.upper()
    if r == m:
        return 0, "Identical (No Change)"
    if r in ("*", "?") or m in ("*", "?"):
        return 200, "Truncating / Indeterminate"

    dist = GRANTHAM_MATRIX.get((r, m), 100)
    if dist < 60:
        cat = "Conservative"
    elif dist < 100:
        cat = "Moderately Conservative"
    elif dist < 150:
        cat = "Moderately Radical"
    else:
        cat = "Radical"
    return dist, cat


def get_blosum62_score(aa_ref: str, aa_mut: str) -> int:
    """Returns the BLOSUM62 substitution score (typically -4 to +11)."""
    r, m = aa_ref.upper(), aa_mut.upper()
    return BLOSUM62.get((r, m), -1)


def predict_codon_consequence(
    sequence: str,
    position_1based: int,
    alt_base: str,
    cds_start: int = 1,
) -> Dict[str, Any]:
    """
    Determines the exact codon and amino acid consequence for a Single Nucleotide Variant.

    Args:
        sequence: Full reference DNA sequence.
        position_1based: 1-based variant coordinate.
        alt_base: Substituted single nucleotide (A, C, G, or T).
        cds_start: 1-based start coordinate of the open reading frame / exon.

    Returns:
        Structured dictionary containing wild-type vs mutated codon, amino acid swap,
        consequence class, Grantham score, BLOSUM62 score, and chemical interpretation.
    """
    seq = sequence.strip().upper()
    alt = alt_base.strip().upper()
    idx = position_1based - 1

    if not (0 <= idx < len(seq)):
        raise ValueError(
            f"Position {position_1based} is out of bounds for sequence length {len(seq)}."
        )

    ref_base = seq[idx]

    # Calculate position relative to reading frame
    offset_from_cds = position_1based - cds_start
    if offset_from_cds < 0:
        # 5' UTR or upstream non-coding
        return {
            "variant_type": "5' UTR / Upstream Non-Coding",
            "codon_ref": "N/A",
            "codon_mut": "N/A",
            "codon_number": 0,
            "aa_ref": "N/A",
            "aa_mut": "N/A",
            "hgvs_protein": None,
            "grantham_score": 0,
            "grantham_category": "Non-Coding",
            "blosum62_score": 0,
            "description": "Variant falls upstream of coding sequence.",
        }

    codon_num = (offset_from_cds // 3) + 1
    pos_in_codon = offset_from_cds % 3

    # Slice the wildtype codon
    codon_start = idx - pos_in_codon
    codon_end = codon_start + 3

    if codon_end > len(seq):
        return {
            "variant_type": "Indeterminate",
            "codon_ref": seq[codon_start:],
            "codon_mut": seq[codon_start:idx] + alt + seq[idx + 1 :],
            "codon_number": codon_num,
            "aa_ref": "N/A",
            "aa_mut": "N/A",
            "hgvs_protein": None,
            "grantham_score": None,
            "grantham_category": None,
            "blosum62_score": None,
            "description": "The supplied sequence ends before the affected codon is complete.",
        }

    codon_wt = seq[codon_start:codon_end]
    codon_mut_list = list(codon_wt)
    codon_mut_list[pos_in_codon] = alt
    codon_mut = "".join(codon_mut_list)

    aa_wt = translate_codon(codon_wt)
    aa_mut = translate_codon(codon_mut)

    aa_wt_info = AA_NAMES.get(aa_wt, AA_NAMES["?"])
    aa_mut_info = AA_NAMES.get(aa_mut, AA_NAMES["?"])

    # Classify variant consequence
    if ref_base == alt:
        var_type = "No Mutation (Wild-Type)"
        hgvs_p = f"p.{aa_wt_info['abbr3']}{codon_num}=" if aa_wt != "?" else None
        grantham = 0
        grantham_cat = "Identical"
        blosum = BLOSUM62.get((aa_wt, aa_wt))
        interp = "Sequence is identical to wild-type reference."
    elif "?" in (aa_wt, aa_mut):
        var_type = "Indeterminate"
        hgvs_p = grantham = grantham_cat = blosum = None
        interp = "An unknown base in the affected codon prevents a definite protein consequence."
    elif aa_wt == aa_mut:
        var_type = "Synonymous (Silent)"
        hgvs_p = f"p.{aa_wt_info['abbr3']}{codon_num}="
        grantham = 0
        grantham_cat = "Conservative (Silent)"
        blosum = BLOSUM62.get((aa_wt, aa_wt), 4)
        interp = (
            f"Synonymous codon transition ({codon_wt} → {codon_mut}). "
            f"The translated amino acid remains {aa_wt_info['name']} ({aa_wt}), "
            "preserving primary protein sequence."
        )
    elif aa_mut == "*":
        var_type = "Nonsense (Stop-Gained)"
        hgvs_p = f"p.{aa_wt_info['abbr3']}{codon_num}Ter"
        grantham = 200
        grantham_cat = "Radical (Premature Truncation)"
        blosum = -4
        interp = (
            f"Premature termination codon introduced ({codon_wt} → {codon_mut}). "
            f"Truncates the polypeptide chain at codon {codon_num}, likely triggering "
            "Nonsense-Mediated mRNA Decay (NMD) or loss of essential functional domains."
        )
    elif aa_wt == "*":
        var_type = "Stop-Lost"
        hgvs_p = f"p.Ter{codon_num}{aa_mut_info['abbr3']}ext"
        grantham = 180
        grantham_cat = "Radical (Extension)"
        blosum = -4
        interp = (
            f"Normal stop codon disrupted ({codon_wt} → {codon_mut}), causing abnormal "
            "C-terminal protein extension into the 3' untranslated region."
        )
    else:
        var_type = "Missense"
        hgvs_p = f"p.{aa_wt_info['abbr3']}{codon_num}{aa_mut_info['abbr3']}"
        grantham, grantham_cat = get_grantham_distance(aa_wt, aa_mut)
        blosum = get_blosum62_score(aa_wt, aa_mut)
        interp = (
            f"Non-synonymous missense substitution replacing {aa_wt_info['name']} ({aa_wt}, {aa_wt_info['chem']}) "
            f"with {aa_mut_info['name']} ({aa_mut}, {aa_mut_info['chem']}). "
            f"Grantham chemical distance: {grantham} ({grantham_cat}); BLOSUM62 evolutionary score: {blosum}."
        )

    return {
        "variant_type": var_type,
        "codon_ref": codon_wt,
        "codon_mut": codon_mut,
        "codon_number": codon_num,
        "codon_offset": pos_in_codon + 1,
        "aa_ref": aa_wt,
        "aa_mut": aa_mut,
        "aa_ref_name": aa_wt_info["name"],
        "aa_mut_name": aa_mut_info["name"],
        "aa_ref_chem": aa_wt_info["chem"],
        "aa_mut_chem": aa_mut_info["chem"],
        "hgvs_protein": hgvs_p,
        "grantham_score": grantham,
        "grantham_category": grantham_cat,
        "blosum62_score": blosum,
        "description": interp,
    }
