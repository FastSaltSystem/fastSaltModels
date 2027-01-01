# Contributing model changes

Use a branch and a pull request for proposed changes to `main`. Follow the [Compact export standard](docs/blender-detail.md) for new Blender viewing models. Public readers can suggest changes through issues or a pull request from a fork. Collaborators with Write access can push a branch in this repository.

1. Start from updated `main` and create a descriptive branch. Keep unrelated local changes separate.
2. Edit the Python definition and update the relevant guide in `docs/`.
3. Run the affected build and its meaningful geometry checks. Record prerequisites, assumptions and known limitations.
4. Inspect the changed views. Keep routine scenes and renders in ignored `outputs/`.
5. Include a few selected previews when they help review. Follow the checkpoint policy below.
6. Commit, push the branch, and open a pull request describing what changed, why, and how it was checked. Resolve review comments before merging.

Geometry checks establish only the claims they actually test. Preserve reference drawings, baseline files and author credits. Cross-component changes also need an interface or decision update in the [fastSalt hub](https://github.com/FastSaltSystem/fastSalt); open a separate linked pull request there.

For paired local clones and build entry points, see the [starting page](README.md). Project-wide source and calculation conventions are in [the hub contribution guide](https://github.com/FastSaltSystem/fastSalt/blob/main/CONTRIBUTING.md). Licensing choices remain pending; retain the original terms of referenced material.

## Blender checkpoint policy

Keep working scenes and intermediate files under ignored `outputs/`. A routine edit, a preferred component selection, a commit or a merge leaves the design history in Git without adding a scene.

Reserve a saved checkpoint for a formal design review, a version release or an explicit request. Use Compact unless another detail level is requested. For a public review or release, attach the scene to the GitHub release and record the source revisions, Blender version, checks, asset link and SHA-256 in the dated review record. Preserve existing snapshots unchanged.

The build must be reproducible from tracked Python and declared source data. Keep generated scenes disposable. See the [subsystem rebuild guide](docs/plant-rebuild.md) for current gaps and how to test changes.
