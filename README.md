<div align="center">

# 🧬 GenomeLens 3.1

**Local DNA Sequence Intelligence & Bioinformatics Research Studio**

[![Studio checks](https://github.com/paula785/bioanalysis/actions/workflows/ci.yml/badge.svg)](https://github.com/paula785/bioanalysis/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![React TypeScript](https://img.shields.io/badge/Frontend-React%20%2B%20TypeScript-61DAFB?logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![PyTorch](https://img.shields.io/badge/Models-PyTorch-EE4C2C?logo=pytorch&logoColor=white)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

[Features](#core-modules--capabilities) · [Screenshots](#studio-preview) · [Demos](#demos--project-materials) · [Quick Start](#quick-start) · [AI Assistant](#ai-research-assistant--genomics-rag) · [Architecture](#architecture) · [API](#rest-api-overview) · [Verification](#development--verification)

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/overview-1440-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/images/overview-1440-light.png" />
  <img alt="GenomeLens 3.1 Overview Workspace" src="docs/images/overview-1440-light.png" width="100%" />
</picture>

</div>

> [!NOTE]
> **Research & Exploration Scope:** GenomeLens combines a React/TypeScript interface with a local FastAPI service for exploratory DNA analysis. Baseline models use synthetic training examples, and outputs are uncalibrated exploratory model or comparison scores—**not clinical diagnostics**. See [Evaluation & Release Verification](docs/evaluation.md) for installed assets, benchmark methodology, and evidence boundaries.

---

## Core Modules & Capabilities

| Module / Feature | Description |
| --- | --- |
| **01 Classify** — Sequence Classifier & Motif Attribution | Classifies DNA into `promoter`, `enhancer`, `splice_site`, or `other` via a local 1D-CNN ensemble with bundled pretrained `HyenaDNA` promoter/enhancer models and JASPAR 2024 / vertebrate splice PWMs; computes Input × Gradient saliency, matches high-attribution motifs, and includes an interactive `5,000 bp` active-window slider. |
| **02 Compare** — Variant / Mutation Comparison | Compares reference vs. single-nucleotide variants (SNVs) using a Siamese Dual-Tower 1D-CNN + delta 3-mer scoring; supports continuous coding-frame translation (HGVS protein notation, Grantham distance, BLOSUM62), frame-aligned windowing, optional Nucleotide Transformer v2 delta, and local/Ensembl `rsID` resolution. |
| **03 Generate** — Generative DNA Engine | Samples synthetic promoter-like DNA sequences (`1–20` sequences, `100–500 bp`) from a fitted Order-5 Markov Chain with an optional 5-mer seed, scores each generated sequence automatically, and exports FASTA, JSON, or CSV. |
| **04 Screen** — Antibiotic Resistance Screening | Scans bacterial DNA on both forward (`+`) and reverse (`-`) strands against 10 public-domain NCBI AMRFinderPlus / CARD reference genes using 15-mer seeds and Biopython local pairwise alignment, separating `≥80%` gene-level hits from partial fragments and chunking contigs over `20,000 bp`. |
| **05 Inspect VCF** — VCF Batch Inspector | Validates VCF headers and 8-column variant records conservatively, preserves full alleles, coordinates, sample fields, and `CLNSIG` input annotations, flags invalid or unmapped rows without guessing coordinates, and processes large files in header-preserving batches. |
| **Gene Explorer & 3D Structures** | Explores 5 illustrative human gene loci (`HBB`, `TP53`, `BRCA1`, `CFTR`, `APOE`), runs sliding-window landscape scans (up to `50,000 bp` / `1,000` windows), and loads on-demand AlphaFold 3D PDB protein structures. |
| **Foundation DNA Models** | Optional local inference for **Nucleotide Transformer v2 (50M)** (`512`-dim embeddings) and **DNABERT-2 (117M)** (`768`-dim embeddings) plus zero-shot embedding cosine deltas. |
| **AI Research Assistant** | Floating collapsible drawer powered by an offline `51`-passage TF-IDF + symbol-boosted genomics RAG engine, SSE streaming over any OpenAI-compatible endpoint, opt-in active workspace context sharing, expandable citations, and Markdown export. |

---

## Studio Preview

<table>
  <tr>
    <td width="50%" align="center">
      <strong>Analysis Workspace</strong><br />
      <sub>5 focused tools · live composition bar · saliency &amp; motif inspection</sub><br /><br />
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/images/studio-1440-dark.png" />
        <source media="(prefers-color-scheme: light)" srcset="docs/images/studio-1440-light.png" />
        <img alt="GenomeLens Analysis Workspace" src="docs/images/studio-1440-light.png" width="100%" />
      </picture>
    </td>
    <td width="50%" align="center">
      <strong>Gene Explorer</strong><br />
      <sub>Illustrative gene loci · sliding-window landscape · AlphaFold 3D viewer</sub><br /><br />
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/images/explorer-1440-dark.png" />
        <source media="(prefers-color-scheme: light)" srcset="docs/images/explorer-1440-light.png" />
        <img alt="GenomeLens Gene Explorer" src="docs/images/explorer-1440-light.png" width="100%" />
      </picture>
    </td>
  </tr>
</table>

---

## Demos & Project Materials

| Resource | Purpose |
| --- | --- |
| [GenomeLens_3.1_Demo.mp4](GenomeLens_3.1_Demo.mp4) | End-to-end walkthrough demo video |
| [GenomeLens_3.1_Promo.mp4](GenomeLens_3.1_Promo.mp4) | Studio promotional overview video |
| [GenomeLens_3.1_Promo_2.mp4](GenomeLens_3.1_Promo_2.mp4) | Extended feature promo video |
| [GenomeLens_3.1_Presentation.pptx](GenomeLens_3.1_Presentation.pptx) | Project presentation slide deck |
| [PRD & Plan of Work (PDF)](PRD%20and%20Plan%20of%20Work%20GenomeLens%20%28DNA%20Sequence%20Analyzer%29.pdf) | Product Requirements Document & work plan |
| [docs/evaluation.md](docs/evaluation.md) | 4-module held-out benchmarks & release checks |

---

## Quick Start

**Prerequisites:** Python `3.10+` and Node.js `22.12+` *(reviewed on Python `3.10.7` and Node.js `22.19.0`)*.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

cd frontend
npm ci --ignore-scripts
npm run build
cd ..

.\.venv\Scripts\python.exe run.py
```

> [!TIP]
> - **Linux / macOS:** Replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.
> - **Windows shortcuts:** After setup, launch anytime using `start.bat` or `start.ps1`.
> - **Launcher flags:** Serves both UI and API at **http://127.0.0.1:8000** and opens your browser automatically. Pass `--no-browser` to run headless or `--port 8765` to change the port.

### Studio Routes

| Route | View / Purpose |
| --- | --- |
| `/` | Studio overview, workflow cards, and live engine readiness |
| `/analyze` (`classifier`, `mutation`, `generator`, `amr`, `vcf`) | 5-module sequence analysis workbench |
| `/gene-explorer` | Illustrative gene catalog, landscape scanner, and 3D structures |
| `/methods` · `/learn` | Methods, model cards, evaluation metrics, and learning guides |
| `/api/docs` | Interactive OpenAPI / Swagger UI |
| `/api/health` · `/api/readiness` | Process health and per-engine readiness status |

---

## AI Research Assistant & Genomics RAG

GenomeLens includes a floating, collapsible **AI Assistant** drawer available on every route, combining a local genomics Retrieval-Augmented Generation (RAG) engine with any OpenAI-compatible `/chat/completions` provider:

- **Offline Local RAG (`51` passages):** `src/rag.py` indexes `DISEASE_KNOWLEDGE_BASE` dossiers, gene catalog loci (`HBB`, `TP53`, `BRCA1`, `CFTR`, `APOE`), JASPAR 2024 PWMs, AMR reference genes, `docs/evaluation.md`, and `data/knowledge/genomics_reference.json` using `scikit-learn` TF-IDF cosine similarity with biological symbol boosting.
- **Interactive Chat & Privacy Controls:** Supports Server-Sent Events streaming (`/api/chat/stream`), safe Markdown + copyable DNA/code blocks, context-aware starter prompts, expandable **Sources** citations, **Stop / Clear / Export Markdown** actions, session-memory-only history, and an opt-in **Include active analysis** toggle.

To enable the assistant, copy `.env.example` to `.env` (gitignored and loaded exclusively by the backend) and configure your provider:

```ini
GENOMELENS_AI_API_KEY=your-api-key-here
GENOMELENS_AI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
GENOMELENS_AI_MODEL=gemini-3.5-flash-lite
GENOMELENS_AI_TIMEOUT_SECONDS=45
```

---

## Model Assets & Optional Foundation Weights

A fresh checkout includes the lightweight baseline weights, bundled open-source `HyenaDNA` promoter/enhancer models (`< 3 MB`), 10 public-domain AMR reference genes, and 4-module evaluation reports. Inference **never** downloads model weights or remote code automatically.

| Asset Group | Included by Default | Purpose |
| --- | --- | --- |
| Baseline CNNs, Markov table & `HyenaDNA` (`< 3 MB`) | Yes | Modules 1–3 inference & saliency |
| 10 NCBI AMRFinderPlus / CARD genes | Yes | Module 4 AMR alignment |
| `DNABERT-2-117M` (`Apache-2.0`) | Optional (`download dnabert2`) | 768-dim embeddings & variant deltas |
| `Nucleotide Transformer v2 50M` (`CC BY-NC-SA 4.0`) | Optional (`download foundation`) | 512-dim embeddings & variant deltas |

```powershell
# Offline SHA-256 verification against asset-manifest.json
.\.venv\Scripts\python.exe scripts/assets.py validate
.\.venv\Scripts\python.exe scripts/assets.py validate --strict

# Explicit pinned download of optional large foundation weights
.\.venv\Scripts\python.exe scripts/assets.py download dnabert2
.\.venv\Scripts\python.exe scripts/assets.py download foundation
```

Other asset utilities in `scripts/`:
- `scripts/assets.py record` — track intentionally prepared and reviewed local assets.
- `scripts/assets.py prepare-cached-code` — copy missing Python files from a pinned revision already in the local Hugging Face cache.
- `scripts/download_data.py` — reconstruct the illustrative AMR reference database.

---

## Architecture

```mermaid
flowchart LR
  UI["React + TypeScript Studio (frontend/)"] -->|"REST JSON & SSE"| API["FastAPI App (server/main.py)"]
  UI -->|"In-browser FASTA/FASTQ/GenBank/VCF & .gz/.zip"| UI
  API --> Reg["ModelRegistry & Concurrency Slots"]
  API --> Svc["AnalysisService (server/services.py)"]
  API --> Chat["AI Chat + RAG Service (server/chat.py)"]
  Svc --> Src["Core Models & Bio Ops (src/)"]
  Chat --> RAG["GenomicsKnowledgeBase (51 TF-IDF Passages)"]
  API -.->|"On-demand rsID lookup"| Ensembl["Ensembl REST API"]
  API -.->|"On-demand 3D PDB proxy"| AlphaFold["EBI AlphaFold"]
  Chat -.->|"Configured LLM requests"| LLM["OpenAI-Compatible Provider"]
```

- `src/` — biological operations, PyTorch/Markov/AMR/foundation model wrappers, local genomics RAG (`src/rag.py`), and shared illustrative data (`data/knowledge/genomics_reference.json`).
- `server/` — FastAPI lifespan, thread-safe capability registry (`server/registry.py`), validated services, AI chat + RAG service (`server/chat.py`), typed schemas, and error handling.
- `frontend/` — React feature components (`Analyze.tsx`, `Explorer.tsx`, `AiChat.tsx`, `StructureViewer.tsx`), CSS Modules, session state, generated OpenAPI types, and typed API client.
- `scripts/` — asset validation/downloading, synthetic baseline training (`requirements-training.txt`), held-out human benchmark builder, model evaluation, latency benchmarking, and OpenAPI schema export.
- `app/` & `web/` — archived Streamlit and static HTML/JS prototypes (`PROJECT_REVIEW.md` and `IMPLEMENTATION_REPORT.md` document earlier iterations).

---

<details>
<summary><strong>Workflow Details &amp; Scientific Interpretation</strong></summary>

1. **Multi-format & compressed ingestion:** Paste or upload `.fasta`/`.fa`/`.fna`, `.fastq`/`.fq`, `.gb`/`.gbk`/`.genbank`, `.vcf`, or `.gz`/`.bgz`/`.zip` archives directly in the browser. Multi-record files let you pick one record at a time without concatenating records.
2. **Explicit sequence hygiene:** Inspect the live A/C/G/T/N composition bar and top 3-mers, review 1-based invalid character positions, and explicitly replace invalid characters with `N`. Formatting strips whitespace and normalizes case without silently deleting bases.
3. **Any-size input handling:** Classification uses an interactive `5,000 bp` active-window slider; variant comparison uses a frame-preserving centered window (restoring full-sequence base and codon numbers); AMR scans overlapping `20,000 bp` contig chunks with progress/cancel controls; large VCFs run in header-preserving batches.
4. **Variant comparison:** Uses sequence evidence by default; enable **continuous coding sequence** and supply its 1-based start to compute codon/HGVS protein consequences, Grantham distance, and BLOSUM62 score (ambiguous/incomplete codons report indeterminate). Editing the variant or identifier supersedes any pending resolver lookup.
5. **VCF inspection:** Preserves full alleles, coordinates, headers, and sample fields in JSON, flagging invalid rows with explicit reasons and marking unmapped rows unsupported for genomic scoring. `CLNSIG` is displayed strictly as an input annotation.
6. **AMR screening:** Identity equals exact nucleotide matches divided by alignment columns (including gaps). Gene-level hits require `≥80%` reference coverage; fragments are listed separately. Coordinates are **1-based inclusive in the original input**, including reverse-strand matches.
7. **Held-out local human benchmark generation & evaluation:**
   ```powershell
   .\.venv\Scripts\python.exe scripts/build_human_benchmarks.py
   ```

</details>

<details id="rest-api-overview">
<summary><strong>REST API Overview</strong></summary>

| Category | Endpoints |
| --- | --- |
| **Analysis** | `POST /api/validate`, `/api/classify`, `/api/scan`, `/api/mutation`, `/api/generate`, `/api/amr`, `/api/vcf/batch` |
| **Foundation Models** | `POST /api/foundation/embed`, `/api/foundation/delta`, `/api/dnabert2/embed`, `/api/dnabert2/delta` |
| **AI Assistant** | `GET /api/chat/status`, `POST /api/chat`, `POST /api/chat/stream` |
| **External Records** | `POST /api/resolve/variant`, `GET /api/structure/{accession}`, `GET /api/structure/pdb/{accession}` |
| **Metadata & Reference** | `GET /api/health`, `/api/readiness`, `/api/examples`, `/api/model-card`, `/api/diseases`, `/api/genes`, `/api/genes/{symbol}`, `/api/genome/info` |

</details>

<details id="development--verification">
<summary><strong>Development &amp; Verification</strong></summary>

Run backend and frontend dev servers in two terminals (Vite proxies `/api` to port `8000`; set `GENOMELENS_ORIGINS` for custom dev origins):

```powershell
.\.venv\Scripts\python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8000
# In another terminal
cd frontend
npm run dev
```

Regenerate TypeScript API types after editing Pydantic schemas:

```powershell
.\.venv\Scripts\python.exe scripts/export_openapi.py
cd frontend
npm run api:generate
npm run api:check
```

Run the full verification suite:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests/ -q
# Real-weight integration checks using prepared local assets
.\.venv\Scripts\python.exe -m pytest tests/ --run-models -q
.\.venv\Scripts\python.exe scripts/export_openapi.py --check

cd frontend
npm run lint
npm run typecheck
npm run test
npm run build
npx playwright install chromium
npm run test:e2e
```

</details>

<details>
<summary><strong>Privacy, Resource Limits &amp; Concurrency</strong></summary>

- **Local-first privacy:** Sequence inputs, analysis results, and AI chat messages stay in browser session memory during navigation; only theme preference is persisted automatically. Startup makes **zero** external network calls. External calls happen only on explicit variant resolution (Ensembl), 3D structure loading (AlphaFold), or AI chat requests (configured OpenAI-compatible endpoint).
- **Safe logging:** Server logs record operation, elapsed time, status, and request ID without raw sequences, VCF payloads, chat prompts, or supplied identifiers.
- **Published limits:** Classification / mutation `5,000` bases; landscape `50,000` bases & `1,000` windows; AMR `20,000` bases; VCF `1,000` records & `2 MiB`; JSON request bodies `2 MiB` including encoding overhead; AI chat `24` messages/request, `4,000` chars/message, and `6,000` chars workspace context.
- **Concurrency:** Up to `2` expensive analyses run concurrently per local process with per-model locks and structured error codes (`429 analysis_busy`, `503 model_unavailable`, etc.).

</details>

---

## License

Source code is released under the [MIT License](LICENSE). Pretrained model weights retain their own separate licenses listed in [`asset-manifest.json`](asset-manifest.json). Gene sequences, feature annotations, motif matrices, and cached biological records are illustrative unless independently verified.
