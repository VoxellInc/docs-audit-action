# Voxell AI Docs Contradiction & GEO Audit Action

[![AI Docs Truth](https://api.voxell.ai/badge/github.com/voxellinc/docs-audit-action.svg)](https://voxell.ai/audit/?target=github.com%2Fvoxellinc%2Fdocs-audit-action)

Scan up to `12` Markdown and MDX documentation files (`<= 16 KB` each) in CI for cross-page numeric/policy contradictions, `72%` coding-agent token bloat reduction, and `llms.txt` Generative Engine Optimization (GEO) readiness (`0` to `100` scale). Zero API key required.

## 10-Line Quickstart

Create `.github/workflows/docs-audit.yml`:

```yaml
name: Docs Audit
on: [push, pull_request]
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: VoxellInc/docs-audit-action@v1
        with:
          docs-path: "."
          fail-on-contradictions: "true"
```

Every run writes a structured RAG + Aggarwal GEO report card table and a copy-paste SVG badge snippet directly to `$GITHUB_STEP_SUMMARY`.

## Inputs

| Input | Default | Description |
| :--- | :--- | :--- |
| `docs-path` | `"."` | Relative path to scan for `.md` and `.mdx` documentation files. |
| `max-files` | `"12"` | Maximum number of Markdown files (`<= 16 KB` each) to scan per run. |
| `target-domain` | `""` | Optional domain or `owner/repo` (for example `docs.example.com`) to mint a live report card and SVG badge. |
| `fail-on-contradictions` | `"false"` | Exit non-zero in CI when `contradiction-count > 0`. |

## Outputs

| Output | Description |
| :--- | :--- |
| `grade` | Letter grade (`A+`, `A`, `B`, `C`, `D`, or `F`). |
| `overall-score` | Composite RAG + GEO readiness score (`0` to `100`). |
| `contradiction-count` | Count of cross-page factual, version, or numeric contradictions detected. |
| `badge-markdown` | Ready-to-paste Markdown snippet for the live AI Docs Truth SVG badge. |
| `report-url` | Live report card URL at `https://voxell.ai/audit/`. |

## Model Context Protocol (MCP) Integration

Connect Claude Code, Cursor, Windsurf, or Cline directly to Voxell's keyless X-Ray and Bake-Off tools via MCP:

```json
{
  "mcpServers": {
    "voxell-forge": {
      "type": "http",
      "url": "https://api.voxell.ai/mcp"
    }
  }
}
```

Or invoke keyless X-Ray directly from any terminal or CI runner:

```bash
curl -sS -X POST https://api.voxell.ai/api/v1/agent/xray \
  -H "Content-Type: application/json" \
  -d '{"documents":[{"title":"guide.md","content":"# Rate Limits\nStarter tier allows 120 requests per minute over TLS 1.3."}]}'
```

## License

MIT License. Copyright (c) 2026 Voxell Inc.
