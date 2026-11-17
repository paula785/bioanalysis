# GenomeLens project assessment

Reviewed: 15 October 2026. Scope: the current working directory, including uncommitted additions and edits. Application and model source files were not changed during this review.

## Rating

**Overall: 6/10 in its current state.** GenomeLens is a substantial educational and research prototype with functioning local inference. Its scientific validation, annotation correctness, and release reproducibility need significant work before its output can support dependable biological analysis.

These are qualitative engineering judgments, not benchmark-derived scores:

| Dimension | Rating | Basis |
| --- | --- | --- |
| Educational/demo value | 8/10 | Broad, connected workflows, biological context, saliency, gene tracks, and structure visualization code. |
| Architecture and maintainability | 6.5/10 | Clear model wrappers and typed API schemas; duplicated interfaces, broad exception handling, and frontend/backend drift. |
| Automated testing | 7/10 | All 74 existing tests pass; important correctness and browser integration cases are absent. |
| Scientific validation | 3/10 | Synthetic baseline training and evaluation, heuristic mutation scoring, and no demonstrated independent biological benchmark for the deployed pipeline. |
| Release/production readiness | 4/10 | Missing asset distribution process, permissive resource boundaries, inaccurate health claims, and several user-visible defects. |

No visual UX score is assigned: browser inspection did not complete. The interface assessment above concerns source structure and feature implementation.

## What the project actually contains

- `src/`: validation, encoding, translation, motif scoring, a knowledge base, identifier resolution, VCF parsing, and model wrappers.
- `src/models/`: a four-class CNN, Siamese mutation CNN, Markov generator, ConvVAE definition, AMR matcher, Nucleotide Transformer integration, and DNABERT-2 integration.
- `server/`: FastAPI endpoints and Pydantic request/response schemas. Baseline models are loaded at import; foundation models load lazily.
- `web/`: a plain HTML/CSS/JavaScript interface with custom SVG charts, sequence views, analysis modules, and a gene explorer.
- `app/`: an earlier Streamlit interface with overlapping components and reference data.
- `scripts/` and `notebooks/`: dataset/reference construction, training, and example evaluation workflows.

The served generator uses the Markov model. A ConvVAE class exists, but the current generation endpoint does not use it. The gene catalog contains five selected loci; the genome information endpoint does not constitute a whole-genome annotation engine.

## Verification performed

The complete existing suite passed in the local virtual environment: **74 passed, 1 warning in 6.87 seconds**. Both foundation-model inference tests passed with Hugging Face downloads disabled. The warning concerns DNABERT-2 using PyTorch attention because Triton is unavailable.

The first sandboxed attempt stalled in Windows asyncio socket-pair initialization. Rerunning outside the sandbox resolved that environment restriction. A separate baseline/core selection also passed: 54 tests.

Additional direct probes reproduced the VCF, no-op mutation, resolver schema, and short-fragment AMR findings below. Browser navigation could not connect to the sandboxed preview server, so no browser execution or current visual layout was verified. External biological records, data licenses, and database provenance were not independently audited.

## Main findings, ordered by impact

### 1. VCF consequences can describe an unrelated sequence position — high priority

Locations: `src/vcf_parser.py:123`, `:142`, `:151`, `:165`, `:191`.

Unsupported chromosomes fall back to HBB. Large positions are sometimes reduced modulo a demo sequence's length. REF and ALT are reduced to their first characters, without checking the complete REF allele against a reference assembly. Model input is truncated to the first 300 bases and mutation positions are clamped to 300, potentially scoring a different position from the one used for the displayed consequence. Codon interpretation uses `cds_start=1` on catalog sequences that include noncoding sequence.

Observed examples:

- An input at chromosome 1, position 99,999,999 was annotated as HBB `c.1475A>T`, with an HBB disease association and a benign verdict.
- A deletion record with `REF=CTT`, `ALT=C` became `C>C` and was labeled `No Mutation (Wild-Type)`.

Required direction: explicitly define the supported assembly and transcripts, preserve alleles, validate REF, map positions through strand and exon coordinates, and return a structured unsupported result when mapping is unavailable. Do not substitute an unrelated demo locus.

### 2. Model descriptions overstate the demonstrated training provenance — high priority

Locations: `scripts/train_classifier.py:34`, `scripts/train_mutation.py:32`, `scripts/train_generator.py:27`, `server/main.py:557`.

The checked-in baseline scripts construct randomized, motif-inserted sequences. The mutation script constructs synthetic positive and negative pairs; it does not read ClinVar records. The generator corpus is predominantly generated motif grammar plus two seed examples. The API model card nevertheless labels the mutation benchmark as curated ClinVar SNVs and describes the generator corpus as biological promoter windows without explaining its composition.

The saved metrics report classifier accuracy **80.63%** and macro-F1 **0.8023** on 320 test samples; mutation accuracy **61.25%**, AUROC **0.6964**, and recall **43.59%** on 160 test pairs. These are recorded metrics, not independently reproduced training results. They do not demonstrate performance on independent real biological data. In addition, the deployed mutation output combines the CNN with codon/Grantham rules, whereas the training script evaluates the raw CNN output.

Required direction: accurately label synthetic results, record dataset identifiers and splits, and evaluate the complete deployed scoring pipeline on independent biological examples. Define and measure calibration before presenting scores as probabilities of pathogenicity or promoter fidelity.

### 3. AMR reporting lacks reference coverage and uses an approximate identity — high priority

Location: `src/models/amr_matcher.py:99`.

The reported identity is alignment score divided by query alignment span, rather than the proportion of matching bases over defined alignment columns. No minimum fraction of the reference gene must align. Reverse-strand coordinates are returned in reverse-complement space without conversion to the original input coordinates.

A 50-base fragment from an 862-base reference was reported as a 100% blaTEM-1 match, along with an additional aminoglycoside-associated hit. This demonstrates that a high reported identity can refer to a small shared fragment. The current local database contains five entries.

Required direction: report aligned identity and reference/query coverage separately, distinguish fragments, convert reverse-strand coordinates, and use versioned, traceable reference records with suitable evaluation controls.

### 4. Variant resolution does not populate the browser's expected inputs — medium priority

Locations: `server/schemas.py:101`, `web/js/analyze.js:125`.

The response provides `flanking_sequence`, `target_position_in_seq`, `alt_base`, `rsid`, `gene_symbol`, and `gnomad_maf`. The browser reads `reference_sequence`, `position`, `alternate_base`, `identifier`, `gene`, and `gnomad_frequency`. The inspected resolved response contained none of those six browser-expected fields. The browser also does not check `is_resolved` before displaying success.

Required direction: establish one API contract and test the complete resolve-to-input workflow. The VCF 3D button separately calls `load3DStructure`, while the implementation defines `loadAlphaFoldStructure`.

### 5. Choosing the existing reference base crashes the mutation endpoint — medium priority

Locations: `src/models/mutation_predictor.py:137`, `server/main.py:355`, `server/schemas.py:77`.

The identical-base return omits `kmer_perturbation` and both flanking windows. The endpoint subsequently indexes the missing perturbation field. Calling it with `ATG` repeated 100 times, position 1, and alternate base A reproduced `KeyError: 'kmer_perturbation'`. The existing identical-base test exercises the model wrapper only, so the suite passes despite the endpoint defect.

Required direction: return a consistent response shape for every successful mutation outcome and cover this case through the API.

### 6. VCF result rendering inserts supplied text as HTML — medium priority

Location: `web/js/analyze.js:372`.

VCF identifiers and other returned text are interpolated into `innerHTML`. The parser preserves the identifier from the input. This creates an HTML/script injection path when opening an untrusted VCF. This finding is based on code inspection; no browser payload was executed.

Required direction: build result cells with DOM APIs and `textContent`, and keep untrusted values out of HTML attributes and templates.

### 7. Missing assets can still produce apparently valid output — medium priority

Locations: `src/models/classifier.py:87`, `src/models/mutation_predictor.py:65`, `server/main.py:172`, `:421`.

Without weights, CNN wrappers retain random initialized networks and can still predict. An unfitted generator produces uniform random DNA. If the classifier is unavailable, generation defaults to a promoter label and 90% fidelity. The health endpoint always says operational and advertises both foundation models with static strings, even before confirming their availability.

The current reviewed machine does have baseline weights and functioning foundation models. The concern is behavior in a fresh or degraded installation.

Required direction: separate explicitly labeled demo behavior from trained inference, fail unavailable inference clearly, and derive readiness and quality metadata from actual loaded assets.

## Reproducibility and maintenance

- Git tracks only placeholders in `saved_models/` and `data/processed/`. Current baseline weights and AMR data are ignored, while several new source directories and model assets are untracked. The reviewed working directory therefore differs materially from a fresh checkout.
- Provide a documented asset download/build process, checksums, model/data versions, and a tested clean installation path. Include all required training/export dependencies if those scripts are supported.
- DNABERT-2 loads its model class through the Hub identifier even when weights are local. Offline success on this machine depends on already available cached model code. Pin and package the required custom code and revisions.
- The README still documents Streamlit as the main launcher and claims 21 tests. The current launcher and API also disagree about version and documentation URL: the API uses `/api/docs`, while `run.py` prints `/docs`.
- Standardize shared biological data and presentation logic across the Streamlit and static web applications, or select one primary interface.
- Bound sequence and VCF input sizes and total inference work. Several computationally expensive endpoints have no upper sequence-length bound; request-count rate limiting alone does not bound computation.
- Restrict CORS to intended origins for a deployed service. Its current wildcard configuration contradicts the adjacent restricted-origin comment.
- Many tests check shape, keys, existence, or stored metric thresholds. Extend them with independently specified expected consequences, allele/strand handling, missing-asset behavior, and browser/API contract checks. The AMR positive test currently returns successfully when references are absent.

## Suggested order of work

1. Correct VCF mapping and unsupported-variant handling, resolver field names, and the no-op response. Remove unsafe HTML interpolation and unsupported confidence defaults.
2. Fix AMR identity, coverage, coordinate handling, and reference provenance. Make model readiness truthful and enforce resource limits.
3. Publish accurate model cards, reproducible asset setup, dependency versions, and current launch documentation.
4. Establish independent biological benchmarks for each module and evaluate final served outputs. Add regression tests for every reproduced defect.
5. Improve interface polish and expand the feature set after the core outputs are dependable.

The strongest next investment is trustworthy data handling and measured model quality. The current breadth already provides a useful foundation for an educational genomics studio.
