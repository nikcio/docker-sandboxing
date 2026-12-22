# Create a GitHub PAT and store it for a sandbox

With a GitHub token the sandboxed agent can push over HTTPS. The token lives only in sbx's secret store (the OS keychain), scoped to one sandbox, and never enters the sandbox VM. A proxy injects it into requests to GitHub hosts.

Use a **fine-grained PAT scoped to just the repositories the agent should touch** (broad-scope classic tokens carry scopes like `repo`, `workflow`, `read:org`).

## 1. Create the token

1. On GitHub: **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. Resource owner: you (or the org that owns the repos). Expiration per your policy (e.g. 90 days).
3. **Repository access → Only select repositories**. Pick the repositories the agent works on. Everything not listed is invisible to the agent.
4. Repository permissions, this minimum:
   - **Metadata: Read** (mandatory, set automatically)
   - **Contents: Read and write** for clone, commit, push, tags
   - **Pull requests: Read and write**
   - **Issues: Read and write** *(optional)*
   - **Actions: Read** *(optional, to view CI status)*
5. Deliberately leave out anything the agent doesn't need:
   - **Workflows.** Leave unset. Without it the agent cannot alter your CI.
   - No **Administration**, no **Secrets**, no org-wide permissions.

## 2. Store it for the sandbox

```bash
sbx secret set github --sandbox <sandbox-name>
```

sbx prompts for the token ("Enter secret:") and stores it in its secret store (the OS keychain) at that sandbox's scope. `<sandbox-name>` is the environment's `name:` from your `sbxenv.yaml`.

## 3. Approve the credential binding

The first time you create a sandbox, sbx asks you to approve that the `github` secret may be injected for the GitHub hosts. Approve the prompt and you're done. On built-in agents that already declare a `github` credential (`opencode`, `copilot`, `docker-agent`), the `github-cli` mixin only adds git-identity setup, updates the bundled `gh`, and adds GitHub egress; on workloads without one (`shell`, `claude`, `codex`, etc.), compose the `github-auth` mixin as well.

## Rotate / remove

- Rotation is the same command as storing: `sbx secret set github --sandbox <name>`.
- `sbx env rm` removes the environment's scoped secret; for `--sandbox`-scoped secrets use `sbx secret rm github`.
- Revoke the token from GitHub anytime.

## Without a token

The sandbox can still clone and fetch public repositories and use git over SSH (your host SSH agent is forwarded; private keys stay on the host). Pushing over HTTPS always needs a token, even for public repositories.

## Vault alternative

```bash
sbx secret set github --ref 'op://Private/GitHub/pat'
```
