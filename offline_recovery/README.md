# Offline recovery snapshot

The original 31-file Colab snapshot (20 Python and 11 JSON files) has been imported into `snapshot/`. All 31 SHA-256 checksums were independently matched against the original expected values at commit `a66f777ac28423ee05e54a6cae8961fd5b6a320e`.

## CPU-only validation

From the repository root, run:

```sh
python scripts/verify_offline_recovery.py offline_recovery/snapshot
python -m unittest discover -s tests -p 'test_offline_snapshot_validator.py'
```

The validator checks the pinned 15-entry manifest, Python syntax, JSON parsing and configuration locks without importing or executing snapshot modules. It does not independently authenticate every file or prove runtime recovery. No GPU, model downloads or service startup is required for validation.

## Safety and limitations

This is a preserved recovery and startup implementation, not a production deployment or a live application integration. Mock-only configuration and explicit approval requirements remain in place. Real generation, automatic startup, automatic restart, automatic installation and automatic downloads remain disabled in the saved service configuration. Do not enable these features merely because CPU validation passes.

Actual missing-service startup, disconnected-runtime recovery and stable GPU video generation still require separate validation. Recovery operations in the snapshot are sandbox-restricted where implemented. Preserve existing files, running services and model assets during future integration.
