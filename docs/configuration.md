# Configuration Reference

Configure `VoxellInc/docs-audit-action@v1` in any pull request or push workflow without repository secrets.

## Enforcing Zero Contradictions on Pull Requests

Set `fail-on-contradictions: "true"` to fail the workflow step with exit code `1` only when `contradiction-count > 0`:

```yaml
name: Docs Truth Gate
on:
  pull_request:
    paths:
      - "**.md"
      - "**.mdx"
      - "llms.txt"

jobs:
  verify-docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - id: docs_audit
        uses: VoxellInc/docs-audit-action@v1
        with:
          docs-path: "docs"
          max-files: "12"
          target-domain: "docs.example.com"
          fail-on-contradictions: "true"
      - name: Print Audit Outputs
        run: |
          echo "Grade: ${{ steps.docs_audit.outputs.grade }}"
          echo "Score: ${{ steps.docs_audit.outputs.overall-score }}"
          echo "Report: ${{ steps.docs_audit.outputs.report-url }}"
```

## Limits and Rate Controls

- **Per-file byte cap**: `16,384` bytes (`16 KB`) UTF-8 text per Markdown file.
- **Default file count**: `12` Markdown files per workflow execution (`max-files: "12"`).
- **Network ceiling**: `25s` per HTTP request to `https://api.voxell.ai`.
- **Exit behavior**: Returns `0` by default; returns `1` when `docs-path` is missing or when `fail-on-contradictions` is `"true"` and `contradiction-count > 0`.
