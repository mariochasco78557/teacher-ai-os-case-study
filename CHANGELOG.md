# Changelog

All notable changes to this repository. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the versions follow [Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-12-03

### Added

1. The README is now the index of the portfolio series, with a banner for light and dark themes, badges, a TL;DR and a table of the related repositories.
2. `DATA_PROTECTION.md`: where the data lives, what is in place and what is rolling out from December 2026, and why the main control is that the model never sees names.
3. `SECURITY.md`: how to report a problem, a threat model mapped to recent confirmed incidents, and the order of steps if something is compromised.
4. CI that runs the demo tests and a gitleaks scan, with a custom `.gitleaks.toml`.
5. Dependabot for the demo dependencies and the GitHub Actions, with a waiting period before new versions.
6. This changelog and the Spanish README with the same changes.

### Changed

1. The architecture diagram and the module list now show only the parts described in the case study, plus the pseudonymization layer that is rolling out.
2. `.gitignore` also excludes environment files and token files.

## [0.1.0] - 2026-12-03

### Added

1. First version of the case study in English and Spanish.
2. A runnable docs-as-code demo on fictional content, with tests.
