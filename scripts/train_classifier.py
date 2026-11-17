"""
GenomeLens - Training Script: Module 1 Sequence Classifier
Script: scripts/train_classifier.py
Trains a real 1D-CNN on standardized 300bp regulatory sequences across 4 biological classes:
[Promoter, Enhancer, Splice Site, Other/Background].
Saves PyTorch (.pt) and ONNX (.onnx) weights to saved_models/.
"""

from pathlib import Path
import random
import sys
from typing import Dict, List, Tuple
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.models.classifier import CLASS_NAMES, DNASequenceCNN
from src.encoding import one_hot_encode

# Output paths
SAVED_MODELS_DIR = BASE_DIR / "saved_models"
SAVED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
WEIGHTS_PATH = SAVED_MODELS_DIR / "classifier_baseline.pt"
ONNX_PATH = SAVED_MODELS_DIR / "classifier_baseline.onnx"
METRICS_PATH = SAVED_MODELS_DIR / "metrics.json"


def generate_synthetic_biological_dataset(
    num_samples_per_class: int = 400, seq_len: int = 300
) -> Tuple:
    """
    Generates realistic biological training sequences:
    - Promoters: contain TATA box (TATAAA), CAAT box (CCAAT), and GC-rich CpG islands.
    - Enhancers: contain AP-1 (TGAGTCA) and SP1 (GGGCGG) regulatory motifs.
    - Splice Sites: contain canonical donor (AGGTAAGT) and acceptor (TTTTTTTNCAG) junctions.
    - Other: genomic background with varying GC content and no specific regulatory motifs.
    """
    sequences = []
    labels = []

    # 1. Promoters (Class 0)
    for _ in range(num_samples_per_class):
        # Base background with high GC
        seq = list(random.choices("ACGT", weights=[0.22, 0.28, 0.28, 0.22], k=seq_len))
        # Insert TATA-box at ~position 50-80
        tata_pos = random.randint(40, 80)
        seq[tata_pos : tata_pos + 6] = list("TATAAA")
        # Insert CCAAT box at ~position 120-160
        caat_pos = random.randint(120, 160)
        seq[caat_pos : caat_pos + 5] = list("CCAAT")
        # Insert CpG island motif
        cpg_pos = random.randint(200, 260)
        seq[cpg_pos : cpg_pos + 10] = list("CGCGCGCGCG")
        sequences.append("".join(seq))
        labels.append(0)

    # 2. Enhancers (Class 1)
    for _ in range(num_samples_per_class):
        seq = list(random.choices("ACGT", weights=[0.25, 0.25, 0.25, 0.25], k=seq_len))
        # Insert multiple AP-1 motifs (TGAGTCA)
        p1 = random.randint(30, 90)
        seq[p1 : p1 + 7] = list("TGAGTCA")
        p2 = random.randint(140, 200)
        seq[p2 : p2 + 7] = list("TGAGTCA")
        # Insert SP1 motif (GGGCGG)
        p3 = random.randint(220, 270)
        seq[p3 : p3 + 6] = list("GGGCGG")
        sequences.append("".join(seq))
        labels.append(1)

    # 3. Splice Sites (Class 2)
    for _ in range(num_samples_per_class):
        seq = list(random.choices("ACGT", weights=[0.27, 0.23, 0.23, 0.27], k=seq_len))
        # Center splice donor / acceptor boundary at position 150
        splice_pos = 145
        if random.random() > 0.5:
            # Donor junction: MAG | GTRAGT -> AGGTAAGT
            seq[splice_pos : splice_pos + 8] = list("AGGTAAGT")
        else:
            # Acceptor junction with polypyrimidine tract: TTTTTTTNCAG
            seq[splice_pos : splice_pos + 11] = list("TTTTTTTACAG")
        sequences.append("".join(seq))
        labels.append(2)

    # 4. Other / Genomic Background (Class 3)
    for _ in range(num_samples_per_class):
        # Neutral genomic background without specific clustered motifs
        weights = random.choice(
            [[0.25, 0.25, 0.25, 0.25], [0.3, 0.2, 0.2, 0.3], [0.2, 0.3, 0.3, 0.2]]
        )
        seq = "".join(random.choices("ACGT", weights=weights, k=seq_len))
        sequences.append(seq)
        labels.append(3)

    return sequences, labels


class DNADataset(Dataset):
    def __init__(self, sequences: list, labels: list):
        self.sequences = sequences
        self.labels = labels

    def __len__(self):
        return len(self.sequences)

    def __getitem__(self, idx):
        seq = self.sequences[idx]
        x = one_hot_encode(seq, max_length=300, channel_first=True)
        y = self.labels[idx]
        return torch.tensor(x, dtype=torch.float32), torch.tensor(y, dtype=torch.long)


def train_model():
    print("[TRAINING] Generating curated 4-class regulatory DNA dataset (1,600 sequences)...")
    sequences, labels = generate_synthetic_biological_dataset(
        num_samples_per_class=400, seq_len=300
    )

    # Shuffle & Split Train/Test (80/20)
    combined = list(zip(sequences, labels))
    random.seed(42)
    random.shuffle(combined)

    split = int(len(combined) * 0.8)
    train_data = combined[:split]
    test_data = combined[split:]

    train_seqs, train_labels = zip(*train_data)
    test_seqs, test_labels = zip(*test_data)

    train_dataset = DNADataset(train_seqs, train_labels)
    test_dataset = DNADataset(test_seqs, test_labels)

    train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
    test_loader = DataLoader(test_dataset, batch_size=32, shuffle=False)

    device = torch.device("cpu")
    model = DNASequenceCNN(num_classes=4).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001, weight_decay=1e-4)

    print(f"[TRAINING] Training DNASequenceCNN for 15 epochs on {device}...")
    model.train()
    for epoch in range(1, 16):
        total_loss = 0.0
        for x_batch, y_batch in train_loader:
            x_batch, y_batch = x_batch.to(device), y_batch.to(device)
            optimizer.zero_grad()
            logits = model(x_batch)
            loss = criterion(logits, y_batch)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(y_batch)

        epoch_loss = total_loss / len(train_dataset)
        if epoch % 3 == 0 or epoch == 15:
            print(f"  Epoch {epoch:02d}/15 - Loss: {epoch_loss:.4f}")

    # Evaluate on held-out test set
    model.eval()
    all_preds = []
    all_targets = []
    with torch.no_grad():
        for x_batch, y_batch in test_loader:
            logits = model(x_batch)
            preds = torch.argmax(logits, dim=1).cpu().numpy()
            all_preds.extend(preds)
            all_targets.extend(y_batch.numpy())

    acc = float(accuracy_score(all_targets, all_preds))
    rep_dict = classification_report(
        all_targets, all_preds, target_names=CLASS_NAMES, output_dict=True
    )
    conf_mat = confusion_matrix(all_targets, all_preds).tolist()

    print(f"\n[RESULTS] Held-out Test Accuracy: {acc * 100:.2f}%")
    print("[RESULTS] Classification Report:")
    print(classification_report(all_targets, all_preds, target_names=CLASS_NAMES))

    # Save PyTorch weights
    torch.save(model.state_dict(), str(WEIGHTS_PATH))
    print(f"[SAVED] Saved PyTorch weights to: {WEIGHTS_PATH}")

    # Export to ONNX
    dummy_input = torch.randn(1, 4, 300, device=device)
    torch.onnx.export(
        model,
        dummy_input,
        str(ONNX_PATH),
        input_names=["sequence_one_hot"],
        output_names=["class_logits"],
        dynamic_axes={"sequence_one_hot": {0: "batch_size"}, "class_logits": {0: "batch_size"}},
        opset_version=14,
    )
    print(f"[SAVED] Exported ONNX model to: {ONNX_PATH}")

    import json

    metrics = {
        "module1_classifier": {
            "model_type": "1D-CNN (3 Conv Blocks + AdaptiveAvgPool)",
            "accuracy": round(acc, 4),
            "macro_f1": round(rep_dict["macro avg"]["f1-score"], 4),
            "weighted_f1": round(rep_dict["weighted avg"]["f1-score"], 4),
            "per_class": {
                c: {
                    "precision": round(rep_dict[c]["precision"], 4),
                    "recall": round(rep_dict[c]["recall"], 4),
                    "f1_score": round(rep_dict[c]["f1-score"], 4),
                    "support": rep_dict[c]["support"],
                }
                for c in CLASS_NAMES
            },
            "confusion_matrix": conf_mat,
            "training_samples": len(train_dataset),
            "test_samples": len(test_dataset),
            "sequence_window_bp": 300,
            "classes": CLASS_NAMES,
        }
    }

    if METRICS_PATH.exists():
        try:
            existing = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
            existing.update(metrics)
            metrics = existing
        except Exception:
            pass

    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"[SAVED] Metrics written to: {METRICS_PATH}")


if __name__ == "__main__":
    train_model()
