"""Build locus-grouped human evaluation sets from bundled curated records and run evaluate_models."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.evaluate_models import evaluate
from scripts.assets import sha256
from server.registry import ASSETS, ModelRegistry
from server.schemas import AmrRequest, GenerateRequest
from server.services import AnalysisService
from src.encoding import kmer_to_vector
from src.knowledge_base import (
    APOE_FULL_GENE_SEQUENCE,
    BRCA1_FULL_GENE_SEQUENCE,
    CFTR_FULL_GENE_SEQUENCE,
    HBB_FULL_GENE_SEQUENCE,
    TP53_FULL_GENE_SEQUENCE,
    get_preset_examples,
)
from src.resolver import BENCHMARK_CLINICAL_CONTROLS
from src.translation import translate_codon
from src.utils import calculate_gc_content, get_reverse_complement


def _first_synonymous_wobble(
    seq: str, start_1based: int, offset_limit: int = 90
) -> tuple[int, str]:
    """Find a genuine synonymous SNV inside a coding region (cds_start=1 frame)."""
    clean = seq.strip().upper()
    for pos in range(start_1based, min(len(clean) - 2, start_1based + offset_limit), 3):
        codon = clean[pos - 1 : pos + 2]
        aa = translate_codon(codon)
        if aa in ("?", "*"):
            continue
        for alt in "ACGT":
            if alt != codon[2] and translate_codon(codon[:2] + alt) == aa:
                return pos + 2, alt
    raise ValueError("No synonymous wobble base found in coding slice")


def build_classifier_dataset() -> dict:
    presets = get_preset_examples()
    samples = [
        # --- TRAIN SPLIT (TP53, CFTR, GAPDH, ENH_AP1_SP1) ---
        {
            "id": "tp53_promoter",
            "group": "TP53",
            "split": "train",
            "label": "promoter",
            "request": {"sequence": TP53_FULL_GENE_SEQUENCE[0:300]},
        },
        {
            "id": "tp53_splice_e4_i4",
            "group": "TP53",
            "split": "train",
            "label": "splice_site",
            "request": {"sequence": TP53_FULL_GENE_SEQUENCE[300:600]},
        },
        {
            "id": "tp53_exon_coding_other",
            "group": "TP53",
            "split": "train",
            "label": "other",
            "request": {"sequence": TP53_FULL_GENE_SEQUENCE[850:1150]},
        },
        {
            "id": "cftr_splice_i9_e10",
            "group": "CFTR",
            "split": "train",
            "label": "splice_site",
            "request": {"sequence": CFTR_FULL_GENE_SEQUENCE[330:630]},
        },
        {
            "id": "cftr_exon12_other",
            "group": "CFTR",
            "split": "train",
            "label": "other",
            "request": {"sequence": CFTR_FULL_GENE_SEQUENCE[1180:1480]},
        },
        {
            "id": "gapdh_promoter",
            "group": "GAPDH",
            "split": "train",
            "label": "promoter",
            "request": {
                "sequence": presets["GAPDH Housekeeping Promoter (High GC CpG Island)"]["sequence"]
            },
        },
        {
            "id": "ap1_sp1_enhancer",
            "group": "ENH_AP1_SP1",
            "split": "train",
            "label": "enhancer",
            "request": {"sequence": presets["Human Enhancer (AP-1 / SP1 Clustered)"]["sequence"]},
        },
        # --- VALIDATION SPLIT (APOE, MYC) ---
        {
            "id": "apoe_promoter",
            "group": "APOE",
            "split": "validation",
            "label": "promoter",
            "request": {"sequence": APOE_FULL_GENE_SEQUENCE[0:300]},
        },
        {
            "id": "apoe_splice_i2_e3",
            "group": "APOE",
            "split": "validation",
            "label": "splice_site",
            "request": {"sequence": APOE_FULL_GENE_SEQUENCE[300:600]},
        },
        {
            "id": "apoe_exon4_other",
            "group": "APOE",
            "split": "validation",
            "label": "other",
            "request": {"sequence": APOE_FULL_GENE_SEQUENCE[890:1190]},
        },
        {
            "id": "myc_promoter",
            "group": "MYC",
            "split": "validation",
            "label": "promoter",
            "request": {
                "sequence": presets["MYC Proto-Oncogene Promoter (Oncology Master)"]["sequence"]
            },
        },
        # --- TEST SPLIT (HBB, BRCA1, ENH_NFKB, DESERT_2Q33) ---
        {
            "id": "hbb_promoter",
            "group": "HBB",
            "split": "test",
            "label": "promoter",
            "request": {"sequence": HBB_FULL_GENE_SEQUENCE[0:300]},
        },
        {
            "id": "hbb_splice_e1_i1",
            "group": "HBB",
            "split": "test",
            "label": "splice_site",
            "request": {"sequence": HBB_FULL_GENE_SEQUENCE[180:480]},
        },
        {
            "id": "hbb_intron2_other",
            "group": "HBB",
            "split": "test",
            "label": "other",
            "request": {"sequence": HBB_FULL_GENE_SEQUENCE[750:1050]},
        },
        {
            "id": "hbb_exon3_other",
            "group": "HBB",
            "split": "test",
            "label": "other",
            "request": {"sequence": HBB_FULL_GENE_SEQUENCE[1305:1605]},
        },
        {
            "id": "brca1_promoter",
            "group": "BRCA1",
            "split": "test",
            "label": "promoter",
            "request": {"sequence": BRCA1_FULL_GENE_SEQUENCE[0:300]},
        },
        {
            "id": "brca1_splice_i2_e3",
            "group": "BRCA1",
            "split": "test",
            "label": "splice_site",
            "request": {"sequence": BRCA1_FULL_GENE_SEQUENCE[540:840]},
        },
        {
            "id": "brca1_exon5_other",
            "group": "BRCA1",
            "split": "test",
            "label": "other",
            "request": {"sequence": BRCA1_FULL_GENE_SEQUENCE[720:1020]},
        },
        {
            "id": "nfkb_enhancer",
            "group": "ENH_NFKB",
            "split": "test",
            "label": "enhancer",
            "request": {
                "sequence": presets["NF-kB Inflammatory Enhancer (RELA Element)"]["sequence"]
            },
        },
        {
            "id": "desert_2q33_other",
            "group": "DESERT_2Q33",
            "split": "test",
            "label": "other",
            "request": {
                "sequence": presets["Heterochromatin Intergenic Desert (Negative Control)"][
                    "sequence"
                ]
            },
        },
    ]

    return {
        "provenance": {
            "source": "GenomeLens curated human gene catalog and regulatory control benchmarks (src/knowledge_base.py)",
            "version": "1.0.0-local-curated",
            "license": "MIT",
            "population": "human",
            "label_definition": "Promoter, enhancer, splice_site, and other (coding/intergenic background) partitioned strictly by non-overlapping gene locus.",
            "preprocessing": "300 bp locus windows extracted without reverse-complement or sequence duplication across splits.",
        },
        "samples": samples,
    }


def build_variants_dataset() -> dict:
    presets = get_preset_examples()

    brca1_seq = presets["BRCA1 Pathogenic Missense SNV (c.181T>G, p.Cys61Gly)"]["sequence"]
    brca1_syn_pos, brca1_syn_alt = _first_synonymous_wobble(brca1_seq, 1)

    tp53_seq = presets["TP53 Li-Fraumeni Hotspot (c.818G>A, p.Arg273His)"]["sequence"]
    tp53_syn_pos, tp53_syn_alt = _first_synonymous_wobble(tp53_seq, 1)

    cftr_seq = presets["CFTR G542X Nonsense Mutation (c.1624G>T, p.Gly542Ter)"]["sequence"]
    cftr_syn_pos, cftr_syn_alt = _first_synonymous_wobble(cftr_seq, 1)

    braf_seq = presets["BRAF V600E Kinase Mutation (c.1799T>A, p.Val600Glu)"]["sequence"]
    braf_syn_pos, braf_syn_alt = _first_synonymous_wobble(braf_seq, 1)

    apoe_seq = presets["APOE e4 Alzheimer's Risk (c.388T>C, p.Cys130Arg)"]["sequence"]
    apoe_syn_pos, apoe_syn_alt = _first_synonymous_wobble(apoe_seq, 1)

    samples = [
        # --- TRAIN SPLIT (TP53, CFTR) ---
        {
            "id": "tp53_r273h",
            "group": "TP53",
            "split": "train",
            "label": "pathogenic",
            "request": {
                "reference_sequence": tp53_seq,
                "position": 209,
                "alternate_base": "A",
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        {
            "id": "tp53_r213x",
            "group": "TP53",
            "split": "train",
            "label": "pathogenic",
            "request": {
                "reference_sequence": presets["TP53 Premature Stop Codon (c.637C>T, p.Arg213Ter)"][
                    "sequence"
                ],
                "position": 103,
                "alternate_base": "T",
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        {
            "id": "tp53_syn_ctrl",
            "group": "TP53",
            "split": "train",
            "label": "benign",
            "request": {
                "reference_sequence": tp53_seq,
                "position": tp53_syn_pos,
                "alternate_base": tp53_syn_alt,
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        {
            "id": "cftr_g542x",
            "group": "CFTR",
            "split": "train",
            "label": "pathogenic",
            "request": {
                "reference_sequence": cftr_seq,
                "position": 63,
                "alternate_base": "T",
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        {
            "id": "cftr_syn_ctrl",
            "group": "CFTR",
            "split": "train",
            "label": "benign",
            "request": {
                "reference_sequence": cftr_seq,
                "position": cftr_syn_pos,
                "alternate_base": cftr_syn_alt,
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        # --- VALIDATION SPLIT (APOE) ---
        {
            "id": "apoe_c130r",
            "group": "APOE",
            "split": "validation",
            "label": "pathogenic",
            "request": {
                "reference_sequence": apoe_seq,
                "position": 78,
                "alternate_base": "C",
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        {
            "id": "apoe_syn_ctrl",
            "group": "APOE",
            "split": "validation",
            "label": "benign",
            "request": {
                "reference_sequence": apoe_seq,
                "position": apoe_syn_pos,
                "alternate_base": apoe_syn_alt,
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        # --- TEST SPLIT (HBB, BRCA1, BRAF) ---
        {
            "id": "hbb_rs334_e6v",
            "group": "HBB",
            "split": "test",
            "label": "pathogenic",
            "request": {
                "reference_sequence": BENCHMARK_CLINICAL_CONTROLS["rs334"]["flanking_sequence"],
                "position": 20,
                "alternate_base": "T",
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        {
            "id": "hbb_k9_synonymous",
            "group": "HBB",
            "split": "test",
            "label": "benign",
            "request": {
                "reference_sequence": presets["HBB Synonymous Benign Variant (c.27G>A, p.Lys9=)"][
                    "sequence"
                ],
                "position": 27,
                "alternate_base": "A",
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        {
            "id": "brca1_rs28897700_c61g",
            "group": "BRCA1",
            "split": "test",
            "label": "pathogenic",
            "request": {
                "reference_sequence": brca1_seq,
                "position": 181,
                "alternate_base": "G",
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        {
            "id": "brca1_syn_ctrl",
            "group": "BRCA1",
            "split": "test",
            "label": "benign",
            "request": {
                "reference_sequence": brca1_seq,
                "position": brca1_syn_pos,
                "alternate_base": brca1_syn_alt,
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        {
            "id": "braf_v600e",
            "group": "BRAF",
            "split": "test",
            "label": "pathogenic",
            "request": {
                "reference_sequence": braf_seq,
                "position": 98,
                "alternate_base": "A",
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
        {
            "id": "braf_syn_ctrl",
            "group": "BRAF",
            "split": "test",
            "label": "benign",
            "request": {
                "reference_sequence": braf_seq,
                "position": braf_syn_pos,
                "alternate_base": braf_syn_alt,
                "sequence_context": "coding",
                "cds_start": 1,
            },
        },
    ]

    return {
        "provenance": {
            "source": "GenomeLens curated human clinical benchmarks and synonymous coding controls (src/knowledge_base.py, src/resolver.py)",
            "version": "1.0.0-local-curated",
            "license": "MIT",
            "population": "human",
            "label_definition": "Pathogenic disease-associated variants vs. benign synonymous coding controls, grouped strictly by gene locus.",
            "preprocessing": "Coding frames checked against curated flanking sequences with no duplicate sequence across splits.",
        },
        "samples": samples,
    }


def evaluate_generator(service: AnalysisService) -> dict:
    import numpy as np

    presets = get_preset_examples()
    ref_promoters = [
        p["sequence"]
        for p in presets.values()
        if p["module"] == "classifier" and p["category"] == "Promoters"
    ]
    ref_gc = sum(calculate_gc_content(s) for s in ref_promoters) / len(ref_promoters)
    ref_kmer = np.mean([kmer_to_vector(s, k=3) for s in ref_promoters], axis=0)

    gen = service.generate(GenerateRequest(count=20, length=300, seed_kmer=None))
    seqs = [r["sequence"] for r in gen["sequences"]]
    valid_rate = sum(set(s) <= set("ACGT") and len(s) == 300 for s in seqs) / len(seqs)
    unique_rate = len(set(seqs)) / len(seqs)
    gen_kmer = np.mean([kmer_to_vector(s, k=3) for s in seqs], axis=0)
    kmer_cosine = float(
        np.dot(ref_kmer, gen_kmer) / (np.linalg.norm(ref_kmer) * np.linalg.norm(gen_kmer) + 1e-8)
    )
    mean_promoter_score = sum(r["promoter_fidelity_pct"] or 0.0 for r in gen["sequences"]) / len(
        seqs
    )

    return {
        "task": "generator",
        "sample_count": len(seqs),
        "target_length": 300,
        "valid_dna_and_length_rate": round(valid_rate, 4),
        "uniqueness_rate": round(unique_rate, 4),
        "mean_gc_pct": gen["mean_gc_content"],
        "reference_human_promoter_mean_gc_pct": round(ref_gc, 2),
        "kmer_3_cosine_similarity_to_human_promoters": round(kmer_cosine, 4),
        "mean_classifier_promoter_score_pct": round(mean_promoter_score, 2),
        "model_sha256": sha256(ROOT / ASSETS["generator"]),
    }


def evaluate_amr(service: AnalysisService) -> dict:
    amr_refs = service.registry.get("amr").references
    full_hits = 0
    rev_coord_ok = 0
    fragment_ok = 0

    for ref in amr_refs:
        seq = ref["sequence"]
        res = service.amr(AmrRequest(sequence=seq, min_identity=80.0, check_reverse_strand=False))
        if any(
            h["gene_id"] == ref["id"] and h["reference_coverage_pct"] >= 80.0 for h in res["hits"]
        ):
            full_hits += 1

        pad_left = "ATGCG"
        rev_query = pad_left + get_reverse_complement(seq) + "TTTAAA"
        rev_res = service.amr(
            AmrRequest(sequence=rev_query, min_identity=80.0, check_reverse_strand=True)
        )
        if any(
            h["gene_id"] == ref["id"]
            and h["strand"] == "-"
            and h["match_start"] == len(pad_left) + 1
            and h["match_end"] == len(pad_left) + len(seq)
            for h in rev_res["hits"]
        ):
            rev_coord_ok += 1

        frag_res = service.amr(
            AmrRequest(sequence=seq[20:140], min_identity=80.0, check_reverse_strand=False)
        )
        if any(
            f["gene_id"] == ref["id"] and f["match_type"] == "fragment"
            for f in frag_res["fragments"]
        ):
            fragment_ok += 1

    negatives = [
        HBB_FULL_GENE_SEQUENCE,
        TP53_FULL_GENE_SEQUENCE,
        BRCA1_FULL_GENE_SEQUENCE,
        "ACGT" * 200,
    ]
    false_positives = sum(
        service.amr(AmrRequest(sequence=neg, min_identity=70.0, check_reverse_strand=True))[
            "total_hits"
        ]
        for neg in negatives
    )

    return {
        "task": "amr",
        "reference_count": len(amr_refs),
        "full_gene_detection_rate": round(full_hits / len(amr_refs), 4),
        "reverse_strand_coordinate_accuracy": round(rev_coord_ok / len(amr_refs), 4),
        "fragment_separation_rate": round(fragment_ok / len(amr_refs), 4),
        "negative_control_count": len(negatives),
        "negative_control_false_positives": false_positives,
        "database_sha256": sha256(ROOT / ASSETS["amr"]),
    }


def main() -> None:
    raw_dir = ROOT / "data" / "raw"
    artifacts_dir = ROOT / "artifacts"
    raw_dir.mkdir(parents=True, exist_ok=True)
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    cls_dataset = raw_dir / "human_classifier.json"
    var_dataset = raw_dir / "human_variants.json"
    cls_dataset.write_text(
        json.dumps(build_classifier_dataset(), indent=2) + "\n", encoding="utf-8"
    )
    var_dataset.write_text(json.dumps(build_variants_dataset(), indent=2) + "\n", encoding="utf-8")

    service = AnalysisService(ModelRegistry())

    cls_report = evaluate(cls_dataset, "classifier", service)
    cls_report["model_sha256"] = sha256(ROOT / ASSETS["classifier"])
    (artifacts_dir / "classifier-evaluation.json").write_text(
        json.dumps(cls_report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )

    var_report = evaluate(var_dataset, "mutation", service)
    var_report["model_sha256"] = sha256(ROOT / ASSETS["mutation"])
    (artifacts_dir / "mutation-evaluation.json").write_text(
        json.dumps(var_report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )

    gen_report = evaluate_generator(service)
    (artifacts_dir / "generator-evaluation.json").write_text(
        json.dumps(gen_report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )

    amr_report = evaluate_amr(service)
    (artifacts_dir / "amr-evaluation.json").write_text(
        json.dumps(amr_report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )

    print(
        f"Classifier held-out: test={cls_report['test_count']}, "
        f"accuracy={cls_report['metrics']['accuracy']:.4f}, "
        f"majority_baseline={cls_report['metrics']['training_majority_baseline_accuracy']:.4f}"
    )
    print(
        f"Mutation held-out: test={var_report['test_count']}, "
        f"served_auroc={var_report['metrics']['comparison_score']['auroc']:.4f}, "
        f"raw_auroc={var_report['metrics']['raw_model_score']['auroc']:.4f}"
    )
    print(
        f"Generator eval: n={gen_report['sample_count']}, valid={gen_report['valid_dna_and_length_rate']:.1%}, "
        f"3mer_cos={gen_report['kmer_3_cosine_similarity_to_human_promoters']:.4f}, "
        f"mean_gc={gen_report['mean_gc_pct']}%"
    )
    print(
        f"AMR eval: refs={amr_report['reference_count']}, full={amr_report['full_gene_detection_rate']:.1%}, "
        f"rev_coord={amr_report['reverse_strand_coordinate_accuracy']:.1%}, "
        f"frag={amr_report['fragment_separation_rate']:.1%}, fp={amr_report['negative_control_false_positives']}"
    )


if __name__ == "__main__":
    main()
