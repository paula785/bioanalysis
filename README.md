# GenomeLens: Open-Source DNA Sequence Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python)](https://python.org)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0%2B-EE4C2C.svg?logo=pytorch)](https://pytorch.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28%2B-FF4B4B.svg?logo=streamlit)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/paula785/bioanalysis)

**GenomeLens** is an open-source computational biology and deep learning platform for biological sequence analysis. It unites four interconnected modules in a unified, modern web studio:

1. **Regulatory Sequence Classifier**: 1D-CNN predicting Promoter, Enhancer, Splice Site, or Genomic Background, accompanied by **Input × Gradient Saliency Heatmaps** highlighting transcription factor binding sites.
2. **Mutation Effect Predictor**: Siamese dual-tower representation model assessing the deleteriousness of Single Nucleotide Variants (SNVs) against wild-type genomic context.
3. **Generative DNA Engine**: Order-5 Markov Chain & 1D Convolutional VAE synthesizing biologically valid promoters with realistic k-mer syntax, gated by Module 1 verification.
4. **Antimicrobial Resistance (AMR) Detector**: Local alignment and k-mer surveillance engine scanning bacterial contigs against curated public-domain NCBI AMRFinderPlus reference genes.

---

## Architecture Overview

```
                      Raw DNA Sequence / FASTA
                                 │
                                 ▼
                     IUPAC Validation & Sanitizer
                                 │
         ┌───────────────────────┼───────────────────────┐
         ▼                       ▼                       ▼
   [Module 1]              [Module 2]              [Module 3]
Sequence Classifier   Mutation Effect Predictor   Generative DNA
   1D-CNN (Motifs)       Siamese Dual-Tower      Order-5 Markov
         │                       │                       │
         ▼                       ▼                       ▼
  Saliency Heatmap      Pathogenicity & Diff     Synthetic Promoters
  (TATA, AP-1, CpG)     (Ref vs Alt Context)    (Scored by Module 1)
                                                         │
         ┌───────────────────────────────────────────────┘
         ▼
   [Module 4]
AMR Resistance Detector
NCBI AMRFinderPlus Core
         │
         ▼
Locus Map & Drug Class
```

---

## Quickstart Guide

### 1. Clone & Set Up Environment
```bash
git clone https://github.com/paula785/bioanalysis.git
cd bioanalysis

# Create virtual environment (recommended)
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

### 2. Launch the Streamlit Web Studio
```bash
streamlit run app/Home.py
```
Open your browser to `http://localhost:8501`.

---

## The Four Analysis Modules

| # | Module | Input | Architecture | Outputs |
|---|---|---|---|---|
| **1** | **Sequence Classifier** | DNA Sequence (A, C, G, T, N) | 3-Layer 1D-CNN + Global Pooling | Class (Promoter, Enhancer, Splice Site, Other), Confidence, **Saliency Attribution Heatmap** |
| **2** | **Mutation Predictor** | Sequence + 1-based Position + Alt Base | Siamese Dual-Tower 1D-CNN | Pathogenicity Score $[0, 1]$, Verdict (Pathogenic/Benign/VUS), Flanking Diff |
| **3** | **Generative DNA** | Target type, Length ($L$), Count ($N$) | Order-5 Markov Chain + 1D Conv-VAE | Synthetic sequences, GC/k-mer distribution, **Module 1 verification score** |
| **4** | **Resistance Detector** | Bacterial DNA or FASTA contig | K-mer index + Smith-Waterman Local Alignment | AMR Gene hits, WHO antibiotic class, Identity %, Locus coordinates |

---

## Google Colab Cloud Training Notebooks

Train models on free cloud GPUs (NVIDIA T4) using standalone Jupyter notebooks:

| Notebook | Focus | Open In Colab |
|---|---|---|
| `01_train_sequence_classifier.ipynb` | Train 1D-CNN on regulatory benchmark sequences | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/paula785/bioanalysis/blob/main/notebooks/01_train_sequence_classifier.ipynb) |
| `02_train_mutation_predictor.ipynb` | Train Siamese network on ClinVar SNV benchmark | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/paula785/bioanalysis/blob/main/notebooks/02_train_mutation_predictor.ipynb) |
| `03_train_generative_dna.ipynb` | Fit Markov model & Conv-VAE on human promoters | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/paula785/bioanalysis/blob/main/notebooks/03_train_generative_dna.ipynb) |
| `04_evaluate_amr_card.ipynb` | Benchmark AMR detector on known bacterial contigs | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/paula785/bioanalysis/blob/main/notebooks/04_evaluate_amr_card.ipynb) |

---

## Automated Test Suite

Run the comprehensive unit test suite covering IUPAC validation, sequence encoding, and all 4 biological modules:
```bash
python -m pytest tests/ -v
```
**Status: 21/21 Unit Tests Passing.**

---

## Open-Source Datasets & Legal Compliance

- **NCBI AMRFinderPlus**: Public Domain (US Government Work). Used for bacterial antimicrobial resistance surveillance.
- **NCBI ClinVar**: Public Domain (NIH/NLM). Curated human clinical genomic variation.
- **Genomic Benchmarks**: Open Access (CC-BY). Standardized non-coding regulatory sequences.

---

## Licence

This project is licensed under the permissive **MIT License** — see the [LICENSE](LICENSE) file for details.
