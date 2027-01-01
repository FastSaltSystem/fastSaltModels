# Project guidance

This repository owns Python geometry, Blender generation, and model-specific checks. The sibling `fastSalt` repository participates in the same Fast Salt System project and keeps its own Git history.

Start with [README.md](README.md), the relevant guide in `docs/`, and the sibling project's `STATUS.md` and `design/design-basis.md`.

- Keep the Python package name `textual_graphics`; the repository folder is `fastSaltModels`.
- Run Blender scripts from the repository root. Use file-relative paths so builds remain portable.
- Preserve `references/` and existing `baselines/`. Save a new Blender checkpoint only for a formal design review, version release or explicit user request. Use Compact by default and publish review scenes as release assets. Routine commits and preferred design selections do not authorize a checkpoint.
- Keep the current plant rebuildable from tracked Python and declared source data. Use local, regenerable full-detail intermediates only. Document subsystem inputs and dependencies in [the rebuild guide](docs/plant-rebuild.md).
- Generated working models and renders belong in ignored `outputs/`.
- Default new Blender viewing models to Compact through `textual_graphics.blender_detail.save_model`. Preserve full Python geometry, run checks before export and use full inputs for downstream builds. See [Blender detail](docs/blender-detail.md).
- Record geometry changes and their checks in the relevant model guide; update shared design/interface records when affected.
- Distinguish visual checks from structural, thermal, neutronics, or mass-property validation.
- Review and commit each repository separately. Do not discard unrelated changes.
