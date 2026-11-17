# GenomeLens 3.1 implementation and verification

Delivered on 15 October 2026 for local research and education. This assessment
covers the current working directory, including the pre-existing uncommitted work.
The migration builds on that work and preserves the installed model weights.

## Updated assessment

**Software quality: 8/10 for a local research studio.** This is an engineering
judgment supported by the checks below, rather than a certification or biological
benchmark score.

| Dimension | Assessment | Evidence |
| --- | --- | --- |
| UI/UX | 8/10 | Consistent React workspace, responsive navigation, explicit input states, linked sequence inspection, exports, keyboard dialogs, both themes. |
| Architecture | 8/10 | Separate API routers/services/configuration/external clients; application-owned model registry; generated frontend contracts. |
| Code quality | 8/10 | Strict TypeScript, reusable controls and feature components, CSS Modules, readable formatting, lint and schema-drift checks. |
| Reliability | 8/10 | Regression coverage, real local model integration, explicit missing-asset failures, request/work bounds, safe text rendering, reproducible frontend install. |
| Scientific validation | 3/10 | Existing synthetic baseline training and heuristic scoring; independent biological evaluation remains outside this release. |

## Delivered experience

- Main navigation: Overview, Analyze, Gene Explorer, Methods & Models, and About.
  Existing page URLs remain served, including the learning-page alias.
- Direct analysis links: `/analyze/classifier`, `/analyze/mutation`,
  `/analyze/generator`, `/analyze/amr`, and `/analyze/vcf`.
- Desktop input/results panels, a mobile navigation dialog, light/dark themes,
  consistent controls, status messages, and accessible form labels.
- FASTA record selection preserves separate sequences. Invalid bases require an
  explicit replacement preview. Inputs survive failed requests and navigation;
  editing inputs marks previous results stale.
- Results include summaries, sequence evidence, method/provenance/limitations, and
  JSON/CSV export. Generated sequences also support FASTA downloads.
- Saliency inspection links the base selector and region table to sequence
  context. Landscape tables link selected windows to their sequence and scores.
- The reference structure viewer is bundled locally, deferred until requested,
  and accompanied by an AlphaFold fallback link.
- Only appearance preferences are persisted automatically. Sequence drafts and
  results remain in memory until reload/closure or explicit export.

## Correctness and architecture

- Unchanged mutations now return the complete API shape. Codon consequences
  require explicit continuous coding context, and scoring windows retain the
  actual mutation position.
- Variant resolution consumes the documented response fields and validates its
  cached reference context. Unsupported deletions and inconsistent cached records
  cannot silently populate SNV analysis inputs.
- VCF inspection preserves complete alleles, chromosome positions, and input
  annotations. Unknown loci never become demo genes. Scoring requires an exact,
  reference-checked, deployment-owned mapping; none are bundled by default.
- VCF rows have `scored`, `unsupported`, or `invalid` status, reasons, and nullable
  unavailable outputs. CLNSIG input never overrides a model score.
- AMR identity counts exact matches over alignment columns including gaps. Gene
  hits require 80% reference coverage; fragments remain separate. Reverse-strand
  coordinates refer to the original input using 1-based inclusive ranges.
- HTTP routes use validated services. The application lifespan owns independent
  baseline loading; optional models load under per-model locks on first use.
- Missing assets disable the associated capability. Random initialized models
  and invented generator confidence values are not served as valid inference.
- API failures have stable codes, messages, optional field details, and request
  IDs. `/api/readiness` exposes actual capability state and configured limits.
- Request bodies and analysis work are bounded, expensive operations have a
  two-slot process limit, and configured CORS origins replace the wildcard.
- Logs record route templates, duration, status, and request ID without raw
  sequence/VCF inputs. The production launcher disables raw HTTP access logging.
- Shared biological definitions are centralized for the main app and legacy
  Streamlit adapter. Model cards identify synthetic training and illustrative data.

## Verification results

| Check | Result |
| --- | --- |
| Python regression plus real local model suite | **98 passed**, one optional acceleration warning |
| Frontend unit tests | **4 passed** |
| Browser acceptance tests | **15 passed** |
| Accessibility | No serious or critical axe findings in checked pages/states |
| Responsive layouts | No page-level overflow at 390, 768, and 1440 px in either theme |
| TypeScript type checking and ESLint | Passed |
| Prettier and Python formatting | Passed; Python consistency checked over 55 files |
| Production Vite build | Passed |
| Saved OpenAPI and generated TypeScript drift | Passed |
| Clean frontend install from lockfile | Passed with offline package cache |
| Asset hashes | All six installed capability groups validated offline |
| Python dependency consistency | `pip check`: no broken requirements |
| Python compilation and Git whitespace checks | Passed |
| Real application startup | Passed; four baseline engines ready, optional foundation models on demand |

Browser tests exercise classification, resolver-to-mutation inputs, coding-frame
consequences, generation/FASTA export, AMR, VCF, gene scanning, stale states, FASTA
dialogs, failures, and literal hostile-text rendering. Layout/accessibility checks
cover all main pages across the six viewport/theme combinations, plus populated
results and the record-selection dialog. The optional viewer test verifies lazy
loading and external-service failure fallback.

Browser fixtures are explicitly marked test services, separate from the production
launcher. They provide deterministic UI results. The opt-in Python integration
suite additionally exercises the real baseline API workflow and both installed
foundation-model wrappers with model downloads disabled.

## Reproducibility and use

- Runtime and development direct dependencies are pinned, with a frontend
  lockfile. `npm ci --ignore-scripts` reproduces the compiled interface setup.
- `asset-manifest.json` records reviewed file fingerprints, provenance, licenses,
  and provider revisions. Validation is offline; optional provider downloads are
  explicit commands. Missing provider Python source was prepared from the already
  cached pinned revisions without replacing weights.
- Inference uses local weights and local model code. Importing the API or
  exporting its schema does not initialize models or access external services.
- The Windows launchers and `run.py` use version 3.1 and the correct `/api/docs`
  URL. The launcher waits for health before optionally opening a browser.
- CI is configured for Python checks, formatting, schema drift, frontend checks,
  production builds, and browser acceptance. The GitHub-hosted workflow itself
  has not been executed from this working directory.

The completed real app is available at [local port 8765](http://127.0.0.1:8765/)
while its preview process is running. Normal subsequent launches use `start.bat`,
`start.ps1`, or `python run.py` on port 8000. The README contains installation,
asset preparation, development, and verification commands.

Visual verification artifacts are under `artifacts/ui/` and browser reports under
`frontend/playwright-report/`. Screenshots from automated browser tests use their
explicit fixture service; the open preview uses actual installed baseline assets.

## Remaining limits

- No retraining or independent biological benchmarking was performed. Recorded
  synthetic-run metrics do not validate the final served heuristic, biological
  activity, or clinical predictions.
- No verified genomic assembly/transcript mapping set is bundled. General VCF
  imports are deliberately inspectable but unscored.
- Live availability of Ensembl and AlphaFold was not used as an acceptance
  dependency; cached resolution and external-service failure paths were tested.
- A fresh Python environment and provider weight downloads were not provisioned
  again. The pinned Python environment, dependency consistency, missing-asset
  behavior, clean frontend installation, and actual launcher were checked locally.
- Browser verification used installed Chromium on Windows. Other browser engines
  and the configured Linux CI runner have not been exercised in this session.
- The build reports an `eval` warning in the deferred third-party 3Dmol bundle.
  DNABERT-2 reports that Triton is unavailable and uses its PyTorch attention path.
  Both checks complete successfully; these are dependency/performance follow-ups.
- This is a local single-user release. Public service deployment, accounts,
  durable job storage, and clinical use remain outside its scope.
