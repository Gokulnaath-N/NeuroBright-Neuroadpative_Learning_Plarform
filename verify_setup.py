print("Testing all imports...")

import sys
errors = []

try:
    import torch
    print(f"✅ PyTorch {torch.__version__}")
    print(f"✅ CUDA Available: {torch.cuda.is_available()}")
except Exception as e:
    errors.append(f"❌ PyTorch: {e}")

try:
    import braindecode
    print(f"✅ BrainDecode {braindecode.__version__}")
except Exception as e:
    errors.append(f"❌ BrainDecode: {e}")

try:
    import mne
    print(f"✅ MNE {mne.__version__}")
except Exception as e:
    errors.append(f"❌ MNE: {e}")

try:
    import scipy
    print(f"✅ SciPy {scipy.__version__}")
except Exception as e:
    errors.append(f"❌ SciPy: {e}")

try:
    import numpy
    print(f"✅ NumPy {numpy.__version__}")
except Exception as e:
    errors.append(f"❌ NumPy: {e}")

try:
    import pandas
    print(f"✅ Pandas {pandas.__version__}")
except Exception as e:
    errors.append(f"❌ Pandas: {e}")

try:
    import sklearn
    print(f"✅ Scikit-learn {sklearn.__version__}")
except Exception as e:
    errors.append(f"❌ Scikit-learn: {e}")

try:
    import optuna
    print(f"✅ Optuna {optuna.__version__}")
except Exception as e:
    errors.append(f"❌ Optuna: {e}")

try:
    import serial
    print(f"✅ PySerial {serial.__version__}")
except Exception as e:
    errors.append(f"❌ PySerial: {e}")

try:
    import matplotlib
    print(f"✅ Matplotlib {matplotlib.__version__}")
except Exception as e:
    errors.append(f"❌ Matplotlib: {e}")

try:
    import yaml
    print(f"✅ PyYAML OK")
except Exception as e:
    errors.append(f"❌ PyYAML: {e}")

try:
    import tqdm
    print(f"✅ TQDM {tqdm.__version__}")
except Exception as e:
    errors.append(f"❌ TQDM: {e}")

print("\n" + "="*50)
if errors:
    print("FAILED IMPORTS — Fix these before continuing:")
    for e in errors:
        print(e)
    sys.exit(1)
else:
    print("✅ ALL IMPORTS SUCCESSFUL — Ready to build!")