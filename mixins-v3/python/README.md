# python (v3)

PyPI and python.org egress for Python development with uv/pip. Python,
pip, and uv ship with the base image — this mixin installs nothing; it
opens the egress the deny-by-default sandbox policy would otherwise
block.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/python   # PyPI egress for uv/pip
```

For local development, point `--kit` at the directory instead:
`sbx run <agent> . --kit ./mixins-v3/python`.

## How it works

- No install steps: the base image ships `python3`, `pip`, and `uv`.
- `uv python install` (extra interpreters) downloads from GitHub
  releases, covered by the `github-cli` mixin's GitHub egress.

## Runtime egress

`pypi.org` + wildcard and `files.pythonhosted.org` + wildcard (PyPI index
and package CDN for uv/pip installs), `python.org` + wildcard (docs, FTP
downloads, devguide lifecycles, PEPs for agent lookups). No install-phase
grant.
