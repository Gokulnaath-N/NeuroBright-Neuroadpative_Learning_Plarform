
# train_model.py

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, random_split
from sklearn.metrics import classification_report, confusion_matrix
import os
import time

print("="*55)
print("  NeuroBright — EEGNet Training")
print("="*55)

DEVICE     = torch.device("cuda" if torch.cuda.is_available() else "cpu")
EPOCHS     = 150
BATCH      = 32
LR         = 0.001
VAL_SPLIT  = 0.2
SEED       = 42
N_CLASSES  = 3
N_CHANNELS = 3
N_SAMPLES  = 1000

print(f"\nDevice : {DEVICE}")
if torch.cuda.is_available():
    print(f"GPU    : {torch.cuda.get_device_name(0)}")
torch.manual_seed(SEED)

# ── DATASET ───────────────────────────────────────────
class EEGDataset(Dataset):
    def __init__(self, X, y):
        self.X = torch.FloatTensor(X)
        self.y = torch.LongTensor(y)
    def __len__(self):
        return len(self.y)
    def __getitem__(self, i):
        return self.X[i], self.y[i]

print("\nLoading processed data...")
X = np.load("data/processed/X_windows.npy")
y = np.load("data/processed/y_labels.npy")
print(f"X shape : {X.shape}")
print(f"y shape : {y.shape}")
print(f"Classes : {np.bincount(y)}")

dataset  = EEGDataset(X, y)
val_size = int(len(dataset) * VAL_SPLIT)
trn_size = len(dataset) - val_size
train_ds, val_ds = random_split(
    dataset, [trn_size, val_size],
    generator=torch.Generator().manual_seed(SEED)
)
train_dl = DataLoader(train_ds, batch_size=BATCH, shuffle=True)
val_dl   = DataLoader(val_ds,   batch_size=BATCH, shuffle=False)
print(f"\nTrain  : {trn_size} windows")
print(f"Val    : {val_size} windows")

# ── EEGNET ────────────────────────────────────────────
class EEGNet(nn.Module):
    def __init__(self, n_classes=3, n_channels=3,
                 n_samples=1000, F1=8, D=2, F2=16, dropout=0.5):
        super().__init__()
        self.block1 = nn.Sequential(
            nn.Conv2d(1, F1, (1, 125), padding=(0, 62), bias=False),
            nn.BatchNorm2d(F1),
            nn.Conv2d(F1, F1*D, (n_channels, 1), groups=F1, bias=False),
            nn.BatchNorm2d(F1*D),
            nn.ELU(),
            nn.AvgPool2d((1, 4)),
            nn.Dropout(dropout)
        )
        self.block2 = nn.Sequential(
            nn.Conv2d(F1*D, F1*D, (1, 31), padding=(0, 15),
                      groups=F1*D, bias=False),
            nn.Conv2d(F1*D, F2, (1, 1), bias=False),
            nn.BatchNorm2d(F2),
            nn.ELU(),
            nn.AvgPool2d((1, 8)),
            nn.Dropout(dropout)
        )
        # Calculate flatten size
        dummy  = torch.zeros(1, 1, n_channels, n_samples)
        dummy  = self.block1(dummy)
        dummy  = self.block2(dummy)
        flat   = dummy.view(1, -1).shape[1]

        self.classifier = nn.Sequential(
            nn.Linear(flat, 64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, n_classes)
        )

    def forward(self, x):
        x = x.unsqueeze(1)        # (B, 1, C, T)
        x = self.block1(x)
        x = self.block2(x)
        x = x.view(x.size(0), -1)
        return self.classifier(x)

model     = EEGNet().to(DEVICE)
criterion = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(),
                             lr=LR, weight_decay=1e-4)
scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
    optimizer, T_max=EPOCHS
)

total_params = sum(p.numel() for p in model.parameters())
print(f"\nModel  : EEGNet ({total_params:,} parameters)")

# ── TRAINING LOOP ─────────────────────────────────────
print(f"\nTraining for {EPOCHS} epochs...\n")
print(f"{'Epoch':<8} {'Train Loss':<14} {'Train Acc':<14} "
      f"{'Val Acc':<12} {'Time'}")
print("-"*60)

best_val_acc  = 0.0
best_epoch    = 0
train_losses  = []
val_accs      = []

for epoch in range(1, EPOCHS + 1):
    t0 = time.time()

    # ── Train ──
    model.train()
    total_loss, correct, total = 0, 0, 0
    for xb, yb in train_dl:
        xb, yb = xb.to(DEVICE), yb.to(DEVICE)
        optimizer.zero_grad()
        out  = model(xb)
        loss = criterion(out, yb)
        loss.backward()
        optimizer.step()
        total_loss += loss.item()
        correct    += (out.argmax(1) == yb).sum().item()
        total      += len(yb)

    train_loss = total_loss / len(train_dl)
    train_acc  = correct / total

    # ── Validate ──
    model.eval()
    correct, total = 0, 0
    with torch.no_grad():
        for xb, yb in val_dl:
            xb, yb = xb.to(DEVICE), yb.to(DEVICE)
            out     = model(xb)
            correct += (out.argmax(1) == yb).sum().item()
            total   += len(yb)

    val_acc = correct / total
    elapsed = time.time() - t0

    train_losses.append(train_loss)
    val_accs.append(val_acc)
    scheduler.step()

    # Print every 10 epochs
    if epoch % 10 == 0 or epoch == 1:
        marker = " ← BEST" if val_acc > best_val_acc else ""
        print(f"{epoch:<8} {train_loss:<14.4f} "
              f"{train_acc*100:<14.1f} "
              f"{val_acc*100:<12.1f} "
              f"{elapsed:.1f}s{marker}")

    # Save best model
    if val_acc > best_val_acc:
        best_val_acc = val_acc
        best_epoch   = epoch
        os.makedirs("models/saved", exist_ok=True)
        torch.save({
            'epoch':      epoch,
            'model_state_dict': model.state_dict(),
            'val_acc':    val_acc,
            'optimizer_state_dict': optimizer.state_dict(),
        }, "models/saved/eegnet_best.pth")

# ── FINAL EVALUATION ──────────────────────────────────
print(f"\n{'='*55}")
print(f"  TRAINING COMPLETE")
print(f"{'='*55}")
print(f"Best val accuracy : {best_val_acc*100:.1f}% at epoch {best_epoch}")

# Load best model and run full evaluation
checkpoint = torch.load("models/saved/eegnet_best.pth", 
                        weights_only=True)
model.load_state_dict(checkpoint['model_state_dict'])
model.eval()

all_preds, all_labels = [], []
with torch.no_grad():
    for xb, yb in val_dl:
        xb  = xb.to(DEVICE)
        out = model(xb)
        all_preds.extend(out.argmax(1).cpu().numpy())
        all_labels.extend(yb.numpy())

print(f"\nClassification Report:")
print(classification_report(
    all_labels, all_preds,
    target_names=["focused", "drowsy", "stressed"]
))

print(f"Confusion Matrix:")
print(confusion_matrix(all_labels, all_preds))

print(f"\n✅ Best model saved: models/saved/eegnet_best.pth")
print(f"\nNext step: python app.py --mode infer")
print("="*55)