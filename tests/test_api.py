"""
GenomeLens - Comprehensive FastAPI Integration & Endpoint Tests
Module: tests.test_api
"""

import pytest


def test_api_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "operational"
    assert "models" in data
    assert data["models"]["classifier_trained"] is True
    assert data["models"]["mutation_trained"] is True


def test_api_validate_valid(client):
    res = client.post("/api/validate", json={"sequence": "ATGCATGCATGC"})
    assert res.status_code == 200
    data = res.json()
    assert data["is_valid"] is True
    assert data["length"] == 12
    assert data["gc_content"] == 50.0


def test_api_validate_invalid(client):
    res = client.post("/api/validate", json={"sequence": "ATGCZ123"})
    assert res.status_code == 200
    data = res.json()
    assert data["is_valid"] is False
    assert len(data["bad_indices"]) > 0


def test_api_classify(client):
    seq = "ACATTTGCTTCTGACACAACTGTGTTCACTAGCAACCTCAAACAGACACCATGGTGCATCTGACTCCTGAGGAGAAGTCT" * 4
    res = client.post("/api/classify", json={"sequence": seq, "compute_saliency": True})
    assert res.status_code == 200
    data = res.json()
    assert "predicted_class" in data
    assert "probabilities" in data
    assert len(data["probabilities"]) == 4
    assert data["saliency_scores"] is not None
    assert len(data["saliency_scores"]) == len(seq)


def test_api_scan(client):
    seq = "ATGC" * 100  # 400 bp
    res = client.post("/api/scan", json={"sequence": seq, "window_size": 300, "stride": 50})
    assert res.status_code == 200
    data = res.json()
    assert data["total_length"] == 400
    assert data["total_windows"] > 0
    assert len(data["windows"]) == data["total_windows"]


def test_api_mutation(client):
    seq = "ATGGATTTATCTGCTCTTCGCGTTGAAGAAGTACAAAATGTCATTAATGCTATGCAGAAAATCTTAGAGTGTCCCATCT" * 4
    res = client.post(
        "/api/mutation",
        json={
            "reference_sequence": seq,
            "position": 181,
            "alternate_base": "G",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["reference_base"] == seq[180]
    assert data["alternate_base"] == "G"
    assert "pathogenicity_score" in data
    assert "verdict" in data
    assert "flanking_window_wt" in data


def test_api_generate(client):
    res = client.post("/api/generate", json={"count": 3, "length": 200, "seed_kmer": "TATAA"})
    assert res.status_code == 200
    data = res.json()
    assert len(data["sequences"]) == 3
    for s in data["sequences"]:
        assert s["length"] == 200
        assert "promoter_fidelity_pct" in s


def test_api_amr_positive(client):
    bla_seq = client.app.state.registry.models["amr"].references[0]["sequence"][:150]
    res = client.post("/api/amr", json={"sequence": bla_seq, "min_identity": 70.0})
    assert res.status_code == 200
    data = res.json()
    assert len(data["fragments"]) >= 1
    assert data["fragments"][0]["gene_symbol"] == "fixture-AMR"


def test_api_examples_and_card(client):
    res_ex = client.get("/api/examples")
    assert res_ex.status_code == 200
    assert "presets" in res_ex.json()
    assert "hbb_full_gene" in res_ex.json()

    res_card = client.get("/api/model-card")
    assert res_card.status_code == 200
    assert "metrics" in res_card.json()

    res_dis = client.get("/api/diseases")
    assert res_dis.status_code == 200
    assert "sickle_cell" in res_dis.json()


def test_api_foundation_endpoints(client):
    # 1. Foundation embed
    res_emb = client.post("/api/foundation/embed", json={"sequence": "ATGCGTACGTTAGC"})
    assert res_emb.status_code == 200
    data_emb = res_emb.json()
    assert data_emb["embedding_dim"] == 512
    assert len(data_emb["sample_values"]) == 10
    assert "nucleotide-transformer" in data_emb["model_name"]

    # 2. Foundation delta
    res_delta = client.post(
        "/api/foundation/delta",
        json={
            "ref_sequence": "ATGCGTACGTTAGC",
            "mut_sequence": "ATGCGAACGTTAGC",
        },
    )
    assert res_delta.status_code == 200
    data_delta = res_delta.json()
    assert isinstance(data_delta["cosine_delta"], float)
    assert 0.0 <= data_delta["cosine_delta"] <= 2.0

    # 3. Mutation with foundation scoring enabled
    seq = "ATGGATTTATCTGCTCTTCGCGTTGAAGAAGTACAAAATGTCATTAATGCTATGCAGAAAATCTTAGAGTGTCCCATCT" * 4
    res_mut = client.post(
        "/api/mutation",
        json={
            "reference_sequence": seq,
            "position": 181,
            "alternate_base": "G",
            "use_foundation": True,
        },
    )
    assert res_mut.status_code == 200
    data_mut = res_mut.json()
    assert data_mut["foundation_delta"] is not None
    assert isinstance(data_mut["foundation_delta"], float)


def test_api_vcf_batch_endpoint(client):
    vcf_text = """#CHROM	POS	ID	REF	ALT	QUAL	FILTER	INFO
11	20	rs334	A	T	99	PASS	GENE=HBB
17	181	rs28897700	T	G	95	PASS	GENE=BRCA1
"""
    res = client.post("/api/vcf/batch", json={"vcf_text": vcf_text})
    assert res.status_code == 200
    data = res.json()
    assert data["total_variants"] == 2
    assert len(data["variants"]) == 2
    assert data["variants"][0]["variant_id"] == "rs334"


def test_api_gene_catalog_endpoints(client):
    # 1. Full catalog
    res = client.get("/api/genes")
    assert res.status_code == 200
    genes = res.json()["genes"]
    assert len(genes) >= 5

    # 2. Single gene
    res_tp53 = client.get("/api/genes/TP53")
    assert res_tp53.status_code == 200
    assert res_tp53.json()["symbol"] == "TP53"

    # 3. 404 for unknown gene
    res_fake = client.get("/api/genes/UNKNOWN_GENE_XYZ")
    assert res_fake.status_code == 404


def test_api_genome_info_endpoint(client):
    res = client.get("/api/genome/info")
    assert res.status_code == 200
    info = res.json()
    assert "total_haploid_bases" in info
    assert info["total_haploid_bases"] > 3_000_000_000
    assert info["total_chromosomes"] == 24
