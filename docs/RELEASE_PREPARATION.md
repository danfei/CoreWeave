# GitHub preparation / 推送准备

Prepared: 2026-12-10. Intended remote: `https://github.com/danfei/CoreWeave.git`.

## Included

- Production ISA 2.0 firmware, independent simulator, host regressions and exhaustive audit.
- Current ISA code CSV, six JSON demo recipes and bilingual operation examples.
- Chinese/English README, install/rollback guide, exact hardware verification limits.
- Current UART handshake contract and latest-output semantics.
- Latest approved bilingual A4 trifold PDF plus configurable-font ReportLab generator.
- Historical schematics/diagnostics under clearly marked reference/archive folders.
- GitHub Actions host validation and local recipe/link consistency check.

## Local checks

```sh
python3 -m unittest discover -s tests -p 'test_firmware.py' -v
python3 tests/test_isa_v2_final.py
python3 tools/check_repository.py
```

Preparation checks passed: 13 firmware regression tests; 9 ISA audit groups with 1,272,071 single-step cases, 65,536 maximum-demo input pairs and 256 countdown starts; all six demo recipes and current-document links. A pattern scan found no common private-key/token literals or original device serial in the publication set. This is a targeted scan, not a guarantee against all sensitive content. GitHub Actions has been configured but has not run on GitHub.

The audit JSON records actual results. None of these commands access the hardware. The prepared firmware matches the recorded deployed source byte-for-byte; documentation organization does not change the running device.

## Publication configuration

The owner selected a public repository named `danfei/CoreWeave`, the MIT License, and `danfei` as the commit author. The repository-local Git email uses the GitHub account's numeric-ID noreply address: `10143929+danfei@users.noreply.github.com`.

The published source retains the tested firmware unchanged. The latest editable PCB/BOM and October 25 schematic SVGs remain unavailable. The initial local preparation did not publish anything; publication is a subsequent explicitly requested step.

## Kept only in the original workspace

Deployment backups, machine session details, Python bytecode caches, unreviewed photos and concept graphics, obsolete brochure variants, the earlier V1 technical talk and the abandoned compatibility-proposal audit are not included in the publication set. The original project directory was not renamed or deleted.
