# GenomeLens 3.1 — local research studio

GenomeLens combines a React/TypeScript interface with a local FastAPI service for
DNA classification, variant comparison, synthetic generation, AMR similarity
screening, VCF inspection, and illustrative gene landscapes.

The baseline models use synthetic training examples. Outputs are exploratory
model or comparison scores. [Evaluation and release verification](docs/evaluation.md)
describes the installed assets, benchmark format, and evidence available for each tool.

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
input**, including reverse-strand matches. The five-record collection is
illustrative and does not establish antimicrobial susceptibility.

## Architecture and development

- `src/`: biological operations, model wrappers, and shared illustrative data.
- `server/`: application composition/lifespan, capability registry, validated
  services, HTTP routes, schemas, external clients, and error handling.
- `frontend/`: feature components, CSS Modules, session context, generated API
  types, and one typed client.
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

Sequence inputs and results remain in browser memory during navigation. Only
appearance preferences are stored automatically. Explicit resolution may send a
variant identifier to Ensembl; loading a structure contacts AlphaFold. No external
service is called during startup. Request logs contain operation, elapsed time,
status, and request ID without raw sequences, VCF data, or supplied identifiers.

Published limits: classification/mutation 5,000 bases; landscape 50,000 bases and
1,000 windows; AMR 20,000 bases; VCF 1,000 records and 2 MiB; JSON request bodies
2 MiB including encoding overhead. Two expensive analyses may run concurrently
per local process, with serialized access where model state requires it. Busy,
missing-asset, invalid-input, and external-service errors have stable codes and
request IDs.

Source code is MIT licensed. Pretrained model licenses are listed in the asset
manifest and retain their separate terms. Gene sequences, feature annotations,
motif matrices, and cached biological records are illustrative unless independently
verified. See `PROJECT_REVIEW.md` for the original assessment and the implementation
verification report for the delivered changes.
