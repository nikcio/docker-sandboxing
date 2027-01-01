# opencode-image-paste (v3)

**Purely a workaround:** OpenCode's built-in clipboard image paste does not
work in Docker Sandboxes. This mixin supplies a local OpenCode TUI plugin that
instead reads screenshots from Docker Sandboxes' PNG clipboard bridge and
inserts them into the OpenCode prompt. The plugin is baked into the mixin layer
at image build and linked into the agent's OpenCode plugins directory at
sandbox creation. Remove this mixin if the built-in image paste starts working.

## Build / use

Add the mixin to the `kits:` list in your project's `sbxenv.yaml` (pin
`&ref=<tag>` to a release, as the examples do):

```yaml
kits:
  - git+https://github.com/nikcio/docker-sandboxing.git#dir=mixins-v3/opencode-image-paste   # clipboard image paste for the OpenCode TUI
```

For local development, point `--kit` at the directory instead —
`sbx run <agent> . --kit ./mixins-v3/opencode-image-paste` — or build the
image yourself:

```bash
docker buildx build -f mixins-v3/opencode-image-paste/opencode-image-paste.yaml -t my/opencode-image-paste-mixin:dev mixins-v3/opencode-image-paste/
```

Compose it alongside the `opencode` mixin (or any other OpenCode 2
installation).

## Clipboard images in the TUI

On the host, enable Docker Sandboxes' PNG bridge with
`sbx settings set clipboard.imagePaste true`. Copy a screenshot and press
**Ctrl+Alt+V** in the OpenCode prompt. The local plugin reads only PNGs (up to
8 MiB), and only when you use that shortcut. It does not change Ctrl+V, submit
your prompt, or enable any host settings. If the terminal captures the key,
bind `sbx.image_paste` to an available shortcut in OpenCode's `cli.json`.

This uses the `xclip` helper provided by Docker Sandboxes, not a mounted host
display socket. Use a model that supports image input.

### VS Code

In VS Code, **Ctrl+Alt+V** is bound to editor dictation and the integrated
terminal does not forward the shortcut as the key sequence the plugin expects.
To fix this, edit your VS Code keybindings:

1. Open the Command Palette with **Ctrl+Shift+P** (**Cmd+Shift+P** on macOS) and
   run **Preferences: Open Keyboard Shortcuts (JSON)**. This opens
   `keybindings.json` (for example
   `~/.config/Code/User/keybindings.json` on Linux).
2. Add the entries below to the existing JSON array in `keybindings.json` and
   save the file. If the file only contains `[]`, replace it with the full
   array shown here.

```json
[
  {
    "key": "ctrl+alt+v",
    "command": "-workbench.action.editorDictation.start"
  },
  {
    "key": "ctrl+alt+v",
    "command": "workbench.action.terminal.sendSequence",
    "args": { "text": "\u001b\u0016" },
    "when": "terminalFocus"
  }
]
```

## How it works

- **Baked plugin.** `sbx-image-paste/tui.js` is copied into the mixin layer
  under `/opt/opencode-image-paste/sbx-image-paste` at build time.
- **Install link.** A lifecycle install hook creates
  `${XDG_CONFIG_HOME:-$HOME/.config}/opencode/plugins` and symlinks
  `sbx-image-paste` to the baked plugin directory when that path does not
  already exist. An existing plugin copy or symlink is left untouched.

## Runtime egress

None. The plugin only invokes the `xclip` helper provided by Docker
Sandboxes and inserts an attachment into the running TUI.
