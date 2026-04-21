import logging
import re
from pathlib import Path
from typing import Tuple

import bleach
import markdown

logger = logging.getLogger(__name__)

ALLOWED_TAGS = bleach.sanitizer.ALLOWED_TAGS | {
    "h1", "h2", "h3", "h4", "h5", "h6",
    "pre", "code", "blockquote",
    "table", "thead", "tbody", "tr", "th", "td",
    "img", "a", "p", "ul", "ol", "li",
    "strong", "em", "br", "hr", "span", "div",
    "nav", "aside", "main", "article",
}

ALLOWED_ATTRIBUTES = {
    **bleach.sanitizer.ALLOWED_ATTRIBUTES,
    "a": ["href", "title", "id", "class"],
    "img": ["src", "alt", "title", "width", "height"],
    "div": ["class", "id"],
    "span": ["class"],
    "table": ["class"],
    "th": ["align"],
    "td": ["align"],
    "pre": ["class"],
    "code": ["class"],
    "nav": ["class"],
    "aside": ["class"],
    "h1": ["id"],
    "h2": ["id"],
    "h3": ["id"],
    "h4": ["id"],
    "h5": ["id"],
    "h6": ["id"],
}

DOC_ROOT = Path("docs")


def render_md(path: Path) -> Tuple[str, str]:
    """
    Render markdown file to HTML with TOC.
    
    Args:
        path: Path to markdown file
        
    Returns:
        Tuple of (cleaned_html, toc_html)
    """
    if not path.exists():
        raise FileNotFoundError(f"Document not found: {path}")
    
    md = path.read_text(encoding="utf-8")
    
    md_converter = markdown.Markdown(
        extensions=["toc", "fenced_code", "tables", "codehilite"]
    )
    html = md_converter.convert(md)
    
    clean = bleach.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        strip=True
    )
    
    toc_converter = markdown.Markdown(extensions=["toc"])
    toc_converter.convert(md)
    toc_html = getattr(toc_converter, 'toc', '')
    
    if toc_html:
        toc_html = re.sub(
            r'<ul>',
            '<ul class="toc-list">',
            toc_html
        )
        toc_html = f'<nav class="toc">{toc_html}</nav>'
    else:
        toc_html = '<nav class="toc"></nav>'
    
    return clean, toc_html


def list_docs() -> list:
    """
    List all markdown documents in DOC_ROOT.
    
    Returns:
        List of dicts with name and path
    """
    if not DOC_ROOT.exists():
        DOC_ROOT.mkdir(parents=True, exist_ok=True)
        return []
    
    files = []
    for f in DOC_ROOT.glob("**/*.md"):
        rel_path = f.relative_to(DOC_ROOT)
        files.append({
            "name": f.stem,
            "path": str(rel_path).replace("\\", "/"),
        })
    
    return sorted(files, key=lambda x: x["name"])
