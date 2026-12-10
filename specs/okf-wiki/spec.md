# Spec: OKF v0.2 LLM Wiki & OctoGuard Knowledge Sync (`zeroasterisk/3dprint/wiki/`)

## Goal
Author a conformant Open Knowledge Format (OKF) v0.2 knowledge bundle inside `zeroasterisk/3dprint/wiki/` covering the Sidewinder X2 hardware profile, operator/troubleshooting/difficult-print guides, filament spool inventory, and per-G-code staged print cards (linking directly to `https://zeroasterisk.github.io/3dprint/`), and wire `OctoGuard` on the Raspberry Pi 4 to consume it live.

## Acceptance Criteria
1. Bundle root `wiki/index.md` declares `okf_version: "0.2"` as its sole frontmatter key, and non-root `index.md` files carry no frontmatter. Verify: run OKF v0.2 conformance check across all files under `wiki/`.
2. Every non-reserved `.md` concept under `wiki/` has parseable YAML frontmatter with a non-empty `type`, actor-convention `generated`, zero stored credibility/tier/score fields, and bundle-relative `/...` links. Verify: run Python OKF validator script checking every concept file.
3. Spool inventory concepts (`wiki/spools/*.md`) track loaded/available/needs-inventory status and printed temp ranges; difficult-print policy (`wiki/guides/difficult-prints.md` + `wiki/prints/fried-egg-fabric-mesh.md`) documents asking the human before starting tricky mesh/support prints and offering easier alternatives. Verify: read generated markdown concepts and confirm frontmatter + body content.
4. `OctoGuard` (`octoguard-go`) loads synced `/home/alan/octoguard/wiki/` via `read_wiki`, enriches `list_staged_gcodes` with matching wiki `difficulty` / `viewer_url` / `instructions`, and skips `_old_review/`. Verify: `go test ./...` passes and live Pi `/v1/chat` reads the Fried Egg difficulty warning and spool inventory.
