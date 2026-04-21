import os
import tempfile
from pathlib import Path

import pytest

from prome.admin.doc_viewer import render_md, list_docs, ALLOWED_TAGS


class TestDocsXSS:
    def test_docs_xss_script_removed(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "test.md"
            md_content = """# Test Document

<script>alert('xss')</script>

## Safe Content

This is safe content.
"""
            md_path.write_text(md_content, encoding="utf-8")
            
            html, toc = render_md(md_path)
            
            assert "<script>" not in html
            assert "</script>" not in html
            assert "<h1" in html
            assert "Safe Content" in html

    def test_docs_xss_onclick_removed(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "test.md"
            md_content = """# Test

<a onclick="alert('xss')">Click me</a>

Normal [link](https://example.com) here.
"""
            md_path.write_text(md_content, encoding="utf-8")
            
            html, toc = render_md(md_path)
            
            assert "onclick" not in html
            assert "alert" not in html
            assert '<a href="https://example.com"' in html

    def test_docs_allowed_tags_preserved(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "test.md"
            md_content = """# Heading 1

## Heading 2

### Heading 3

```python
print("hello")
```

| Col1 | Col2 |
|------|------|
| A    | B    |

> Blockquote
"""
            md_path.write_text(md_content, encoding="utf-8")
            
            html, toc = render_md(md_path)
            
            assert "<h1" in html
            assert "<h2" in html
            assert "<h3" in html
            assert "<pre>" in html or "<code>" in html
            assert "<table>" in html
            assert "<blockquote>" in html


class TestTocJump:
    def test_toc_has_links(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "test.md"
            md_content = """# Main Title

## Section One

Content here.

## Section Two

More content.

### Subsection
"""
            md_path.write_text(md_content, encoding="utf-8")
            
            html, toc = render_md(md_path)
            
            assert '<nav class="toc">' in toc
            assert "Section One" in toc
            assert "Section Two" in toc
            assert '<a href="#' in toc or '<a href="' in toc

    def test_toc_list_class(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = Path(tmpdir) / "test.md"
            md_content = """# Title

## First

## Second
"""
            md_path.write_text(md_content, encoding="utf-8")
            
            html, toc = render_md(md_path)
            
            assert 'class="toc-list"' in toc


class TestListDocs:
    def test_list_docs_empty(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            old_root = None
            import prome.admin.doc_viewer as dv
            old_root = dv.DOC_ROOT
            try:
                dv.DOC_ROOT = Path(tmpdir)
                docs = list_docs()
                assert docs == []
            finally:
                dv.DOC_ROOT = old_root

    def test_list_docs_with_files(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            import prome.admin.doc_viewer as dv
            old_root = dv.DOC_ROOT
            try:
                dv.DOC_ROOT = Path(tmpdir)
                
                (Path(tmpdir) / "doc1.md").write_text("# Doc 1", encoding="utf-8")
                (Path(tmpdir) / "doc2.md").write_text("# Doc 2", encoding="utf-8")
                
                docs = list_docs()
                
                assert len(docs) == 2
                names = [d["name"] for d in docs]
                assert "doc1" in names
                assert "doc2" in names
            finally:
                dv.DOC_ROOT = old_root
