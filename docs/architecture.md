# Architecture & Scoring Pipeline

`VoxellInc/docs-audit-action` executes on standard `ubuntu-latest` GitHub Actions runners using Python `3.10+` standard library HTTP calls with `0` external package installations and a `25s` per-request network ceiling.

## Three-Stage Execution Flow

1. **Deterministic Markdown Collection (`<= 16 KB` per file)**:
   The runner walks `docs-path` (default `"."`), prioritizing `README.md` and `docs/*.md` while skipping `.git`, `node_modules`, and build artifacts. Up to `max-files` (default `12`) Markdown files are truncated cleanly on UTF-8 line boundaries at `16,384` bytes (`16 KB`).
2. **Keyless Cross-Page Contradiction & GEO Scan**:
   Collected files are submitted to `POST https://api.voxell.ai/api/v1/agent/xray`. Voxell measures Vector Quality Score (VQS) passage density (`0` to `100`), Aggarwal Generative Engine Optimization (GEO) citation density (`0` to `100`), Context Firewall token deflation percentage, and cross-document numeric or policy conflicts.
3. **Live Report Card & SVG Badge Priming**:
   For public repositories or explicit `target-domain` inputs, the runner queries `GET https://api.voxell.ai/api/v1/public-audit` to mint a cached 7-day report card at `https://voxell.ai/audit/<target>/` and a dynamic SVG shield at `https://api.voxell.ai/badge/<target>.svg`.

## Scoring Reference

| Grade | Composite Score | Contradiction Gate | Recommended CI Action |
| :--- | :--- | :--- | :--- |
| `A+` | `92` to `100` | `0` conflicts | Pass and publish live `README.md` badge |
| `A` | `85` to `91` | `0` conflicts | Pass |
| `B` | `74` to `84` | `0` to `1` conflict | Pass with step summary review |
| `C` | `60` to `73` | Any | Review stale version or parameter drift |
| `D` / `F` | `< 60` | Any | Block merge when `fail-on-contradictions: "true"` |
