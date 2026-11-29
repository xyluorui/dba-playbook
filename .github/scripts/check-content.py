#!/usr/bin/env python3
# 用途: 校验 GitBook 目录、相对链接及显式锚点
# 用法: python3 .github/scripts/check-content.py
# 适用: Python 3.9+
# 风险: 只读
# 依赖: Python 标准库
# 日期: 2026-11-29

from collections import Counter
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
SUMMARY = DOCS / "SUMMARY.md"

FENCE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})(.*)$")
INLINE = re.compile(r"(?<!`)(`+)(?!`)[^\n]*?(?<!`)\1(?!`)")
LINK = re.compile(r"""(?<!\\)\]\(\s*(?:<([^>\n]+)>|([^\s)]+))(?:\s+["'][^\n]*?["'])?\s*\)""")
HTML_LINK = re.compile(r"""<(?:a|img|source)\b[^>]*?\b(?:href|src)=["']([^"']+)["']""")
EXPLICIT_ANCHOR = re.compile(r"""\bid=["']([^"']+)["']""")
HEADING = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)
REDIRECT = re.compile(r'^\s+"([^"]+)":\s+(\S+)\s*$', re.MULTILINE)


def prose(path):
    """Return source lines that GitBook renders outside fenced code blocks."""
    lines = []
    opened = None
    for line in path.read_text(encoding="utf-8").splitlines():
        fence = FENCE.match(line)
        if not opened:
            if fence:
                opened = fence[1]
            else:
                lines.append(line)
        elif fence and fence[1][0] == opened[0] and len(fence[1]) >= len(opened) and not fence[2].strip():
            opened = None
    return "\n".join(lines), opened


def targets(text):
    text = INLINE.sub("", text)
    for match in LINK.finditer(text):
        yield match[1] or match[2]
    yield from HTML_LINK.findall(text)


def resolve(page, reference):
    url = urlsplit(reference)
    if url.scheme in {"https", "http", "mailto", "tel"} or url.netloc:
        return None, ""
    if url.scheme or url.path.startswith("/"):
        raise ValueError(f"使用相对路径：{reference}")
    target = (page.parent / unquote(url.path)).resolve() if url.path else page
    if url.path.endswith("/") and (target / "README.md").is_file():
        target = (target / "README.md").resolve()
    if not target.is_relative_to(DOCS):
        raise ValueError(f"链接目标超出 GitBook 内容目录：{reference}")
    return target, unquote(url.fragment)


def anchors(text):
    ids = set(EXPLICIT_ANCHOR.findall(text))
    for title in HEADING.findall(text):
        title = re.sub(r"<[^>]+>", "", title)
        title = re.sub(r"[^\w\s-]", "", title.casefold())
        slug = re.sub(r"\s+", "-", title.strip())
        ids.add(slug)
    return ids


def check():
    pages = {path for path in DOCS.rglob("*.md") if path.name != "AGENTS.md" and path != SUMMARY}
    documents = {page: prose(page) for page in [SUMMARY, *sorted(pages)]}
    known_anchors = {page: anchors(body) for page, (body, _) in documents.items()}
    errors = []
    summary_pages = Counter()
    routes = {}
    total_links = 0

    for page, (body, open_fence) in documents.items():
        relative = page.relative_to(ROOT)
        if open_fence:
            errors.append(f"{relative}：代码块围栏未闭合")
        if page in pages:
            route = page.parent if page.name == "README.md" else page.with_suffix("")
            if route in routes:
                errors.append(f"{relative}：GitBook 路径和 {routes[route]} 重复")
            routes[route] = relative
            duplicate_ids = [name for name, count in Counter(EXPLICIT_ANCHOR.findall(body)).items() if count > 1]
            if duplicate_ids:
                errors.append(f"{relative}：重复锚点 {', '.join(duplicate_ids)}")

        for reference in targets(body):
            try:
                target, fragment = resolve(page, reference)
            except ValueError as error:
                errors.append(f"{relative}：{error}")
                continue
            if target is None:
                continue
            total_links += 1
            if page == SUMMARY:
                summary_pages[target] += 1
                if target not in pages or fragment:
                    errors.append(f"{relative}：目录项必须指向内容页：{reference}")
            if not target.is_file():
                errors.append(f"{relative}：链接失效：{reference}")
            elif target.suffix == ".md" and target not in pages:
                errors.append(f"{relative}：链接目标缺少 GitBook 目录项：{reference}")
            elif fragment and target in known_anchors and fragment not in known_anchors[target]:
                errors.append(f"{relative}：锚点不存在：{reference}")

    if next(iter(summary_pages), None) != DOCS / "README.md":
        errors.append("docs/SUMMARY.md：第一项应是 README.md")
    for page in sorted(pages):
        entries = summary_pages[page]
        if entries != 1:
            errors.append(f"docs/SUMMARY.md：{page.relative_to(DOCS)} 应出现一次，实际 {entries} 次")

    redirect_file = DOCS / ".gitbook.yaml"
    for old_path, reference in REDIRECT.findall(redirect_file.read_text(encoding="utf-8")):
        target, _ = resolve(SUMMARY, reference)
        if target not in pages:
            errors.append(f"{redirect_file.relative_to(ROOT)}：重定向 {old_path} 的目标不存在：{reference}")

    for error in errors:
        print(error)
    print(f"GitBook 校验：{len(pages)} 个页面，{total_links} 处站内链接，{len(errors)} 个问题")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(check())
