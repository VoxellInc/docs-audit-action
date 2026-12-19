#!/usr/bin/env python3
"""Voxell AI Docs Contradiction & GEO Audit runner for GitHub Actions.

Zero API key required. Uses Python 3 standard library only.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API_ORIGIN = os.environ.get("VOXELL_API_ORIGIN", "https://api.voxell.ai").rstrip("/")
WEB_ORIGIN = os.environ.get("VOXELL_WEB_ORIGIN", "https://voxell.ai").rstrip("/")
MAX_FILE_BYTES = 16 * 1024
XRAY_BATCH_LIMIT = 10
USER_AGENT = "VoxellDocsAuditAction/1.0 (+https://voxell.ai/audit/)"

SKIP_DIRS = {
    ".git",
    ".github",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "vendor",
    "dist",
    "build",
    "target",
    "__pycache__",
    ".next",
    ".nuxt",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
}


def scrub_dashes(text: str) -> str:
    return text.replace(chr(8212), " - ").replace(chr(8211), "-")


def parse_bool(raw: str) -> bool:
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def parse_max_files(raw: str) -> int:
    try:
        val = int(raw.strip())
    except ValueError:
        return 12
    return max(1, min(val, 50))


def priority_key(rel_posix: str) -> tuple[int, int, str]:
    low = rel_posix.lower()
    if low in {"readme.md", "readme.mdx"}:
        return (0, 0, low)
    parts = low.split("/")
    if parts[0] in {"docs", "documentation", "guides", "api", "reference"}:
        return (1, len(parts), low)
    return (2, len(parts), low)


def truncate_utf8(raw_bytes: bytes, limit: int) -> str:
    if len(raw_bytes) <= limit:
        return raw_bytes.decode("utf-8", errors="replace")
    clipped = raw_bytes[:limit].decode("utf-8", errors="ignore")
    last_nl = clipped.rfind("\n")
    if last_nl >= limit // 2:
        return clipped[:last_nl]
    return clipped


def collect_markdown_docs(docs_root: Path, max_files: int) -> tuple[list[dict[str, str]], bool]:
    has_llms_txt = False
    for candidate_root in (docs_root, Path(".")):
        for fname in ("llms.txt", "llms-full.txt"):
            p = candidate_root / fname
            if p.is_file() and p.stat().st_size >= 32:
                has_llms_txt = True

    candidates: list[tuple[tuple[int, int, str], str, Path]] = []
    if docs_root.is_file():
        rel_posix = docs_root.as_posix()
        candidates.append(((0, 0, rel_posix.lower()), rel_posix, docs_root))
    elif docs_root.is_dir():
        for root, dirs, files in os.walk(docs_root):
            dirs[:] = sorted(
                d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")
            )
            root_path = Path(root)
            for fname in sorted(files):
                low = fname.lower()
                if not (low.endswith(".md") or low.endswith(".mdx")):
                    continue
                fpath = root_path / fname
                if not fpath.is_file():
                    continue
                try:
                    rel = fpath.relative_to(docs_root).as_posix()
                except ValueError:
                    rel = fpath.as_posix()
                if docs_root != Path(".") and not rel.startswith(docs_root.as_posix()):
                    display_rel = f"{docs_root.as_posix().rstrip('/')}/{rel}"
                else:
                    display_rel = rel
                candidates.append((priority_key(rel), display_rel, fpath))

    candidates.sort(key=lambda item: item[0])
    docs: list[dict[str, str]] = []
    for _, display_rel, fpath in candidates:
        if len(docs) >= max_files:
            break
        try:
            raw = fpath.read_bytes()
        except OSError:
            continue
        text = scrub_dashes(truncate_utf8(raw, MAX_FILE_BYTES).strip())
        if len(text) < 16:
            continue
        docs.append({"title": scrub_dashes(display_rel), "content": text})
    return docs, has_llms_txt


def http_json(
    method: str,
    url: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 20.0,
) -> tuple[int, dict[str, Any]]:
    body_bytes = None
    headers = {
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }
    if payload is not None:
        body_bytes = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=body_bytes, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return resp.status, json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        raw = ""
        try:
            raw = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        try:
            parsed = json.loads(raw) if raw.strip() else {"error": str(exc)}
        except json.JSONDecodeError:
            parsed = {"error": raw.strip() or str(exc)}
        return exc.code, parsed
    except Exception as exc:
        return 0, {"error": str(exc)}


def run_xray_batches(docs: list[dict[str, str]], corpus_name: str) -> dict[str, Any]:
    batches: list[list[dict[str, str]]] = []
    if len(docs) <= XRAY_BATCH_LIMIT:
        batches.append(docs)
    else:
        batches.append(docs[:XRAY_BATCH_LIMIT])
        anchor = docs[:2]
        idx = XRAY_BATCH_LIMIT
        while idx < len(docs):
            window = anchor + docs[idx : idx + (XRAY_BATCH_LIMIT - len(anchor))]
            batches.append(window)
            idx += XRAY_BATCH_LIMIT - len(anchor)

    merged_findings: list[dict[str, Any]] = []
    seen_findings: set[tuple[str, str, str]] = set()
    rag_weighted = 0.0
    geo_weighted = 0.0
    total_chunks = 0
    raw_tokens = 0
    proj_tokens = 0
    contradiction_count = 0
    claim_url = ""
    grade = ""
    succeeded = 0
    last_error = ""

    for batch_idx, batch in enumerate(batches):
        status, data = http_json(
            "POST",
            f"{API_ORIGIN}/api/v1/agent/xray",
            {"documents": batch, "corpus_name": corpus_name},
            timeout=25.0,
        )
        if status != 200:
            last_error = scrub_dashes(str(data.get("error", f"HTTP {status}")))
            if batch_idx == 0:
                return {"ok": False, "status": status, "error": last_error}
            break

        succeeded += 1
        chunks = max(1, int(data.get("chunks_scored", len(batch)) or 1))
        rag_score = int(data.get("rag_readiness_score", 0) or 0)
        geo_score = int(data.get("geo_score", 0) or 0)
        rag_weighted += rag_score * chunks
        geo_weighted += geo_score * chunks
        total_chunks += chunks

        if not grade:
            grade = str(data.get("grade", "")).strip()
        if not claim_url:
            claim_url = str(data.get("claim_url", "")).strip()

        fw = data.get("token_firewall_estimate") or {}
        if batch_idx == 0:
            raw_tokens += int(fw.get("raw_corpus_tokens", 0) or 0)
            proj_tokens += int(fw.get("projected_turn_tokens", 0) or 0)
        else:
            raw_tokens += int(fw.get("raw_corpus_tokens", 0) or 0) // 2
            proj_tokens += int(fw.get("projected_turn_tokens", 0) or 0) // 2

        geo_metrics = data.get("geo_metrics") or {}
        penalty = float(geo_metrics.get("contradiction_penalty", 0.0) or 0.0)
        batch_conflicts_by_penalty = int(round(penalty / 12.5)) if penalty > 0 else 0

        batch_conflict_findings = 0
        for f in data.get("free_findings") or []:
            kind = str(f.get("kind", "")).strip()
            doc_title = scrub_dashes(str(f.get("doc_title", "")).strip())
            issue = scrub_dashes(str(f.get("issue", "")).strip())
            fix = scrub_dashes(str(f.get("fix", "")).strip())
            sev = scrub_dashes(str(f.get("severity", "medium")).strip())
            sig = (kind, doc_title, issue)
            if kind == "contradiction":
                batch_conflict_findings += 1
            if sig not in seen_findings:
                seen_findings.add(sig)
                merged_findings.append(
                    {
                        "kind": kind,
                        "severity": sev,
                        "doc_title": doc_title,
                        "chunk_index": int(f.get("chunk_index", 0) or 0),
                        "issue": issue,
                        "fix": fix,
                    }
                )
        contradiction_count += max(batch_conflict_findings, batch_conflicts_by_penalty)

    dedup_contradictions = sum(
        1 for f in merged_findings if f.get("kind") == "contradiction"
    )
    contradiction_count = max(contradiction_count, dedup_contradictions)

    avg_rag = int(round(rag_weighted / max(1, total_chunks)))
    avg_geo = int(round(geo_weighted / max(1, total_chunks)))
    deflation_pct = 0.0
    if raw_tokens > 0 and proj_tokens < raw_tokens:
        deflation_pct = round(((raw_tokens - proj_tokens) / raw_tokens) * 100.0, 1)

    return {
        "ok": True,
        "batches_run": succeeded,
        "documents_scanned": len(docs),
        "chunks_scored": total_chunks,
        "rag_score": avg_rag,
        "geo_score": avg_geo,
        "grade": grade,
        "contradiction_count": contradiction_count,
        "deflation_pct": deflation_pct,
        "raw_tokens": raw_tokens,
        "projected_tokens": proj_tokens,
        "findings": merged_findings,
        "claim_url": claim_url,
    }


def compute_overall_and_grade(
    rag_score: int,
    geo_score: int,
    deflation_pct: float,
    has_llms_txt: bool,
    contradiction_count: int,
) -> tuple[int, str]:
    token_efficiency = max(0, 100 - int(round(deflation_pct * 0.35)))
    llms_bonus = 6 if has_llms_txt else 0
    conflict_penalty = min(24, contradiction_count * 6)
    overall = (
        int(
            round(
                0.46 * rag_score
                + 0.38 * geo_score
                + 0.16 * token_efficiency
            )
        )
        + llms_bonus
        - conflict_penalty
    )
    overall = max(12, min(100, overall))

    if overall >= 92 and contradiction_count == 0:
        grade = "A+"
    elif overall >= 85 and contradiction_count == 0:
        grade = "A"
    elif overall >= 74 and contradiction_count <= 1:
        grade = "B"
    elif overall >= 60:
        grade = "C"
    elif overall >= 45:
        grade = "D"
    else:
        grade = "F"
    return overall, grade


def normalize_target_key(raw_target: str) -> str:
    t = raw_target.strip()
    t = re.sub(r"^https?://", "", t, flags=re.IGNORECASE)
    t = t.strip("/")
    if t.lower().startswith("www."):
        t = t[4:]
    parts = t.split("/")
    if len(parts) == 2 and "." not in parts[0]:
        return f"github.com/{parts[0].lower()}/{parts[1].lower()}"
    return t.lower()


def resolve_target(target_domain: str, gh_repo: str) -> str:
    if target_domain.strip():
        raw = target_domain.strip()
        if "/" in raw and "." not in raw.split("/")[0]:
            return f"github.com/{raw.strip('/')}"
        return raw
    if gh_repo.strip():
        return f"github.com/{gh_repo.strip('/')}"
    return ""


def write_github_output(key: str, value: str) -> None:
    out_path = os.environ.get("GITHUB_OUTPUT", "").strip()
    if not out_path:
        return
    clean_val = scrub_dashes(str(value))
    with open(out_path, "a", encoding="utf-8") as fh:
        if "\n" in clean_val:
            delim = "VOXELL_EOF"
            fh.write(f"{key}<<{delim}\n{clean_val}\n{delim}\n")
        else:
            fh.write(f"{key}={clean_val}\n")


def write_step_summary(markdown: str) -> None:
    sum_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    clean_md = scrub_dashes(markdown)
    if sum_path:
        with open(sum_path, "a", encoding="utf-8") as fh:
            fh.write(clean_md + "\n")


def build_summary_markdown(
    target_label: str,
    grade: str,
    overall_score: int,
    rag_score: int,
    geo_score: int,
    contradiction_count: int,
    token_bloat_pct: float,
    has_llms_txt: bool,
    docs_count: int,
    badge_markdown: str,
    report_url: str,
    findings: list[dict[str, Any]],
) -> str:
    llms_status = "Present" if has_llms_txt else "Missing"
    lines = [
        "## Voxell AI Docs Contradiction & GEO Audit",
        "",
        f"{badge_markdown}",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| **Target** | `{target_label}` |",
        f"| **Grade** | **{grade}** (`{overall_score}/100`) |",
        f"| **RAG Readiness Score** | `{rag_score}/100` |",
        f"| **Aggarwal GEO Score** | `{geo_score}/100` |",
        f"| **Cross-Page Contradictions** | `{contradiction_count}` |",
        f"| **Agent Token Bloat Deflation** | `{token_bloat_pct:.1f}%` |",
        f"| **llms.txt Discovery** | `{llms_status}` |",
        f"| **Markdown Files Audited** | `{docs_count}` |",
        f"| **Live Report Card** | [{report_url}]({report_url}) |",
        "",
    ]

    if findings:
        lines.extend(
            [
                "### Top Findings",
                "",
                "| Type | Severity | Document | Issue | Recommended Fix |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
        )
        for item in findings[:6]:
            kind = str(item.get("kind", "geo")).upper()
            sev = str(item.get("severity", "medium"))
            doc_t = str(item.get("doc_title", "-")).replace("|", "/")
            issue = str(item.get("issue", "")).replace("|", "/")
            fix = str(item.get("fix", "")).replace("|", "/")
            lines.append(f"| `{kind}` | `{sev}` | `{doc_t}` | {issue} | {fix} |")
        lines.append("")

    lines.extend(
        [
            "### Add Live Truth Badge to `README.md`",
            "",
            "```markdown",
            badge_markdown,
            "```",
            "",
            "---",
            f"**Connect Verified Docs via Zero-Key HTTP MCP:** Wire Claude Code, Codex, or Cursor to `{API_ORIGIN}/mcp` - try the [Live MCP Demo]({WEB_ORIGIN}/mcp/#mcp-live-demo).",
            f"**Benchmarks & Receipts:** Inspect retrieval benchmarks, contradiction proofs, and public Spaces at [{WEB_ORIGIN}/retrieval/]({WEB_ORIGIN}/retrieval/) and [{report_url}]({report_url}).",
        ]
    )
    return scrub_dashes("\n".join(lines))


def upsert_pr_comment(markdown: str) -> None:
    token = os.environ.get("INPUT_GITHUB_TOKEN", "").strip() or os.environ.get("GITHUB_TOKEN", "").strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    event_path = os.environ.get("GITHUB_EVENT_PATH", "").strip()
    api_url = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    if not (token and repo and event_path and os.path.isfile(event_path)):
        return
    try:
        with open(event_path, "r", encoding="utf-8") as fh:
            ev = json.load(fh)
    except Exception:
        return
    pr_num = (ev.get("pull_request") or {}).get("number")
    if not pr_num:
        return

    marker = "<!-- voxell-docs-audit-comment -->"
    body_text = f"{marker}\n{scrub_dashes(markdown)}"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }

    comments_url = f"{api_url}/repos/{repo}/issues/{pr_num}/comments?per_page=100"
    existing_id = None
    try:
        req = urllib.request.Request(comments_url, headers=headers, method="GET")
        with urllib.request.urlopen(req, timeout=15.0) as resp:
            items = json.loads(resp.read().decode("utf-8", errors="replace"))
            if isinstance(items, list):
                for item in items:
                    if marker in str(item.get("body", "")):
                        existing_id = item.get("id")
                        break
    except Exception as exc:
        print(f"::warning::Unable to list PR comments: {scrub_dashes(str(exc))}")
        return

    target_url = (
        f"{api_url}/repos/{repo}/issues/comments/{existing_id}"
        if existing_id
        else f"{api_url}/repos/{repo}/issues/{pr_num}/comments"
    )
    method = "PATCH" if existing_id else "POST"
    payload = json.dumps({"body": body_text}).encode("utf-8")
    req_headers = dict(headers)
    req_headers["Content-Type"] = "application/json"
    try:
        req = urllib.request.Request(target_url, data=payload, headers=req_headers, method=method)
        with urllib.request.urlopen(req, timeout=15.0):
            pass
    except Exception as exc:
        print(f"::warning::Unable to publish PR comment: {scrub_dashes(str(exc))}")


def main() -> int:
    docs_path_raw = os.environ.get("INPUT_DOCS_PATH", ".").strip() or "."
    max_files = parse_max_files(os.environ.get("INPUT_MAX_FILES", "12"))
    target_domain = os.environ.get("INPUT_TARGET_DOMAIN", "").strip()
    fail_on_contradictions = parse_bool(
        os.environ.get("INPUT_FAIL_ON_CONTRADICTIONS", "false")
    )
    gh_repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    gh_visibility = os.environ.get("GITHUB_REPOSITORY_VISIBILITY", "").strip().lower()
    skip_public_prime = parse_bool(os.environ.get("VOXELL_SKIP_PUBLIC_PRIME", "false"))

    docs_root = Path(docs_path_raw)
    if not docs_root.exists():
        print(f"::error::docs-path does not exist: {docs_path_raw}", file=sys.stderr)
        return 1

    docs, has_local_llms = collect_markdown_docs(docs_root, max_files)
    if not docs:
        print(
            f"::warning::No readable .md/.mdx files found under {docs_path_raw}; skipping X-Ray scan."
        )

    corpus_name = target_domain or gh_repo or docs_root.resolve().name or "docs-audit"
    xray_res: dict[str, Any] = {"ok": False}
    if docs:
        xray_res = run_xray_batches(docs, corpus_name)
        if not xray_res.get("ok"):
            print(
                f"::warning::Keyless X-Ray endpoint returned {xray_res.get('status')}: {xray_res.get('error')}"
            )

    resolved_target = resolve_target(target_domain, gh_repo)
    target_key = normalize_target_key(resolved_target) if resolved_target else "github.com/voxellinc/docs-audit-action"

    public_data: dict[str, Any] = {}
    should_prime_public = bool(resolved_target) and not skip_public_prime
    if not target_domain and gh_visibility in {"private", "internal"}:
        should_prime_public = False

    if should_prime_public:
        encoded_q = urllib.parse.quote(resolved_target, safe="")
        pub_status, pub_resp = http_json(
            "GET",
            f"{API_ORIGIN}/api/v1/public-audit?target={encoded_q}",
            timeout=25.0,
        )
        if pub_status == 200 and pub_resp.get("target_key"):
            public_data = pub_resp
            target_key = str(pub_resp["target_key"])

    if xray_res.get("ok"):
        rag_score = int(xray_res["rag_score"])
        geo_score = int(xray_res["geo_score"])
        contradiction_count = int(xray_res["contradiction_count"])
        token_bloat_pct = float(xray_res["deflation_pct"])
        has_llms = has_local_llms or bool(public_data.get("has_llms_txt", False))
        overall_score, computed_grade = compute_overall_and_grade(
            rag_score, geo_score, token_bloat_pct, has_llms, contradiction_count
        )
        grade = str(xray_res.get("grade") or computed_grade)
        if contradiction_count > 0 and grade in {"A+", "A"}:
            grade = computed_grade
        findings = list(xray_res.get("findings") or [])
    elif public_data:
        rag_score = int(public_data.get("rag_score", 0) or 0)
        geo_score = int(public_data.get("geo_score", 0) or 0)
        overall_score = int(public_data.get("overall_score", 0) or 0)
        grade = str(public_data.get("grade", "C"))
        contradiction_count = int(public_data.get("contradiction_count", 0) or 0)
        token_bloat_pct = float(public_data.get("token_bloat_pct", 0.0) or 0.0)
        has_llms = has_local_llms or bool(public_data.get("has_llms_txt", False))
        findings = list(public_data.get("findings") or [])
    else:
        rag_score = 0
        geo_score = 0
        overall_score = 0
        grade = "N/A"
        contradiction_count = 0
        token_bloat_pct = 0.0
        has_llms = has_local_llms
        findings = []

    clean_target_key = target_key.strip("/")
    report_url = f"{WEB_ORIGIN}/audit/{clean_target_key}/"
    badge_svg_url = str(
        public_data.get("badge_svg_url") or f"{API_ORIGIN}/badge/{clean_target_key}.svg"
    )
    badge_markdown = f"[![AI Docs Truth]({badge_svg_url})]({report_url})"

    write_github_output("grade", grade)
    write_github_output("overall-score", str(overall_score))
    write_github_output("contradiction-count", str(contradiction_count))
    write_github_output("badge-markdown", badge_markdown)
    write_github_output("report-url", report_url)

    summary_md = build_summary_markdown(
        target_label=clean_target_key,
        grade=grade,
        overall_score=overall_score,
        rag_score=rag_score,
        geo_score=geo_score,
        contradiction_count=contradiction_count,
        token_bloat_pct=token_bloat_pct,
        has_llms_txt=has_llms,
        docs_count=len(docs) or int(public_data.get("doc_count", 0) or 0),
        badge_markdown=badge_markdown,
        report_url=report_url,
        findings=findings,
    )
    write_github_output("summary-markdown", summary_md)
    write_step_summary(summary_md)
    if parse_bool(os.environ.get("INPUT_POST_PR_COMMENT", "false")):
        upsert_pr_comment(summary_md)
    print(summary_md)

    if fail_on_contradictions and contradiction_count > 0:
        print(
            f"::error::Detected {contradiction_count} cross-page documentation contradiction(s) with fail-on-contradictions=true.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
