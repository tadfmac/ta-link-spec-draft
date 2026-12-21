#!/usr/bin/env python3
#
#  render_ja.py：仕様の日本語訳（Markdown）を HTML にする
#
#  Programmed by Claude Code
#
#  Copyright (c) 2026 Hideyuki Kodama (TripArts Music)
#  SPDX-License-Identifier: MIT
#
#  英語版は kramdown-rfc と xml2rfc で清書する。RFC の書式は本文に ASCII 以外の文字をほとんど認めないので、
#  日本語訳は Python の markdown で HTML にし、英語版の HTML（xml2rfc が作ったもの）の CSS をそのまま使って
#  見た目をそろえる。和文の字体を足し、目次を左に置く。
#
#  使い方：python3 tools/render_ja.py draft-kodama-talink-00.ja.md out/draft-kodama-talink-00.html \
#            out/draft-kodama-talink-00.ja.html
#  必要：pip install markdown
import html
import re
import sys

import markdown

JA_CSS = """
:root {
  --font-sans: 'Noto Sans', 'Hiragino Sans', 'Hiragino Kaku Gothic ProN', 'Noto Sans JP', 'Yu Gothic', Meiryo, sans-serif;
  --font-serif: 'Noto Serif', 'Hiragino Mincho ProN', 'Noto Serif JP', 'Yu Mincho', serif;
  --font-mono: 'Roboto Mono', 'Hiragino Sans', 'Noto Sans Mono CJK JP', monospace;
}
body { line-height: 1.75; }
pre { line-height: 1.4; }
table { border-collapse: collapse; margin: 1em 0; }
th, td { border: 1px solid #ccc; padding: 0.3em 0.6em; vertical-align: top; text-align: left; }
th { background: #f3f3f3; }
#ja-note { font-size: 0.9em; color: #555; border-left: 4px solid #ccc; padding-left: 0.8em; }
"""


def slugify(value, separator):
    # 節の番号があれば、それを ID にする（例：「4.5. ta-link のヘッダー」→ section-4.5）
    m = re.match(r"(付録\s*([A-Z])|([0-9]+(?:\.[0-9]+)*))\.?\s", value)
    if m:
        return "appendix-" + m.group(2) if m.group(2) else "section-" + m.group(3)
    return "s-" + re.sub(r"[^\w]+", separator, value, flags=re.UNICODE).strip(separator).lower()


def main(src, en_html, out):
    en = open(en_html, encoding="utf-8").read()
    m = re.search(r"<style[^>]*>(.*?)</style>", en, re.S)
    css = m.group(1) if m else ""
    # 狭い画面で目次を開け閉めするスクリプトだけを写す（datatracker から情報を取るものは写さない）
    toc_js = ""
    for sm in re.finditer(r"<script[^>]*>(.*?)</script>", en, re.S):
        if 'getElementById("toc")' in sm.group(1) and "fetch" not in sm.group(1):
            toc_js = sm.group(1)
    text = open(src, encoding="utf-8").read()
    title_m = re.match(r"#\s+(.+)", text)
    title = title_m.group(1).strip() if title_m else "ta-link"
    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "toc", "sane_lists"],
        extension_configs={"toc": {"slugify": slugify, "toc_depth": "2-3"}},
    )
    body = md.convert(text)
    page = f"""<!DOCTYPE html>
<html lang="ja" class="Internet-Draft">
<head>
<meta charset="utf-8">
<meta content="width=device-width, initial-scale=1" name="viewport">
<title>{html.escape(title)}</title>
<style type="text/css">{css}</style>
<style type="text/css">{JA_CSS}</style>
</head>
<body class="xml2rfc">
<div id="toc">
<section id="section-toc.1">
<a href="#" onclick="scroll(0,0)" class="toplink">&#9650;</a><h2 class="section-title" id="name-table-of-contents">目次</h2>
<nav class="toc">{md.toc}</nav>
</section>
</div>
<p id="ja-note">これは Internet-Draft draft-kodama-talink-00 の日本語訳（非公式）です。正は英語版（draft-kodama-talink-00.html）です。</p>
{body}
<script>{toc_js}</script>
</body>
</html>
"""
    open(out, "w", encoding="utf-8").write(page)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: render_ja.py <ja.md> <en.html> <out.html>")
    main(*sys.argv[1:])
