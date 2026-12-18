# GenomeLens 3.1 — local research studio

GenomeLens combines a React/TypeScript interface with a local FastAPI service for
DNA classification, variant comparison, synthetic generation, AMR similarity
screening, VCF inspection, illustrative gene landscapes, and a floating
RAG-powered AI Research Assistant.

The baseline models use synthetic training examples. Outputs are exploratory
model or comparison scores. [Evaluation and release verification](docs/evaluation.md)
describes the installed assets, benchmark format, and evidence available for each tool.

## Core Modules & Capabilities

| Module / Feature | What it does |
| --- | --- |
| **01 Classify** — Sequence Classifier & Motif Attribution | Classifies DNA into `promoter`, `enhancer`, `splice_site`, or `other` using a local 1D-CNN ensemble with bundled pretrained `HyenaDNA` promoter/enhancer models and JASPAR 2024 / vertebrate splice PWMs; computes Input × Gradient saliency, matches high-attribution motifs, and provides an interactive `5,000 bp` active-window slider. |
| **02 Compare** — Variant / Mutation Comparison | Compares reference vs. single-base SNV sequences via a Siamese Dual-Tower 1D-CNN + delta 3-mer scoring; supports optional continuous coding-frame translation (HGVS protein, Grantham distance, BLOSUM62), frame-aligned windowing, optional Nucleotide Transformer v2 delta, and local/Ensembl variant identifier resolution (`rsID`). |
| **03 Generate** — Generative DNA Engine | Samples synthetic promoter-like DNA sequences (`1–20` sequences, `100–500 bp`) from a fitted Order-5 Markov Chain with an optional 5-mer seed, automatically scores each sequence with the classifier, and exports FASTA/JSON/CSV. |
| **04 Screen** — Antibiotic Resistance Screening | Scans bacterial DNA on both forward and reverse strands against 10 public-domain NCBI AMRFinderPlus / CARD reference genes using 15-mer seeds and Biopython local pairwise alignment, separating `≥80%` gene-level hits from partial fragments and chunking contigs over `20,000 bp`. |
| **05 Inspect VCF** — VCF Batch Inspector | Validates VCF headers and 8-column records conservatively, preserves full alleles/coordinates/sample fields and `CLNSIG` annotations, flags invalid or unmapped rows without guessing coordinates, and batches large VCFs automatically. |
| **Gene Explorer & 3D Structures** | Explores 5 illustrative human gene loci (`HBB`, `TP53`, `BRCA1`, `CFTR`, `APOE`), runs sliding-window landscape scans (up to `50,000 bp` / `1,000` windows), and loads on-demand AlphaFold 3D PDB protein structures. |
| **Foundation DNA Models** | Optional local inference for **Nucleotide Transformer v2 (50M)** (`512`-dim embeddings) and **DNABERT-2 (117M)** (`768`-dim embeddings) plus zero-shot variant cosine deltas. |
| **AI Research Assistant** | Floating collapsible drawer with an offline 51-passage TF-IDF + symbol-boosted genomics RAG engine, SSE streaming via any OpenAI-compatible provider, opt-in workspace context sharing, inline source citations, and Markdown export. |

## Demos, Presentation & Project Materials

- [GenomeLens_3.1_Demo.mp4](GenomeLens_3.1_Demo.mp4) — Walkthrough demo video
- [GenomeLens_3.1_Promo.mp4](GenomeLens_3.1_Promo.mp4) and [GenomeLens_3.1_Promo_2.mp4](GenomeLens_3.1_Promo_2.mp4) — Promo videos
- [GenomeLens_3.1_Presentation.pptx](GenomeLens_3.1_Presentation.pptx) — Project presentation deck
- [PRD and Plan of Work GenomeLens (DNA Sequence Analyzer).pdf](PRD%20and%20Plan%20of%20Work%20GenomeLens%20(DNA%20Sequence%20Analyzer).pdf) — PRD and plan of work
- [docs/evaluation.md](docs/evaluation.md) — Evaluation and release verification

## Install and launch

Requirements: Python 3.10 and Node.js 22.12 or newer. The reviewed environment uses
Python 3.10.7 and Node.js 22.19.0. Run these commands from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm ci --ignore-scripts
npm run build
cd ..
.\.venv\Scripts\python.exe run.py
```

On Linux/macOS replace `.venv\Scripts\python.exe` with `.venv/bin/python`.
Windows users can subsequently use `start.bat` or `start.ps1`. The normal launcher
serves the compiled interface and API together at **http://127.0.0.1:8000**. It
opens a browser after the health check succeeds; `python run.py --no-browser`
starts the service without opening a window. Use `--port 8765` to change the port.

- Studio: `/analyze` and `/analyze/classifier`, `/mutation`, `/generator`, `/amr`, `/vcf` beneath `/analyze`
- Explorer: `/gene-explorer`
- Methods and learning: `/methods`, `/learn`
- API reference: `/api/docs`
- Process health: `/api/health`; capability readiness: `/api/readiness`
- AI Research Assistant: `/api/chat/status`, `/api/chat`, `/api/chat/stream`

A fresh checkout includes the lightweight baseline weights, bundled open-source
`HyenaDNA` promoter/enhancer models (`< 3 MB`), 10 public-domain AMR reference
genes, and 4-module evaluation reports. Large optional foundation weights
(`DNABERT-2-117M` and `Nucleotide Transformer v2 50M`) can be downloaded
explicitly via `scripts/assets.py`.

## Prepare and validate assets

```powershell
.\.venv\Scripts\python.exe scripts/assets.py validate
# Optional: fail if any reviewed asset is missing
.\.venv\Scripts\python.exe scripts/assets.py validate --strict
# Explicit network download of an optional model and its pinned source
.\.venv\Scripts\python.exe scripts/assets.py download dnabert2
.\.venv\Scripts\python.exe scripts/assets.py download foundation
```

Validation is offline. `asset-manifest.json` lists paths, hashes, provider revisions,
licenses, and preparation commands. Inference never downloads weights or model
code. The download command stages pinned provider files and checks the reviewed
fingerprints before installation. If provider packaging differs from the reviewed
container, it reports the mismatch and preserves the installed files. To track
intentionally prepared and reviewed local assets, use `scripts/assets.py record`.
`prepare-cached-code` copies only missing Python files from the pinned
revision already present in a local Hugging Face cache.

The small illustrative AMR database can be reconstructed with
`python scripts/download_data.py`. Historical synthetic baseline training commands
are listed in the manifest. They require the optional `requirements-training.txt`
dependencies and produce new model versions and hashes; they are not necessary
for launching the studio. This release does not retrain existing assets.

## Workflows and interpretation

1. Choose a tool and an illustrative example, or paste/upload `.fasta`/`.fa`/`.fna`,
   `.fastq`/`.fq`, `.gb`/`.gbk`/`.genbank`, `.vcf`, or compressed `.gz`/`.bgz`/`.zip`
   archives directly in the browser.
2. Select one record from multi-record FASTA, FASTQ, or GenBank files. Records are never joined.
3. Inspect the live A/C/G/T/N composition bar and top 3-mers, and review invalid
   characters before explicitly replacing them with `N`. Formatting removes whitespace
   and normalizes case; it does not silently delete characters.
4. Any-size inputs are supported cleanly without truncation: classification uses an
   interactive active-window slider (`5,000 bp`), mutation comparison uses a
   frame-preserving centered window (restoring full-sequence base and codon numbers),
   AMR scans overlapping `20,000 bp` contig chunks with cancel/progress support, and
   large VCFs run in header-preserving batches.
5. Inspect model scores, sequence context, provenance, and warnings. Input changes
   mark an existing result as stale. Export JSON, CSV, or generated FASTA when needed.

Held-out local human benchmark generation and evaluation:

```powershell
.\.venv\Scripts\python.exe scripts/build_human_benchmarks.py
```

Variant comparison uses sequence evidence by default. Enable **continuous coding
sequence** and supply its start when you have a continuous coding sequence. Ambiguous
or incomplete codons receive an indeterminate consequence. The comparison result
reports its scoring method and the raw model output when available. Cached resolver
annotations and population frequencies are illustrative. Editing the variant input
or identifier supersedes a pending lookup.

VCF inspection preserves full alleles, coordinates, headers, and sample fields in
JSON, with a reason for invalid rows. Genomic scoring requires an exact,
reference-checked, deployment-owned assembly/transcript mapping. The bundled
application inspects records and marks unmapped rows unsupported for scoring.
CLNSIG is displayed as an input annotation. The 2 MiB transport limit includes
the complete UTF-8 JSON body, including escaped VCF tabs and line breaks.

AMR identity is exact nucleotide matches divided by alignment columns including
gaps. Gene-level hits require at least 80% reference coverage; fragments are listed
separately. Displayed hit coordinates are **1-based inclusive in the original
input**, including reverse-strand matches. The ten-record collection is
illustrative and does not establish antimicrobial susceptibility.

## AI Research Assistant & Genomics RAG

GenomeLens includes a floating, collapsible **AI Assistant** drawer (bottom-right
button across all studio routes) backed by a local genomics Retrieval-Augmented
Generation (RAG) engine and any OpenAI-compatible chat completions provider:

- **Local Genomics RAG (`51` passages):** `src/rag.py` indexes `DISEASE_KNOWLEDGE_BASE`
  dossiers, full gene catalog loci and annotations (`HBB`, `TP53`, `BRCA1`, `CFTR`,
  `APOE`), JASPAR 2024 transcription factor PWMs, AMR reference genes,
  `docs/evaluation.md`, and `data/knowledge/genomics_reference.json` using
  `scikit-learn` TF-IDF cosine similarity with biological symbol boosting.
- **Chat UX & Privacy Controls:** Supports Server-Sent Events streaming
  (`/api/chat/stream`), safe Markdown and DNA/code blocks with copy buttons,
  context-aware starter prompt chips, expandable **Sources** citations,
  **Stop / Clear / Export Markdown** controls, session-memory-only history, and an
  explicit **Include active analysis** toggle showing what workspace summary is
  shared.
- **Provider Configuration:** Copy `.env.example` to `.env` (gitignored and loaded
  exclusively on the FastAPI backend) and set:
  ```ini
  GENOMELENS_AI_API_KEY=your-api-key-here
  GENOMELENS_AI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
  GENOMELENS_AI_MODEL=gemini-3.5-flash-lite
  GENOMELENS_AI_TIMEOUT_SECONDS=45
  ```
  Outputs are exploratory research explanations and are not clinical diagnoses.

## REST API Overview

| Category | Endpoints |
| --- | --- |
| **Analysis** | `POST /api/validate`, `/api/classify`, `/api/scan`, `/api/mutation`, `/api/generate`, `/api/amr`, `/api/vcf/batch` |
| **Foundation Models** | `POST /api/foundation/embed`, `/api/foundation/delta`, `/api/dnabert2/embed`, `/api/dnabert2/delta` |
| **AI Assistant** | `GET /api/chat/status`, `POST /api/chat`, `POST /api/chat/stream` |
| **External Records** | `POST /api/resolve/variant`, `GET /api/structure/{accession}`, `GET /api/structure/pdb/{accession}` |
| **Metadata & Reference** | `GET /api/health`, `/api/readiness`, `/api/examples`, `/api/model-card`, `/api/diseases`, `/api/genes`, `/api/genes/{symbol}`, `/api/genome/info` |

## Architecture and development

- `src/`: biological operations, model wrappers, local genomics RAG (`src/rag.py`),
  and shared illustrative data (`data/knowledge/genomics_reference.json`).
- `server/`: application composition/lifespan, capability registry, validated
  services, AI chat + RAG service (`server/chat.py`, `server/routes/chat.py`),
  HTTP routes, schemas, external clients, and error handling.
- `frontend/`: feature components (including `features/AiChat.tsx`), CSS Modules,
  session context, generated API types, and one typed client.
- `app/` and `web/`: historical Streamlit and static prototypes. Use `run.py` for
  the supported React/FastAPI studio. PROJECT_REVIEW.md and IMPLEMENTATION_REPORT.md
  describe earlier versions.

Development runs two local processes:

```powershell
.\.venv\Scripts\python.exe -m uvicorn server.main:app --host 127.0.0.1 --port 8000
# In another terminal
cd frontend
npm run dev
```

Vite proxies `/api` to port 8000. The server binds to loopback. Set
`GENOMELENS_ORIGINS` to a comma-separated list of explicitly allowed development
origins if using a different local port; production requests are same-origin.

After editing request/response schemas:

```powershell
.\.venv\Scripts\python.exe scripts/export_openapi.py
cd frontend
npm run api:generate
npm run api:check
```

Schema export does not initialize models or start a server. CI separately checks
that the saved OpenAPI document and generated TypeScript types are current.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests/ -q
# Explicit real-model integration checks, using prepared local assets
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

The default Python suite uses offline service fixtures and skips real-weight tests.
Browser tests start an explicitly marked fixture server on port 8766 and cover the
complete workflows, export contents, keyboard dialogs, input preservation, hostile
text, six viewport/theme combinations, and automated accessibility checks. This
fixture server is never used by the production launcher. To reuse an existing
compatible Chromium install, set `PLAYWRIGHT_EXECUTABLE_PATH` to its executable.
CI installs the browser version expected by the lockfile.

## Data, resource limits, and operations

Sequence inputs, analysis results, and AI chat messages remain in browser session
memory during navigation. Only appearance preferences are stored automatically.
Explicit resolution may send a variant identifier to Ensembl; loading a structure
contacts AlphaFold; sending an AI chat message queries the configured
OpenAI-compatible provider with retrieved local RAG passages and opt-in workspace
context. No external service is called during startup. Request logs contain
operation, elapsed time, status, and request ID without raw sequences, VCF data,
chat prompts, or supplied identifiers.

Published limits: classification/mutation 5,000 bases; landscape 50,000 bases and
1,000 windows; AMR 20,000 bases; VCF 1,000 records and 2 MiB; JSON request bodies
2 MiB including encoding overhead; AI chat 24 messages per request, 4,000 chars per
message, and 6,000 chars workspace context. Two expensive analyses may run concurrently
per local process, with serialized access where model state requires it. Busy,
missing-asset, invalid-input, and external-service errors have stable codes and
request IDs.

Source code is MIT licensed. Pretrained model licenses are listed in the asset
manifest and retain their separate terms. Gene sequences, feature annotations,
motif matrices, and cached biological records are illustrative unless independently
verified. See `PROJECT_REVIEW.md` for the original assessment and the implementation
verification report for the delivered changes.
