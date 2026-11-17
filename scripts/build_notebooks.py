"""Build executable notebooks for the installed GenomeLens studio assets."""

import json
from pathlib import Path

NOTEBOOKS_DIR = Path(__file__).resolve().parent.parent / "notebooks"
SETUP = """from pathlib import Path
import sys

root = next((p for p in (Path.cwd(), *Path.cwd().parents)
             if (p / 'asset-manifest.json').is_file()), None)
if root is None:
    raise RuntimeError('Open this notebook from the released GenomeLens project.')
if str(root) not in sys.path:
    sys.path.insert(0, str(root))
from server.registry import ModelRegistry
from server.services import AnalysisService

studio = AnalysisService(ModelRegistry(root=root))
"""

NOTEBOOKS = [
    (
        "01_train_sequence_classifier.ipynb",
        "Sequence classifier walkthrough",
        "Run the installed synthetic-trained CNN and inspect class scores and attribution coverage.",
        """from server.schemas import ClassifyRequest

result = studio.classify(ClassifyRequest(sequence='ACGT' * 75, compute_saliency=True))
print(result['probabilities'])
print('Attribution positions', len(result['saliency_scores']))
print(result['warnings'])
""",
    ),
    (
        "02_train_mutation_predictor.ipynb",
        "Variant comparison walkthrough",
        "Inspect an exploratory comparison and an indeterminate coding consequence. Recorded training metrics come from synthetic pairs.",
        """from server.schemas import MutationRequest

result = studio.mutation(MutationRequest(
    reference_sequence='ANC' + 'ACG' * 7, position=1, alternate_base='T',
    sequence_context='coding',
))
print(result['comparison_score'], result['score_method'])
print(result['codon_info']['description'])
""",
    ),
    (
        "03_train_generative_dna.ipynb",
        "Synthetic sampler walkthrough",
        "Inspect the installed Markov baseline and summarize its educational example outputs.",
        """from server.schemas import GenerateRequest

result = studio.generate(GenerateRequest(count=5, length=200))
sequences = result['sequences']
print('Lengths', [len(record['sequence']) for record in sequences])
print('Unique examples', len({record['sequence'] for record in sequences}))
print('Mean GC', result['mean_gc_content'])
print(result['warnings'])
""",
    ),
    (
        "04_evaluate_amr_card.ipynb",
        "Resistance similarity walkthrough",
        "Exercise alignment on a bundled illustrative reference. This is a smoke check of the local matcher.",
        """from server.schemas import AmrRequest

reference = studio.registry.get('amr').references[0]
result = studio.amr(AmrRequest(sequence=reference['sequence']))
print([(row['gene_symbol'], row['reference_coverage_pct']) for row in result['hits']])
print('Fragments', len(result['fragments']))
print(result['warnings'])
""",
    ),
]


def build_all_notebooks():
    for filename, title, description, example in NOTEBOOKS:
        intro = (
            f"# {title}\n\n{description}\n\n"
            "Use the project Python environment and prepare the local assets described in README.md. "
            "In Colab, open or mount the matching project release before running the cells. "
            "See docs/evaluation.md for the held-out evaluation workflow.\n"
        )
        notebook = {
            "cells": [
                {"cell_type": "markdown", "metadata": {}, "source": intro.splitlines(True)},
                *[
                    {
                        "cell_type": "code",
                        "execution_count": None,
                        "metadata": {},
                        "outputs": [],
                        "source": source.splitlines(True),
                    }
                    for source in (SETUP, example)
                ],
            ],
            "metadata": {"language_info": {"name": "python"}},
            "nbformat": 4,
            "nbformat_minor": 0,
        }
        (NOTEBOOKS_DIR / filename).write_text(
            json.dumps(notebook, indent=1) + "\n", encoding="utf-8"
        )
        print(f"Generated {filename}")


if __name__ == "__main__":
    build_all_notebooks()
