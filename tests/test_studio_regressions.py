"""Behavioral regressions from PROJECT_REVIEW.md; all fixtures are offline."""

import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from scripts import assets
from server.application import create_app
from server.errors import ApiError
from server.registry import ModelRegistry, ASSETS
from server.routes import analysis
from server.schemas import (
    AmrRequest,
    ClassifyRequest,
    MutationRequest,
    MutationResponse,
    ValidateRequest,
    VcfBatchResponse,
)
from fastapi.testclient import TestClient
from src.models.classifier import SequenceClassifierPredictor
from src.models.generator import MarkovDNAGenerator
from src.vcf_parser import evaluate_vcf_batch, parse_vcf_record, parse_vcf_text
from src.resolver import resolve_variant_identifier


def test_noop_endpoint_has_complete_shape(client):
    response = client.post(
        "/api/mutation",
        json={"reference_sequence": "ATG" * 100, "position": 1, "alternate_base": "A"},
    )
    assert response.status_code == 200
    result = response.json()
    assert result["pathogenicity_score"] == 0
    assert result["kmer_perturbation"] == 0
    assert result["flanking_window_wt"] == result["flanking_window_mut"]
    assert result["codon_info"] is None


def test_coding_context_is_explicit(client):
    payload = {
        "reference_sequence": "ATGGTGCACCTGACTCCTGAGGAG",
        "position": 20,
        "alternate_base": "T",
    }
    assert client.post("/api/mutation", json=payload).json()["codon_info"] is None
    payload.update(sequence_context="coding", cds_start=1)
    result = client.post("/api/mutation", json=payload).json()
    assert result["codon_info"]["codon_ref"] == "GAG"
    assert result["codon_info"]["codon_mut"] == "GTG"
    assert result["codon_info"]["hgvs_protein"] == "p.Glu7Val"


def test_unused_coding_offset_cannot_block_sequence_comparison(client):
    response = client.post(
        "/api/mutation",
        json={
            "reference_sequence": "ATG" * 20,
            "position": 2,
            "alternate_base": "A",
            "sequence_context": "unspecified",
            "cds_start": 1000,
        },
    )
    assert response.status_code == 200
    assert response.json()["codon_info"] is None


def test_coding_offset_and_distant_position(mutation_model):
    sequence = "C" * 450 + "ATGGTGCACCTGACTCCTGAGGAG"
    result = mutation_model.predict_mutation(
        sequence, 470, "T", cds_start=451, sequence_context="coding"
    )
    assert result["codon_info"]["hgvs_protein"] == "p.Glu7Val"
    assert result["scored_window_start"] <= 470 <= result["scored_window_end"]
    assert result["scored_window_end"] == len(sequence)


@pytest.mark.parametrize("sequence", ["ANC" + "ACG" * 7, "ACG" * 7 + "A"])
def test_mutation_with_unknown_or_incomplete_codon(registry, sequence):
    position = 1 if sequence.startswith("ANC") else len(sequence)
    body = {
        "reference_sequence": sequence,
        "position": position,
        "alternate_base": "T",
        "sequence_context": "coding",
    }
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(registry=registry)))
    result = MutationResponse.model_validate(
        analysis.mutation(MutationRequest(**body), request)
    ).model_dump()
    assert result["codon_info"]["variant_type"] == "Indeterminate"
    assert result["codon_info"]["hgvs_protein"] is None
    assert result["is_harmful"] is None
    assert result["verdict"] == "Exploratory sequence comparison"
    assert result["score_method"] == "sequence_comparison_v1"
    body["sequence_context"] = "unspecified"
    comparison = analysis.mutation(MutationRequest(**body), request)
    assert result["comparison_score"] == comparison["comparison_score"]


def test_vcf_preserves_empty_columns_and_breakend_spelling():
    header = "#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\tSample1"
    broken = "chr1\t10\tbroken\ta\tg\t.\tPASS\t\tGT\t0/1"
    breakend = "chr1\t11\tbreakend\ta\ta[chr2:42[\t.\tPASS\t.\tGT\t0/1"
    invalid = "chr1\t12\tbadalt\tA\t?\t.\tPASS\t."
    result = VcfBatchResponse.model_validate(
        evaluate_vcf_batch("\r\n".join([header, broken, breakend, invalid]))
    ).model_dump()
    assert result["header_lines"] == [header]
    row, adjacency, bad_alt = result["variants"]
    assert (row["status"], row["info_text"], row["format"], row["samples"]) == (
        "invalid",
        "",
        "GT",
        ["0/1"],
    )
    assert row["raw_line"] == broken
    assert adjacency["status"] == "unsupported"
    assert (adjacency["ref_allele"], adjacency["alt_allele"]) == ("a", "a[chr2:42[")
    assert bad_alt["status"] == "invalid"
    assert "ALT" in bad_alt["reason"]


def test_alphabet_validity_and_operation_eligibility(registry):
    sequence = "N" * 20
    inspected = analysis.validate(ValidateRequest(sequence=sequence))
    checked = analysis.validate(ValidateRequest(sequence=sequence, operation="classify"))
    assert inspected["is_valid"] is checked["is_valid"] is True
    assert inspected["analysis_eligible"] is None
    assert checked["analysis_eligible"] is False
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(registry=registry)))
    with pytest.raises(ApiError) as exc:
        analysis.classify(ClassifyRequest(sequence=sequence), request)
    assert exc.value.detail == checked["analysis_message"]


def test_overlapping_resistance_reference_labels_are_reported(registry, amr_reference):
    registry.get("amr").references.append({**amr_reference, "id": "other", "gene_symbol": "Other"})
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(registry=registry)))
    result = analysis.amr(AmrRequest(sequence=amr_reference["sequence"]), request)
    assert len(result["hits"]) == 2
    assert any("overlapping coordinates" in warning for warning in result["warnings"])


def test_asset_download_keeps_installed_files_on_failed_verification(tmp_path, monkeypatch):
    import huggingface_hub

    folder = tmp_path / "saved_models" / "dnabert2"
    folder.mkdir(parents=True)
    installed = folder / "config.json"
    installed.write_text("reviewed", encoding="utf-8")
    manifest = tmp_path / "asset-manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "assets": {
                    "dnabert2": {
                        "files": [
                            {
                                "path": str(installed.relative_to(tmp_path)),
                                "sha256": assets.sha256(installed),
                            }
                        ]
                    }
                }
            }
        ),
        encoding="utf-8",
    )

    def download_fixture(*, local_dir, **kwargs):
        (Path(local_dir) / "config.json").write_text("different", encoding="utf-8")

    monkeypatch.setattr(assets, "ROOT", tmp_path)
    monkeypatch.setattr(assets, "MANIFEST", manifest)
    monkeypatch.setattr(huggingface_hub, "snapshot_download", download_fixture)
    with pytest.raises(SystemExit, match="mismatched"):
        assets.download("dnabert2")
    assert installed.read_text(encoding="utf-8") == "reviewed"


def test_vcf_preserves_deletion_and_never_invents_locus():
    result = evaluate_vcf_batch(
        "1\t99999999\tnovel\tA\tT\t99\tPASS\t.\n7\t117559590\tdeletion\tCTT\tC\t99\tPASS\tGENE=CFTR;CLNSIG=Pathogenic"
    )
    assert result["total_variants"] == result["unsupported_count"] == 2
    assert result["scored_count"] == result["pathogenic_count"] == 0
    first, second = result["variants"]
    assert first["gene_symbol"] is None and first["position"] == 99999999
    assert second["ref_allele"] == "CTT" and second["alt_allele"] == "C"
    assert second["pathogenicity_score"] is None
    assert second["database_annotation"] == "Pathogenic"


def test_vcf_exact_mapping_requires_reference_match(mutation_model):
    sequence = "ATGGTGCACCTGACTCCTGAGGAG"
    mapping = {
        ("GRCh38", "11", 100, "T", "A"): {
            "sequence": sequence,
            "position_in_sequence": 20,
            "strand": "-",
            "cds_start": 1,
            "transcript_id": "fixture_transcript",
            "gene_symbol": "fixture_gene",
        }
    }
    record = "##reference=GRCh38\n11\t100\tfixture\tT\tA\t99\tPASS\tCLNSIG=Benign"
    row = evaluate_vcf_batch(record, mutation_model, mapping)["variants"][0]
    assert row["status"] == "scored"
    assert row["hgvs_p"] == "p.Glu7Val"
    assert row["database_annotation"] == "Benign"
    assert row["pathogenicity_score"] != 0.1  # input annotation does not overwrite model output
    mapping[next(iter(mapping))]["position_in_sequence"] = 2
    assert evaluate_vcf_batch(record, mutation_model, mapping)["variants"][0]["status"] == "invalid"


@pytest.mark.parametrize(
    "line", ["11", "11\tnot-a-position\tid\tA\tG\t.\tPASS\t.", "11\t0\tid\tA\tG\t.\tPASS\t."]
)
def test_bad_vcf_rows_are_retained(line):
    result = evaluate_vcf_batch(line)
    assert result["invalid_count"] == 1
    assert result["variants"][0]["status"] == "invalid"
    assert parse_vcf_record(line)["error"]


def test_vcf_record_limits():
    with pytest.raises(ValueError, match="1,000"):
        parse_vcf_text("11\t1\tid\tA\tG\t.\tPASS\t.\n" * 1001)
    with pytest.raises(ValueError, match="2 MiB"):
        parse_vcf_text("é" * 1048577)


def test_resolver_contract_and_unsupported_deletion(client):
    record = client.post("/api/resolve/variant", json={"identifier": "rs334"}).json()
    assert record["supports_snv"]
    assert record["flanking_sequence"][record["target_position_in_seq"] - 1] == record["ref_base"]
    deletion = client.post("/api/resolve/variant", json={"identifier": "rs113993960"}).json()
    assert deletion["is_resolved"] and not deletion["supports_snv"]
    assert deletion["flanking_sequence"] is None


def test_external_resolution_failure_does_not_invent_data(monkeypatch):
    import requests

    def fail(*args, **kwargs):
        raise requests.ConnectionError("fixture offline")

    monkeypatch.setattr(requests, "get", fail)
    result = resolve_variant_identifier("rs999999999")
    assert not result["is_resolved"]
    assert "flanking_sequence" not in result
    assert "gnomad_maf" not in result


def test_missing_assets_disable_inference(tmp_path):
    registry = ModelRegistry(root=tmp_path)
    with TestClient(create_app(registry), raise_server_exceptions=False) as client:
        assert client.get("/api/health").json()["status"] == "operational"
        assert (
            client.get("/api/readiness").json()["capabilities"]["classifier"]["state"]
            == "unavailable"
        )
        response = client.post("/api/classify", json={"sequence": "ACGT" * 20})
        assert response.status_code == 503
        assert response.json()["code"] == "model_unavailable"
    with pytest.raises(RuntimeError):
        SequenceClassifierPredictor(weights_path=str(tmp_path / "missing.pt")).predict("ACGT" * 20)
    with pytest.raises(RuntimeError):
        MarkovDNAGenerator(model_path=str(tmp_path / "missing.json")).generate()


def test_independent_startup_and_busy_slots(tmp_path):
    class Model:
        has_trained_weights = True
        references = ["fixture"]

    def loader(name, root):
        if name == "classifier":
            raise ValueError("Broken classifier fixture")
        return Model()

    for name in ("classifier", "mutation", "generator", "amr"):
        path = tmp_path / ASSETS[name]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("fixture")
    registry = ModelRegistry(tmp_path, loader)
    registry.initialize_baselines()
    assert set(registry.models) == {"mutation", "generator", "amr"}
    with registry.analysis():
        with registry.analysis():
            with pytest.raises(ApiError) as error:
                with registry.analysis():
                    pass
            assert error.value.code == "analysis_busy"
    with registry.analysis():
        pass
    with pytest.raises(RuntimeError), registry.analysis("mutation"):
        raise RuntimeError("injected inference failure")
    with registry.analysis("mutation"), registry.analysis("amr"):
        pass


def test_api_limits_structured_errors_and_input_integrity(client):
    for route, payload in [
        ("/api/classify", {"sequence": "A" * 5001}),
        ("/api/amr", {"sequence": "A" * 20001}),
        ("/api/classify", {"sequence": "ACGTZ" * 10}),
        ("/api/scan", {"sequence": "ACGT" * 12500, "stride": 10}),
    ]:
        response = client.post(route, json=payload)
        assert response.status_code == 400
        assert response.json()["code"] and response.json()["request_id"]
        assert response.headers["X-Request-ID"] == response.json()["request_id"]
    bad = client.post(
        "/api/mutation",
        json={"reference_sequence": "ATG" * 20, "position": 0, "alternate_base": "T"},
    )
    assert bad.status_code == 422 and bad.json()["fields"]


def test_no_fake_generator_score_when_classifier_is_missing(client, registry):
    registry.models.pop("classifier")
    result = client.post("/api/generate", json={"count": 2, "length": 100}).json()
    assert len(result["sequences"]) == 2
    assert all(row["promoter_fidelity_pct"] is None for row in result["sequences"])


def test_hostile_vcf_text_is_preserved_as_data(client):
    identifier = "<img/src=x/onerror=alert(1)>"
    result = client.post(
        "/api/vcf/batch", json={"vcf_text": f"1\t10\t{identifier}\tA\tG\t.\tPASS\t."}
    ).json()
    assert result["variants"][0]["variant_id"] == identifier
    assert result["variants"][0]["status"] == "unsupported"


def test_logging_omits_sequence_and_identifier(client, caplog):
    import logging

    with caplog.at_level(logging.INFO, logger="genomelens"):
        client.post("/api/classify", json={"sequence": "ACGTTGCA" * 10})
    assert "operation=/api/classify" in caplog.text
    assert "ACGTTGCA" not in caplog.text


def test_contract_export_is_model_free():
    app = create_app(initialize_models=False)
    assert app.state.registry.models == {}
    assert "/api/readiness" in app.openapi()["paths"]
    assert "ErrorResponse" in app.openapi()["components"]["schemas"]


def test_body_limit_and_unknown_api_errors(client):
    response = client.post("/api/vcf/batch", json={"vcf_text": "A" * (2 * 1024 * 1024)})
    assert response.status_code == 413
    assert response.json()["code"] == "body_too_large"
    assert client.get("/api").status_code == 404
    assert client.get("/api/not-a-route").json()["code"] == "not_found"


def test_vcf_request_limit_counts_streamed_json_bytes(client):
    from server.config import LIMITS

    row = "chr1\t20\tid\tA\tT\t.\tPASS\t."

    def encode(text):
        return json.dumps({"vcf_text": text}).encode("utf-8")

    padding = LIMITS["body_bytes"] - len(encode("#\n" + row))
    text = "#" + "a" * padding + "\n" + row
    body = encode(text)
    assert len(body) == LIMITS["body_bytes"]
    assert (
        client.post(
            "/api/vcf/batch", content=body, headers={"Content-Type": "application/json"}
        ).status_code
        == 200
    )
    oversized = encode(text + "a")
    chunks = (oversized[offset : offset + 32768] for offset in range(0, len(oversized), 32768))
    response = client.post(
        "/api/vcf/batch", content=chunks, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413


def test_disallowed_origin_gets_no_cors_permission(client):
    response = client.get("/api/readiness", headers={"Origin": "https://unrelated.example"})
    assert "access-control-allow-origin" not in response.headers


def test_structure_service_failure_is_actionable(client, monkeypatch):
    import requests
    from server.external import fetch_structure

    fetch_structure.cache_clear()

    def fail(*args, **kwargs):
        raise requests.ConnectionError("fixture offline")

    monkeypatch.setattr(requests, "get", fail)
    response = client.get("/api/structure/pdb/FIX123")
    assert response.status_code == 502
    assert response.json()["code"] == "structure_unavailable"
    assert response.json()["request_id"]
