"""Opt-in complete API flow with the actual prepared local baseline assets."""

import pytest
from fastapi.testclient import TestClient
from server.application import create_app

pytestmark = pytest.mark.model_integration


def test_real_local_studio_workflow():
    with TestClient(create_app()) as client:
        readiness = client.get("/api/readiness").json()
        for name in ("classifier", "mutation", "generator", "amr"):
            assert readiness["capabilities"][name]["state"] == "ready"
        seq = "ACGT" * 75
        classified = client.post("/api/classify", json={"sequence": seq}).json()
        assert len(classified["saliency_scores"]) == len(seq)
        assert sum(classified["probabilities"].values()) == pytest.approx(1, abs=1e-5)
        record = client.post("/api/resolve/variant", json={"identifier": "rs334"}).json()
        compared = client.post(
            "/api/mutation",
            json={
                "reference_sequence": record["flanking_sequence"],
                "position": record["target_position_in_seq"],
                "alternate_base": record["alt_base"],
                "sequence_context": "coding",
                "cds_start": 1,
            },
        ).json()
        assert compared["codon_info"]["hgvs_protein"] == "p.Glu7Val"
        generated = client.post("/api/generate", json={"count": 3, "length": 200}).json()
        assert len(generated["sequences"]) == 3
        assert all(len(row["sequence"]) == 200 for row in generated["sequences"])
        reference = client.app.state.registry.models["amr"].references[0]
        screened = client.post("/api/amr", json={"sequence": reference["sequence"]}).json()
        assert any(
            hit["gene_symbol"] == reference["gene_symbol"] and hit["reference_coverage_pct"] == 100
            for hit in screened["hits"]
        )
        inspected = client.post(
            "/api/vcf/batch", json={"vcf_text": "1\t100\tnovel\tA\tG\t.\tPASS\t."}
        ).json()
        assert inspected["unsupported_count"] == 1
        landscape = client.post(
            "/api/scan", json={"sequence": "ACGT" * 150, "window_size": 300, "stride": 100}
        ).json()
        assert landscape["total_windows"] == 4
