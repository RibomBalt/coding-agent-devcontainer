# Workspace Hostname Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Set `agentdev-{project-name}` as the hostname for newly created development containers.

**Architecture:** Derive the hostname from the workspace directory basename in `workspace_up`. Append `--hostname=...` to `runArgs` in the existing temporary override config so project config and `connect` remain unchanged.

**Tech Stack:** Python, JSON Dev Container CLI override config.

**Spec:** `docs/superpowers/specs/2026-11-26-workspace-hostname-design.md`

## Global Constraints

- Hostname uses the workspace directory basename, lowercased, with runs of invalid characters replaced by `-`, edge hyphens removed, and a final maximum length of 64 characters.
- Hostname is added only as a Docker CLI option in the temporary override; do not edit the project's persistent `devcontainer.json`.
- Do not change `connect` discovery or connection behavior.

## Review Focus

- Non-DNS characters in directory names: ensure normalization leaves a valid, non-empty hostname.
- Very long directory names: ensure the final hostname does not exceed 64 characters.
- A custom workspace mount target: hostname must continue to use the host workspace basename.
- Existing `up` reuse path: hostname configuration must not trigger explicit recreation; only the existing force-recreate behavior recreates containers.
- Temporary override cleanup: retain the existing `finally` cleanup path.

---

### Task 1: Inject the workspace hostname in the temporary override

**Files:**
- Modify: `coding_agent_devcontainer/up.py`
- Modify: `test/cli/test_services.py`
- Modify: `test/cli/test_ports.py`

**Interfaces:**
- Consumes: `workspace_path: str` argument to `workspace_up`.
- Produces: a private hostname helper in `up.py` and a Docker `--hostname=...` option appended to temporary override `runArgs`.

- [x] Derive the hostname from `Path(workspace_path).name`: lowercase the basename, replace each run outside `[a-z0-9-]` with `-`, trim leading/trailing hyphens, use `project` if normalization is empty, then prefix `agentdev-` and truncate the project portion as needed so the total is at most 64 characters.
- [x] Append the derived `--hostname=...` option to the existing `override["runArgs"]` before writing the temporary JSON file; keep existing complete-config behavior and cleanup unchanged.
- [x] Update existing override assertions to account for the appended hostname argument without adding new test cases.
- [x] Review the resulting diff and confirm it does not alter persistent project config, existing `runArgs` values, port behavior, or `connect`.
