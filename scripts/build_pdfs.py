"""Build publication-ready SSRN Working Paper PDF and NRC Public Comment PDF
from Markdown sources using pure Python + Google Chrome headless --print-to-pdf.
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
ART_DIR = Path(r"C:\Users\johnp\.gemini\antigravity\brain\e0518231-43a5-4cff-94ff-4a0d49eac064")
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def latex_to_html(expr: str) -> str:
    """Convert inline/display LaTeX used in our working paper into crisp semantic HTML/Unicode."""
    s = expr.strip()
    # Specific display equations / symbols
    repls = [
        (r"\text{MW}_{\text{th}}", "MW<sub>th</sub>"),
        (r"\text{PV}(\tau)", "PV(&tau;)"),
        (r"\text{EAC}_t", "EAC<sub><i>t</i></sub>"),
        (r"\text{Cumulative Spend}_{\le t}", "Cumulative Spend<sub>&le;<i>t</i></sub>"),
        (r"\text{Remaining DCE}_t", "Remaining DCE<sub><i>t</i></sub>"),
        (r"\text{Shortfall}", "Shortfall"),
        (r"\text{DECON},0", "DECON,0"),
        (r"\text{hold}", "hold"),
        (r"\text{cost}", "cost"),
        (r"\text{real}", "real"),
        (r"\text{sim}", "sim"),
        (r"\text{rad}", "rad"),
        (r"\text{base}", "base"),
        (r"\text{sys}", "sys"),
        (r"\text{SF}", "SF"),
        (r"\text{Co60}", "Co60"),
        (r"\text{Fe55}", "Fe55"),
        (r"\text{Ni63}", "Ni63"),
        (r"\text{Co}", "Co"),
        (r"\text{Fe}", "Fe"),
        (r"\text{Ni}", "Ni"),
        (r"\text{yr}", " yr"),
        (r"\text{M}", "M"),
        (r"\text{i.i.d.}", "i.i.d."),
        (r"\mathbf{1}_{\{B_{t-1} > 0\}}", "<b>1</b><sub>{<i>B</i><sub><i>t</i>&minus;1</sub> &gt; 0}</sub>"),
        (r"\mathbf{1}_{\{B_{t-1} \le 0\}}", "<b>1</b><sub>{<i>B</i><sub><i>t</i>&minus;1</sub> &le; 0}</sub>"),
        (r"\mathbb{P}", "&#8473;"),
        (r"\mathcal{N}", "<i>N</i>"),
        (r"\sum_{t=0}^{\tau-1}", "&sum;<sub><i>t</i>=0</sub><sup>&tau;&minus;1</sup>"),
        (r"\frac{O_{hold}}{(1+s)^t}", "<span class='frac'><span><i>O</i><sub>hold</sub></span><span>(1 + <i>s</i>)<sup><i>t</i></sup></span></span>"),
        (r"\frac{C_{DECON,0}\left[(1-\alpha) + \alpha D(\tau)\right]}{(1+s)^\tau}", "<span class='frac'><span><i>C</i><sub>DECON,0</sub>[(1 &minus; &alpha;) + &alpha;<i>D</i>(&tau;)]</span><span>(1 + <i>s</i>)<sup>&tau;</sup></span></span>"),
        (r"\tfrac{1}{2}", "&frac12;"),
        (r"\sqrt{\rho}", "&radic;&rho;"),
        (r"\sqrt{1-\rho}", "&radic;(1 &minus; &rho;)"),
        (r"\exp\!\left(", "exp("),
        (r"\left(", "("),
        (r"\right)", ")"),
        (r"\left[", "["),
        (r"\right]", "]"),
        (r"\qquad", "&nbsp;&nbsp;&nbsp;&nbsp;"),
        (r"\quad", "&nbsp;&nbsp;"),
        (r"\,", "&thinsp;"),
        (r"\!", ""),
        (r"\ge", "&ge;"),
        (r"\le", "&le;"),
        (r"\approx", "&approx;"),
        (r"\equiv", "&equiv;"),
        (r"\sim", "&sim;"),
        (r"\in", "&isin;"),
        (r"\to", "&rarr;"),
        (r"\pm", "&plusmn;"),
        (r"\cdot", "&middot;"),
        (r"\dots", "&hellip;"),
        (r"\alpha", "&alpha;"),
        (r"\beta", "&beta;"),
        (r"\delta", "&delta;"),
        (r"\varepsilon", "&varepsilon;"),
        (r"\lambda", "&lambda;"),
        (r"\mu", "&mu;"),
        (r"\nu", "&nu;"),
        (r"\rho", "&rho;"),
        (r"\sigma", "&sigma;"),
        (r"\tau", "&tau;"),
        (r"\$", "$"),
        (r"\%", "%"),
        (r"\{", "{"),
        (r"\}", "}"),
        (r"\stackrel{i.i.d.}{\sim}", "&sim;<sub>i.i.d.</sub>"),
    ]
    for k, v in repls:
        s = s.replace(k, v)
    # Remove remaining \text{...}
    s = re.sub(r"\\text\{([^}]+)\}", r"\1", s)
    # Superscripts & subscripts
    s = re.sub(r"\^\{([^}]+)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"_\{([^}]+)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"\^([A-Za-z0-9\*])", r"<sup>\1</sup>", s)
    s = re.sub(r"_([A-Za-z0-9])", r"<sub>\1</sub>", s)
    return s


def inline_md(text: str, enable_math: bool = True) -> str:
    # Unescape \$ from KaTeX-safe markdown into literal $
    text = text.replace(r"\$", "&#36;")
    text = text.replace(r"\*", "*")

    # Inline math $...$ (only for working paper where literal dollars are \$)
    if enable_math:
        def repl_math(m: re.Match) -> str:
            return f"<span class='math'>{latex_to_html(m.group(1))}</span>"
        text = re.sub(r"\$([^$\n]+?)\$", repl_math, text)

    # Inline code `...`
    text = re.sub(r"`([^`]+)`", lambda m: f"<code>{html.escape(m.group(1))}</code>", text)
    # Bold **...**
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    # Italic *...*
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    # Links [text](url)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"<a href='\2'>\1</a>", text)
    return text


def md_to_html_body(md_text: str, base_dir: Path, enable_math: bool = True) -> str:
    lines = md_text.lstrip("\ufeff").splitlines()
    out: list[str] = []
    i = 0
    in_ul = False
    in_ol = False

    def close_lists() -> None:
        nonlocal in_ul, in_ol
        if in_ul:
            out.append("</ul>")
            in_ul = False
        if in_ol:
            out.append("</ol>")
            in_ol = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            close_lists()
            i += 1
            continue

        # Horizontal rule
        if stripped == "---":
            close_lists()
            out.append("<hr/>")
            i += 1
            continue

        # Display math $$...$$
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            close_lists()
            eq = latex_to_html(stripped[2:-2])
            out.append(f"<div class='equation'>{eq}</div>")
            i += 1
            continue

        # Blockquote / alert
        if stripped.startswith(">"):
            close_lists()
            bq_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                t = lines[i].strip()[1:].strip()
                if t.startswith("[!NOTE]"):
                    t = t[len("[!NOTE]"):].strip()
                if t:
                    bq_lines.append(inline_md(t, enable_math))
                i += 1
            out.append(f"<div class='callout'>{' '.join(bq_lines)}</div>")
            continue

        # Image ![caption](path)
        m_img = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if m_img:
            close_lists()
            cap = m_img.group(1)
            src = m_img.group(2)
            if not src.startswith("http") and not src.startswith("file:"):
                img_path = (base_dir / src).resolve()
                src_uri = img_path.as_uri()
            else:
                src_uri = src
            out.append(
                f"<figure><img src='{src_uri}' alt='{html.escape(cap)}'/><figcaption>{html.escape(cap)}</figcaption></figure>"
            )
            i += 1
            continue

        # Headings
        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            close_lists()
            lvl = len(m_h.group(1))
            out.append(f"<h{lvl}>{inline_md(m_h.group(2), enable_math)}</h{lvl}>")
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|") and "---" in lines[i + 1]:
            close_lists()
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            aligns_raw = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            aligns = []
            for a in aligns_raw:
                if a.startswith(":") and a.endswith(":"):
                    aligns.append("center")
                elif a.endswith(":"):
                    aligns.append("right")
                else:
                    aligns.append("left")
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            cls = "wide-table" if len(headers) >= 9 else "std-table"
            tbl = [f"<table class='{cls}'><thead><tr>"]
            for h_idx, h_txt in enumerate(headers):
                al = aligns[h_idx] if h_idx < len(aligns) else "left"
                tbl.append(f"<th style='text-align:{al}'>{inline_md(h_txt, enable_math)}</th>")
            tbl.append("</tr></thead><tbody>")
            for r in rows:
                tbl.append("<tr>")
                for c_idx, c_txt in enumerate(r):
                    al = aligns[c_idx] if c_idx < len(aligns) else "left"
                    tbl.append(f"<td style='text-align:{al}'>{inline_md(c_txt, enable_math)}</td>")
                tbl.append("</tr>")
            tbl.append("</tbody></table>")
            out.append("".join(tbl))
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            if in_ol:
                out.append("</ol>")
                in_ol = False
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            item = re.sub(r"^[-*]\s+", "", stripped)
            out.append(f"<li>{inline_md(item, enable_math)}</li>")
            i += 1
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            if in_ul:
                out.append("</ul>")
                in_ul = False
            if not in_ol:
                out.append("<ol>")
                in_ol = True
            item = re.sub(r"^\d+\.\s+", "", stripped)
            out.append(f"<li>{inline_md(item, enable_math)}</li>")
            i += 1
            continue

        # Paragraph
        close_lists()
        p_lines = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith("#") or nxt.startswith("|") or nxt.startswith(">") or nxt.startswith("![") or nxt.startswith("$$") or nxt == "---" or re.match(r"^([-*]|\d+\.)\s+", nxt):
                break
            p_lines.append(nxt)
            i += 1
        p_html = inline_md(" ".join(p_lines), enable_math)
        if p_html.startswith("<strong>Table ") and ":" in p_html[:25]:
            out.append(f"<p class='table-caption'>{p_html}</p>")
        else:
            out.append(f"<p>{p_html}</p>")

    close_lists()
    return "\n".join(out)


CSS = """
@page {
    size: letter;
    margin: 0.78in 0.8in 0.82in 0.8in;
    @bottom-center {
        content: counter(page);
        font-family: Georgia, "Times New Roman", serif;
        font-size: 9pt;
        color: #555;
    }
}
body {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10.2pt;
    line-height: 1.46;
    color: #1a1a1a;
    margin: 0;
    padding: 0;
}
h1 {
    font-size: 16.5pt;
    line-height: 1.25;
    text-align: center;
    margin: 0 0 10pt 0;
    color: #111;
}
h2 {
    font-size: 12.2pt;
    border-bottom: 0.8pt solid #ccc;
    padding-bottom: 3pt;
    margin: 16pt 0 7pt 0;
    color: #111;
    page-break-after: avoid;
}
h3 {
    font-size: 10.8pt;
    margin: 12pt 0 5pt 0;
    color: #222;
    page-break-after: avoid;
}
p {
    margin: 0 0 7.5pt 0;
    text-align: justify;
}
hr {
    border: none;
    border-top: 0.6pt solid #ddd;
    margin: 11pt 0;
}
ul, ol {
    margin: 4pt 0 8pt 18pt;
    padding: 0;
}
li {
    margin-bottom: 4pt;
    text-align: justify;
}
code {
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.8pt;
    background: #f4f5f7;
    padding: 0.5pt 2.5pt;
    border-radius: 2pt;
}
.math {
    font-family: Georgia, "Times New Roman", serif;
}
.equation {
    text-align: center;
    margin: 9pt 0;
    font-size: 10.4pt;
    page-break-inside: avoid;
}
.frac {
    display: inline-flex;
    flex-direction: column;
    vertical-align: middle;
    text-align: center;
    font-size: 9.2pt;
    margin: 0 2pt;
}
.frac > span:first-child {
    border-bottom: 0.7pt solid #111;
    padding: 0 3pt 1pt 3pt;
}
.frac > span:last-child {
    padding: 1pt 3pt 0 3pt;
}
.callout {
    background: #f7f9fc;
    border-left: 3pt solid #0072B2;
    padding: 7pt 10pt;
    margin: 9pt 0;
    font-size: 9.4pt;
    text-align: left;
}
table {
    width: 100%;
    border-collapse: collapse;
    margin: 9pt 0 4pt 0;
    font-family: "Segoe UI", Arial, sans-serif;
    page-break-inside: avoid;
}
table.std-table { font-size: 8.1pt; }
table.wide-table { font-size: 7.1pt; }
thead tr {
    border-top: 1.4pt solid #111;
    border-bottom: 0.9pt solid #111;
    background: #fafafa;
}
tbody tr {
    border-bottom: 0.4pt solid #e2e2e2;
}
tbody tr:last-child {
    border-bottom: 1.4pt solid #111;
}
th, td {
    padding: 3.2pt 3.5pt;
    vertical-align: middle;
}
.table-caption {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 8.4pt;
    color: #444;
    margin: 2pt 0 10pt 0;
    text-align: left;
}
figure {
    margin: 10pt 0 12pt 0;
    text-align: center;
    page-break-inside: avoid;
}
figure img {
    max-width: 100%;
    height: auto;
    border: 0.4pt solid #e5e5e5;
}
figcaption {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 8.5pt;
    color: #444;
    margin-top: 4pt;
}
a {
    color: #005a8d;
    text-decoration: none;
}
"""


def render_pdf(md_path: Path, html_path: Path, pdf_path: Path, title: str, enable_math: bool = True) -> None:
    md_text = md_path.read_text(encoding="utf-8")
    body = md_to_html_body(md_text, md_path.parent, enable_math=enable_math)
    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{html.escape(title)}</title>
<style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""
    html_path.write_text(full_html, encoding="utf-8")
    cmd = [
        str(CHROME),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode != 0 or not pdf_path.exists():
        raise RuntimeError(f"Chrome PDF failed ({res.returncode}): {res.stderr}")
    print(f"Built {pdf_path.name} ({pdf_path.stat().st_size / 1024:.1f} KB)")


def main() -> None:
    wp_pdf = OUT / "working_paper_ssrn.pdf"
    render_pdf(
        OUT / "working_paper.md",
        OUT / "working_paper_ssrn.html",
        wp_pdf,
        "Measuring the Unmeasured: U.S. Nuclear Decommissioning (2017-2026)",
    )
    shutil.copy2(wp_pdf, ART_DIR / wp_pdf.name)

    nrc_pdf = OUT / "nrc_public_comment_docket_2025_1138.pdf"
    render_pdf(
        OUT / "nrc_public_comment_docket_2025_1138.md",
        OUT / "nrc_public_comment.html",
        nrc_pdf,
        "Technical Regulatory Submission to the U.S. NRC (NRC-2025-1138 / NRC-2026-4588)",
        enable_math=False,
    )
    shutil.copy2(nrc_pdf, ART_DIR / nrc_pdf.name)
    print(f"Copied both PDFs to {ART_DIR}")


if __name__ == "__main__":
    main()
