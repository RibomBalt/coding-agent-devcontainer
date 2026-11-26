# Lark Channel Feature Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Add an optional `lark-channel` feature that installs the selected RibomBalt bridge fork and persists its state per normalized workspace name.

**Architecture:** Pin the fork as a root Git submodule, stage its source into the feature package during release, and copy it into the image from the feature's root installer. A node-owned postCreate script performs the full dependency install/build and global package install; `render.py` supplies the project-specific named volume.

**Tech Stack:** Dev Container Features, Bash, Python, Git submodules, pnpm 10, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-11-27-lark-channel-feature-design.md`

## Global Constraints

- Use fork commit `7c2afe4ebdc6458d2c8aecf5c03dda49063968ff` as the submodule gitlink.
- Feature install runs as root; postCreate runs as node and uses `$PNPM_HOME/bin`; do not use sudo or su in postCreate.
- Do not add the feature to the base image; discover and publish it through `src/lark-channel/devcontainer-feature.json`.
- Mount `/home/node/.lark-channel` from `lark-channel-{normalized workspace basename}`; do not append a hash.
- Stage `vendor/lark-coding-agent-bridge` into the feature package before the release action packages `src/`.
- Put the feature integration test in `test/lark-channel/test.sh` and CLI behavior tests in `test/cli/`.

## Review Focus

- GitHub Actions must materialize the pinned submodule before staging; public SSH-form URLs should be checked for checkout action conversion to HTTPS.
- The staged vendor copy must be included in the feature artifact and not accidentally tracked as a second copy; the package inspection step owns this check.
- The postCreate script must run from a node-writable source directory and have the pinned lockfile available for full install/build; the feature test owns this check.
- The `--allow-build=protobufjs` global install must not suppress the required `esbuild` build during the full source build; the feature test owns this check.
- Workspace names that are empty after normalization and names near the Docker volume-name length limit must produce valid stable names without a hash; CLI unit tests own these cases.

---

### Task 1: Pin and stage the bridge source for feature publishing

**Files:**
- Create: `.gitmodules`
- Create: `scripts/stage-lark-channel-feature.sh`
- Modify: `.github/workflows/release.yaml`
- Modify: `.gitignore`
- Modify: `scripts/03-feature-test.sh`

**Interfaces:**
- Consumes: the GitHub SSH URL `git@github.com:RibomBalt/lark-coding-agent-bridge.git`.
- Produces: submodule `vendor/lark-coding-agent-bridge` pinned at the spec commit; release staging at `src/lark-channel/vendor/lark-coding-agent-bridge/` before `devcontainers/action@v1` runs.

- [x] Add the submodule at `vendor/lark-coding-agent-bridge` and ensure its gitlink records commit `7c2afe4ebdc6458d2c8aecf5c03dda49063968ff`.
- [x] Configure the release workflow checkout to fetch submodules recursively.
- [x] Add `scripts/stage-lark-channel-feature.sh` to copy the submodule contents into `src/lark-channel/vendor/lark-coding-agent-bridge/` without `.git`; ignore the generated staging directory.
- [x] Call the staging script in the release workflow before feature publishing and from `scripts/03-feature-test.sh` when testing `lark-channel`.
- [x] Confirm the staging step preserves `package.json`, `pnpm-lock.yaml`, source, build config, and runtime files while not copying `.git` metadata.

### Task 2: Add the optional feature and user-level installer

**Files:**
- Create: `src/lark-channel/devcontainer-feature.json`
- Create: `src/lark-channel/install.sh`
- Create: `src/lark-channel/install-lark-channel-bridge.sh`
- Create: `test/lark-channel/test.sh`

**Interfaces:**
- Consumes: the staged source at `$FEATURE_DIR/vendor/lark-coding-agent-bridge`.
- Produces: source under `/usr/local/share/lark-channel-bridge/source`, a node-executable postCreate installer, and feature metadata with `postCreateCommand` pointing to that installer.

- [x] Define feature id `lark-channel`, version `1.0.0`, no dynamic metadata mounts, and postCreate command `/usr/local/bin/install-lark-channel-bridge.sh`.
- [x] In root `install.sh`, copy staged source to `/usr/local/share/lark-channel-bridge/source`, install the postCreate script under `/usr/local/bin`, create `/home/node/.lark-channel`, and assign writable ownership to node.
- [x] Create `test/lark-channel/test.sh` to verify as node that `lark-channel-bridge` is on PATH, `lark-channel-bridge --help` succeeds, and `/home/node/.lark-channel` is writable.
- [x] Run `./scripts/03-feature-test.sh lark-channel`; before the feature exists, expect the command to fail because feature metadata is missing.
- [x] Add feature metadata with id `lark-channel`, version `1.0.0`, no dynamic metadata mounts, and postCreate command `/usr/local/bin/install-lark-channel-bridge.sh`.
- [x] In root `install.sh`, copy staged source to `/usr/local/share/lark-channel-bridge/source`, install the postCreate script under `/usr/local/bin`, create `/home/node/.lark-channel`, and assign writable ownership to node.
- [x] In the postCreate script, prepend `$PNPM_HOME/bin` to PATH, run `pnpm install --frozen-lockfile`, run the repository's full `pnpm build`, pack the built package, and globally install the tarball with `pnpm add -g --allow-build=protobufjs`.
- [x] Make the user-level install idempotent and ensure temporary package archives are removed on success or failure.
- [x] Run `./scripts/03-feature-test.sh lark-channel`; expect the full source install/build and feature test to complete successfully.

### Task 3: Add a project-specific persistent state volume

**Files:**
- Modify: `coding_agent_devcontainer/render.py`
- Modify: `coding_agent_devcontainer/up.py` only if extracting a shared project-name normalizer is needed
- Create: `test/cli/test_lark_channel.py`

**Interfaces:**
- Consumes: `selected: list[str]` and the resolved `workspace_path` already accepted by `render_devcontainer`.
- Produces: a mount entry only when `lark-channel` is selected, with source `lark-channel-{normalized basename}` and target `/home/node/.lark-channel`.

- [x] Add `test_render_adds_normalized_lark_channel_volume`, `test_render_omits_lark_channel_volume_when_unselected`, `test_lark_channel_volume_name_falls_back_for_empty_slug`, `test_lark_channel_volume_name_respects_docker_limit`, and `test_lark_channel_volume_name_reuses_same_basename` in `test/cli/test_lark_channel.py`.
- [x] Run `uv run pytest test/cli/test_lark_channel.py`; expect the new assertions to fail because the renderer has no Lark volume logic yet.
- [x] Add one workspace-name normalizer using lowercase, replacement of consecutive characters outside `[a-z0-9-]` with `-`, edge-hyphen trimming, fallback `workspace`, and truncation so the volume source stays within Docker's 255-character limit.
- [x] Append `source=lark-channel-{normalized},target=/home/node/.lark-channel,type=volume` to generated mounts only when the feature is selected.
- [x] Preserve the same source name across container rebuilds and do not append a hash.
- [x] Review generated config flow to ensure init/update both use the same resolved host workspace basename and unrelated projects receive no new mount.
- [x] Run `uv run pytest test/cli/test_lark_channel.py`; expect all five cases to pass.

### Task 4: Review the complete feature and release path

**Files:**
- Review: all files created or modified in Tasks 1–3

- [x] Run `uv run ruff check coding_agent_devcontainer/render.py` and shell syntax checks on both new scripts.
- [x] Parse the new feature metadata as JSON and inspect `git diff --check`.
- [x] Confirm the submodule gitlink and staged-copy workflow agree on the exact feature path and commit.
- [x] Confirm no package source is copied into or installed in the base image.
- [x] Run `devcontainer features package ./src/lark-channel --output-folder /tmp/lark-channel-feature-package` after staging; inspect the generated archive and confirm it contains the pinned package manifest, lockfile, source, and build files.
- [x] In a disposable workspace, generate the feature config, run `up`, inspect Docker mounts for the expected named volume, write a marker under `/home/node/.lark-channel`, force-recreate once, and confirm the marker remains.
