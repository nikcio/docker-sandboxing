import { execFile } from "node:child_process"
import { rmSync } from "node:fs"
import { mkdtemp, rm, writeFile } from "node:fs/promises"
import { join } from "node:path"
import { promisify } from "node:util"

const pngSignature = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])
const run = promisify(execFile)

export default {
  id: "sbx-image-paste",
  setup({ renderer, keymap, ui }) {
    if (process.platform !== "linux" || typeof renderer.keyInput?.processPaste !== "function") return

    const stagedImages = new Set()
    const cleanStagedImages = () => {
      for (const dir of stagedImages) {
        try {
          rmSync(dir, { recursive: true, force: true })
        } catch {}
      }
    }
    let busy = false
    let disposed = false
    const prompt = () => {
      const focused = renderer.currentFocusedRenderable
      // The full-size OpenCode composer installs this hook; dialogs and embedded terminals do not.
      return typeof focused?.getClipboardText === "function" ? focused : undefined
    }
    const warn = (message) => ui.toast.show({ message, variant: "warning" })

    keymap.layer(() => ({
      mode: "base",
      commands: [{
        id: "sbx.image_paste",
        title: "Paste sandbox clipboard image",
        bind: "ctrl+alt+v",
        run: (_input, event) => {
          const target = prompt()
          if (!target || disposed) return false
          event?.preventDefault()
          event?.stopPropagation()
          if (busy) return
          return paste(target)
        },
      }],
    }))

    async function paste(target) {
      busy = true
      let directory
      try {
        // Use Docker's guest helper without requiring DISPLAY, a shell, or access to clipboard text.
        const { stdout } = await run("xclip", ["-selection", "clipboard", "-t", "image/png", "-o"], {
          encoding: "buffer",
          timeout: 2000,
          killSignal: "SIGKILL",
          maxBuffer: 8 * 1024 * 1024,
        })
        if (!stdout.subarray(0, pngSignature.length).equals(pngSignature)) {
          warn("No PNG image on the sandbox clipboard.")
          return
        }
        if (disposed || prompt() !== target) return
        directory = await mkdtemp("/tmp/sbx-opencode-")
        const file = join(directory, "clipboard.png")
        await writeFile(file, stdout, { flag: "wx", mode: 0o600 })
        if (disposed || prompt() !== target) return

        // OpenCode's bracketed-paste path reads the PNG and inserts an ordinary attachment chip.
        renderer.keyInput.processPaste(Buffer.from(file))
        const staged = directory
        directory = undefined
        // The TUI resolves pasted paths asynchronously; do not remove the file while it is reading.
        if (stagedImages.size === 0) process.once("exit", cleanStagedImages)
        stagedImages.add(staged)
        setTimeout(() => {
          void rm(staged, { recursive: true, force: true }).then(() => {
            stagedImages.delete(staged)
            if (stagedImages.size === 0) process.removeListener("exit", cleanStagedImages)
          }).catch(() => {})
        }, 30_000).unref()
      } catch (error) {
        if (disposed || prompt() !== target) return
        warn(error?.code === "ENOENT"
          ? "Docker Sandboxes' xclip helper was not found."
          : error?.code === "ERR_CHILD_PROCESS_STDIO_MAXBUFFER"
            ? "Clipboard image exceeds 8 MiB."
            : "Could not read the PNG from Docker Sandboxes' clipboard.")
      } finally {
        if (directory) await rm(directory, { recursive: true, force: true }).catch(() => {})
        busy = false
      }
    }

    return () => {
      disposed = true
    }
  },
}
