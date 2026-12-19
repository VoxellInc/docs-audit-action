# Voxell AI Docs Contradiction & GEO Audit Action

[![AI Docs Truth](https://api.voxell.ai/badge/github.com/voxellinc/docs-audit-action.svg)](https://voxell.ai/audit/github.com/voxellinc/docs-audit-action/)
[![MCP Registry](https://img.shields.io/badge/MCP_Registry-ai.voxell%2Fforge-0d6b4a)](https://voxell.ai/mcp/#mcp-live-demo)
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
    permissions:
      contents: read
      pull-requests: write
    steps:
      - uses: actions/checkout@v4
      - uses: VoxellInc/docs-audit-action@v1
        with:
          docs-path: "."
          fail-on-contradictions: "true"
          post-pr-comment: "true"
```

Every run writes a structured RAG + Aggarwal GEO report card table, an embeddable live README badge, and a 2-line Space MCP footer directly to `$GITHUB_STEP_SUMMARY` (and optionally to a sticky PR comment when `post-pr-comment: "true"`):

```markdown
[![AI Docs Truth](https://api.voxell.ai/badge/github.com/owner/repo.svg)](https://voxell.ai/audit/github.com/owner/repo/)
```

## Inputs

| Input | Default | Description |
| :--- | :--- | :--- |
| `docs-path` | `"."` | Relative path to scan for `.md` and `.mdx` documentation files. |
| `max-files` | `"12"` | Maximum number of Markdown files (`<= 16 KB` each) to scan per run. |
| `target-domain` | `""` | Optional domain or `owner/repo` (for example `docs.example.com`) to mint a live report card and SVG badge at `https://voxell.ai/audit/<target>/`. |
| `fail-on-contradictions` | `"false"` | Exit non-zero in CI when `contradiction-count > 0`. |
| `post-pr-comment` | `"false"` | Upsert a sticky PR comment with the live badge, report card, and Space MCP footer (`pull-requests: write`). |
| `github-token` | `${{ github.token }}` | Token used when `post-pr-comment` is `"true"`. |

## Outputs

| Output | Description |
| :--- | :--- |
| `grade` | Letter grade (`A+`, `A`, `B`, `C`, `D`, or `F`). |
| `overall-score` | Composite RAG + GEO readiness score (`0` to `100`). |
| `contradiction-count` | Count of cross-page factual, version, or numeric contradictions detected. |
| `badge-markdown` | Ready-to-paste Markdown snippet: `[![AI Docs Truth](https://api.voxell.ai/badge/<target>.svg)](https://voxell.ai/audit/<target>/)`. |
| `report-url` | Live report card URL at `https://voxell.ai/audit/<target>/`. |
| `summary-markdown` | Full Markdown audit report card (with badge and Space MCP footer) for custom PR/Slack workflows. |

## Space MCP Loop (Zero-Key HTTP MCP)

Connect **Claude Code**, **OpenAI Codex CLI**, **Cursor**, **Google Antigravity**, or **Windsurf** directly to verified documentation Spaces and keyless X-Ray contradiction checks over Streamable HTTP MCP:

```bash
claude mcp add --transport http voxell-forge https://api.voxell.ai/mcp
codex mcp add voxell-forge --url https://api.voxell.ai/mcp
```

```json
{
  "mcpServers": {
    "voxell-forge": {
      "url": "https://api.voxell.ai/mcp"
    }
  }
}
```

- **Interactive Live MCP Demo:** [https://voxell.ai/mcp/#mcp-live-demo](https://voxell.ai/mcp/#mcp-live-demo)
- **Retrieval Benchmarks & Receipts:** [https://voxell.ai/retrieval/](https://voxell.ai/retrieval/)
- **Public Docs Truth Auditor:** [https://voxell.ai/audit/](https://voxell.ai/audit/)
- **Plans for Private Full-Repo Corpora:** `$0` Free, `$10` PAYG Wallet (`2,000` cited answers), `$24/mo` Builder, `$129/mo` Team ([https://voxell.ai/pricing/](https://voxell.ai/pricing/) or autonomous agent provisioning at [https://agents.voxell.ai/llms.txt](https://agents.voxell.ai/llms.txt)).

Or invoke keyless X-Ray directly from any terminal or CI runner:

```bash
curl -sS -X POST https://api.voxell.ai/api/v1/agent/xray \
  -H "Content-Type: application/json" \
  -d '{"documents":[{"title":"guide.md","content":"# Rate Limits\nStarter tier allows 120 requests per minute over TLS 1.3."}]}'
```

## Engineering Hubs & Companion Security Audits

- **AI Documentation Truth Leaderboard:** [https://voxell.ai/audit/](https://voxell.ai/audit/)
- **Retrieval Benchmarks & Verifiable Receipts:** [https://voxell.ai/retrieval/](https://voxell.ai/retrieval/) | [Live MCP Demo](https://voxell.ai/mcp/#mcp-live-demo)
- **Voxell Forge Recipes & Atlas Public Spaces:** [https://voxell.ai/forge/recipes/](https://voxell.ai/forge/recipes/) | [https://voxell.ai/atlas/](https://voxell.ai/atlas/)
- **Companion Vulnerability & VEX MCP / CI Gate:** Connect `https://app.vciy.com/api/v1/mcp` or [`VoxellInc/vciy-action`](https://github.com/VoxellInc/vciy-action) for [Live CISA KEV](https://vciy.com/kev), [CycloneDX / OpenVEX Audit Gate](https://vciy.com/vex), and [Vulnerability Decision Records](https://vciy.com/vdr).

## Citation & License

Cite via [`CITATION.cff`](CITATION.cff). MIT License. Copyright (c) 2026 Voxell, Inc.
