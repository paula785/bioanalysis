"""
GenomeLens - Notebook Generator Script
Script: scripts/build_notebooks.py
Generates clean, standalone Jupyter notebooks with Colab badges for paula785/bioanalysis.
"""

import json
from pathlib import Path

NOTEBOOKS_DIR = Path(__file__).resolve().parent.parent / "notebooks"
NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)

GITHUB_REPO = "https://github.com/paula785/bioanalysis"


def create_notebook(filename: str, title: str, description: str, training_code: str):
    nb_path = NOTEBOOKS_DIR / filename
    badge_url = f"https://colab.research.google.com/github/paula785/bioanalysis/blob/main/notebooks/{filename}"

    cells = [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                f"# {title}\n",
                f"[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({badge_url})\n\n",
                f"{description}\n",
            ],
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "## 1. Setup Environment on Google Colab (Free T4 GPU)\n",
                "Clone the GenomeLens repository and install requirements:\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                f"!git clone {GITHUB_REPO}.git\n",
                "%cd bioanalysis\n",
                "!pip install -q -r requirements.txt\n",
                "import torch\n",
                "print(f'CUDA Available: {torch.cuda.is_available()}')\n",
                "if torch.cuda.is_available():\n",
                "    print(f'Device Name: {torch.cuda.get_device_name(0)}')\n",
            ],
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": ["## 2. Execute Training Pipeline\n"],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [training_code],
        },
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": [
                "## 3. Download & Save Trained Model Weights\n",
                "Export weights to Google Drive or local machine:\n",
            ],
        },
        {
            "cell_type": "code",
            "execution_count": None,
            "metadata": {},
            "outputs": [],
            "source": [
                "from google.colab import files\n",
                "import os\n",
                "saved_files = os.listdir('saved_models')\n",
                "print(f'Available model artifacts: {saved_files}')\n",
            ],
        },
    ]

    notebook_json = {
        "cells": cells,
        "metadata": {
            "accelerator": "GPU",
            "colab": {"gpuType": "T4", "provenance": []},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 0,
    }

    nb_path.write_text(json.dumps(notebook_json, indent=1), encoding="utf-8")
    print(f"[SUCCESS] Generated: {nb_path}")


def build_all_notebooks():
    # 01 Classifier
    create_notebook(
        filename="01_train_sequence_classifier.ipynb",
        title="GenomeLens - Module 1: Sequence Classifier Training",
        description="Trains the 1D-CNN regulatory sequence classifier on promoters, enhancers, and splice sites with Input*Gradient saliency attribution.",
        training_code=(
            "!python scripts/train_classifier.py\n"
            "from src.models.classifier import SequenceClassifierPredictor\n"
            "predictor = SequenceClassifierPredictor()\n"
            "test_seq = 'ACATTTGCTTCTGACACAACTGTGTTCACTAGCAACCTCAAACAGACACCATGGTGCATCTGACTCCTGAGGAGAAGTCT'\n"
            "result = predictor.predict(test_seq)\n"
            "print('Prediction:', result)\n"
        ),
    )

    # 02 Mutation
    create_notebook(
        filename="02_train_mutation_predictor.ipynb",
        title="GenomeLens - Module 2: Mutation Effect Predictor Training",
        description="Trains Siamese Dual-Tower Neural Network on ClinVar human SNV benchmark variants with gene-level splitting.",
        training_code=(
            "from src.models.mutation_predictor import MutationEffectPredictor\n"
            "predictor = MutationEffectPredictor()\n"
            "ref = 'ATGGATTTATCTGCTCTTCGCGTTGAAGAAGTACAAAATGTCATTAATGCTATGCAGAAAATCTTAGAGTGTCCCATCT'\n"
            "res = predictor.predict_mutation(ref, position_1based=10, alternate_base='C')\n"
            "print('Mutation Effect Result:', res)\n"
        ),
    )

    # 03 Generator
    create_notebook(
        filename="03_train_generative_dna.ipynb",
        title="GenomeLens - Module 3: Generative DNA Engine",
        description="Fits an Order-5 Markov Chain and trains a 1D Conv-VAE on promoter sequences with Module 1 biological gatekeeping.",
        training_code=(
            "from src.models.generator import MarkovDNAGenerator\n"
            "gen = MarkovDNAGenerator(order=5)\n"
            "training_seqs = ['TATAAACGCGATCGATCGATCGATCTATAAACGCGCGCTATAAAGCGCCGATCGATC'] * 5\n"
            "gen.fit(training_seqs)\n"
            "batch = gen.generate_batch(count=5, length=200)\n"
            "for item in batch:\n"
            "    print(f\"{item['id']}: len={item['length']} gc={item['gc_content']}%\")\n"
        ),
    )

    # 04 AMR
    create_notebook(
        filename="04_evaluate_amr_card.ipynb",
        title="GenomeLens - Module 4: AMR Detector Benchmark",
        description="Benchmarks the AMR sequence alignment detector against curated NCBI AMRFinderPlus reference genes.",
        training_code=(
            "from src.models.amr_matcher import AntibioticResistanceDetector\n"
            "detector = AntibioticResistanceDetector()\n"
            "print(f'Loaded {len(detector.references)} core AMR reference models.')\n"
            "test_bacterial_contig = detector.references[0]['sequence'][:200]\n"
            "hits = detector.scan_sequence(test_bacterial_contig)\n"
            "print('Detected Hits:', hits)\n"
        ),
    )


if __name__ == "__main__":
    build_all_notebooks()
