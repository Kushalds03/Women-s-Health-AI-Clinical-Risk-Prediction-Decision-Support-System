"""
Merge raw women's health datasets into a clinical master table.

Delegates to data.pipelines.merge_clinical for patient-level joins that preserve
diagnosis and laboratory columns. Run label_builder.py afterward for y_* targets.
"""
from __future__ import annotations

from data.pipelines.merge_clinical import run


def main() -> None:
    master, _log = run(write_legacy=True, write_training_copy=True)
    print("\nMASTER DATASET CREATED")
    print(f"Shape: {master.shape}")
    print("Columns sample:", list(master.columns[:20]), "..." if len(master.columns) > 20 else "")
    print("\nNext: python training/label_builder.py")
    print("       python training/generate_data_quality_report.py")


if __name__ == "__main__":
    main()
