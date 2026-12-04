# Changelog

All notable changes to Redpowers are documented here. Redpowers is a fork of [obra/superpowers](https://github.com/obra/superpowers). Upstream changes are not re-documented; this file only covers fork-specific additions.

## [0.2.0] — 2026-12-04

### Changed
- Synced with upstream Superpowers **v7.0.2** (merged `obra/superpowers@22f0b46`, 250 upstream commits since the v0.1.0 fork point `b557648`). Upstream changes are listed in `RELEASE-NOTES.md`. Highlights: brainstorming rebuild, task-scoped subagent-driven-development with fix loop and helper scripts, inline executing-plans, worktree rework, `writing-skills` reorganised into `references/`, new `diagnosing-superpowers` skill, and bootstrap support for more harnesses.
- Upstream removed `agents/code-reviewer.md` and the deprecated `commands/` (`brainstorm`, `write-plan`, `execute-plan`); the fork follows. The `.cursor-plugin` manifest no longer declares `agents`/`commands`.
- Upstream replaced `CLAUDE.md` with `AGENTS.md`; README now points to `AGENTS.md` for the upstream contribution policy.
- New upstream harness manifests (`.codex-plugin`, `.antigravity-plugin`, `.devin-plugin`, `.kimi-plugin`, `.muse-plugin`, `.agents/plugins/marketplace.json`) renamed to `redpowers` with fork author/homepage/repository, matching the v0.1.0 convention. `.hermes-plugin/plugin.yaml` keeps the name `superpowers` because the Hermes bootstrap addresses skills as `superpowers:<skill>`.
- `package.json` adopts upstream's Pi package fields while keeping the `redpowers` name.
- All manifests listed in `.version-bump.json` set to `0.2.0`.
- README: install notes for OpenCode V2 and other harnesses, current Codex situation, versioning/sync instructions, and the inherited visual-companion telemetry opt-out.

### Fixed
- `.muse-plugin/plugin.json` lists skills explicitly; the four `security-review-*` skills are now registered there.

## [0.1.0] — 2026-04-20

### Added
- Skill `security-review-threat-model` — once-per-repo attack surface mapper; produces `.security/threat-model.yaml`
- Skill `security-review-file` — three-pass (Planning / Detection / Validation) per-file vulnerability detection with canonical finding schema
- Skill `security-review-triage` — reachability-ranked P0-P3 report with chain-elevation
- Skill `security-review-repo` — whole-repo orchestrator with threat-model gate and cost handshake
- Pattern library bootstrap at `skills/security-review-patterns/` with `missing-authz` and `sql-injection` references
- Pressure-test specs for all four skills under `tests/pressure-tests/`
- Synthetic fixtures for `security-review-file` under `tests/pressure-tests/fixtures/review-file/` (Node IDOR, Python SQL-i, Go path-traversal)

### Changed
- Plugin renamed from `superpowers` to `redpowers` across `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.cursor-plugin/plugin.json`, `gemini-extension.json`, and `package.json`
- Plugin version reset to `0.1.0` (fork-specific; no longer tracks upstream Superpowers versioning)
- `author`, `homepage`, and `repository` fields updated to reference the fork (`github.com/RCXDd/redpowers`); attribution to Jesse Vincent / Superpowers preserved in author strings

### Notes
- Canonical finding schema lives at `skills/security-review-file/schemas/finding.schema.yaml`; triage consumes it
- The four security-review skills are designed for an LLM-only workflow (no external SAST required)
- `skills/security-review-patterns/` is reference documentation, not a skill. It has no `SKILL.md` and is not auto-registered; detection subagents load pattern files on-demand by path.
- Inspired by the Vidoc reproduction of Anthropic's Mythos findings (April 2026)
- v0.1.0 scope is Web/SaaS (Node, Python, Go). Mobile, Native, IaC, and CI/CD integrations are deferred — see README "Scope" section.
