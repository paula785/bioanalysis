"""
GenomeLens - Training Script: Module 3 Markov Promoter Generator
Script: scripts/train_generator.py
Fits an Order-5 Markov chain on real and canonical human promoter syntax.
Saves transition probabilities to saved_models/markov_promoters.json.
"""

from pathlib import Path
import random
import sys
import json

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.models.generator import MarkovDNAGenerator
from app.components import HBB_FULL_GENE_SEQUENCE, get_preset_examples

SAVED_MODELS_DIR = BASE_DIR / "saved_models"
SAVED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
MARKOV_PATH = SAVED_MODELS_DIR / "markov_promoters.json"


def generate_rich_promoter_corpus(num_sequences: int = 500, seq_len: int = 300):
    """
    Builds a corpus of native human promoters + biologically canonical promoter grammar.
    """
    corpus = []
    presets = get_preset_examples()
    # 1. Native HBB promoter
    corpus.append(presets["Human HBB Promoter (Beta-Globin)"]["sequence"])
    corpus.append(HBB_FULL_GENE_SEQUENCE[:300])

    # 2. Canonical promoter grammar with true human TATA-box, CCAAT-box, GC-boxes, and Inr elements
    tata_motifs = ["TATAAA", "TATAA", "CATAAAA", "TATATAA"]
    ccaat_motifs = ["CCAAT", "GGCCAAT", "ATTGG"]
    gc_motifs = ["GGGCGG", "CCGCCC", "CGCGCGCG"]
    inr_motifs = ["CCACTG", "TCAGTC", "TCACTC"]

    random.seed(42)
    for _ in range(num_sequences):
        # Human promoters average 55-65% GC
        seq = list(random.choices("ACGT", weights=[0.21, 0.29, 0.29, 0.21], k=seq_len))
        # Upstream CCAAT box
        caat_pos = random.randint(30, 80)
        c_mot = random.choice(ccaat_motifs)
        seq[caat_pos : caat_pos + len(c_mot)] = list(c_mot)
        # TATA box at -30 to -25 upstream of TSS (~120-160)
        tata_pos = random.randint(120, 160)
        t_mot = random.choice(tata_motifs)
        seq[tata_pos : tata_pos + len(t_mot)] = list(t_mot)
        # Initiator motif at TSS (~180)
        inr_pos = random.randint(175, 195)
        i_mot = random.choice(inr_motifs)
        seq[inr_pos : inr_pos + len(i_mot)] = list(i_mot)
        # Proximal GC-rich CpG island / Sp1 sites
        for _ in range(3):
            gc_pos = random.randint(190, 280)
            g_mot = random.choice(gc_motifs)
            seq[gc_pos : gc_pos + len(g_mot)] = list(g_mot)

        corpus.append("".join(seq))

    return corpus


def train_markov_generator():
    print("[TRAINING] Generating 500+ biological promoter corpus...")
    corpus = generate_rich_promoter_corpus(num_sequences=500, seq_len=300)
    gen = MarkovDNAGenerator(order=5)
    print("[TRAINING] Fitting Order-5 Markov transition probabilities...")
    gen.fit(corpus)
    gen.save(str(MARKOV_PATH))
    print(f"[SAVED] Saved Markov promoter transition matrix to: {MARKOV_PATH}")
    print(
        f"[INFO] Learned {len(gen.transitions)} distinct 5-mer contexts with {len(gen.start_kmers)} start seeds."
    )


if __name__ == "__main__":
    train_markov_generator()
