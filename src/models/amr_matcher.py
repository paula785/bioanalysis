"""
GenomeLens - Module 4: Antibiotic Resistance (AMR) Detector
Module: src.models.amr_matcher
Scans bacterial DNA sequences for antibiotic resistance genes using fast
k-mer indexing and local sequence alignment against curated AMRFinder/CARD databases.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from Bio.Align import PairwiseAligner

from src.utils import get_reverse_complement, sanitize_dna_sequence

DEFAULT_DB_PATH = (
    Path(__file__).resolve().parent.parent.parent / "data" / "processed" / "amr_reference_core.json"
)


class AntibioticResistanceDetector:
    """
    Scans input sequences against curated AMR reference genes.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.references = self._load_database()

        # Initialize Biopython aligner for local pairwise alignment
        self.aligner = PairwiseAligner()
        self.aligner.mode = "local"
        self.aligner.match_score = 1.0
        self.aligner.mismatch_score = -1.0
        self.aligner.open_gap_score = -2.0
        self.aligner.extend_gap_score = -0.5

    def _load_database(self) -> List[Dict[str, str]]:
        if not self.db_path.exists():
            return []
        try:
            return json.loads(self.db_path.read_text(encoding="utf-8"))
        except Exception:
            return []

    def scan_sequence(
        self,
        query_sequence: str,
        k: int = 15,
        min_identity: float = 70.0,
        check_reverse_strand: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Scans a bacterial sequence for resistance gene matches.

        Args:
            query_sequence: Raw bacterial DNA.
            k: K-mer seed length for candidate filtering.
            min_identity: Minimum percentage identity threshold (0-100).
            check_reverse_strand: If True, also checks reverse-complement.

        Returns:
            List of detected resistance hits sorted by match identity.
        """
        clean_query = sanitize_dna_sequence(query_sequence)
        if not self.references:
            raise RuntimeError("AMR references are unavailable.")
        if len(clean_query) < k:
            return []

        hits = []

        # Strand 1: Forward
        self._find_hits_for_strand(
            clean_query, strand="+", k=k, min_identity=min_identity, hits=hits
        )

        # Strand 2: Reverse Complement
        if check_reverse_strand:
            rev_query = get_reverse_complement(clean_query)
            self._find_hits_for_strand(
                rev_query, strand="-", k=k, min_identity=min_identity, hits=hits
            )

        # Sort hits by identity percentage descending
        hits.sort(key=lambda h: h["identity_pct"], reverse=True)
        return hits

    def _find_hits_for_strand(
        self,
        seq: str,
        strand: str,
        k: int,
        min_identity: float,
        hits: List[Dict[str, Any]],
    ):
        query_kmers = set()
        for i in range(len(seq) - k + 1):
            query_kmers.add(seq[i : i + k])

        for ref in self.references:
            ref_seq = ref["sequence"]
            # Fast k-mer overlap check
            ref_kmers = set(ref_seq[i : i + k] for i in range(len(ref_seq) - k + 1))
            common_kmers = query_kmers.intersection(ref_kmers)

            # If at least 2 common k-mers, run local alignment
            if len(common_kmers) >= 2:
                # API input limits bound the local alignment workload.
                alignments = self.aligner.align(seq, ref_seq)
                # Taking the first alignment avoids counting all equally optimal
                # alignments, which can overflow on repetitive sequences.
                best_aln = next(iter(alignments), None)
                if best_aln is not None:
                    score = best_aln.score
                    coords = best_aln.coordinates
                    identical = columns = query_bases = reference_bases = 0
                    for col in range(coords.shape[1] - 1):
                        q0, q1 = map(int, coords[0, col : col + 2])
                        r0, r1 = map(int, coords[1, col : col + 2])
                        qlen, rlen = q1 - q0, r1 - r0
                        columns += max(qlen, rlen)
                        query_bases += qlen
                        reference_bases += rlen
                        if qlen and rlen:
                            identical += sum(
                                a == b and a in "ACGT" for a, b in zip(seq[q0:q1], ref_seq[r0:r1])
                            )
                    identity = 100 * identical / columns if columns else 0
                    coverage = 100 * reference_bases / len(ref_seq)
                    start, end = int(coords[0, 0]), int(coords[0, -1])
                    if strand == "-":
                        start, end = len(seq) - end, len(seq) - start

                    if identity >= min_identity:
                        hits.append(
                            {
                                "gene_id": ref["id"],
                                "gene_symbol": ref["gene_symbol"],
                                "drug_class": ref["drug_class"],
                                "mechanism": ref["mechanism"],
                                "organism": ref.get("organism", "Bacteria"),
                                "identity_pct": round(identity, 1),
                                "strand": strand,
                                "match_start": start + 1,
                                "match_end": end,
                                "aligned_length": columns,
                                "reference_coverage_pct": round(coverage, 2),
                                "query_coverage_pct": round(100 * query_bases / len(seq), 2),
                                "match_type": "gene" if coverage >= 80 else "fragment",
                                "alignment_score": round(score, 1),
                            }
                        )
