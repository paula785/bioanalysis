# GenomeLens evaluation and release verification

## Data and model inventory

The reviewed artifacts, their file hashes, and preparation commands are in
[`asset-manifest.json`](../asset-manifest.json). Run `python scripts/assets.py validate`
against the candidate release. Keep the source revision and the manifest together
when reproducing a result.

| Area | Installed evidence | Independent evaluation needed |
| --- | --- | --- |
| Classifier | Local CNN and recorded synthetic motif dataset results | Human sequence classes with documented genomic intervals, label definitions, and independent groups |
| Mutation comparison | Local Siamese CNN and recorded synthetic pair results for its raw output | Human variant records with a versioned source, resolved labels, and checked sequence context |
| Generator | Fitted Markov baseline with synthetic examples and two local seed examples | Descriptive comparison to a declared corpus and documented quality limits. The VAE remains experimental |
| Resistance screening | Five illustrative references and alignment regression cases | Independently curated positives, negatives, fragments, and matching coordinates |
| Gene catalog and resolver | Illustrative catalog sequences and cached example annotations | Verified assembly, transcript, coordinates, accession, and annotation dates for each showcased record |
| Foundation embeddings | Pinned optional provider artifacts and local inference smoke tests | A task-specific downstream benchmark before interpreting embedding distances as biological predictions |
| VCF | Tabular inspection and tested reference-check logic | A verified assembly/transcript mapping set before genomic scoring |

The inspector recognizes common alternate allele forms described in the
[VCF specification](https://samtools.github.io/hts-specs/VCFv4.5.pdf). A row's
scoring status also depends on the availability of a verified reference mapping.

## Run the held-out evaluation

Prepare a local JSON dataset with a `provenance` object and a `samples` array.
Use a versioned human dataset and document the source, version, license,
population (`human`), and label_definition. Record preprocessing, exclusions,
coordinate conventions, conflicts, and the origin of the group assignments in
the same provenance object.

Each sample has an `id`, `group`, `split` (`train`, `validation`, or `test`),
`label`, and `request`. The request uses the same schema as `/api/classify`
or `/api/mutation`. Classifier labels are promoter, enhancer, splice_site,
and other. Mutation labels are benign and pathogenic as defined by the chosen
dataset. Use gene or locus groups and review related sequences before fixing the
split. The evaluator checks for overlapping groups and exact sequence duplicates,
including reverse complements, across supplied partitions. Document overlap with
the original training material separately when training records are available.

```text
python scripts/build_human_benchmarks.py
python scripts/evaluate_models.py classifier data/raw/human_classifier.json --output artifacts/classifier-evaluation.json
python scripts/evaluate_models.py mutation data/raw/human_variants.json --output artifacts/mutation-evaluation.json
```

### Reproduced 4-module held-out evaluation

Running `scripts/build_human_benchmarks.py` generates locus-grouped human
datasets (`data/raw/human_classifier.json` and `data/raw/human_variants.json`) with zero
sequence, reverse-complement, or gene-group overlap across `train`, `validation`, and `test`
partitions, and evaluates all four studio modules into `artifacts/*-evaluation.json` (surfaced
under `metrics.held_out_evaluation` in `/api/model-card`):

- **Classifier (`test=9`, `coverage=100%`, groups `HBB`, `BRCA1`, `ENH_NFKB`, `DESERT_2Q33`):**
  accuracy **77.8%** (`0.7778`), macro-F1 **0.7833**, weighted-F1 **0.7630**, vs. training majority
  baseline **22.2%** (`0.2222`). Uses the local ensemble of `DNASequenceCNN`, open-source
  pretrained `HyenaDNA` (Genomic Benchmarks `human_nontata_promoters` & `human_enhancers_cohn`),
  JASPAR 2024 PWMs, and vertebrate splice-junction PWMs.
- **Mutation (`test=6`, `coverage=100%`, groups `HBB`, `BRCA1`, `BRAF` under explicit coding context):**
  raw Siamese CNN (`raw_model_score`) AUROC **0.5556** (AP **0.7000**); served heuristic
  (`coding_comparison_v1`) AUROC **1.0000** (AP **1.0000**). On this small coding-only set,
  separation comes from codon/Grantham rules; optional `Nucleotide Transformer v2` (`EsmForMaskedLM`)
  and `DNABERT-2` provide local representation deltas and Masked LM LLR.
- **Generator (`n=20`, `length=300 bp`):** **100.0%** valid canonical DNA & exact length,
  **100.0%** unique sequences, mean GC **58.55%** (vs. **70.47%** reference human promoters),
  3-mer cosine similarity **0.6503** to human promoters, and **91.62%** mean Module 1 promoter score.
- **AMR (`10` public-domain reference genes):** **100.0%** full-gene detection, **100.0%**
  reverse-strand 1-based coordinate accuracy, **100.0%** partial fragment separation (`120 bp`),
  and **0** false positives across `4` human and repetitive negative controls.

The evaluator runs the same service as the app and records dataset and model
hashes, coverage, and per-sample predictions. It reports per-class performance
and confusion matrices for classification and ranking metrics for both the raw
mutation network and the served comparison. It also reports results by scoring
method. Select models and thresholds on validation data before evaluating the
final test partition. Report sample counts and uncertainty alongside any released
metrics. Use a dataset reviewer to verify the label definitions and provenance.

## Release checks

1. Build from a clean source checkout with the documented Python and Node versions.
2. Validate the exact baseline artifacts, then test a prepared installation and
   the UI behavior when optional assets are absent.
3. Run Python, OpenAPI, and frontend checks, including browser tests with a working
   loopback interface. Use `--run-models` when the real local assets are available.
4. Exercise classification, variant lookup and comparison, FASTA export, reference
   similarity, and VCF inspection with the final release.
5. Record warm and cold timings, test hardware, app revision, and artifact hashes.
6. Execute the example notebooks and record the same walkthrough for the demo.

### Verification status

| Check | Result |
| --- | --- |
| Python checks without HTTP transport | 77 passed, including real local model checks and the new regressions |
| Frontend | Five unit tests, lint, TypeScript, schema drift check, and production build passed |
| Resolver | The built UI passed the delayed-response case in Chrome with mocked requests |
| Notebook examples | All four code-cell workflows executed with the installed artifacts |
| Model evaluation commands | Both tasks produced reports with synthetic test inputs and labels |
| Artifact fingerprints | All six installed asset groups matched the manifest |
| Clean source copy | OpenAPI and readiness with missing weights passed. The separate npm install could not retrieve uncached dependencies in this environment |
| Full integration | The HTTP and full browser suites remain pending. A minimal Python asyncio startup stalls in Windows socket-pair initialization in the test environment |

Independent biological evaluation, verified genomic mappings, and installation
on a second machine remain open release checks. The recorded synthetic results
retain their original scope.

Run `python scripts/benchmark_studio.py` to measure the 1,000-base classifier
service with attribution. The report identifies the model hash, CPU, cold
model loading plus first analysis, warm p95, and peak process memory.
The measurements cover local service execution. HTTP and browser timings
require an end-to-end run.

### Local measurements

The installed classifier was tested on Windows with Python 3.10.7 and an
Intel CPU with 12 logical processors. On a 1,000-base synthetic input with
attribution enabled, 25 warm requests had a p95 of **25.3 ms** and a median
of about **23.4 ms**. The first request, including model loading, took
**3.27 seconds**. Peak process working set was about **216 MiB**.

The reference self-match audit returned the expected full-length hit for each
of the five bundled records. Two records with different labels also matched
each other at **99.4% identity** over overlapping regions. The results now
flag overlapping matches. This audit uses the bundled inputs and measures
internal behavior. Independent reference review and a separate test set are
needed to estimate false-positive and false-negative rates.

## Demo sequence

Start the studio and check readiness. Classify an illustrative sequence and
inspect the attribution. Compare a human example with the supplied coding frame,
then show an ambiguous codon and its indeterminate result. Inspect a VCF containing
an unsupported allele and an invalid record, and export the JSON to show the
preserved fields. Close by comparing the model cards and the held-out evaluation
status. Record these steps on the final release once the HTTP and browser checks pass.
