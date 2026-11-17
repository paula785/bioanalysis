# Local assets

Large weights are deliberately distributed separately from source. The root
`asset-manifest.json` records the reviewed local hashes, provenance, provider
revisions, and preparation commands. A hash identifies a file; it does not validate
its biological content.

The Python files in the foundation-model directories are provider source from the
pinned revisions named in the manifest. They retain their original notices and
model licenses: DNABERT-2 (Apache-2.0) and Nucleotide Transformer (CC BY-NC-SA 4.0).
The project's MIT license applies to GenomeLens source, not to those model assets.

Inference uses local files only, including model code. It never fills a missing
weight with an initialized random network. Run `python scripts/assets.py validate`
from the project root to inspect availability without downloading anything.

For an explicit provider download, use `python scripts/assets.py download
dnabert2` or `python scripts/assets.py download foundation`. Existing safetensors
weights are preserved. A converted provider weight container can have a different
byte hash; review it and explicitly record a new manifest only after checking the
source revision and local changes.
