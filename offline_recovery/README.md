# Offline recovery integration staging

The original 31-file Colab snapshot is pending import. Do not treat this directory as a working recovery system. Run `python scripts/verify_offline_recovery.py offline_recovery/snapshot` after importing the original files. The validator checks the pinned 15-entry manifest, syntax, JSON parsing and configuration locks without importing or executing snapshot modules. It does not authenticate every file or prove runtime recovery. No GPU, model downloads, or service startup is required for validation.
