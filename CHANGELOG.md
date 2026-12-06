# Changelog

## [1.0.0] - 2026-12-06

### Changed
- Migrated distribution to **InBoost LongRun Community Edition v1.0.0 (BSL 1.1)**, converting to MIT on 2029-12-06.
- Replaced legacy Python/evaluation runtime files with pure static `CGO_ENABLED=0` Go stdlib-only binaries built and Sigstore-attested in [inboost-dev/inboost-longrun](https://github.com/inboost-dev/inboost-longrun).
- Bundled all 5 platform binaries directly inside npm tarballs and PyPI wheels with zero `postinstall` scripts and zero runtime network calls.
- Added SHA256 verification to `install.ps1` and aligned `install.sh` with the canonical repository.

### Removed
- Removed legacy evaluation runtime wrappers, license key files, and unverified metrics/artifacts unrelated to Community Edition v1.0.0.
