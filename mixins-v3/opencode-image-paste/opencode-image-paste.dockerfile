# syntax=docker/dockerfile:1
FROM scratch

# The plugin tree lives under /opt (not the agent home): a mixin's layers are
# an overlay on an unknown base, so its content must not claim /home/agent
# paths the base or the agent user owns. The startup hook links it into the
# agent's OpenCode plugins directory.
COPY sbx-image-paste/tui.js /opt/opencode-image-paste/sbx-image-paste/tui.js
