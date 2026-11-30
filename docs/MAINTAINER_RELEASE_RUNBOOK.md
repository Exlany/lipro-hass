# Maintainer Release Runbook

> Maintainer-only guide for cutting, verifying, and governing tagged releases.

## Scope & Custody Model

This repository currently follows a single-maintainer release model (`.github/CODEOWNERS`), with no backup delegate designated. Every tagged release reuses `.github/workflows/ci.yml`, followed by the security, packaging, and signing stages in `.github/workflows/release.yml`.

- If the maintainer is unavailable, pause new tagged releases and release promises while keeping [SUPPORT.md](../SUPPORT.md) and [SECURITY.md](../SECURITY.md) channels active.
- Release custody only transfers after both `.github/CODEOWNERS` and this runbook explicitly record the new maintainer or delegate.

## Canonical Metadata Sources

| Metadata | Canonical Source |
| --- | --- |
| Package version | `pyproject.toml`, `custom_components/lipro/manifest.json`, `custom_components/lipro/const/base.py` |
| Runtime dependency bounds | `pyproject.toml` + `custom_components/lipro/manifest.json` |
| Minimum Home Assistant version | `hacs.json` (`2026.10.4`), mirrored in `pyproject.toml` |
| Firmware certification data | `custom_components/lipro/firmware_support.json` |
| Public docs & release notes | [README.md](../README.md), [README_zh.md](../README_zh.md), [CHANGELOG.md](../CHANGELOG.md), [SECURITY.md](../SECURITY.md), [SUPPORT.md](../SUPPORT.md), [TROUBLESHOOTING.md](TROUBLESHOOTING.md) |

> Private repositories and forks skip CI HACS validation because HACS only validates public GitHub repositories.

## Release Security & Verification Controls

Every tagged release enforces:

- Pinned GitHub Actions revisions in `ci.yml`, `release.yml`, and `codeql.yml`
- Full CI reuse prior to packaging, checked out at `refs/tags/${RELEASE_TAG}`
- Tag-to-`pyproject.toml` version match
- Blocking runtime `pip-audit` on the tagged source
- Fail-closed `CodeQL` gate (both `/language:python` and `/language:actions` analyses must complete on the exact release commit with zero open alerts)
- Published `dist/SHA256SUMS`, `dist/install.sh`, SPDX SBOM (`dist/lipro-hass-vX.Y.Z.spdx.json`), and release identity manifest (`dist/lipro-hass-vX.Y.Z.release-identity.txt`)
- Automated install smoke test against a temporary Home Assistant config directory (`bash dist/install.sh --archive-file dist/lipro-hass-vX.Y.Z.zip --checksum-file dist/SHA256SUMS`)
- GitHub artifact attestations (build provenance, verified via `gh attestation verify`) and keyless `cosign sign-blob` signatures (artifact signing, verified via `cosign verify-blob --bundle`)

> **CodeQL Note:** GitHub default setup and advanced workflow uploads (`.github/workflows/codeql.yml`) cannot coexist. If SARIF upload fails with `advanced configurations cannot be processed when the default setup is enabled`, disable **default setup only** in repository settings while keeping `.github/workflows/codeql.yml` active, then rerun the exact head commit. See [GitHub's documentation](https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/troubleshoot-sarif-uploads/default-setup-enabled).

## Pre-Release Checklist

Before tagging a release:

1. Ensure the working tree is clean and all intended changes are committed.
2. Verify version numbers match across `pyproject.toml`, `custom_components/lipro/manifest.json`, `custom_components/lipro/const/base.py`, and `uv.lock`.
3. Update [CHANGELOG.md](../CHANGELOG.md) and ensure public docs/templates reflect any version or workflow changes.
4. Run local checks:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run python scripts/check_translations.py
uv run python scripts/check_markdown_links.py
uv run pytest -q --ignore=tests/benchmarks
```

## Dry Run & Rehearsal (`workflow_dispatch`)

You can verify the full release pipeline on an existing tag without publishing public assets:

- Trigger `.github/workflows/release.yml` via `workflow_dispatch` with `tag=vX.Y.Z` and **`publish_assets=false`** (default).
- Set `publish_assets=true` only when intentionally publishing verified assets for that tag.
- Never bypass failing security, CodeQL, or signing gates.

## Release Execution Steps

1. Create and push tag `vX.Y.Z` matching `project.version`.
2. Monitor `.github/workflows/release.yml` through `validate` → `security_gate` → `code_scanning_gate` → `build` → publish.
3. Confirm the GitHub Release includes:
   - `lipro-hass-vX.Y.Z.zip` (containing only `custom_components/lipro` under root)
   - `install.sh` and `SHA256SUMS`
   - `lipro-hass-vX.Y.Z.spdx.json` and `lipro-hass-vX.Y.Z.release-identity.txt`
   - Matching `.sigstore.json` signature bundles and GitHub artifact attestations

## Post-Release Verification & Rollback

- Spot-check one asset with `cosign verify-blob --bundle ...` and verify the release install smoke test passed in the workflow summary.
- Spot-check links on the rendered GitHub Release page and root READMEs.
- **Rollback policy:** Never use `git push --force` or `git reset --hard` to rewrite a published tag. Cut a follow-up patch release (`vX.Y.(Z+1)`) with corrected assets and explicit release notes.
- **Known blockers:** Never silently carry forward unresolved high-risk issues—document them explicitly in `CHANGELOG.md` or release notes.
