"""Read-only environment & package validator for NeuroBright."""

import importlib
import sys
from pathlib import Path

REQUIRED_BASE_MODULES = [
    "yaml",
    "numpy",
    "scipy",
    "mne",
    "optuna",
    "serial",
    "fastapi",
    "uvicorn",
    "pydantic",
]

OPTIONAL_ML_MODULES = [
    "torch",
    "pandas",
    "sklearn",
    "braindecode",
]


def check_modules(modules: list[str], label: str) -> list[str]:
    missing = []
    print(f"\n--- {label} ---")
    for mod in modules:
        try:
            importlib.import_module(mod)
            print(f"[OK]   {mod}")
        except Exception as exc:
            print(f"[FAIL] {mod}: {exc}")
            missing.append(mod)
    return missing


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    print(f"Python: {sys.version.split()[0]}")
    print(f"Repo root: {root}")

    missing_base = check_modules(REQUIRED_BASE_MODULES, "Core Python Packages")
    missing_ml = check_modules(OPTIONAL_ML_MODULES, "Heavy ML Packages (DLL/CUDA)")

    if missing_base:
        print(f"\nSummary: {len(missing_base)} core package(s) failed.")
        return 1

    if missing_ml:
        print(
            f"\nSummary: Core packages OK; {len(missing_ml)} ML package(s) failed "
            "(if WinError 4551, run outside restricted sandbox)."
        )
        return 0

    print("\nSummary: All Python packages verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
