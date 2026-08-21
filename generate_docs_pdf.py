#!/usr/bin/env python3
"""
generate_docs_pdf.py — Converte todos os arquivos .md do projeto para PDF
com formatação e estilo oficiais do GitHub Markdown usando WeasyPrint.
Salva e atualiza os arquivos gerados no diretório docs/.
"""

import os
import re
import sys
import time
import subprocess
from pathlib import Path

# CSS estilo oficial GitHub Markdown adaptado para visualização e impressão em PDF (A4)
GITHUB_PDF_CSS = """
@page {
    size: A4;
    margin: 18mm 16mm 20mm 16mm;
    @top-left {
        content: string(doc-title);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
        font-size: 8pt;
        color: #656d76;
        border-bottom: 1px solid #d0d7de;
        padding-bottom: 4px;
        width: 100%;
    }
    @bottom-left {
        content: "Diário de Obras PROINFRA UFSM (DDO-UFSM)";
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
        font-size: 8pt;
        color: #656d76;
        border-top: 1px solid #d0d7de;
        padding-top: 4px;
    }
    @bottom-right {
        content: "Página " counter(page) " de " counter(pages);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
        font-size: 8pt;
        color: #656d76;
        border-top: 1px solid #d0d7de;
        padding-top: 4px;
    }
}

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif, "Apple Color Emoji", "Segoe UI Emoji";
    font-size: 10pt;
    line-height: 1.5;
    color: #1f2328;
    background-color: #ffffff;
    word-wrap: break-word;
    margin: 0;
    padding: 0;
}

/* Títulos */
h1 {
    string-set: doc-title content();
    font-size: 18pt;
    font-weight: 600;
    padding-bottom: 0.3em;
    border-bottom: 1px solid #d0d7de;
    margin-top: 0;
    margin-bottom: 16px;
    page-break-after: avoid;
    color: #1f2328;
}

h2 {
    font-size: 14pt;
    font-weight: 600;
    padding-bottom: 0.3em;
    border-bottom: 1px solid #d0d7de;
    margin-top: 24px;
    margin-bottom: 14px;
    page-break-after: avoid;
    color: #1f2328;
}

h3 {
    font-size: 12pt;
    font-weight: 600;
    margin-top: 20px;
    margin-bottom: 10px;
    page-break-after: avoid;
    color: #1f2328;
}

h4, h5, h6 {
    font-size: 10.5pt;
    font-weight: 600;
    margin-top: 16px;
    margin-bottom: 8px;
    page-break-after: avoid;
    color: #1f2328;
}

p, ul, ol, dl, table, pre, blockquote {
    margin-top: 0;
    margin-bottom: 14px;
}

hr {
    height: 0.2em;
    padding: 0;
    margin: 20px 0;
    background-color: #d0d7de;
    border: 0;
}

/* Links */
a {
    color: #0969da;
    text-decoration: none;
}

a:hover {
    text-decoration: underline;
}

/* Listas */
ul, ol {
    padding-left: 2em;
}

li + li {
    margin-top: 0.25em;
}

/* Checkboxes estilo GitHub */
.task-list-item {
    list-style-type: none;
    margin-left: -1.4em;
}

.task-checkbox {
    display: inline-block;
    width: 12px;
    height: 12px;
    border: 1px solid #d0d7de;
    border-radius: 3px;
    margin-right: 6px;
    vertical-align: middle;
    text-align: center;
    line-height: 12px;
    font-size: 9px;
    font-weight: bold;
}

.task-checkbox.checked {
    background-color: #0969da;
    border-color: #0969da;
    color: #ffffff;
}

/* Código Inline */
code {
    padding: 0.2em 0.4em;
    margin: 0;
    font-size: 85%;
    background-color: rgba(175, 184, 193, 0.2);
    border-radius: 6px;
    font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
}

/* Blocos de Código */
pre {
    padding: 12px 16px;
    overflow: auto;
    font-size: 85%;
    line-height: 1.45;
    color: #1f2328;
    background-color: #f6f8fa;
    border: 1px solid #d0d7de;
    border-radius: 6px;
    font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
    page-break-inside: avoid;
}

pre code {
    background-color: transparent;
    padding: 0;
    border: 0;
    font-size: 100%;
}

.codehilite {
    background-color: #f6f8fa;
    border: 1px solid #d0d7de;
    border-radius: 6px;
    margin-bottom: 16px;
    page-break-inside: avoid;
}

.codehilite pre {
    border: none;
    margin: 0;
}

/* Tabelas */
table {
    border-spacing: 0;
    border-collapse: collapse;
    width: 100%;
    margin-top: 0;
    margin-bottom: 16px;
    page-break-inside: avoid;
    font-size: 9pt;
}

table th {
    font-weight: 600;
    background-color: #f6f8fa;
    border: 1px solid #d0d7de;
    padding: 6px 13px;
    text-align: left;
}

table td {
    border: 1px solid #d0d7de;
    padding: 6px 13px;
}

table tr {
    background-color: #ffffff;
    border-top: 1px solid #d0d7de;
}

table tr:nth-child(2n) {
    background-color: #f6f8fa;
}

/* Blockquotes */
blockquote {
    padding: 0 1em;
    color: #59636e;
    border-left: 0.25em solid #d0d7de;
    margin: 0 0 16px 0;
    page-break-inside: avoid;
}

/* GitHub Alerts / Callouts */
.gh-alert {
    padding: 10px 16px;
    margin-bottom: 16px;
    border-left: 4px solid;
    border-radius: 0 6px 6px 0;
    page-break-inside: avoid;
}

.gh-alert-title {
    font-weight: 600;
    margin-bottom: 4px;
    font-size: 9.5pt;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

.gh-alert-note {
    background-color: #f0f7ff;
    border-color: #0969da;
    color: #1f2328;
}
.gh-alert-note .gh-alert-title { color: #0969da; }

.gh-alert-tip {
    background-color: #f0fdf4;
    border-color: #1a7f37;
    color: #1f2328;
}
.gh-alert-tip .gh-alert-title { color: #1a7f37; }

.gh-alert-important {
    background-color: #faf5ff;
    border-color: #8250df;
    color: #1f2328;
}
.gh-alert-important .gh-alert-title { color: #8250df; }

.gh-alert-warning {
    background-color: #fffbeb;
    border-color: #9a6700;
    color: #1f2328;
}
.gh-alert-warning .gh-alert-title { color: #9a6700; }

.gh-alert-caution {
    background-color: #fef2f2;
    border-color: #cf222e;
    color: #1f2328;
}
.gh-alert-caution .gh-alert-title { color: #cf222e; }

/* Imagens */
img {
    max-width: 100%;
    height: auto;
}

/* Cabeçalho centralizado (estilo README GitHub com brasão) */
div[align="center"],
.gh-center {
    text-align: center;
    margin-bottom: 20px;
}

div[align="center"] h1,
.gh-center h1 {
    border-bottom: none;
    margin-top: 12px;
    margin-bottom: 8px;
    font-size: 20pt;
    text-align: center;
}

div[align="center"] p,
.gh-center p {
    margin: 6px 0;
    text-align: center;
}

/* Brasão UFSM / Logos com largura controlada */
div[align="center"] img[src*="brasao"],
img[src*="brasao"],
img[width="80"],
img[width="100"] {
    width: 80px !important;
    max-width: 80px !important;
    height: auto !important;
    margin: 0 auto 8px auto;
    display: inline-block;
}

/* Badges / Shields.io */
a img[src*="shields.io"],
img[src*="shields.io"],
img[src*="badge"] {
    height: 20px !important;
    max-height: 20px !important;
    width: auto !important;
    vertical-align: middle;
    margin: 2px 2px;
    display: inline-block;
}

sub, sup {
    font-size: 75%;
    line-height: 0;
    position: relative;
    vertical-align: baseline;
}
sub { bottom: -0.25em; }
sup { top: -0.5em; }
"""

def preprocess_markdown(text: str) -> str:
    """Processa extensões específicas do GitHub Markdown (HTML blocks, Alerts e Task Lists)."""
    
    # 1. Habilita interpretação de Markdown dentro de blocos HTML (adiciona markdown="1")
    def add_markdown_attr(match):
        tag = match.group(0)
        if 'markdown=' not in tag:
            return tag[:-1] + ' markdown="1">'
        return tag

    text = re.sub(r'<div\b[^>]*>', add_markdown_attr, text, flags=re.IGNORECASE)
    text = re.sub(r'<center\b[^>]*>', add_markdown_attr, text, flags=re.IGNORECASE)

    # 2. Alertas GitHub (> [!NOTE], etc.)
    alert_types = {
        'NOTE': ('gh-alert-note', 'ℹ️ Note'),
        'TIP': ('gh-alert-tip', '💡 Tip'),
        'IMPORTANT': ('gh-alert-important', '🟣 Important'),
        'WARNING': ('gh-alert-warning', '⚠️ Warning'),
        'CAUTION': ('gh-alert-caution', '🛑 Caution'),
    }

    def replace_alert(match):
        alert_type = match.group(1).upper()
        content = match.group(2).strip()
        css_class, title = alert_types.get(alert_type, ('gh-alert-note', alert_type))
        lines = [line.lstrip('> ') for line in content.split('\n')]
        inner_content = '\n'.join(lines)
        return f'<div class="gh-alert {css_class}" markdown="1"><div class="gh-alert-title">{title}</div>\n\n{inner_content}\n</div>\n'

    text = re.sub(
        r'^>\s*\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*\n((?:>.*(?:\n|$))*)',
        replace_alert,
        text,
        flags=re.MULTILINE
    )

    # 3. Checkboxes (- [ ] e - [x])
    text = re.sub(
        r'^[ \t]*-[ \t]+\[ \][ \t]+(.*)$',
        r'<li class="task-list-item"><span class="task-checkbox"></span> \1</li>',
        text,
        flags=re.MULTILINE
    )
    text = re.sub(
        r'^[ \t]*-[ \t]+\[[xX]\][ \t]+(.*)$',
        r'<li class="task-list-item"><span class="task-checkbox checked">✓</span> \1</li>',
        text,
        flags=re.MULTILINE
    )

    return text

def convert_with_container(md_content: str, title: str) -> bytes:
    """Executa a conversão no container backend que possui WeasyPrint e Pygments instalados."""
    python_code = f"""
import sys, re, markdown, weasyprint
from pygments.formatters import HtmlFormatter

raw_text = sys.stdin.read()

# 1. Habilita markdown inside html blocks
def add_markdown_attr(match):
    tag = match.group(0)
    if 'markdown=' not in tag:
        return tag[:-1] + ' markdown=\"1\">'
    return tag

text = re.sub(r'<div\\b[^>]*>', add_markdown_attr, raw_text, flags=re.IGNORECASE)
text = re.sub(r'<center\\b[^>]*>', add_markdown_attr, text, flags=re.IGNORECASE)

# 2. Alertas GitHub
alert_types = {{
    'NOTE': ('gh-alert-note', 'ℹ️ Note'),
    'TIP': ('gh-alert-tip', '💡 Tip'),
    'IMPORTANT': ('gh-alert-important', '🟣 Important'),
    'WARNING': ('gh-alert-warning', '⚠️ Warning'),
    'CAUTION': ('gh-alert-caution', '🛑 Caution'),
}}

def replace_alert(match):
    alert_type = match.group(1).upper()
    content = match.group(2).strip()
    css_class, title = alert_types.get(alert_type, ('gh-alert-note', alert_type))
    lines = [line.lstrip('> ') for line in content.split('\\n')]
    inner_content = '\\n'.join(lines)
    return f'<div class=\"gh-alert {{css_class}}\" markdown=\"1\"><div class=\"gh-alert-title\">{{title}}</div>\\n\\n{{inner_content}}\\n</div>\\n'

text = re.sub(r'^>\\s*\\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\\]\\s*\\n((?:>.*(?:\\n|$))*)', replace_alert, text, flags=re.MULTILINE)
text = re.sub(r'^[ \\t]*-[ \\t]+\\[ \\][ \\t]+(.*)$', r'<li class=\"task-list-item\"><span class=\"task-checkbox\"></span> \\1</li>', text, flags=re.MULTILINE)
text = re.sub(r'^[ \\t]*-[ \\t]+\\[[xX]\\][ \\t]+(.*)$', r'<li class=\"task-list-item\"><span class=\"task-checkbox checked\">✓</span> \\1</li>', text, flags=re.MULTILINE)

html_body = markdown.markdown(
    text,
    extensions=['extra', 'md_in_html', 'codehilite', 'tables', 'fenced_code', 'toc', 'sane_lists']
)

css = '''{GITHUB_PDF_CSS}'''
pygments_css = HtmlFormatter(style='default').get_style_defs('.codehilite')
full_html = f'<!DOCTYPE html><html lang=\"pt-BR\"><head><meta charset=\"UTF-8\"><title>{title}</title><style>{{css}}{{pygments_css}}</style></head><body>{{html_body}}</body></html>'

pdf = weasyprint.HTML(string=full_html).write_pdf()
sys.stdout.buffer.write(pdf)
"""

    cmd = ["docker", "compose", "exec", "-T", "backend", "python", "-c", python_code]
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    stdout, stderr = proc.communicate(input=md_content.encode('utf-8'))

    if proc.returncode != 0:
        err_msg = stderr.decode('utf-8', errors='replace')
        raise RuntimeError(f"Falha ao gerar PDF no container backend: {err_msg}")

    return stdout

def convert_local(md_content: str, title: str) -> bytes:
    """Executa a conversão localmente se weasyprint e markdown estiverem instalados no host."""
    import markdown
    from pygments.formatters import HtmlFormatter
    import weasyprint

    processed_text = preprocess_markdown(md_content)
    html_body = markdown.markdown(
        processed_text,
        extensions=['extra', 'md_in_html', 'codehilite', 'tables', 'fenced_code', 'toc', 'sane_lists']
    )
    pygments_css = HtmlFormatter(style='default').get_style_defs('.codehilite')
    full_html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
    {GITHUB_PDF_CSS}
    {pygments_css}
    </style>
</head>
<body>
    {html_body}
</body>
</html>
"""
    return weasyprint.HTML(string=full_html).write_pdf()

def main():
    root_dir = Path(__file__).resolve().parent
    docs_dir = root_dir / "docs"
    docs_dir.mkdir(exist_ok=True)

    # Diretórios a ignorar na busca por markdown
    ignore_dirs = {
        'node_modules', '.git', '.quasar', 'dist', 'docs',
        'dumps', '__pycache__', '.venv', 'venv', 'env',
        'staticfiles', 'media', 'collected_static'
    }

    # Busca todos os arquivos .md relevantes
    md_files = []
    for p in root_dir.glob('**/*.md'):
        parts = set(p.relative_to(root_dir).parts)
        if not parts.intersection(ignore_dirs):
            md_files.append(p)

    md_files.sort(key=lambda x: x.name)

    if not md_files:
        print("\033[33mNenhum arquivo .md encontrado para conversão.\033[0m")
        return 0

    print(f"\n\033[1m=== Conversão de Documentação Markdown → PDF (Estilo GitHub) ===\033[0m\n")
    print(f"Diretório de destino: \033[36m{docs_dir.relative_to(root_dir)}/\033[0m")
    print(f"Arquivos encontrados: \033[1m{len(md_files)}\033[0m\n")

    # Verifica se pode rodar localmente ou via container backend
    can_run_local = False
    try:
        import markdown
        import pygments
        import weasyprint
        can_run_local = True
    except ImportError:
        can_run_local = False

    converted_count = 0
    total_start = time.time()

    for md_file in md_files:
        rel_path = md_file.relative_to(root_dir)
        output_pdf = docs_dir / f"{md_file.stem}.pdf"
        try:
            raw_content = md_file.read_text(encoding='utf-8')
            if can_run_local:
                pdf_bytes = convert_local(raw_content, md_file.stem)
            else:
                pdf_bytes = convert_with_container(raw_content, md_file.stem)

            output_pdf.write_bytes(pdf_bytes)
            size_kb = len(pdf_bytes) / 1024
            print(f"  \033[32m[OK]\033[0m {str(rel_path):<24} → \033[36m{output_pdf.name:<20}\033[0m ({size_kb:>6.1f} KB)")
            converted_count += 1
        except Exception as e:
            print(f"  \033[31m[ERRO]\033[0m {str(rel_path)}: {e}")

    total_time = time.time() - total_start
    print(f"\n\033[1;32m✓ {converted_count} arquivo(s) PDF gerado(s) e atualizado(s) em docs/ em {total_time:.2f}s.\033[0m\n")
    return 0

if __name__ == "__main__":
    sys.exit(main())
