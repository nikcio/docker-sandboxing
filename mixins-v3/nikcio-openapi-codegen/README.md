# nikcio-openapi-codegen (v3)

The [openapi-code-generator](https://openapi.nikcio.com) .NET global tool
`Nikcio.OpenApiCodeGen` (the `openapi-codegen` CLI, for generating C#
models from OpenAPI 3.x documents), baked into the mixin layer at image
build. Requires the `dotnet` mixin.

## Build / use

Add both `dotnet` and `nikcio-openapi-codegen` to the `kits:` list in
your project's `sbxenv.yaml` (pin `&ref=<tag>` to a release, as the
[examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/dotnet                   # .NET / NuGet
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/nikcio-openapi-codegen   # openapi-codegen (C#)
```

For local development, point `--kit` at both directories —
`sbx run <agent> . --kit ./mixins-v3/dotnet --kit ./mixins-v3/nikcio-openapi-codegen` —
or build the image yourself:

```bash
docker buildx build -f mixins-v3/nikcio-openapi-codegen/nikcio-openapi-codegen.yaml -t my/codegen-mixin:dev mixins-v3/nikcio-openapi-codegen/
```

## Build args

| Arg | Default | Description |
| --- | ------- | ----------- |
| `codegenVersion` | `latest` | Nikcio.OpenApiCodeGen version |

## How it works

- Declares `requires: [dotnet]`: the .NET SDK, `libicu`, and .NET
  environment variables come from the `dotnet` mixin instead of being
  duplicated in this layer.
- `dotnet tool install --allow-roll-forward --tool-path /out/opt/agent-dotnet-tools Nikcio.OpenApiCodeGen`
  (pinned with `codegenVersion` if set) installs the tool in a throwaway
  SDK build stage. The final layer ships only `/opt/agent-dotnet-tools`
  and appends it to `PATH` via image `ENV`, so `openapi-codegen` works in
  both login and non-login shells and rolls forward onto newer .NET
  runtimes.
- The version resolves the pinned tag at build, so the image is a
  snapshot: rebuild (or pin via `codegenVersion`) to update it.

## Runtime egress

`openapi.nikcio.com` (the generator's docs site), `nuget.org` + wildcard
(`dotnet tool install`/`update` upgrades). No install-phase grant.
