"""
GenomeLens - Unit Tests for Live Variant Resolver & 3D Structure Endpoints
Test file: tests/test_resolver.py
"""

import pytest
from src.resolver import resolve_variant_identifier


def test_resolve_rs334_sickle_cell():
    res = resolve_variant_identifier("rs334")
    assert res["is_resolved"] is True
    assert res["gene_symbol"] == "HBB"
    assert res["ref_base"] == "A"
    assert res["alt_base"] == "T"
    assert res["clinical_significance"] == "Pathogenic"
    assert res["target_position_in_seq"] == 20
    assert "flanking_sequence" in res
    assert res["gnomad_maf"] > 0


def test_resolve_rs28897700_brca1():
    res = resolve_variant_identifier("rs28897700")
    assert res["is_resolved"] is True
    assert res["gene_symbol"] == "BRCA1"
    assert res["ref_base"] == "T"
    assert res["alt_base"] == "G"
    assert res["clinical_significance"] == "Pathogenic"


def test_api_resolve_variant_endpoint(client):
    resp = client.post("/api/resolve/variant", json={"identifier": "rs334"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_resolved"] is True
    assert data["gene_symbol"] == "HBB"
    assert data["ref_base"] == "A"
    assert data["alt_base"] == "T"


def test_api_structure_endpoint(client):
    resp = client.get("/api/structure/P68871")
    assert resp.status_code == 200
    data = resp.json()
    assert data["uniprot_id"] == "P68871"
    assert "AF-P68871-F1" in data["alphafold_id"]
    assert "pdb" in data["pdb_url"]
    assert data["highlight_residue"] == 7
