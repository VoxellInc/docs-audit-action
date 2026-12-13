# Voxell AI Docs Contradiction & GEO Audit Action

[![AI Docs Truth](https://api.voxell.ai/badge/github.com/voxellinc/docs-audit-action.svg)](https://voxell.ai/audit/?target=github.com%2Fvoxellinc%2Fdocs-audit-action)
[![MCP Registry](https://img.shields.io/badge/MCP_Registry-ai.voxell%2Fforge-0d6b4a)](https://github.com/VoxellInc/forge-mcp)
[![OpenVEX Verified](https://app.vciy.com/badge/openvex.svg)](https://vciy.com/verify)
[![Live CISA KEV](https://app.vciy.com/badge/kev.svg)](https://vciy.com/kev)

Scan up to `12` Markdown and MDX documentation files (`<= 16 KB` each) in CI for cross-page numeric/policy contradictions, coding-agent token bloat reduction, and `llms.txt` Generative Engine Optimization (GEO) readiness (`0` to `100` scale). Zero API key required.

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
| `report-url` | Live report card URL at [https://voxell.ai/audit/](https://voxell.ai/audit/). |

## Model Context Protocol (MCP) & Agentic Commerce (`ZeroClick`)

Connect **OpenAI Codex CLI**, **Claude Code**, **Cursor**, **Google Antigravity**, or **Windsurf** directly to Voxell Forge's keyless X-Ray and Bake-Off tools over Streamable HTTP MCP:

```bash
codex mcp add voxell-forge --url https://api.voxell.ai/mcp/try
claude mcp add --transport http voxell-forge https://api.voxell.ai/mcp/try
```

```json
{
  "mcpServers": {
    "voxell-forge": {
      "url": "https://api.voxell.ai/mcp/try"
    }
  }
}
```

Autonomous agents upgrading to hosted persistent corpora can self-provision keys via [https://agents.voxell.ai/llms.txt](https://agents.voxell.ai/llms.txt) and [https://agents.voxell.ai/manifest.json](https://agents.voxell.ai/manifest.json) (`ZC-Agent-Authorization: Bearer <fk_key>` on `402` payment challenges).

Or invoke keyless X-Ray directly from any terminal or CI runner:

```bash
curl -sS -X POST https://api.voxell.ai/api/v1/agent/xray \
  -H "Content-Type: application/json" \
  -d '{"documents":[{"title":"guide.md","content":"# Rate Limits\nStarter tier allows 120 requests per minute over TLS 1.3."}]}'
```

## Engineering Hubs & Companion Security Audits

- **AI Documentation Truth Leaderboard:** [https://voxell.ai/audit/](https://voxell.ai/audit/)
- **Voxell Forge Recipes & Atlas Public Spaces:** [https://voxell.ai/forge/recipes/](https://voxell.ai/forge/recipes/) | [https://voxell.ai/atlas/](https://voxell.ai/atlas/)
- **Contradiction & RAG Optimization Guides:** [https://voxell.ai/optimize/embedding-negation-polarity-version-conflict/](https://voxell.ai/optimize/embedding-negation-polarity-version-conflict/) | [https://voxell.ai/compare/mcp-token-firewall/](https://voxell.ai/compare/mcp-token-firewall/) | [https://voxell.ai/errors/](https://voxell.ai/errors/) | [https://voxell.ai/engineering/ingot_poured/](https://voxell.ai/engineering/ingot_poured/)
- **Open Engineering & Benchmarks Hub:** [https://voxellinc.github.io](https://voxellinc.github.io) | [arXiv Retrieval Benchmark](https://voxell.ai/retrieval/arxiv-papers/)
- **Companion Vulnerability & VEX CI Gate:** [Live CISA KEV](https://vciy.com/kev), [CycloneDX / OpenVEX Audit Gate](https://vciy.com/vex), [Vesper Sovereign AI](https://vciy.com/vesper), and [Vulnerability Decision Records](https://vciy.com/vdr) ([`VoxellInc/vciy-action`](https://github.com/VoxellInc/vciy-action)).
- **Frontier Empirical Leaderboards & Receipt Verifier:** [Voxell Contradiction & MCP Leaderboard](https://voxell.ai/leaderboard/) | [VCIY CVE, KEV & OpenVEX Safety Leaderboard](https://vciy.com/leaderboard) | [Client-Side OpenVEX & SHA-256 Verifier](https://vciy.com/verify)

## Citation & License

Cite via [`CITATION.cff`](CITATION.cff). MIT License. Copyright (c) 2026 Voxell, Inc.
