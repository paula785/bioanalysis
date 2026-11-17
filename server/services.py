"""Validated biological operations, independent of HTTP routing."""

from itertools import combinations

from server.config import LIMITS
from server.errors import ApiError, dna
from src.utils import calculate_gc_content

SYNTHETIC_WARNING = "Baseline trained on synthetic motif examples; scores are uncalibrated and have not been validated on independent biological data."


class AnalysisService:
    def __init__(self, registry):
        self.registry = registry

    def classify(self, req):
        seq = dna(req.sequence, LIMITS["classify"])
        with self.registry.analysis("classifier"):
            model = self.registry.get("classifier")
            result = model.predict(seq)
            scores = motifs = None
            if req.compute_saliency:
                from src.motifs import match_salient_motifs

                scores, windows = model.compute_saliency(seq, result["predicted_class"])
                scores = [round(float(s), 4) for s in scores]
                motifs = match_salient_motifs(seq, windows)
                for motif in motifs:
                    motif["start"] += 1  # source windows use zero-based half-open slices
                    if motif.get("jaspar_match"):
                        motif["jaspar_match"]["match_start"] += 1
            return {
                **result,
                "gc_content": calculate_gc_content(seq),
                "saliency_scores": scores,
                "top_motifs": motifs,
                "interpretation": f"The synthetic-trained classifier assigned the highest score to {result['predicted_class'].replace('_', ' ')}. Attribution highlights model sensitivity, not verified biological function.",
                "provenance": "Local 1D-CNN; synthetic regulatory training examples; motif matrices are illustrative",
                "warnings": [
                    SYNTHETIC_WARNING,
                    "Training window: 300 bp. Other lengths are outside the reported evaluation setting.",
                    "Displayed nucleotide coordinates are 1-based inclusive.",
                ],
            }

    def scan(self, req):
        seq = dna(req.sequence, LIMITS["scan"], req.window_size)
        count = (len(seq) - req.window_size) // req.stride + 1
        if count > LIMITS["scan_windows"]:
            raise ApiError("too_many_windows", "Use a larger stride: maximum 1,000 windows.")
        windows = []
        with self.registry.analysis("classifier"):
            model = self.registry.get("classifier")
            for start in range(0, len(seq) - req.window_size + 1, req.stride):
                result = model.predict(seq[start : start + req.window_size])
                p = result["probabilities"]
                windows.append(
                    {
                        "window_idx": len(windows) + 1,
                        "start_bp": start + 1,
                        "end_bp": start + req.window_size,
                        "center_bp": start + (req.window_size + 1) // 2,
                        "predicted_class": result["predicted_class"],
                        "confidence": result["confidence"],
                        "promoter_prob": p["promoter"],
                        "enhancer_prob": p["enhancer"],
                        "splice_prob": p["splice_site"],
                        "other_prob": p["other"],
                    }
                )
        return {
            "total_length": len(seq),
            "window_size": req.window_size,
            "stride": req.stride,
            "total_windows": len(windows),
            "windows": windows,
            "warnings": [
                SYNTHETIC_WARNING,
                "Scores across windows are exploratory; they do not verify annotated gene features.",
            ],
        }

    def mutation(self, req):
        seq = dna(req.reference_sequence, LIMITS["mutation"])
        alt = req.alternate_base.upper()
        if alt not in "ACGT" or len(alt) != 1:
            raise ApiError("invalid_alternate", "Alternate base must be A, C, G or T.")
        if not 1 <= req.position <= len(seq):
            raise ApiError(
                "invalid_position", "Mutation position must lie within the reference sequence."
            )
        if seq[req.position - 1] == "N":
            raise ApiError(
                "unknown_reference", "The reference base at the mutation position is unknown."
            )
        if req.use_foundation and len(seq) > LIMITS["foundation_compare"]:
            raise ApiError(
                "foundation_length", "Foundation comparison supports at most 1,000 bases."
            )
        with self.registry.analysis("mutation", *(["foundation"] if req.use_foundation else [])):
            result = self.registry.get("mutation").predict_mutation(
                seq,
                req.position,
                alt,
                cds_start=req.cds_start,
                sequence_context=req.sequence_context,
            )
            warnings = [
                SYNTHETIC_WARNING,
                "The comparison score is exploratory and uncalibrated.",
            ]
            delta = None
            if req.use_foundation:
                mutant = seq[: req.position - 1] + alt + seq[req.position :]
                delta = self.registry.get("foundation").score_variant_delta(seq, mutant)
            if req.sequence_context != "coding":
                warnings.append(
                    "No coding context supplied: codon and protein consequences are intentionally unavailable."
                )
            codon = result.get("codon_info")
            interpretation = (
                f"Sequence comparison at base {req.position}. The selected bases are identical."
                if result["reference_base"] == alt
                else f"Sequence comparison at base {req.position}. Score {result['comparison_score']:.3f}."
            )
            if codon:
                interpretation += f" {codon['description']}"
            if result["score_method"] == "sequence_comparison_v1":
                warnings.append("This score uses the model output and sequence features only.")
            return {
                **result,
                "interpretation": interpretation,
                "foundation_delta": delta,
                "warnings": warnings,
                "provenance": "Local synthetic-trained Siamese CNN with explicit heuristic rules",
            }

    def generate(self, req):
        seed = req.seed_kmer.upper() if req.seed_kmer else None
        if seed and (len(seed) != 5 or any(b not in "ACGT" for b in seed)):
            raise ApiError(
                "invalid_seed", "Use exactly five canonical bases for the optional seed."
            )
        with self.registry.analysis("generator", "classifier"):
            generator = self.registry.get("generator")
            if seed and seed not in generator.transitions:
                raise ApiError(
                    "unknown_seed",
                    "This seed is absent from the fitted transition table. Choose another seed or leave it blank.",
                )
            try:
                classifier = self.registry.get("classifier")
            except ApiError:
                classifier = None
            records = []
            for i in range(req.count):
                seq = generator.generate(req.length, seed)
                result = classifier.predict(seq) if classifier else None
                records.append(
                    {
                        "id": f"SYN_PROM_{i + 1:02d}",
                        "sequence": seq,
                        "length": len(seq),
                        "gc_content": calculate_gc_content(seq),
                        "predicted_class": result["predicted_class"] if result else None,
                        "promoter_fidelity_pct": (
                            round(100 * result["probabilities"]["promoter"], 2) if result else None
                        ),
                    }
                )
        warnings = [
            "Generated sequences reproduce local Markov statistics; promoter activity has not been experimentally validated.",
            "Promoter score is an uncalibrated classifier output, not measured fidelity.",
        ]
        if classifier is None:
            warnings.append("Classifier unavailable; generated sequences have no classifier score.")
        return {
            "sequences": records,
            "mean_gc_content": round(sum(r["gc_content"] for r in records) / len(records), 2),
            "generator_order": generator.order,
            "model_type": "Order-5 Markov chain",
            "warnings": warnings,
            "provenance": "Predominantly synthetic motif grammar with two local seed examples",
        }

    def amr(self, req):
        seq = dna(req.sequence, LIMITS["amr"])
        with self.registry.analysis("amr"):
            matches = self.registry.get("amr").scan_sequence(
                seq, min_identity=req.min_identity, check_reverse_strand=req.check_reverse_strand
            )
        hits = [h for h in matches if h["match_type"] == "gene"]
        fragments = [h for h in matches if h["match_type"] == "fragment"]
        warnings = [
            "Small illustrative local reference collection. Independent provenance review is pending.",
            "A susceptibility conclusion requires independent evidence. Fragments show partial similarity.",
        ]
        if any(
            left["gene_id"] != right["gene_id"]
            and left["strand"] == right["strand"]
            and max(left["match_start"], right["match_start"])
            <= min(left["match_end"], right["match_end"])
            for left, right in combinations(hits, 2)
        ):
            warnings.append(
                "Different reference labels match overlapping coordinates on the same strand. "
                "These hits may describe the same input region."
            )
        return {
            "total_hits": len(hits),
            "hits": hits,
            "fragments": fragments,
            "targeted_drug_classes": sorted({h["drug_class"] for h in hits}),
            "top_identity_pct": hits[0]["identity_pct"] if hits else 0.0,
            "interpretation": f"{len(hits)} gene-level match(es) meet 80% reference coverage; {len(fragments)} partial match(es) are listed separately. Sequence similarity alone does not establish organism susceptibility.",
            "warnings": warnings,
            "provenance": "Local pairwise alignment; identity = exact matches / alignment columns (including gaps)",
        }

    def foundation(self, name, req, delta=False):
        with self.registry.analysis(name):
            model = self.registry.get(name)
            if delta:
                ref, mut = dna(req.ref_sequence, 1000, 6), dna(req.mut_sequence, 1000, 6)
                score = model.score_variant_delta(ref, mut)
                return {
                    "model_name": model.model_name,
                    "cosine_delta": score,
                    "interpretation": "Cosine distance between pooled embeddings; not a pathogenicity score.",
                    "warnings": ["Embedding distance is exploratory and uncalibrated."],
                }
            import numpy as np

            embedding = model.get_embeddings(dna(req.sequence, 1000, 6))
            return {
                "model_name": model.model_name,
                "embedding_dim": len(embedding),
                "mean_activation": float(np.mean(embedding)),
                "l2_norm": float(np.linalg.norm(embedding)),
                "sample_values": [float(v) for v in embedding[:10]],
                "warnings": [
                    "Pretrained representations; downstream biological validity is not established by embedding shape."
                ],
            }
