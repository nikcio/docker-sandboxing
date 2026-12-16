# sets — prebuilt kit sets for common use cases

A [kit set](https://docs.docker.com/ai/sandboxes/customize/author/kit-sets/) bundles several v3 mixins into one kit reference. Each directory here holds a `kind: set` descriptor that composes this repo's existing mixins for a generic use case: the shared OpenCode baseline (`opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`) plus the stack, tool, or integration mixins the use case needs.

Every set contains only mixins, so publishing derives `kind: mixin`. Use a set with an agent workload (the built-in `opencode` agent or your own) instead of listing each mixin separately:

```yaml
schemaVersion: "1"
name: my-project
agent: opencode
kits:
  - docker.io/nikcio/sbx-set-opencode-node:vX.Y.Z   # replace with the release tag you want
workspace:
  path: .
  clone: false
```

Or add it to a one-off sandbox run:

```bash
sbx run opencode --kit docker.io/nikcio/sbx-set-opencode-node:vX.Y.Z .
```

The sets are published to Docker Hub on every release as `docker.io/nikcio/sbx-set-<name>:vX.Y.Z` (also `:latest`). Docker Hub is already in the default `kit.allowedSources` from [getting started](../docs/getting-started.md).

## Available sets

| Set | Use case | Composed mixins |
| --- | -------- | --------------- |
| [`opencode-node`](opencode-node/opencode-node.yaml) | Node.js only | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node` |
| [`opencode-dotnet`](opencode-dotnet/opencode-dotnet.yaml) | .NET only | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `dotnet` |
| [`opencode-python`](opencode-python/opencode-python.yaml) | Python only | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `python` |
| [`opencode-go`](opencode-go/opencode-go.yaml) | Go only | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `go` |
| [`opencode-rust`](opencode-rust/opencode-rust.yaml) | Rust only | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `rust` |
| [`opencode-fullstack`](opencode-fullstack/opencode-fullstack.yaml) | .NET + Node.js + Docker + browser tests | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node`, `dotnet`, `docker-hub`, `playwright` |
| [`opencode-browser`](opencode-browser/opencode-browser.yaml) | Browser automation | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node`, `playwright` |
| [`opencode-dotnet-openapi`](opencode-dotnet-openapi/opencode-dotnet-openapi.yaml) | .NET + C# OpenAPI codegen | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `dotnet`, `nikcio-openapi-codegen` |
| [`opencode-node-openapi`](opencode-node-openapi/opencode-node-openapi.yaml) | Node.js + typed OpenAPI client docs | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node`, `openapi-ts` |
| [`opencode-node-docker`](opencode-node-docker/opencode-node-docker.yaml) | Node.js + in-sandbox Docker | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node`, `docker-hub` |
| [`opencode-node-uniform`](opencode-node-uniform/opencode-node-uniform.yaml) | Node.js frontend with Uniform | `opencode`, `env-guard`, `opencode-zeldoc`, `github-cli`, `node`, `uniform` |

Every set includes the Zeldoc.ai provider as the default. To use a different model provider, compose the individual mixins instead (see [docs/mixins.md](../docs/mixins.md)); the provider mixins are listed in the [mixin reference](../README.md#mixin-reference).

## Publishing

Each set descriptor lists published mixin refs, not local paths or git URLs, because a kit set only resolves registry references. The publish workflow builds the mixins referenced by the sets from `mixins-v3/`, pushes them as `docker.io/nikcio/sbx-mixin-<name>:vX.Y.Z` (plus `:latest`), then builds each set here and pushes it as `docker.io/nikcio/sbx-set-<name>:vX.Y.Z` (plus `:latest`). Release Please bumps the component refs in the descriptors on each release.

To validate one set locally with `docker buildx build`, first build and tag the mixins it references with matching refs, then run:

```bash
docker buildx build -f sets/opencode-node/opencode-node.yaml -t x/opencode-node-set:dev sets/opencode-node/
```
