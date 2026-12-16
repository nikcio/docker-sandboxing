# Versioning

A single SemVer version for the whole repo, managed by [release-please](https://github.com/googleapis/release-please):

- `.release-please-manifest.json`, the current version
- `.release-please-config.json`, the release config (`extra-files` lists everything a release rewrites)
- `CHANGELOG.md`, generated in the release PR

## Release flow

1. Conventional commits land on `main` (see [commit-messages.md](commit-messages.md)).
2. The release-please workflow opens a release PR that bumps:
   - `CHANGELOG.md`
   - the `&ref=vX.Y.Z` git pins in `examples/*.sbxenv.yaml`
3. Merging the release PR tags `vX.Y.Z` and publishes the GitHub release.
4. The Publish kits workflow builds the mixins referenced by `sets/` and the
   sets themselves and pushes them to Docker Hub as `vX.Y.Z` (plus `latest`).

Direct mixin consumption stays git-referenced: the examples pin `&ref=vX.Y.Z`
git refs. Published set images are only the registry-backed bundles under
`sets/` and their component mixins. The sandbox runs on Docker's built-in
`docker/sandbox-templates:opencode-docker` image, and stack toolchains are
baked into the mixin images at build.

## Version bumps

| Commit | Bump |
|--------|------|
| `fix:`, `deps:` | patch |
| `feat:` | minor |
| `feat!:` / `BREAKING CHANGE:` footer | major |
| `chore:`, `docs:`, `ci:`, `test:` | no release |

## Rules

- Never bump pinned versions by hand. The release PR owns every `x-release-please` block, including the component refs in `sets/*/*.yaml`.
- `kit/` (the base kit) and `sbxenv.yaml` (dev env) are never bumped.

## Adding a stack

No kit needed, because stacks are mixins:

1. A mixin directory `mixins-v3/<stack>/` with a `<stack>.yaml` descriptor
   (copy an existing stack mixin, e.g. `mixins-v3/node/`).
2. An example in `examples/` composing the base kit plus the stack mixin.
3. Optional: add the stack to the relevant `sets/` descriptors if it belongs
   in a generic use-case set.
