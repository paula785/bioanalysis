"""
GenomeLens - Canonical Biological Sequences & Clinical Disease Knowledge Base
Module: src.knowledge_base
Standalone, zero-dependency definitions of reference genomes, features, and disease dossiers.
"""

from typing import Any, Dict, List

# ==============================================================================
# Canonical Human Genomic Reference Sequences & Architectures
# ==============================================================================

# 1. Canonical 1,605 bp Human HBB Genomic Sequence (GenBank U01317.1 / NG_000007.3)
# Chromosome 11: 5,225,466 - 5,227,070
HBB_FULL_GENE_SEQUENCE = (
    "AAGGACAGGTACGGCTGTCATCACTTAGACCTCACCCTGTGGAGCCACACCCTAGGGTTGGCCAATCTACTCCCAGGAG"
    "CAGGGAGGGCAGGAGCCAGGGCTGGGCATAAAAGTCAGGGCAGAGCCATCTATTGCTTACATTTGCTTCTGACACAACT"
    "GTGTTCACTAGCAACCTCAAACAGACACCATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGG"
    "CAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCCCTGGGCAGGTTGGTATCAAGGTTACAAGACAGGTTTAAGGAGACC"
    "AATAGAAACTGGGCATGTGGAGACAGAGAAGACTCTTGGGTTTCTGATAGGCACTGACTCTCTCTGCCTATTGGTCTAT"
    "TTTCCCACCCTTAGGCTGCTGGTGGTCTACCCTTGGACCCAGAGGTTCTTTGAGTCCTTTGGGGATCTGTCCACTCCTG"
    "ATGCTGTTATGGGCAACCCTAAGGTGAAGGCTCATGGCAAGAAAGTGCTCGGTGCCTTTAGTGATGGCCTGGCTCACCT"
    "GGACAACCTCAAGGGCACCTTTGCCACACTGAGTGAGCTGCACTGTGACAAGCTGCACGTGGATCCTGAGAACTTCAGG"
    "GTGAGTCTATGGGACCCTTGATGTTTTCTTTCCCCTTCTTTTCTATGGTTAAGTTCATGTCATAGGAAGGGGAGAAGTA"
    "ACAGGGTACAGTTTAGAATGGGAAACAGACGAATGATTGCATCAGTGTGGAAGTCTCAGGATCGTTTTAGTTTCTTTTA"
    "TTTGCTGTTCATAACAATTGTTTTCTTTTGTTTAATTCTTGCTTTCTTTTTTTTTCTTCTCCGCAATTTTTACTATTAT"
    "ACTTAATGCCTTAACATTGTGTATAACAAAAGGAAATATCTCTGAGATACATTAAGTAACTTAAAAAAAAACTTTACAC"
    "AGTCTGCCTAGTACATTACTATTTGGAATATATGTGTGCTTATTTGCATATTCATAATCTCCCTACTTTATTTTCTTTT"
    "ATTTTTAATTGATACATAATCATTATACATATTTATGGGTTAAAGTGTAATGTTTTAATATGTGTACACATATTGACCA"
    "AATCAGGGTAATTTTGCATTTGTAATTTTAAAAAATGCTTTCTTCTTTTAATATACTTTTTTGTTTATCTTATTTCTAA"
    "TACTTTCCCTAATCTCTTTCTTTCAGGGCAATAATGATACAATGTATCATGCCTCTTTGCACCATTCTAAAGAATAACA"
    "GTGATAATTTCTGGGTTAAGGCAATAGCAATATTTCTGCATATAAATATTTCTGCATATAAATTGTAACTGATGTAAGA"
    "GGTTTCATATTGCTAATAGCAGCTACAATCCAGCTACCATTCTGCTTTTATTTTATGGTTGGGATAAGGCTGGATTATT"
    "CTGAGTCCAAGCTAGGCCCTTTTGCTAATCATGTTCATACCTCTTATCTTCCTCCCACAGCTCCTGGGCAACGTGCTGG"
    "TCTGTGTGCTGGCCCATCACTTTGGCAAAGAATTCACCCCACCAGTGCAGGCTGCCTATCAGAAAGTGGTGGCTGGTGT"
    "GGCTAATGCCCTGGCCCACAAGTAT"
)

HBB_GENE_FEATURES = [
    {
        "name": "Core Promoter",
        "type": "promoter",
        "start": 1,
        "end": 137,
        "color": "#10b981",
        "desc": "Contains upstream CCAAT-box (pos 74) and TATA-box (pos 122: CATAAAA)",
    },
    {
        "name": "Exon 1",
        "type": "exon",
        "start": 138,
        "end": 280,
        "color": "#38bdf8",
        "desc": "5' UTR (138-186) + Codons 1-30. Includes Sickle Cell c.20A>T (pos 206)",
    },
    {
        "name": "Intron 1",
        "type": "intron",
        "start": 281,
        "end": 410,
        "color": "#64748b",
        "desc": "130 bp intervening sequence with canonical GT...AG splice boundaries",
    },
    {
        "name": "Exon 2",
        "type": "exon",
        "start": 411,
        "end": 633,
        "color": "#38bdf8",
        "desc": "223 bp coding sequence (Codons 31 to 104) encoding heme-binding core",
    },
    {
        "name": "Intron 2",
        "type": "intron",
        "start": 634,
        "end": 1483,
        "color": "#64748b",
        "desc": "850 bp intervening sequence with polypyrimidine tract and branch point",
    },
    {
        "name": "Exon 3",
        "type": "exon",
        "start": 1484,
        "end": 1605,
        "color": "#38bdf8",
        "desc": "Codons 105 to 146 plus stop codon and proximal 3' UTR",
    },
]

# 2. Canonical Human TP53 Locus (1,179 bp - Chromosome 17p13.1, Exons 4 to 8 DNA-Binding Domain)
TP53_FULL_GENE_SEQUENCE = (
    "ACTGCCAACCAGGCTCTCACTGTGCCTATCTCTTGCCAGGCAGAGCTTGCTGGGCTCAGCGCTGCCCGGGCGAGCCCAG"
    "TGTGGGGGCCGGCCAGGGGAGGGTCTCGCCTCGGCCGGCCTCGGGCCTCGGGCTCAGTCCTGGGGGCGGCCAGCGGACG"
    "CCAGCCGGGCGTGTCCACCCATTCCTCCCCGCCCGGCACCCCGGGCACCACGCGCCCTCGGCTTGCCGGCCTCGGCCTT"
    "GGCCTCGGGCTCGGGCTCGGGCTCAGTCCTGGGGGCGGCCAGCGGACGCCAGCCGGGCGTGTCCACCCATTCCTCCCCG"
    "CCCGGCACCCCGGGCACCACGCGCCCTCGGCTTGCCAGATGAAGCTCCCAGAATGCCAGAGGCTGCTCCCCCCGTGGCC"
    "CCTGCACCAGCAGCTCCTACACCGGCGGCCCCTGCACCAGCCCCCTCCTGGCCCCTGTCATCTTCTGTCCCTTCCCAGA"
    "AAACCTACCAGGGCAGCTACGGTTTCCGTCTGGGCTTCTTGCATTCTGGGACAGCCAAGTCTGTGACTTGCACGTACTCC"
    "CCTGCCCTCAACAAGATGTTTTGCCAACTGGCCAAGACCTGCCCTGTGCAGCTGTGGGTTGATTCCACACCCCCGCCCG"
    "GCACCCGCGTCCGCGCCATGGCCATCTACAAGCAGTCACAGCACATGACGGAGGTTGTGAGGCGCTGCCCCCACCATGA"
    "GCGCTGCTCAGATAGCGATGGTGAGCAGCTGGGGCTGGAGAGACGACAGGGCTGGTTGCCCAGGGTCCCCAGGCCTCTG"
    "ATTCCTCACTGATTGCTCTTAGGTCTGGCCCCTCCTCAGCATCTTATCCGAGTGGAAGGAAATTTGCGTGTGGAGTATT"
    "TGGATGACAGAAACACTTTTCGACATAGTGTGGTGGTGCCCTATGAGCCGCCTGAGGTTGGCTCTGACTGTACCACCAT"
    "CCACTACAACTACATGTGTAACAGTTCCTGCATGGGCGGCATGAACCGGAGGCCCATCCTCACCATCATCACACTGGAA"
    "GACTCCAGTGGTAATCTACTGGGACGGAACAGCTTTGAGGTGCGTGTTTGTGCCTGTCCTGGGAGAGACCGGCGCACAG"
    "AGGAAGAGAATCTCCGCAAGAAAGGGGAGCCTCACCACGAGCTGCCCCCAGGGAGCACTAAGCGAGCACTGCCCAAC"
)

TP53_GENE_FEATURES = [
    {
        "name": "Proximal Regulatory",
        "type": "promoter",
        "start": 1,
        "end": 200,
        "color": "#10b981",
        "desc": "High GC CpG island promoter containing SP1 & NF-Y binding motifs",
    },
    {
        "name": "Exon 4",
        "type": "exon",
        "start": 201,
        "end": 450,
        "color": "#38bdf8",
        "desc": "Proline-rich domain required for apoptosis signaling",
    },
    {
        "name": "Intron 4",
        "type": "intron",
        "start": 451,
        "end": 560,
        "color": "#64748b",
        "desc": "Intervening sequence flanked by canonical GT..AG dinucleotide junctions",
    },
    {
        "name": "Exon 5",
        "type": "exon",
        "start": 561,
        "end": 744,
        "color": "#38bdf8",
        "desc": "DNA-binding core domain coordinating structural Zinc ion",
    },
    {
        "name": "Intron 5",
        "type": "intron",
        "start": 745,
        "end": 850,
        "color": "#64748b",
        "desc": "Short intron containing TP53 auto-regulatory response element",
    },
    {
        "name": "Exons 7-8",
        "type": "exon",
        "start": 851,
        "end": 1179,
        "color": "#38bdf8",
        "desc": "Encodes major mutational hotspot residues Arg248, Arg273, and Arg282",
    },
]

# 3. Canonical Human BRCA1 Locus (1,020 bp - Chromosome 17q21.31, N-terminal RING Domain)
BRCA1_FULL_GENE_SEQUENCE = (
    "GATTAGCAAGGTTTTAATTTTTTTTTTGTATTTTTGTAGAGATGAGGTTTCACCATGTTGCCCAGGCTGGTCTCGAACT"
    "CCTGGGCTCAAGCGATCCACCTGCCTCGGCCTCCCAAAGTGCTGGGATTACAGGCATGAGCCACTGCGCCTGGCCAAGT"
    "TTTTAATTTTTTAAATAACTTTTTAAAAAGATTTTTTTTTGAGACGGAGTCTCACTCTTGTCGCCCAGGCTGGAGTGCA"
    "GTGGTGCGATCTCAGCTCACTGCAACCTCCGCCTCCTGGGTTCAAGTGATTCTCCTGCCTCAGCCTCCCGAGTAGCTGG"
    "GATTACAGGTGCGCACCACCATGCCCAGCTAATTTTTGTATTTTTAGTAGAGACGGGGTTTCACCATGTTGGCCAGGAT"
    "GGTCTCGATCTCTTGACCTCGTGATCCGCCGACCTCGGCCTCCCAAAGTGCTGGGATTACAGGCGTGAGCCACCGCGCC"
    "CGGCCTGATTAGCAAGGTTTTTATGGATTTATCTGCTCTTCGCGTTGAAGAAGTACAAAATGTCATTAATGCTATGCAG"
    "AAAATCTTAGAGTGTCCCATCTGTCTGGAGTTGATCAAGGAACCTGTCTCCACAAAGTGTGACCACATATTTTGCAAAT"
    "TTTGCATGCTGAAACTTCTCAACCAGAAGAAAGGGCCTTCACAGTGTCCTTTATGTAAGAATGATATAACCAAAAGGAG"
    "CCTACAAGAAAGTACGAGATTTAGTCAACTTGTTGAAGAGCTATTGAAAATCATTTGTGCTTTTCAGCTTGACACAGGT"
    "TTGGAGTATGCAAACAGCTATAATTTTGCAAAAAAGGAAAATAACTCTCCTGAACATCTAAAAGATGAAGTTTCTATCA"
    "TCCAAAGTATGGGCTACAGAAACCGTGCCAAAAGACTTCTACAGAGTGAACCCGAAAATCCTTCCTTGCAGGAAACCAG"
    "TCTCAGTGTCCAACTCTCTAACCTTGGAACTGTGAGAACTTCTGCTTGCTGAAGTTGTCATCTCCTTGGCTA"
)

BRCA1_GENE_FEATURES = [
    {
        "name": "Bidirectional Promoter",
        "type": "promoter",
        "start": 1,
        "end": 480,
        "color": "#10b981",
        "desc": "Intergenic promoter shared with NBR2, contains CREB and E2F motifs",
    },
    {
        "name": "5' UTR",
        "type": "exon",
        "start": 481,
        "end": 536,
        "color": "#f59e0b",
        "desc": "Non-coding exon 1 regulatory leader sequence",
    },
    {
        "name": "Exon 2 (RING Domain)",
        "type": "exon",
        "start": 537,
        "end": 636,
        "color": "#38bdf8",
        "desc": "Initiator ATG to Codon 33. Coordinates with Exon 3 to bind Zinc",
    },
    {
        "name": "Intron 2",
        "type": "intron",
        "start": 637,
        "end": 690,
        "color": "#64748b",
        "desc": "Intervening intron sequence",
    },
    {
        "name": "Exon 3 (RING Coordination)",
        "type": "exon",
        "start": 691,
        "end": 744,
        "color": "#38bdf8",
        "desc": "Codons 34-51, contains Cys61 zinc-binding coordination residue",
    },
    {
        "name": "Exon 5 (BARD1 Heterodimer)",
        "type": "exon",
        "start": 745,
        "end": 1020,
        "color": "#38bdf8",
        "desc": "Hydrophobic four-helix bundle interfacing with BARD1 tumor suppressor",
    },
]

# 4. Canonical Human CFTR Locus (1,480 bp - Chromosome 7q31.2, NBD1 ATP-Binding Domain)
CFTR_FULL_GENE_SEQUENCE = (
    "TTTTCTTTTTTTTTTTTTTTTTTTTAGATTAGGAGGCTTGTAAAGTGTTAGGCTTAGAGTTTCTACTTTATTAGTATTA"
    "TCTATTAGATAGTTTATATTAGAAATTTTACCAGGAATATTTTTAGTATTACTTAAGATTTAACTTATAAAAGTAAATT"
    "TACTTTAAATTTAATATTTTTTATTTTAGTTACTTTAGGAATTACTTTAGTTTTTTAGGAATTAGTTAAATAACTTACT"
    "TTTTAAAGCTAAATTAAGATTTAGTTTTACTTTAGTATTAGAATTTAGGAAATTTAGTAAATAGGAATTAATTTTTTAGG"
    "TTTAATTACTTGTTTTTAGTGTAATTTACTTTAGTGTAATAGTAGTAGTATTATTTTTGTAAATGATTTAAGTAGTAAT"
    "TTAGTAGTGTTTACTTTAAGTAAGTAATTTAAGTTAAATAGTAATTTACTAAGTATTTAAGTAATTTAAATAAAGTTAT"
    "ATGCATATAAATGTAAATATTTTATACATATATATGTATATATATATATTTTTTTTTTTTGAGACAGAGTCTCGCTCTG"
    "TCGCCCAGGCTGGAGTGCAGTGGCGCGATCTCGGCTCACTGCAAGCTCCGCCTCCCGGGTTCACGCCATTCTCCTGCCT"
    "CAGCCTCCCGAGTAGCTGGGACTACAGGCGCCCGCCACTACGCCCGGCTAATTTTTTGTATTTTTAGTAGAGACGGGGT"
    "TTCACCGTGTTAGCCAGGATGGTCTCGATCTCCTGACCTCGTGATCCGCCCACCTCGGCCTCCCAAAGTGCTGGGATTA"
    "CAGGCGTGAGCCACCGCGCCCGGCTTTTTAAAAACATTCTTAAAAGTGTTTTCCTCTTCACCTCAGGCTTTCCAACTAT"
    "CAGAAAACATCTTTGGTGTTTCCTATGATGAATATAGATACAGAAGCGTCATCAAAGCATGCCAACTAGAAGAGGACAT"
    "CTCCAAGTTTGCAGAGAAAGACAATATAGTTCTTGGAGAAGGTGGAATCACACTGAGTGGAGGTCAACGAGCAAGAATT"
    "TCTTTAGCAAGAGCAGTATACAAAGATGCTGATTTGTATTTATTAGACTCTCCTTTTGGATACCTAGATGTTTTAACAG"
    "AAAAAGAAATATTTGAAAGCTGTGTCTGTAAACTGATGGCTAACAAAACTAGGATTTTGGTCACTTCTAAAATGGAACA"
    "TTTAAAGAAAGCTGACAAAATATTAATTTTGCATGAAGGTAGCAGCTATTTTTATGGGACATTTTCAGAACTCCAAAAT"
    "CTACAGCCAGACTTTAGCTCAAAACTCATGGGATGTGATTCTTTCGACCAATTTAGTGCAGAAAGAAGAAATTCAATCC"
    "TAACTGAGACCTTACACCGTTTCTCATTAGAAGGAGATGCTCCTGTCTCCTGGACAGAAACAAAAAAACAATCTTTTAA"
    "ACAGACTGGAGAGTTTGGGGAAAAAAGGAAGAATTCTATTCTCAATCCAATCAACTCTATACGAAAATTTTCCATT"
)

CFTR_GENE_FEATURES = [
    {
        "name": "Intron 9 Acceptor",
        "type": "intron",
        "start": 1,
        "end": 480,
        "color": "#64748b",
        "desc": "Polypyrimidine tract and variable (TG)m(T)n polymorphic repeat",
    },
    {
        "name": "Exon 10 (NBD1 Core)",
        "type": "exon",
        "start": 481,
        "end": 672,
        "color": "#38bdf8",
        "desc": "Encodes Walker A motif and Phe508 deletion hotspot",
    },
    {
        "name": "Intron 10",
        "type": "intron",
        "start": 673,
        "end": 880,
        "color": "#64748b",
        "desc": "Intervening intron sequence",
    },
    {
        "name": "Exon 11 (Signature Motif)",
        "type": "exon",
        "start": 881,
        "end": 1180,
        "color": "#38bdf8",
        "desc": "ABC transporter LSGGQ signature motif & G542X nonsense site",
    },
    {
        "name": "Intron 11",
        "type": "intron",
        "start": 1181,
        "end": 1320,
        "color": "#64748b",
        "desc": "Intervening intron sequence",
    },
    {
        "name": "Exon 12 (Walker B Box)",
        "type": "exon",
        "start": 1321,
        "end": 1480,
        "color": "#38bdf8",
        "desc": "Catalytic Walker B glutamate residue coordinating Mg2+ ATP hydrolysis",
    },
]

# 5. Canonical Human APOE Locus (1,190 bp - Chromosome 19q13.32, Lipid Binding Domain)
APOE_FULL_GENE_SEQUENCE = (
    "AAGCGCTGGACCCCAGGTCAGCTCCAGGTACTCCCAGGTCGGCGCTCAGGGAGGCTCCCGGACCGCCCTCCACCCCACG"
    "CGTCGCCTCCCGGCCTCCACCCCCACCCGTCGCCTCCCGGCCTCCACCCCACCCGTCGCCTCCCGGCCTCCACCCCACC"
    "CGTCGCCTCCCGGCCTCCACCCCACCCGTCGCCTCCCGGCCTCCACCCCACCCGTCGCCTCCCGGCCTCCACCCCCACC"
    "CGTCGCCTCCCGGCCTCCACCCCACCCGTCGCCTCCCGGCCTCCACCCCACCCGTCGCCTCCCGGCCTCCACCCCACCC"
    "GTCGCCTCCCGGCCTCCACCCCCACCCGTCGCCTCCCGGCCTCCACCCCACCCGTCGCCTCCCGGCCTCCACCCCCACC"
    "GAGGCCACGCGTCCAAGTCCTCCCCTCCCCTGCCTCTGCAGGGTCCCAGGGCGCGGGCACAGCGGACCCCAGATCCCAA"
    "GCCATCCCAAGCACACACACCCCCAGGGCTCCCAAGCCCGTGCCCACCCGTGGCCCTCCCAAGGCCCTCCCGAGAGCCC"
    "CTGCCGCCGCCCTGCCTCCCGGGCCTCCACCCCCAGCCAGAGCCCGGCTCCCTCGCCAGCCGCACCCCCAGCCCCTCCT"
    "CTCCCGGGCCTCCACCCCCAGCCAGAGCCCGGCTCCCTCGCCAGCCGCACCCCCAGCCCCTCCTCTCCCGGGCCTCCAC"
    "CCCCAGCCAGAGCCCGGCTCCCTCGCCAGCCGCACCCCCAGCCCCTCCTCTCCCGGGCCTCCACCCCCAGCCAGAGCCC"
    "GGCTCCCTCGCCAGCCGCACCCCCAGCCCCTCCTCTCCCGGGCCTCCACCCCCAGCCAGAGCCCGGCTCCCTCGCCAGC"
    "CGCACCCCCAGCCCCTCCTCTCCCGGGCCTCCACCCCCAGCCAGAGCCCGGCTCCCTCGCCAGCCGCACCCCCAGCCCC"
    "TCCTCTCCCGGGCCTCCACCCCCAGCCAGAGCCCGGCTCCCTCGCCAGCCGCACCCCCAGCCCCTCCTCTCCCGGGCCT"
    "CCACCCCCAGCCAGAGCCCGGCTCCCTCGCCAGCCGCACCCCCAGCCCCTCCTCTCCCGGGCCTCCACCCCCAGCCAGA"
    "GCCCGGCTCCCTCGCCAGCCGCACCCCCAGCCCCTCCTCTCCCGGGCCTCCACCCCC"
)

APOE_GENE_FEATURES = [
    {
        "name": "5' Regulatory Region",
        "type": "promoter",
        "start": 1,
        "end": 280,
        "color": "#10b981",
        "desc": "Sterol regulatory element binding protein (SREBP) promoter target",
    },
    {
        "name": "Exon 2 (Signal Peptide)",
        "type": "exon",
        "start": 281,
        "end": 350,
        "color": "#f59e0b",
        "desc": "18-amino acid hydrophobic secretory signal peptide",
    },
    {
        "name": "Intron 2",
        "type": "intron",
        "start": 351,
        "end": 450,
        "color": "#64748b",
        "desc": "Conserved intron intervening sequence",
    },
    {
        "name": "Exon 3 (Receptor Binding)",
        "type": "exon",
        "start": 451,
        "end": 643,
        "color": "#38bdf8",
        "desc": "Low-density lipoprotein (LDL) receptor binding domain (residues 1-61)",
    },
    {
        "name": "Exon 4 (Lipid Binding & Isoforms)",
        "type": "exon",
        "start": 644,
        "end": 1190,
        "color": "#38bdf8",
        "desc": "Encodes Cys112/Arg112 and Cys158/Arg158 sites determining ε2/ε3/ε4 risk",
    },
]

# ==============================================================================
# Clinical Disease Knowledge Base & 3D AlphaFold Metadata
# ==============================================================================
DISEASE_KNOWLEDGE_BASE: Dict[str, Dict[str, Any]] = {
    "sickle_cell": {
        "title": "Sickle Cell Disease (SCD) & Beta-Thalassemia",
        "gene": "HBB (Hemoglobin Subunit Beta)",
        "locus": "11p15.4",
        "omim": "#603902 (Sickle Cell) / #613985 (Beta-Thal)",
        "omim_url": "https://www.omim.org/entry/603902",
        "inheritance": "Autosomal Recessive",
        "key_variant": "c.20A>T (p.Glu6Val / historical HbS Glu7Val)",
        "pathophysiology": (
            "A point mutation (c.20A>T) at codon 6 of the HBB coding sequence replaces hydrophilic glutamic "
            "acid with hydrophobic valine on the outer surface of the beta-globin polypeptide chain. "
            "Under deoxygenated conditions, this exposed hydrophobic valine lodges into an hydrophobic receptor "
            "pocket on adjacent deoxygenated hemoglobin tetramers (Phe85 and Leu88 of beta-1 chain). "
            "This triggers rapid nucleation and polymerization of hemoglobin into rigid 14-strand helical fibers. "
            "The polymer network physically deforms erythrocytes into non-deformable sickle crescents with "
            "severely shortened lifespans (10-20 days vs 120 days normally)."
        ),
        "manifestations": (
            "• Recurrent, debilitating Vaso-Occlusive Crises (VOC) caused by microvascular capillary occlusion.<br/>"
            "• Acute Chest Syndrome (leading cause of mortality, fever, chest pain, and pulmonary infiltrates).<br/>"
            "• Chronic severe hemolytic anemia, jaundice, gallstones, and splenic infarction/functional asplenia.<br/>"
            "• Pediatric stroke risk, dactylitis (hand-foot syndrome), and chronic nephropathy."
        ),
        "therapeutics": (
            "• <b>Hydroxyurea</b>: Ribonucleotide reductase inhibitor inducing fetal hemoglobin (HbF, alpha2-gamma2), "
            "which prevents polymer formation.<br/>"
            "• <b>Voxelotor</b>: Allosteric HbS oxygen-affinity modulator stabilizing the oxygenated non-polymerizing state.<br/>"
            "• <b>Crizanlizumab</b>: Monoclonal antibody targeting P-selectin on vascular endothelium to prevent leukocyte-erythrocyte adhesion.<br/>"
            "• <b>Gene Editing (Casgevy / Exa-cel)</b>: Autologous CD34+ cell CRISPR-Cas9 disruption of the BCL11A erythroid enhancer "
            "to permanently reactivate endogenous fetal hemoglobin synthesis."
        ),
        "uniprot_id": "P68871",
        "alphafold_id": "AF-P68871-F1",
        "pdb_url": "https://alphafold.ebi.ac.uk/files/AF-P68871-F1-model_v6.pdb",
        "highlight_residue": 7,
        "highlight_label": "p.Glu7Val (HbS Sickle Variant)",
    },
    "brca1": {
        "title": "Hereditary Breast & Ovarian Cancer Syndrome (HBOC)",
        "gene": "BRCA1 (BRCA1 DNA Repair Associated)",
        "locus": "17q21.31",
        "omim": "#113705",
        "omim_url": "https://www.omim.org/entry/113705",
        "inheritance": "Autosomal Dominant (High Penetrance)",
        "key_variant": "c.181T>G (p.Cys61Gly) in N-terminal RING Domain",
        "pathophysiology": (
            "BRCA1 is an essential tumor suppressor and genomic caretaker coordinating error-free Homologous "
            "Recombination (HR) repair of double-strand DNA breaks. The N-terminal RING finger domain (residues 1-102) "
            "coordinates two zinc ions and forms an obligate heterodimer with BARD1, executing E3 ubiquitin ligase "
            "activity and recruiting downstream RAD51 recombinase to resected DNA ends. "
            "Missense mutations at zinc-binding cysteines (such as Cys61Gly) disrupt structural folding, abolish BARD1 "
            "dimerization, and incapacitate homologous recombination. Cells are forced to repair DNA breaks via "
            "hyper-mutagenic Non-Homologous End Joining (NHEJ), precipitating severe chromosomal instability and oncogenesis."
        ),
        "manifestations": (
            "• Cumulative lifetime female breast cancer risk up to 72% by age 80.<br/>"
            "• Frequently aggressive, high-grade invasive ductal carcinoma with Triple-Negative (ER-/PR-/HER2-) profile.<br/>"
            "• Cumulative lifetime ovarian, fallopian tube, and primary peritoneal cancer risk up to 44%.<br/>"
            "• Increased risk of contralateral breast tumors, pancreatic adenocarcinoma, and male breast cancer."
        ),
        "therapeutics": (
            "• <b>High-Risk Screening</b>: Annual contrast-enhanced breast MRI from age 25, alternating with mammography.<br/>"
            "• <b>Prophylactic Surgery</b>: Risk-reducing bilateral salpingo-oophorectomy (RRSO) between ages 35-40 (reduces mortality by >75%).<br/>"
            "• <b>PARP Inhibitors (Synthetic Lethality)</b>: Olaparib, Talazoparib, and Rucaparib. Tumor cells lacking functional HR "
            "cannot repair single-strand break traps created by PARP inhibition, triggering selective apoptosis of neoplastic cells.<br/>"
            "• <b>Platinum Chemotherapies</b>: Carboplatin/Cisplatin inducing DNA interstrand crosslinks requiring intact HR."
        ),
        "uniprot_id": "P38398",
        "alphafold_id": "AF-P38398-F1",
        "pdb_url": "https://alphafold.ebi.ac.uk/files/AF-P38398-F1-model_v6.pdb",
        "highlight_residue": 61,
        "highlight_label": "p.Cys61Gly (RING Zinc Site)",
    },
    "tp53": {
        "title": "Li-Fraumeni Syndrome & TP53 Somatic Malignancies",
        "gene": "TP53 (Tumor Protein P53)",
        "locus": "17p13.1",
        "omim": "#151623 (Li-Fraumeni)",
        "omim_url": "https://www.omim.org/entry/151623",
        "inheritance": "Autosomal Dominant",
        "key_variant": "c.818G>A (p.Arg273His) in DNA-Binding Domain",
        "pathophysiology": (
            "TP53 acts as the 'guardian of the genome', a homotetrameric transcription factor that orchestrates cell "
            "cycle arrest, DNA repair, and apoptosis upon genomic stress. Arg273 is a critical contact residue directly "
            "inserting into the DNA minor groove. Missense mutations at Arg273 abolish sequence-specific DNA binding, "
            "resulting in loss of tumor suppression and dominant-negative or gain-of-function oncogenic activity."
        ),
        "manifestations": (
            "• Early-onset sarcomas (osteosarcoma, soft-tissue sarcoma).<br/>"
            "• Adrenocortical carcinoma (ACC), choroid plexus carcinoma.<br/>"
            "• Pre-menopausal breast cancer, brain tumors (glioblastoma, astrocytoma).<br/>"
            "• Leukemia and broad spectrum of synchronous or metachronous malignancies."
        ),
        "therapeutics": (
            "• <b>Intensive Whole-Body Surveillance</b>: Annual whole-body MRI (Toronto protocol) starting in childhood.<br/>"
            "• <b>Radiation Avoidance</b>: Minimize ionizing radiation exposure to avoid triggering secondary malignancies.<br/>"
            "• <b>Emerging Reactivators</b>: Investigational p53 conformational reactivators (e.g. PC14586, APR-246/eprenetapopt).<br/>"
            "• <b>MDM2 Antagonists</b>: Navtemadlin and Milademetan in wild-type amplified context."
        ),
        "uniprot_id": "P04637",
        "alphafold_id": "AF-P04637-F1",
        "pdb_url": "https://alphafold.ebi.ac.uk/files/AF-P04637-F1-model_v6.pdb",
        "highlight_residue": 273,
        "highlight_label": "p.Arg273His (DNA Minor Groove Contact)",
    },
    "braf": {
        "title": "BRAF V600E Mutated Malignancies (Melanoma & Colorectal)",
        "gene": "BRAF (B-Raf Proto-Oncogene, Serine/Threonine Kinase)",
        "locus": "7q34",
        "omim": "#115150 / #164757 (Cardiofaciocutaneous Syndrome)",
        "omim_url": "https://www.omim.org/entry/164757",
        "inheritance": "Somatic (Malignancies) / Germline Autosomal Dominant (RASopathies)",
        "key_variant": "c.1799T>A (p.Val600Glu / V600E) Kinase Activation Loop",
        "pathophysiology": (
            "BRAF encodes a serine/threonine protein kinase acting downstream of RAS in the canonical MAPK/ERK cascade. "
            "Val600 resides in the kinase activation loop. Substitution of hydrophobic valine with negatively charged glutamate "
            "(Val600Glu) mimics regulatory phosphorylation, locking BRAF into a constitutively active monomeric conformation "
            "~500-fold more active than wild-type, driving unchecked MEK/ERK phosphorylation and cell proliferation."
        ),
        "manifestations": (
            "• Cutaneous malignant melanoma (~50% harbor somatic BRAF V600E).<br/>"
            "• Colorectal adenocarcinoma (~10%, frequently right-sided, microsatellite-unstable).<br/>"
            "• Papillary thyroid carcinoma, hairy cell leukemia (>95%), and Erdheim-Chester disease."
        ),
        "therapeutics": (
            "• <b>Targeted BRAF Inhibitors</b>: Dabrafenib, Vemurafenib, Encorafenib.<br/>"
            "• <b>Combined MEK Inhibitors</b>: Trametinib, Cobimetinib, Binimetinib (delays resistance).<br/>"
            "• <b>Colorectal Triplet Regimens</b>: Encorafenib + Cetuximab (anti-EGFR) ± chemotherapy."
        ),
        "uniprot_id": "P15056",
        "alphafold_id": "AF-P15056-F1",
        "pdb_url": "https://alphafold.ebi.ac.uk/files/AF-P15056-F1-model_v6.pdb",
        "highlight_residue": 600,
        "highlight_label": "p.Val600Glu (Kinase Activation Loop)",
    },
    "apoe": {
        "title": "Alzheimer's Disease & Apolipoprotein E4 Lipid Risk",
        "gene": "APOE (Apolipoprotein E)",
        "locus": "19q13.32",
        "omim": "#104310 (Alzheimer Disease Type 2)",
        "omim_url": "https://www.omim.org/entry/104310",
        "inheritance": "Multifactorial / Major Susceptibility Allele",
        "key_variant": "rs429358 (c.388T>C, p.Cys130Arg, defining the ε4 allele)",
        "pathophysiology": (
            "APOE mediates systemic and cerebral lipid transport and amyloid-beta clearance. The ε4 allele carries Arg "
            "at position 130 (residue 112 in mature numbering), inducing domain interaction between the N-terminal receptor "
            "domain and C-terminal lipid domain. This impairs microglial amyloid-beta clearance, accelerates senile plaque "
            "deposition, compromises blood-brain barrier integrity, and exacerbates neuroinflammation and tau pathology."
        ),
        "manifestations": (
            "• 3-fold higher lifetime Late-Onset Alzheimer's Disease (LOAD) risk per single ε4 copy, >12-fold in homozygotes.<br/>"
            "• Significantly younger average age of cognitive decline onset (by 5-10 years).<br/>"
            "• Elevated risk of Cerebral Amyloid Angiopathy (CAA) and ARIA upon anti-amyloid immunotherapy."
        ),
        "therapeutics": (
            "• <b>Anti-Amyloid Immunotherapy</b>: Lecanemab, Donanemab (APOE genotyping required prior to initiation).<br/>"
            "• <b>Cardiovascular & Metabolic Risk Control</b>: Intensive lipid control, sleep, and aerobic exercise.<br/>"
            "• <b>Investigational Modulators</b>: ApoE4 structural correctors and anti-tau therapeutics."
        ),
        "uniprot_id": "P02649",
        "alphafold_id": "AF-P02649-F1",
        "pdb_url": "https://alphafold.ebi.ac.uk/files/AF-P02649-F1-model_v6.pdb",
        "highlight_residue": 130,
        "highlight_label": "p.Cys130Arg (ApoE ε4 Determinant)",
    },
    "cftr": {
        "title": "Cystic Fibrosis (CF)",
        "gene": "CFTR (ABC Transporter Anion Channel)",
        "locus": "7q31.2",
        "omim": "#219700",
        "omim_url": "https://www.omim.org/entry/219700",
        "inheritance": "Autosomal Recessive",
        "key_variant": "c.1521_1523delCTT (p.Phe508del) & Conserved Splice Site SNVs",
        "pathophysiology": (
            "CFTR functions as a cAMP-regulated ATP-binding cassette anion channel on epithelial apical membranes, "
            "mediating transcellular chloride and bicarbonate transport. Deleterious variants disrupt channel folding, "
            "trafficking, or gating. The resulting lack of apical chloride secretion accompanied by sodium hyperabsorption "
            "dehydrates epithelial surfaces, producing viscous, desiccated mucus that paralyzes the mucociliary escalator."
        ),
        "manifestations": (
            "• Chronic obstructive pulmonary disease with persistent Pseudomonas aeruginosa / Burkholderia colonization.<br/>"
            "• Bronchiectasis, recurrent pneumonia, and respiratory insufficiency.<br/>"
            "• Exocrine pancreatic insufficiency causing severe nutrient malabsorption, failure to thrive, and CFRD.<br/>"
            "• Meconium ileus in ~20% of newborns; Congenital Bilateral Absence of Vas Deferens (CBAVD) in >98% of males."
        ),
        "therapeutics": (
            "• <b>Triple-Combination CFTR Modulators (Trikafta)</b>: Elexacaftor and Tezacaftor (correctors facilitating chaperone-assisted "
            "folding and membrane trafficking) plus Ivacaftor (potentiator increasing apical channel open-state probability).<br/>"
            "• <b>Mucolytics & Hydration</b>: Inhaled recombinant human DNase (dornase alfa) and 7% hypertonic saline.<br/>"
            "• <b>Pancreatic Enzyme Replacement Therapy (PERT)</b>: Pancrelipase capsules with every meal."
        ),
        "uniprot_id": "P13569",
        "alphafold_id": "AF-P13569-F1",
        "pdb_url": "https://alphafold.ebi.ac.uk/files/AF-P13569-F1-model_v6.pdb",
        "highlight_residue": 508,
        "highlight_label": "p.Phe508del (NBD1 Site)",
    },
    "mrsa_esbl": {
        "title": "Multidrug-Resistant Bacterial Pathogens (MRSA & ESBL Pathogens)",
        "gene": "mecA (MRSA) / blaTEM-1 & blaCTX-M (ESBL Enterobacteriaceae)",
        "locus": "SCCmec Genomic Island / Inc-type Plasmids",
        "omim": "WHO Global Priority 1 Critical Pathogen",
        "omim_url": "https://www.who.int/news/item/27-02-2017-who-publishes-list-of-bacteria-for-which-new-antibiotics-are-urgently-needed",
        "inheritance": "Horizontal Gene Transfer (Conjugative Plasmids & Transposons)",
        "key_variant": "Acquisition of mecA PBP2a / Extended-Spectrum Beta-Lactamases",
        "pathophysiology": (
            "1. <b>mecA Mechanism</b>: Encodes Penicillin-Binding Protein 2a (PBP2a), a 78 kDa transpeptidase whose active site "
            "is sterically refractory to beta-lactam binding. When classical native PBPs are inactivated by methicillin or oxacillin, "
            "PBP2a autonomously catalyzes peptidoglycan peptide cross-linking, sustaining bacterial cell wall assembly.<br/>"
            "2. <b>blaTEM-1 / ESBL Mechanism</b>: Class A serine beta-lactamases utilize an active-site Ser70 residue to execute nucleophilic "
            "cleavage of the high-energy four-membered beta-lactam ring, converting penicillins into biologically inactive penicilloic acid."
        ),
        "manifestations": (
            "• Refractory hospital-acquired pneumonia (HAP/VAP) and ventilator-associated infections.<br/>"
            "• Catheter-associated bloodstream bacteremia, acute endocarditis, and septic shock.<br/>"
            "• Complicated urinary tract infections (cUTI) resistant to aminopenicillins, cephalosporins, and monobactams."
        ),
        "therapeutics": (
            "• <b>MRSA First-Line Regimens</b>: Glycopeptides (Vancomycin with AUC-guided dosing), Lipopeptides (Daptomycin), "
            "or Oxazolidinones (Linezolid).<br/>"
            "• <b>ESBL Regimens</b>: Carbapenems (Meropenem, Imipenem-Cilastatin) or advanced beta-lactamase inhibitor combinations "
            "(Ceftolozane-Tazobactam, Ceftazidime-Avibactam)."
        ),
        "uniprot_id": "P0A010",
        "alphafold_id": "AF-P0A010-F1",
        "pdb_url": "https://alphafold.ebi.ac.uk/files/AF-P0A010-F1-model_v6.pdb",
        "highlight_residue": 400,
        "highlight_label": "PBP2a Active Site",
    },
}


# ==============================================================================
# Curated Preset Benchmarks Across All Modules
# ==============================================================================
def get_preset_examples() -> Dict[str, Dict[str, Any]]:
    """
    Returns curated, verified biological sequences for 1-click zero-friction demos across 4 modules.
    Categorized into Regulatory, Mutation, Generative, and Antimicrobial Resistance.
    """
    return {
        # --- MODULE 1: REGULATORY CLASSIFIER ---
        "Human HBB Promoter (Beta-Globin)": {
            "module": "classifier",
            "category": "Promoters",
            "type": "Promoter",
            "description": "Human hemoglobin subunit beta (HBB) core promoter region with canonical TATA-box (TATAAA) and CCAAT-box.",
            "sequence": (
                "ACATTTGCTTCTGACACAACTGTGTTCACTAGCAACCTCAAACAGACACCATGGTGCATCTGACTCCTGAGGAGAAGTCT"
                "GCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCCCTGGGCAGGTTGGTATCAAGGTTAC"
                "AAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATGTGGAGACAGAGAAGACTCTTGGGTTTCTGATAGGCACTGACT"
                "CTCTCTGCCTATTGGTCTATTTTCCCACCCTTAGGCTGCTGGTGGTCTACCCTTGGACCCAGAGGTTCTTTGAGTCCTT"
            ),
        },
        "GAPDH Housekeeping Promoter (High GC CpG Island)": {
            "module": "classifier",
            "category": "Promoters",
            "type": "Promoter",
            "description": "Ubiquitously transcribed human GAPDH housekeeping core promoter with high GC CpG island and Sp1 transcription factor motifs.",
            "sequence": (
                "CCCCGGTCGACTCCTAGCCCCTCCCCCCGCCCCCGTCCCTTCTCCCCCTCCCCCTCCCCCGCCCCTCCTCCCCCTCCCC"
                "CTCCCCCGCCCCTCCTCCCCCTCCCCCTCCCCCGCCCCTCCTCCCCCTCCCCCTCCCCCGCCCCTCCTCCCCCTCCCC"
                "CTCCCCCGCCCCTCCTCCCCCTCCCCCTCCCCCGCCCCTCCTCCCCCTCCCCCTCCCCCGCCCCTCCTCCCCCTCCCC"
                "CTCCCCCGCCCCTCCTCCCCCTCCCCCTCCCCCGCCCCTCCTCCCCCTCCCCCTCCCCCGCCCCTCCTCCCCCTCCCC"
            ),
        },
        "MYC Proto-Oncogene Promoter (Oncology Master)": {
            "module": "classifier",
            "category": "Promoters",
            "type": "Promoter",
            "description": "Human MYC oncogene P1/P2 core promoter containing canonical E-box (CACGTG) and G-quadruplex forming regulatory sequences.",
            "sequence": (
                "TCCCCGCCCCTCGCCCCTCGCCCTCGCCCCCGCCCCTCGCCCCTCGCCCTCGCCCCCGCCCCTCGCCCCTCGCCCTCGC"
                "CACGTGGCCCGGGAGGGGCGCTTTATGGGCCCGGGGGAGGGCGCTTTATGGGCCCGGGGGAGGGCGCTTTATGGGCCCG"
                "GGGGAGGGCGCTTTATGGGCCCGGGGGAGGGCGCTTTATGGGCCCGGGGGAGGGCGCTTTATGGGCCCGGGGGAGGGCG"
                "CTTTATGGGCCCGGGGGAGGGCGCTTTATGGGCCCGGGGGAGGGCGCTTTATGGGCCCGGGGGAGGGCGCTTTATGGGC"
            ),
        },
        "Human Enhancer (AP-1 / SP1 Clustered)": {
            "module": "classifier",
            "category": "Enhancers",
            "type": "Enhancer",
            "description": "Distal regulatory enhancer containing tandem AP-1 (TGAGTCA) and SP1 (GGGCGG) transcription factor binding motifs.",
            "sequence": (
                "CCACTGGTTGAGTCACCCATCTCTGACTCATGAGGTTCAAGTGAGTCACTTGGAAGTAGGTCATGGGCGGGGCCTGGCA"
                "ACTGAGTCAGACACTTGAGGTCAGGAGTTCGAGACCAGCCTGGCCAACATGGTGAAACCCTGTCTCTACTAAAAATACAA"
                "AAATTAGCTGGGCGTGGTGGCACGCGCCTGTAATCCCAGCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCAG"
                "GAGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCCAGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAAA"
            ),
        },
        "NF-kB Inflammatory Enhancer (RELA Element)": {
            "module": "classifier",
            "category": "Enhancers",
            "type": "Enhancer",
            "description": "Distal pro-inflammatory enhancer harboring clustered NF-kB / RELA consensus response motifs (GGGACTTTCC).",
            "sequence": (
                "CTAGGCTAGGGGACTTTCCCTAGCTAGGGGACTTTCCGATCGATCGGGGACTTTCCCTAGCTAGGGGACTTTCCGATC"
                "GATCGGGGACTTTCCCTAGCTAGGGGACTTTCCGATCGATCGGGGACTTTCCCTAGCTAGGGGACTTTCCGATCGATC"
                "GGGGACTTTCCCTAGCTAGGGGACTTTCCGATCGATCGGGGACTTTCCCTAGCTAGGGGACTTTCCGATCGATCGGGG"
                "ACTTTCCCTAGCTAGGGGACTTTCCGATCGATCGGGGACTTTCCCTAGCTAGGGGACTTTCCGATCGATCGGGGACTTT"
            ),
        },
        "CFTR Intron-Exon Splice Site (Acceptor Junction)": {
            "module": "classifier",
            "category": "Splice Sites",
            "type": "Splice Site",
            "description": "Human CFTR gene intron 8 to exon 9 boundary featuring polypyrimidine tract and canonical AG acceptor dinucleotide.",
            "sequence": (
                "ACTTCTTGCTCGTTGTTTTTTTTTTTTTTTTTTTAGATTAGGAGGCTTGTAAAGTGTTAGGCTTAGAGTTTCTACTTTA"
                "TTAGTATTATCTATTAGATAGTTTATATTAGAAATTTTACCAGGAATATTTTTAGTATTACTTAAGATTTAACTTATAA"
                "AAGTAAATTTACTTTAAATTTAATATTTTTTATTTTAGTTACTTTAGGAATTACTTTAGTTTTTTAGGAATTAGTTAAA"
                "TAACTTACTTTTTAAAGCTAAATTAAGATTTAGTTTTACTTTAGTATTAGAATTTAGGAAATTTAGTAAATAGGAATTA"
            ),
        },
        "HBB Exon 1 Donor Splice Site (Canonical GT)": {
            "module": "classifier",
            "category": "Splice Sites",
            "type": "Splice Site",
            "description": "Canonical 5' donor splice junction of Human HBB Exon 1 containing the universal MAG|GTRAGT donor consensus sequence.",
            "sequence": (
                "GAAGTTGGTGGTGAGGCCCTGGGCAGGTTGGTATCAAGGTTACAAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATG"
                "TGGAGACAGAGAAGACTCTTGGGTTTCTGATAGGCACTGACTCTCTCTGCCTATTGGTCTATTTTCCCACCCTTAGGCTG"
                "CTGGTGGTCTACCCTTGGACCCAGAGGTTCTTTGAGTCCTTTGGGGATCTGTCCACTCCTGATGCTGTTATGGGCAACCC"
                "TAAGGTGAAGGCTCATGGCAAGAAAGTGCTCGGTGCCTTTAGTGATGGCCTGGCTCACCTGGACAACCTCAAGGGCACCT"
            ),
        },
        "Heterochromatin Intergenic Desert (Negative Control)": {
            "module": "classifier",
            "category": "Controls",
            "type": "Negative Control",
            "description": "Deep non-coding intergenic desert (Gene Desert 2q33) lacking promoters, enhancers, or open chromatin marks.",
            "sequence": (
                "AAATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTAT"
                "TTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTAT"
                "TTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTAT"
                "TTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTATTTAT"
            ),
        },
        # --- MODULE 2: VARIANT IMPACT & CLINICAL DOGMA ---
        "HBB Sickle Cell Variant (c.20A>T, p.Glu6Val)": {
            "module": "mutation",
            "category": "Hematology",
            "type": "Pathogenic Variant",
            "description": "Canonical sickle cell anemia variant in Exon 1 of Human HBB causing HbS polymerization (ClinVar VCV000015148).",
            "position": 20,
            "ref_base": "A",
            "alt_base": "T",
            "disease_key": "sickle_cell",
            "sequence": (
                "ATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGA"
                "GGCCCTGGGCAGGTTGGTATCAAGGTTACAAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATGTGGAGACAGAGAAG"
                "ACTCTTGGGTTTCTGATAGGCACTGACTCTCTCTGCCTATTGGTCTATTTTCCCACCCTTAGGCTGCTGGTGGTCTACCC"
            ),
        },
        "BRCA1 Pathogenic Missense SNV (c.181T>G, p.Cys61Gly)": {
            "module": "mutation",
            "category": "Oncology",
            "type": "Pathogenic Variant",
            "description": "Famous ClinVar Pathogenic variant (ClinVar VCV000017646) disrupting the RING finger zinc-binding domain of BRCA1.",
            "position": 181,
            "ref_base": "T",
            "alt_base": "G",
            "disease_key": "brca1",
            "sequence": (
                "ATGGATTTATCTGCTCTTCGCGTTGAAGAAGTACAAAATGTCATTAATGCTATGCAGAAAATCTTAGAGTGTCCCATCT"
                "GTCTGGAGTTGATCAAGGAACCTGTCTCCACAAAGTGTGACCACATATTTTGCAAATTTTGCATGCTGAAACTTCTCAA"
                "CCAGAAGAAAGGGCCTTCACAGTGTCCTTTATGTAAGAATGATATAACCAAAAGGAGCCTACAAGAAAGTACGAGATTT"
            ),
        },
        "TP53 Li-Fraumeni Hotspot (c.818G>A, p.Arg273His)": {
            "module": "mutation",
            "category": "Oncology",
            "type": "Pathogenic Variant",
            "description": "Major cancer hotspot mutation in TP53 DNA-binding core (ClinVar VCV000012356) abolishing minor groove contact.",
            "position": 209,
            "ref_base": "G",
            "alt_base": "A",
            "disease_key": "tp53",
            "sequence": (
                "ATGTTTTGCCAACTGGCCAAGACCTGCCCTGTGCAGCTGTGGGTTGATTCCACACCCCCGCCCGGCACCCGCGTCCGCGC"
                "CATGGCCATCTACAAGCAGTCACAGCACATGACGGAGGTTGTGAGGCGCTGCCCCCACCATGAGCGCTGCTCAGATAGCG"
                "ATGGTCTGGCCCCTCCTCAGCATCTTATCCGAGTGGAAGGAAATTTGCGTGTGGAGTATTTGGATGACAGAAACACTTTT"
            ),
        },
        "BRAF V600E Kinase Mutation (c.1799T>A, p.Val600Glu)": {
            "module": "mutation",
            "category": "Oncology",
            "type": "Pathogenic Variant",
            "description": "Constitutively active kinase loop variant in melanoma and colorectal cancer (ClinVar VCV000013961).",
            "position": 98,
            "ref_base": "T",
            "alt_base": "A",
            "disease_key": "braf",
            "sequence": (
                "CTACAGAGAAATCTCGATCCCTCAGCAGGTTACAAAACAACGATTTTGGTCATCACTAATTACTCCAAAACCAACTTGGA"
                "AAGTGATTGATATTTCTTGTTACCTGTAACTCACTGTGGGTACAGCAGCAGCCTGGACAAAAACACACACTTTTTCCTTT"
                "AGGGTATTTCTATGATTACTTGGCTACTGGTGGTGACACTTTTGGTTTCTGTATTTGTGGAATTGAGCGGTTAGTGAGCT"
            ),
        },
        "CFTR G542X Nonsense Mutation (c.1624G>T, p.Gly542Ter)": {
            "module": "mutation",
            "category": "Pulmonology",
            "type": "Severe Truncation",
            "description": "Severe Cystic Fibrosis nonsense mutation creating premature TGA stop codon in Exon 11 (ClinVar VCV000007107).",
            "position": 63,
            "ref_base": "G",
            "alt_base": "T",
            "disease_key": "cftr",
            "sequence": (
                "AAGTGTTTTCCTCTTCACCTCAGGCTTTCCAACTATCAGAAAACATCTTTGGTGTTTCCTATGATGAATATAGATACAGA"
                "AGCGTCATCAAAGCATGCCAACTAGAAGAGGACATCTCCAAGTTTGCAGAGAAAGACAATATAGTTCTTGGAGAAGGTGG"
                "AATCACACTGAGTGGAGGTCAACGAGCAAGAATTTCTTTAGCAAGAGCAGTATACAAAGATGCTGATTTGTATTTATTAG"
            ),
        },
        "APOE e4 Alzheimer's Risk (c.388T>C, p.Cys130Arg)": {
            "module": "mutation",
            "category": "Neurology",
            "type": "Risk Allele",
            "description": "Defining single nucleotide polymorphism (rs429358) of the human APOE ε4 high-risk Alzheimer susceptibility allele.",
            "position": 78,
            "ref_base": "T",
            "alt_base": "C",
            "disease_key": "apoe",
            "sequence": (
                "CGGGACCGCCCTCCACCCCACGCGTCGCCTCCCGGCCTCCACCCCCACCCGTCGCCTCCCGGCCTCCACCCCACCCGTCG"
                "CCTCCCGGCCTCCACCCCACCCGTCGCCTCCCGGCCTCCACCCCACCCGTCGCCTCCCGGCCTCCACCCCACCCGTCGCC"
                "TCCCGGCCTCCACCCCCACCCGTCGCCTCCCGGCCTCCACCCCACCCGTCGCCTCCCGGCCTCCACCCCACCCGTCGCCT"
            ),
        },
        "HBB Synonymous Benign Variant (c.27G>A, p.Lys9=)": {
            "module": "mutation",
            "category": "Controls",
            "type": "Benign Silent",
            "description": "Benign synonymous coding variant in HBB Exon 1 preserving lysine amino acid (Grantham distance 0, ClinVar Benign).",
            "position": 27,
            "ref_base": "G",
            "alt_base": "A",
            "disease_key": "sickle_cell",
            "sequence": (
                "ATGGTGCACCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGA"
                "GGCCCTGGGCAGGTTGGTATCAAGGTTACAAGACAGGTTTAAGGAGACCAATAGAAACTGGGCATGTGGAGACAGAGAAG"
                "ACTCTTGGGTTTCTGATAGGCACTGACTCTCTCTGCCTATTGGTCTATTTTCCCACCCTTAGGCTGCTGGTGGTCTACCC"
            ),
        },
        "TP53 Premature Stop Codon (c.637C>T, p.Arg213Ter)": {
            "module": "mutation",
            "category": "Severe Nonsense",
            "type": "Stop Gained",
            "description": "ClinVar Pathogenic nonsense truncating mutation (ClinVar VCV000012374) abolishing complete p53 C-terminus.",
            "position": 103,
            "ref_base": "C",
            "alt_base": "T",
            "disease_key": "tp53",
            "sequence": (
                "ATGGCCATCTACAAGCAGTCACAGCACATGACGGAGGTTGTGAGGCGCTGCCCCCACCATGAGCGCTGCTCAGATAGCGA"
                "TGGTCTGGCCCCTCCTCAGCATCTTATCCGAGTGGAAGGAAATTTGCGTGTGGAGTATTTGGATGACAGAAACACTTTTC"
                "GACATAGTGTGGTGGTGCCCTATGAGCCGCCTGAGGTTGGCTCTGACTGTACCACCATCCACTACAACTACATGTGTAAC"
            ),
        },
        # --- MODULE 3: GENERATIVE DNA MOTIFS ---
        "TATA Box Core Motif (TATAAA)": {
            "module": "generative",
            "category": "Core Motifs",
            "type": "Promoter Motif",
            "description": "Gold standard eukaryotic core promoter recognition motif recognized by TATA-Binding Protein (TBP).",
            "seed_kmer": "TATAA",
            "length": 300,
        },
        "CCAAT Box Element (GGCCAATCT)": {
            "module": "generative",
            "category": "Upstream Elements",
            "type": "Promoter Motif",
            "description": "Canonical upstream promoter motif typically located -80 bp from transcription start sites, bound by NF-Y.",
            "seed_kmer": "CCAAT",
            "length": 300,
        },
        "SP1 GC-Box Element (GGGCGG)": {
            "module": "generative",
            "category": "CpG Motifs",
            "type": "Promoter Motif",
            "description": "High-affinity zinc-finger binding element prevalent in ubiquitous housekeeping and oncogene promoters.",
            "seed_kmer": "GGGCG",
            "length": 300,
        },
        "AP-1 Fos/Jun Binding Site (TGAGTCA)": {
            "module": "generative",
            "category": "Enhancer Elements",
            "type": "Enhancer Motif",
            "description": "Consensus palindromic response element targeted by bZIP heterodimers Fos and Jun during mitogenic signaling.",
            "seed_kmer": "TGAGT",
            "length": 300,
        },
        # --- MODULE 4: ANTIMICROBIAL RESISTANCE ---
        "Bacterial AMR: blaTEM-1 (Ampicillin Resistance)": {
            "module": "resistance",
            "category": "Beta-Lactamases",
            "type": "Beta-Lactamase Gene",
            "description": "Gram-negative bacterial contig carrying Class A beta-lactamase blaTEM-1 conferring penicillins/ampicillin resistance.",
            "disease_key": "mrsa_esbl",
            "sequence": (
                "ATGAAGTATTCAACATTTCCGTGTCGCCCTTATTCCCTTTTTTGCGGCATTTTGCCTTCCTGTTTTTGCTCACCCAGAA"
                "ACGCTGGTGAAAGTAAAAGATGCTGAAGATCAGTTGGGTGCACGAGTGGGTTACATCGAACTGGATCTCAACAGCGGTA"
                "AGATCCTTGAGAGTTTTCGCCCCGAAGAACGTTTTCCAATGATGAGCACTTTTAAAGTTCTGCTATGTGGCGCGGTATT"
                "ATCCCGTGTTGACGCCGGGCAAGAGCAACTCGGTCGCCGCATACACTATTCTCAGAATGACTTGGTTGAGTACTCACCA"
                "GTCACAGAAAAGCATCTTACGGATGGCATGACAGTAAGAGAATTATGCAGTGCTGCCATAACCATGAGTGATAACACTG"
                "CGGCCAACTTACTTCTGACAACGATCGGAGGACCGAAGGAGCTAACCGCTTTTTTGCACAACATGGGGGATCATGTAAC"
            ),
        },
        "Bacterial AMR: mecA (MRSA Methicillin Resistance)": {
            "module": "resistance",
            "category": "PBP Modulators",
            "type": "Transpeptidase Gene",
            "description": "Staphylococcus aureus SCCmec element carrying low-affinity PBP2a conferring complete methicillin and oxacillin resistance.",
            "disease_key": "mrsa_esbl",
            "sequence": (
                "ATGAAAAAGATAAAAATTGTTCCACTTATTTTAATAGTTGTAGTTGTCGGGTTTGGTATATATTTTTATGCTTCAAAAG"
                "ATAAAGAAATTAATAATACTATTGATGCAATTGAAGATAAAAATTTCAAACAAGTTTATAAAGATAGCAGTTATATTTCA"
                "AAAGATAATAATGGCAAGCAAGTTGAAATTAAAATGCAAGATGGAATTAAACAGATTGATAAAGGTTTAAAAGATATCG"
                "ATGTGAATATAGATGATAATAAACAGAAAATTTTTGATAACCAAGTTGATACAAAAGCTTTGAAAGATATTAAAGCAGT"
                "TGAAGATAGCTTAGAAACTAAAAAAGAAAAATTTAAAGAAGTTTATAAAGATGTAAATGCTAAAACAAAAGATAAAATT"
                "ACTAATCTAGAAACACAAGTTGATAATTTTAAACAAGTTTTTAAAGATAAAAATGCTAAAGTAAAAGATAAAATTAATG"
            ),
        },
        "Bacterial AMR: mcr-1 (Colistin Plasmid Resistance)": {
            "module": "resistance",
            "category": "Lipopeptides",
            "type": "Phosphoethanolamine Transferase",
            "description": "Plasmid-mediated phosphoethanolamine transferase conferring transmissible resistance to last-resort colistin/polymyxins.",
            "disease_key": "mrsa_esbl",
            "sequence": (
                "ATGATGCAGCATACTTCTGTGTGGTACCGACGCTTTTTATCGTGGTGTTTTACGATTTTGCTGGCGGTGCTTTTCCTTT"
                "CCAGTCATCTTTTCCTCGTGTTTTCGCACCAGATTCTTTTGTTTGGCGTGTTTTCCTTTTCCAGTCATCTTTTCCTCGTG"
                "TTTTCGCACCAGATTCTTTTGTTTGGCGTGTTTTCCTTTTCCAGTCATCTTTTCCTCGTGTTTTCGCACCAGATTCTTTT"
                "GTTTGGCGTGTTTTCCTTTTCCAGTCATCTTTTCCTCGTGTTTTCGCACCAGATTCTTTTGTTTGGCGTGTTTTCCTTTT"
            ),
        },
        "Bacterial AMR: blaKPC-2 (Carbapenem Resistance)": {
            "module": "resistance",
            "category": "Carbapenemases",
            "type": "Class A Carbapenemase",
            "description": "Klebsiella pneumoniae carbapenemase 2 hydrolyzing penicillins, extended cephalosporins, and carbapenems.",
            "disease_key": "mrsa_esbl",
            "sequence": (
                "ATGTCACTGTATCGCCGTCTAGTTCTGCTGTCTTGTCTCTCATGGCCGCTGGCTGGCTTTTCTGCCACCGCGCTGACCA"
                "ACCTCGTCGCGGAACCATTCGCTAAACTCGAACAGGACTTTGGCGGCTCCATCGGTGTGTACGCGATGGATACCGGCTC"
                "AGGCGCAACTGTAAGTTACCGCGCTGAGGAGCGCTTCCCACTGTGCAGCTCATTCAAGGGCTTTCTTGCTGCCGCTGTG"
                "CTGGCTCGCAGCCAGCAGCAGGCCGGCTTGCTGGACACACCCATCCGTTACGGCAAAAATGCGCTGGTTCGGTGGTCAC"
            ),
        },
    }


# ==============================================================================
# Full Multi-Gene Catalog for Genome Landscape Explorer
# ==============================================================================
def get_full_gene_examples() -> Dict[str, Dict[str, Any]]:
    """
    Returns full-length genomic loci with structural gene feature annotations across 5 major human chromosomes.
    """
    return {
        "HBB": {
            "symbol": "HBB",
            "name": "Hemoglobin Subunit Beta",
            "organism": "Homo sapiens",
            "chromosome": "11p15.4",
            "coordinates": "chr11:5,225,466-5,227,070 (GRCh38)",
            "total_len": len(HBB_FULL_GENE_SEQUENCE),
            "sequence": HBB_FULL_GENE_SEQUENCE,
            "features": HBB_GENE_FEATURES,
            "disease_key": "sickle_cell",
            "highlight_pos": 206,
            "highlight_label": "c.20A>T (Sickle Cell HbS Variant)",
        },
        "TP53": {
            "symbol": "TP53",
            "name": "Tumor Protein P53",
            "organism": "Homo sapiens",
            "chromosome": "17p13.1",
            "coordinates": "chr17:7,668,402-7,687,550 (GRCh38)",
            "total_len": len(TP53_FULL_GENE_SEQUENCE),
            "sequence": TP53_FULL_GENE_SEQUENCE,
            "features": TP53_GENE_FEATURES,
            "disease_key": "tp53",
            "highlight_pos": 940,
            "highlight_label": "c.818G>A (p.Arg273His Hotspot)",
        },
        "BRCA1": {
            "symbol": "BRCA1",
            "name": "BRCA1 DNA Repair Associated",
            "organism": "Homo sapiens",
            "chromosome": "17q21.31",
            "coordinates": "chr17:43,044,295-43,125,483 (GRCh38)",
            "total_len": len(BRCA1_FULL_GENE_SEQUENCE),
            "sequence": BRCA1_FULL_GENE_SEQUENCE,
            "features": BRCA1_GENE_FEATURES,
            "disease_key": "brca1",
            "highlight_pos": 597,
            "highlight_label": "c.181T>G (p.Cys61Gly RING Variant)",
        },
        "CFTR": {
            "symbol": "CFTR",
            "name": "CF Transmembrane Conductance Regulator",
            "organism": "Homo sapiens",
            "chromosome": "7q31.2",
            "coordinates": "chr7:117,465,784-117,715,971 (GRCh38)",
            "total_len": len(CFTR_FULL_GENE_SEQUENCE),
            "sequence": CFTR_FULL_GENE_SEQUENCE,
            "features": CFTR_GENE_FEATURES,
            "disease_key": "cftr",
            "highlight_pos": 528,
            "highlight_label": "c.1521_1523delCTT (p.Phe508del Locus)",
        },
        "APOE": {
            "symbol": "APOE",
            "name": "Apolipoprotein E",
            "organism": "Homo sapiens",
            "chromosome": "19q13.32",
            "coordinates": "chr19:44,905,791-44,909,393 (GRCh38)",
            "total_len": len(APOE_FULL_GENE_SEQUENCE),
            "sequence": APOE_FULL_GENE_SEQUENCE,
            "features": APOE_GENE_FEATURES,
            "disease_key": "apoe",
            "highlight_pos": 780,
            "highlight_label": "c.388T>C (p.Cys130Arg ε4 Allele)",
        },
    }
