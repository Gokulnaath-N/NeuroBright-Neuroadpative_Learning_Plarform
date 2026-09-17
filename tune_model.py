# tune_model.py

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, random_split
import optuna
import os

DEVICE     = torch.device("cuda" if torch.cuda.is_available() else "cpu")
SEED       = 42
N_CLASSES  = 3
N_CHANNELS = 3
N_SAMPLES  = 1000

print("="*55)
print("  NeuroBright — Optuna Hyperparameter Tuning")
print(f"  Device: {DEVICE}")
print("="*55)

# ── DATASET ───────────────────────────────────────────
class EEGDataset(Dataset):
    def __init__(self, X, y):
        self.X = torch.FloatTensor(X)
        self.y = torch.LongTensor(y)
    def __len__(self): return len(self.y)
    def __getitem__(self, i): return self.X[i], self.y[i]

X = np.load("data/processed/X_windows.npy")
y = np.load("data/processed/y_labels.npy")

dataset  = EEGDataset(X, y)
val_size = int(len(dataset) * 0.2)
trn_size = len(dataset) - val_size
train_ds, val_ds = random_split(
    dataset, [trn_size, val_size],
    generator=torch.Generator().manual_seed(SEED)
)

# ── EEGNET ────────────────────────────────────────────
class EEGNet(nn.Module):
    def __init__(self, n_classes=3, n_channels=3, n_samples=1000,
                 F1=8, D=2, F2=16, dropout=0.5):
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
        dummy = torch.zeros(1, 1, n_channels, n_samples)
        dummy = self.block1(dummy)
        dummy = self.block2(dummy)
        flat  = dummy.view(1, -1).shape[1]
        self.classifier = nn.Sequential(
            nn.Linear(flat, 64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, n_classes)
        )

    def forward(self, x):
        x = x.unsqueeze(1)
        x = self.block1(x)
        x = self.block2(x)
        x = x.view(x.size(0), -1)
        return self.classifier(x)

# ── OPTUNA OBJECTIVE ──────────────────────────────────
def objective(trial):
    # Parameters Optuna will search
    F1       = trial.suggest_categorical('F1', [4, 8, 16])
    D        = trial.suggest_int('D', 1, 4)
    dropout  = trial.suggest_float('dropout', 0.2, 0.6)
    lr       = trial.suggest_float('lr', 1e-4, 1e-2, log=True)
    batch    = trial.suggest_categorical('batch', [16, 32, 64])
    wd       = trial.suggest_float('weight_decay', 1e-5, 1e-3, log=True)
    epochs   = trial.suggest_int('epochs', 80, 200)
    F2       = F1 * D

    train_dl = DataLoader(train_ds, batch_size=batch, shuffle=True)
    val_dl   = DataLoader(val_ds,   batch_size=batch, shuffle=False)

    model = EEGNet(
        n_classes=N_CLASSES, n_channels=N_CHANNELS,
        n_samples=N_SAMPLES, F1=F1, D=D, F2=F2, dropout=dropout
    ).to(DEVICE)

    optimizer = torch.optim.Adam(
        model.parameters(), lr=lr, weight_decay=wd
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=epochs
    )
    criterion = nn.CrossEntropyLoss()

    # Train
    for epoch in range(epochs):
        model.train()
        for xb, yb in train_dl:
            xb, yb = xb.to(DEVICE), yb.to(DEVICE)
            optimizer.zero_grad()
            loss = criterion(model(xb), yb)
            loss.backward()
            optimizer.step()
        scheduler.step()

        # Pruning — stop bad trials early
        if epoch % 20 == 0 and epoch > 0:
            model.eval()
            correct, total = 0, 0
            with torch.no_grad():
                for xb, yb in val_dl:
                    xb, yb = xb.to(DEVICE), yb.to(DEVICE)
                    correct += (model(xb).argmax(1)==yb).sum().item()
                    total   += len(yb)
            acc = correct / total
            trial.report(acc, epoch)
            if trial.should_prune():
                raise optuna.exceptions.TrialPruned()

    # Final validation
    model.eval()
    correct, total = 0, 0
    with torch.no_grad():
        for xb, yb in val_dl:
            xb, yb = xb.to(DEVICE), yb.to(DEVICE)
            correct += (model(xb).argmax(1)==yb).sum().item()
            total   += len(yb)

    return correct / total

# ── RUN TUNING ────────────────────────────────────────
print("\nRunning 50 trials — takes about 15-20 minutes on RTX 4050")
print("Optuna will prune bad trials early to save time\n")

study = optuna.create_study(
    direction='maximize',
    pruner=optuna.pruners.MedianPruner(n_startup_trials=5)
)
study.optimize(objective, n_trials=50, show_progress_bar=True)

print(f"\n{'='*55}")
print(f"  TUNING COMPLETE")
print(f"{'='*55}")
print(f"Best accuracy : {study.best_value*100:.1f}%")
print(f"Best params   :")
for k, v in study.best_params.items():
    print(f"  {k:<15}: {v}")

# ── RETRAIN WITH BEST PARAMS ──────────────────────────
print(f"\n{'='*55}")
print(f"  Retraining with best parameters...")
print(f"{'='*55}")

p      = study.best_params
F1     = p['F1']
D      = p['D']
F2     = F1 * D
epochs = p['epochs']

train_dl = DataLoader(train_ds, batch_size=p['batch'], shuffle=True)
val_dl   = DataLoader(val_ds,   batch_size=p['batch'], shuffle=False)

model = EEGNet(
    n_classes=N_CLASSES, n_channels=N_CHANNELS,
    n_samples=N_SAMPLES, F1=F1, D=D, F2=F2,
    dropout=p['dropout']
).to(DEVICE)

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=p['lr'],
    weight_decay=p['weight_decay']
)
scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
    optimizer, T_max=epochs
)
criterion = nn.CrossEntropyLoss()

print(f"\n{'Epoch':<8} {'Val Acc':<12}")
print("-"*20)

best_acc = 0
for epoch in range(1, epochs + 1):
    model.train()
    for xb, yb in train_dl:
        xb, yb = xb.to(DEVICE), yb.to(DEVICE)
        optimizer.zero_grad()
        loss = criterion(model(xb), yb)
        loss.backward()
        optimizer.step()
    scheduler.step()

    if epoch % 20 == 0 or epoch == epochs:
        model.eval()
        correct, total = 0, 0
        with torch.no_grad():
            for xb, yb in val_dl:
                xb, yb = xb.to(DEVICE), yb.to(DEVICE)
                correct += (model(xb).argmax(1)==yb).sum().item()
                total   += len(yb)
        acc = correct / total
        print(f"{epoch:<8} {acc*100:.1f}%")

        if acc > best_acc:
            best_acc = acc
            os.makedirs("models/saved", exist_ok=True)
            torch.save(
                model.state_dict(),
                "models/saved/eegnet_tuned.pth"
            )

print(f"\n{'='*55}")
print(f"  Final Accuracy : {best_acc*100:.1f}%")
print(f"  Model saved    : models/saved/eegnet_tuned.pth")
print(f"{'='*55}")
print(f"\nNext step: python app.py --mode infer")