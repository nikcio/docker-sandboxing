# job-runner (v3)

Adds the `sbx-job` CLI (`/usr/local/bin/sbx-job`, pure Python 3 standard
library) to run detached dev servers and watchers with process-group cleanup
and automatic port publishing via Docker Sandboxes' `ports.publish` API.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the [examples](../../examples) do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/job-runner
```

For local development, point `--kit` at the directory instead:
`sbx run shell . --kit ./mixins-v3/job-runner`.

Requires a base workload with `python3` (included in Docker's `shell` and
agent base images).

## Usage

```bash
# Start a dev server, wait for port 8080, and publish it via _sbx/api/ports
sbx-job start --name web --port 8080 -- python3 -m http.server 8080 --bind 0.0.0.0

# Inspect running and exited jobs
sbx-job list
sbx-job list --json

# Read or follow job logs
sbx-job logs web -n 50
sbx-job logs web -f

# Publish an existing job's port or any numeric port manually
sbx-job publish web
sbx-job publish 3000

# Stop a job (SIGTERM to -pgid, then SIGKILL after timeout) or all jobs
sbx-job stop web
sbx-job stop --all --timeout 10
```

Options for `sbx-job start`:

- `--name <name>`: job name matching `^[A-Za-z0-9._-]+$` (auto-generated if omitted). Duplicate running job names are rejected.
- `--port <port>`: wait for TCP readiness on `127.0.0.1:<port>` (fails fast if the process exits early) and publish unless `--no-publish` is passed.
- `--cwd <dir>`: working directory for the job (defaults to the current directory).
- `--wait-port <secs>`: readiness timeout in seconds (default `15`).
- `--publish` / `--no-publish`: toggle automatic port publishing (defaults to publishing when `--port` is given).

## How it works

- **Process groups and state.** Each job starts in its own session (`start_new_session=True`), with stdout and stderr redirected to `${SBX_JOBS_DIR:-/tmp/sbx-jobs}/<name>.log` and metadata written atomically to `<name>.json`. `sbx-job stop` signals `-pgid` with `SIGTERM` and falls back to `SIGKILL` so child processes are cleaned up too.
- **Loopback warning.** When `--port` is ready, `sbx-job` checks `/proc/net/tcp` and `/proc/net/tcp6` and warns if the port is bound only to loopback (`127.0.0.1` / `::1`) instead of `0.0.0.0` / `::`. Host port forwarding requires a non-loopback bind.
- **Port publishing.** Requests `POST ${HTTP_PROXY%/}/_sbx/api/ports` directly (bypassing proxy routing, equivalent to `curl --noproxy '*'`) with `[{"sandbox_port": <port>}]`, parses `host_ip` and `host_port`, and saves/prints `http://<host_ip>:<host_port>`. If `HTTP_PROXY` is unset or the runtime returns an error (such as HTTP 404), `sbx-job start` logs a warning and keeps the started server running.
- **Binding lifetime.** Published host bindings are ephemeral and loopback-only on the host. Stopping the sandbox removes the binding; restarting the sandbox does not republish ports automatically.

## Capabilities

- `com.docker.sandbox/api@1` (`optional: true`): requests `operation: ports.publish` with `approval: none`.
- `com.docker.sandbox/agent-context@1` and `com.docker.sandbox/agent-context@2` (`optional: true`): instructs agents to use `sbx-job`, bind servers to `0.0.0.0`, inspect output via `sbx-job logs`, and clean up with `sbx-job stop`.

## Environment variables

- `SBX_JOBS_DIR`: directory for job metadata and log files (default `/tmp/sbx-jobs`).
- `HTTP_PROXY` (fallback `http_proxy`): sandbox proxy origin used to reach `/_sbx/api/ports`.

## Development

Run the unit tests without extra dependencies:

```bash
python3 -m unittest discover -s mixins-v3/job-runner -v
```
