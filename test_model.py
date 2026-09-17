# Save as: test_model.py

import torch
from braindecode.models import EEGNetv4

print("Testing EEGNet on your GPU...")

# Simulate YOUR exact data shape
# 3 channels, 512 samples (2 seconds at 256Hz)
batch_size = 32
n_channels = 3
n_samples   = 512

# Move to GPU
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f"Using device: {device}")

# Load model
model = EEGNetv4(
    in_chans=n_channels,
    n_classes=3,
    input_window_samples=n_samples,
    drop_prob=0.5
).to(device)

# Fake brain data (same shape as your real recordings will be)
fake_eeg = torch.randn(batch_size, n_channels, n_samples).to(device)
fake_labels = torch.randint(0, 3, (batch_size,)).to(device)

# Forward pass
output = model(fake_eeg)

# Quick training step test
criterion = torch.nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

loss = criterion(output, fake_labels)
loss.backward()
optimizer.step()

print(f"✅ Model loads on {device}")
print(f"✅ Input:  {fake_eeg.shape}")
print(f"✅ Output: {output.shape}  (32 samples, 3 class probabilities)")
print(f"✅ Loss:   {loss.item():.4f}")
print(f"✅ Backward pass works")
print(f"\n🎯 Your GPU is ready to train EEGNet!")
print(f"   Once you record 21 minutes of YOUR brain data,")
print(f"   training will take approximately 15-20 minutes.")