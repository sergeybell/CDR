"""Check a LaTeX tree against the REVTeX 4.2 documentation.

Every rule below is taken from one of three documents distributed with
REVTeX 4.2 (CTAN: macros/latex/contrib/revtex) and cites its section:

  AG   REVTeX 4.2 Author's Guide (auguide4-2.pdf)
  APS  APS Author Guide for REVTeX 4.2 (apsguide4-2.pdf)
  SUM  REVTeX 4.2 Command and Options Summary (summary4-2.pdf)

Levels
  ERROR    the guide requires something ("must", "required", "not allowed",
           "incompatible", a named package clash).
  WARNING  the guide recommends something ("should", "should be avoided",
           "preferred").
  NOTE     a fact stated in the guide that is useful to know but is not
           a requirement (e.g. an option documented as unnecessary).

Scope
  Rules from the AG and SUM describe how the class works and apply to any
  REVTeX 4.2 document.  Rules from APS sections III-IX are markup rules for
  submissions to APS journals (APS, Sec. I: "authors should follow the
  guidelines in this document when preparing their submissions to Physical
  Review ...").  By default an APS "must / not allowed" rule is reported as
  WARNING marked [APS]; with --aps it is reported as ERROR.

Nothing here is a house-style heuristic: placement [H], float.sty,
placeins.sty, hyperref, \\newpage before a section are not violations of
these guides and are not reported as errors.

Usage:
  python support/check-revtex/check_revtex.py
  python support/check-revtex/check_revtex.py --latex versions/V2/latex
  python support/check-revtex/check_revtex.py --latex versions/V2/latex --aps
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEFAULT_LATEX = ROOT / "versions" / "V2" / "latex"

MAX_LOCATIONS = 8

# ---------------------------------------------------------------------------
# Class options documented in SUM, Table I ("Frequently Used Class Options",
# "Other Class Options"), plus the standard LaTeX paper sizes (AG III.1:
# "a4paper is available as well as the rest of the standard LaTeX paper
# sizes").
# ---------------------------------------------------------------------------
SOCIETY_OPTIONS = {"aps", "aip", "aapm", "sor"}
JOURNAL_OPTIONS = {
    # [aps]
    "prl", "pra", "prb", "prc", "prd", "pre", "prab", "prper", "prx",
    "prapplied", "prfluids", "prmaterials", "physrev", "rmp",
    # [aip]
    "apl", "bmf", "cha", "jap", "jcp", "jmp", "rse", "pof", "pop", "rsi",
    "apm", "adv", "sd",
    # [aapm], [sor]
    "mph", "jor",
}
LAYOUT_OPTIONS = {"preprint", "reprint", "twocolumn", "onecolumn"}
PAPER_OPTIONS = {
    "letterpaper", "a4paper", "a5paper",
    "b5paper", "legalpaper", "executivepaper",
}
OTHER_OPTIONS = {
    "10pt", "11pt", "12pt",
    "groupedaddress", "superscriptaddress", "unsortedaddress", "runinaddress",
    "draft", "final", "linenumbers", "longbibliography",
    "amsfonts", "noamsfonts", "amssymb", "noamssymb", "amsmath", "noamsmath",
    "preprintnumbers", "nopreprintnumbers", "floatfix",
    "bibnotes", "nobibnotes", "footinbib", "nofootinbib",
    "eprint", "noeprint", "altaffilletter", "altaffillsymbol",
    "showkeys", "noshowkeys", "tightenlines", "floats", "endfloats",
    "endfloats*", "titlepage", "notitlepage", "oneside", "twoside",
    "fleqn", "eqsecnum", "balancelastpage", "nobalancelastpage",
    "raggedbottom", "flushbottom", "raggedfooter", "noraggedfooter",
    "byrevtex", "citeautoscript", "galley", "nomerge", "showpacs",
}
KNOWN_OPTIONS = (SOCIETY_OPTIONS | JOURNAL_OPTIONS | LAYOUT_OPTIONS
                 | PAPER_OPTIONS | OTHER_OPTIONS)

# AG II.2: "Here are some common packages that clash with REVTeX 4.2".
CLASHING_PACKAGES = {
    "multicol": "REVTeX incorporates its own support for multiple-column typesetting",
    "cite": "REVTeX 4.2 has this functionality built-in already via the natbib package",
    "mcite": "REVTeX 4.2 already contains a lot of this functionality through its "
             "updated syntax for the \\cite command and the latest natbib package",
    "endfloat": "the same functionality can be accomplished using the endfloats class option",
}

FRONT_MATTER_MACROS = (
    "title", "author", "affiliation", "noaffiliation", "collaboration",
    "email", "homepage", "altaffiliation", "thanks", "date", "keywords",
    "preprint", "surname", "firstname",
)


# ---------------------------------------------------------------------------
# Rules: id -> (level, scope, citation, text)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Rule:
    level: str      # ERROR / WARNING / NOTE
    scope: str      # "revtex" (AG, SUM) or "aps" (APS Author Guide)
    cite: str
    text: str


RULES: dict[str, Rule] = {
    # Document class
    "class": Rule("ERROR", "revtex", 'AG III.1: "\\documentclass[options]{revtex4-2}"',
                  "document class must be revtex4-2"),
    "option-unknown": Rule("WARNING", "revtex", "SUM, Table I (class options); AG III.1",
                           "class option is not listed in the REVTeX 4.2 Command and Options Summary"),
    "option-journal": Rule("WARNING", "revtex",
                           'AG III.1: "one only needs to choose: ... One of the chosen society\'s journal styles"',
                           "no journal option (pra, prl, prab, ...)"),
    "option-layout": Rule("WARNING", "revtex",
                          'AG III.1: "A layout option such as preprint ..., reprint ..., or twocolumn"',
                          "no layout option (preprint, reprint, twocolumn)"),
    "option-paper": Rule("WARNING", "aps",
                         'APS II.2: "Manuscripts should be submitted to APS formatted for letter size paper"; '
                         'SUM: "[letterpaper] is default"',
                         "paper size is not letter"),
    "option-longbib": Rule("NOTE", "revtex", 'SUM: "[longbibliography] ... (Unnecessary in 4.2.)"',
                           "longbibliography is unnecessary in REVTeX 4.2"),
    # Packages
    "pkg-clash": Rule("ERROR", "revtex",
                      'AG II.2: "Other packages will conflict with REVTeX 4.2 and should be avoided ... '
                      'common packages that clash with REVTeX 4.2"',
                      "package clashes with REVTeX 4.2"),
    "pkg-float": Rule("WARNING", "revtex", 'AG II.2: "REVTeX 4.2 has limited compatible with float.sty"',
                      "float.sty has limited compatibility with REVTeX 4.2"),
    "newfloat-preamble": Rule("ERROR", "revtex",
                              'AG II.2: "be sure to put any \\newfloat commands after the \\begin{document} line"',
                              "\\newfloat in the preamble"),
    "pkg-lineno": Rule("WARNING", "revtex",
                       'AG V.7: "using the class option ensures that the default parameters ... are set up correctly"',
                       "lineno.sty loaded directly; use the linenumbers class option"),
    "bm-missing": Rule("ERROR", "revtex", 'AG VI.7: "this requires an explicit \\usepackage{bm}"',
                       "\\bm used without \\usepackage{bm}"),
    "longtable-missing": Rule("ERROR", "revtex", 'SUM: "\\begin{longtable} ... \\usepackage{longtable} required"',
                              "longtable environment used without \\usepackage{longtable}"),
    "graphics-missing": Rule("ERROR", "revtex",
                             "AG IX.1: \\includegraphics is provided by the graphics or graphicx package",
                             "\\includegraphics used without graphics/graphicx"),
    "amsfonts-missing": Rule("ERROR", "revtex", 'SUM: "\\mathbb ... \\mathfrak ... Requires [amsfonts] or [amssymb]"',
                             "\\mathbb/\\mathfrak used without amsfonts or amssymb"),
    # Front matter
    "begin-document": Rule("ERROR", "revtex",
                           'AG IV: "be sure to put in a \\begin{document} line (and put in an \\end{document} as well)"',
                           "missing \\begin{document} or \\end{document}"),
    "title": Rule("WARNING", "aps", 'APS III.1: "The title of the manuscript should be specified using the \\title macro"',
                  "no \\title"),
    "author": Rule("WARNING", "aps", 'APS III.2: "Use a single \\author macro for each author\'s name"',
                   "no \\author"),
    "maketitle": Rule("WARNING", "revtex",
                      'AG IV.8: "the final step for formatting the front matter ... is to execute the \\maketitle macro"',
                      "no \\maketitle"),
    "after-maketitle": Rule("ERROR", "revtex",
                            'AG IV.8: "The \\maketitle macro must follow all of the macros listed above"; '
                            'AG IV.4: "the abstract must be specified before the \\maketitle command"',
                            "front-matter macro or abstract after \\maketitle"),
    "abstract-env": Rule("ERROR", "aps", 'APS III.3: "The abstract must be specified using the abstract environment"',
                         "abstract given as a section instead of the abstract environment"),
    "thanks-misuse": Rule("ERROR", "aps",
                          'APS III.2: "The \\email macro may be used ... The \\thanks macro must not be used for this"',
                          "\\thanks contains an e-mail address or URL"),
    "frontmatter-footnote": Rule("ERROR", "aps",
                                 'APS IV: "Footnotes giving additional information about authors ... must not be '
                                 'specified using the \\footnote macro"',
                                 "\\footnote in the front matter"),
    "manual-superscript": Rule("ERROR", "aps",
                               'APS III.2: "Superscripts linking authors to affiliations must be accomplished using '
                               'the superscriptaddress class option rather than putting in explicit superscripts by hand"',
                               "explicit superscript in \\author or \\affiliation"),
    "frontmatter-centering": Rule("WARNING", "aps",
                                  'APS III: "explicit centering environments in the front matter are not needed '
                                  'and should not be used"',
                                  "centering in the front matter"),
    # Body
    "sectioning": Rule("WARNING", "aps", 'APS V.1: "\\part, \\chapter, and \\subparagraph should not be used"',
                       "\\part, \\chapter or \\subparagraph used"),
    "manual-xref": Rule("ERROR", "aps",
                        'APS V.1: "Cross-referencing a section must be done by using the proper \\label and \\ref '
                        'commands. Cross-referencing by hand is not allowed"',
                        "number typed by hand after Fig./Table/Eq./Sec./Section"),
    "ack-env": Rule("WARNING", "revtex",
                    'AG V.5: "Use the acknowledgments environment for an acknowledgments section"; APS V.3',
                    "acknowledgments typed as a section"),
    "counters": Rule("ERROR", "aps",
                     'APS V.4: "No counters may be created and the standard ones may not be altered"',
                     "counter created or altered"),
    "font-decl": Rule("ERROR", "aps",
                      'APS V.5: "New fonts may not be declared with \\newfont. Font attribute commands ... are all '
                      'disallowed ... the \\symbol macro is also not allowed"',
                      "font declaration or attribute command"),
    "old-fonts": Rule("WARNING", "aps",
                      'APS V.5: "It is preferable to avoid the older TeX and LaTeX 2.09 macros for controlling '
                      'fonts such as \\rm, \\it"',
                      "old font switch (\\rm, \\it, \\bf, ...)"),
    "lists": Rule("ERROR", "aps", 'APS V.6.1: "Generalized lists (\\begin{list}) and trivial lists '
                  '(\\begin{trivlist}) are not allowed"', "list or trivlist environment"),
    "newenvironment": Rule("ERROR", "aps",
                           'APS V.6.2: "Creating generalized new environments with \\newenvironment is not allowed"',
                           "\\newenvironment used"),
    "boxes": Rule("ERROR", "aps",
                  'APS V.7: "Most boxes and macros to manipulate them are not allowed. These include \\raisebox, '
                  '\\parbox, \\minipage, ... \\mbox, \\fbox ... Rules produced with \\rule are not allowed"',
                  "box or rule command"),
    "marginpar": Rule("ERROR", "aps",
                      'APS V.7.1: "Margin notes created with \\marginpar are not allowed, as are the associated '
                      'style parameters"', "margin note or margin-note parameter"),
    "low-level-def": Rule("ERROR", "aps",
                          'APS IX: "Authors may not use TeX\'s low-level commands \\def, \\edef, and \\gdef"; '
                          'AG II.1: \\newcommand "is preferred over" \\def', "\\def, \\edef or \\gdef used"),
    "ams-exceptions": Rule("ERROR", "aps",
                           'APS VI: "The explicit exceptions are \\genfrac, \\boxed, and \\smash. The markup '
                           'contained in amsextra and amsthm may not be used"',
                           "\\genfrac, \\boxed, \\smash, amsthm or amsextra used"),
    "picture": Rule("ERROR", "aps", 'APS VII.1: "The picture environment must not be used directly"',
                    "picture environment used"),
    "custom-footnotes": Rule("WARNING", "aps",
                             'APS IV: "Avoid custom footnotes using \\footnotemark and \\footnotetext [except in '
                             'the context of tables]"', "\\footnotemark/\\footnotetext outside a table"),
    "url": Rule("WARNING", "aps", 'APS IV: "URLs should be specified using the \\url macro"',
                "URL typed outside \\url"),
    "quotes": Rule("WARNING", "revtex",
                   'AG V.2: "Use directional quotes for quotation marks around quoted text (``xxx\'\'), not '
                   'straight double quotes"', "straight double quote in text"),
    # Floats
    "placement": Rule("ERROR", "revtex",
                      'AG XI: "<placement> can be any combination of htbp!"; SUM: "A placement option of H will '
                      'allow a long table to break across pages"', "unknown float placement specifier"),
    "float-centering": Rule("WARNING", "revtex",
                            'AG IX.1: "it is unnecessary (and undesirable) to use explicit centering commands '
                            'inside the float environments"', "\\centering or center environment inside a float"),
    "label-in-caption": Rule("WARNING", "revtex",
                             'AG IX.1: "The \\label{key} command should be inserted inside the figure caption"; '
                             'AG X: "a \\label{key} command should appear within the \\caption"',
                             "float \\label outside \\caption"),
    "widetext-float": Rule("WARNING", "revtex",
                           'AG XI: "figure and table environments should not be enclosed in a widetext environment"',
                           "figure/table inside widetext"),
    "float-shortcut": Rule("ERROR", "revtex",
                           'AG XI: "The endfloats option ... requires explicit \\begin{figure} ... lines. In particular, '
                           'do not define typing shortcuts for table and figure environments"',
                           "macro that expands to \\begin/\\end of a figure or table"),
    "longtable-ruled": Rule("ERROR", "revtex",
                            'AG X.3: "Currently, the longtable* and ruledtabular environments are incompatible"',
                            "ruledtabular inside longtable*"),
    "ruledtabular": Rule("WARNING", "aps",
                         'APS VIII.1: "REVTeX 4.2 provides the ruledtabular environment ... This environment should '
                         'be used whenever possible"', "table without ruledtabular"),
    # Bibliography
    "bibstyle-body": Rule("ERROR", "revtex",
                          'AG VIII.4: "\\bibliographystyle ... must appear in the preamble before the '
                          '\\begin{document} line in REVTeX 4.2"', "\\bibliographystyle after \\begin{document}"),
    "bibstyle-override": Rule("WARNING", "aps",
                              'SUM: "APS journal options select the proper default (apsrev or apsrmp)"; APS IV: '
                              '"References should be formatted ... according to the Physical Review Style Guide. '
                              'Note that using BibTeX automatically ensures this"',
                              "\\bibliographystyle overrides the APS default style"),
    "bibtex": Rule("WARNING", "aps", 'APS IV: "Authors are strongly encouraged to use BibTeX"',
                   "no \\bibliography{...}"),
    "bbl-inline": Rule("NOTE", "aps",
                       'APS IV: "current production processes require that the .bbl file be included directly into '
                       'the manuscript\'s main .tex file"',
                       "for an APS submission paste the .bbl into main.tex"),
}


# ---------------------------------------------------------------------------
# Reading the tree
# ---------------------------------------------------------------------------
COMMENT_RE = re.compile(r"(?<!\\)%.*$", re.M)
INPUT_RE = re.compile(r"\\(?:input|include)\{([^}]+)\}")
VERBATIM_RE = re.compile(r"\\begin\{(verbatim\*?|lstlisting|minted)\}.*?\\end\{\1\}", re.S)


@dataclass
class Source:
    path: Path
    rel: str
    text: str           # comments and verbatim blanked, line structure kept
    offset: int = 0     # start of the region of interest (e.g. body of main.tex)

    def line(self, pos: int) -> int:
        return self.text.count("\n", 0, pos) + 1

    def where(self, pos: int) -> str:
        return f"{self.rel}:{self.line(pos)}"


def blank(match: re.Match) -> str:
    return re.sub(r"[^\n]", " ", match.group(0))


def clean(text: str) -> str:
    text = COMMENT_RE.sub(lambda m: " " * len(m.group(0)), text)
    return VERBATIM_RE.sub(blank, text)


def read_tree(main: Path, root: Path) -> list[Source]:
    seen: set[Path] = set()
    out: list[Source] = []

    def add(path: Path) -> None:
        path = path.resolve()
        if path in seen or not path.is_file():
            return
        seen.add(path)
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            rel = path.as_posix()
        src = Source(path, rel, clean(path.read_text(encoding="utf-8")))
        out.append(src)
        for m in INPUT_RE.finditer(src.text):
            name = m.group(1).strip()
            if not name.endswith(".tex"):
                name += ".tex"
            add(main.parent / name)

    add(main)
    return out


def split_options(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [o.strip() for o in raw.replace("\n", " ").split(",") if o.strip()]


def braced(text: str, start: int) -> tuple[str, int]:
    """Content of the brace group that opens at text[start]."""
    depth = 0
    for i in range(start, len(text)):
        c = text[i]
        if c == "{" and (i == 0 or text[i - 1] != "\\"):
            depth += 1
        elif c == "}" and text[i - 1] != "\\":
            depth -= 1
            if depth == 0:
                return text[start + 1:i], i + 1
    return text[start + 1:], len(text)


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------
@dataclass
class Finding:
    rule: str
    details: list[str] = field(default_factory=list)
    locations: list[str] = field(default_factory=list)


class Report:
    def __init__(self, aps: bool) -> None:
        self.aps = aps
        self.findings: "OrderedDict[str, Finding]" = OrderedDict()

    def add(self, rule: str, where: str | None = None, detail: str | None = None) -> None:
        f = self.findings.setdefault(rule, Finding(rule))
        if where and where not in f.locations:
            f.locations.append(where)
        if detail and detail not in f.details:
            f.details.append(detail)

    def level(self, rule: str) -> str:
        r = RULES[rule]
        if r.level == "ERROR" and r.scope == "aps" and not self.aps:
            return "WARNING"
        return r.level

    def count(self, level: str) -> int:
        return sum(1 for k in self.findings if self.level(k) == level)

    def render(self) -> str:
        lines: list[str] = []
        for level in ("ERROR", "WARNING", "NOTE"):
            for key, f in self.findings.items():
                if self.level(key) != level:
                    continue
                r = RULES[key]
                tag = " [APS]" if r.scope == "aps" else ""
                if r.scope == "aps" and r.level == "ERROR" and not self.aps:
                    tag = " [APS; ERROR with --aps]"
                head = f"{level}{tag} {key}: {r.text}"
                if f.details:
                    head += " (" + ", ".join(f.details[:10]) + ")"
                lines.append(head)
                lines.append(f"    source: {r.cite}")
                if f.locations:
                    shown = ", ".join(f.locations[:MAX_LOCATIONS])
                    more = len(f.locations) - MAX_LOCATIONS
                    lines.append(f"    at: {shown}" + (f" (+{more} more)" if more > 0 else ""))
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
DOCUMENTCLASS_RE = re.compile(r"\\documentclass\s*(?:\[([^\]]*)\])?\s*\{([^}]+)\}", re.S)
USEPACKAGE_RE = re.compile(r"\\(?:usepackage|RequirePackage)\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}")
FLOAT_RE = re.compile(r"\\begin\{(figure|table)(\*?)\}(?:\s*\[([^\]]*)\])?(.*?)\\end\{\1\2\}", re.S)
XREF_RE = re.compile(
    r"(?<![\\\w])(Figs?\.|Figures?|Tables?|Tabs?\.|Eqs?\.|Equations?|Secs?\.|Sections?)"
    r"(?:~|\s|\\,|\\ )*\(?(\d+|[IVX]+\b)"
)


def check(latex_dir: Path, aps: bool) -> Report:
    report = Report(aps)
    main = latex_dir / "main.tex"
    if not main.is_file():
        raise SystemExit(f"missing {main}")
    sources = read_tree(main, latex_dir)
    top = sources[0]
    text = top.text

    begin = text.find("\\begin{document}")
    end = text.find("\\end{document}")
    if begin < 0 or end < 0:
        report.add("begin-document", top.rel)
        begin = begin if begin >= 0 else len(text)
    preamble = text[:begin]

    # --- document class -------------------------------------------------
    dc = DOCUMENTCLASS_RE.search(preamble)
    options: list[str] = []
    if not dc or dc.group(2).strip() != "revtex4-2":
        report.add("class", top.where(dc.start()) if dc else top.rel,
                   dc.group(2).strip() if dc else "no \\documentclass")
    if dc:
        options = [o.lower() for o in split_options(dc.group(1))]
    opts = set(options)
    where_dc = top.where(dc.start()) if dc else top.rel
    if dc and dc.group(2).strip() == "revtex4-2":
        for o in options:
            if o not in KNOWN_OPTIONS:
                report.add("option-unknown", where_dc, o)
        if not opts & JOURNAL_OPTIONS:
            report.add("option-journal", where_dc)
        if not opts & LAYOUT_OPTIONS:
            report.add("option-layout", where_dc)
        society_aps = "aps" in opts or not opts & SOCIETY_OPTIONS
        paper = opts & PAPER_OPTIONS
        if society_aps and paper and "letterpaper" not in paper:
            report.add("option-paper", where_dc, ", ".join(sorted(paper)))
        if "longbibliography" in opts:
            report.add("option-longbib", where_dc)

    # --- packages ---------------------------------------------------------
    packages: dict[str, str] = {}
    for m in USEPACKAGE_RE.finditer(preamble):
        for p in split_options(m.group(1)):
            packages.setdefault(p, top.where(m.start()))
    for p, where in packages.items():
        if p in CLASHING_PACKAGES:
            report.add("pkg-clash", where, f"{p}: {CLASHING_PACKAGES[p]}")
        if p == "float":
            report.add("pkg-float", where)
        if p == "lineno":
            report.add("pkg-lineno", where)
        if p in ("amsthm", "amsextra"):
            report.add("ams-exceptions", where, p)
    m = re.search(r"\\newfloat\b", preamble)
    if m:
        report.add("newfloat-preamble", top.where(m.start()))

    # --- whole tree -------------------------------------------------------
    def scan(pattern: str, rule: str, detail=None, flags=0, region="all"):
        rx = re.compile(pattern, flags)
        for src in sources:
            t = src.text
            lo, hi = 0, len(t)
            if src is top and region == "body":
                lo = begin
            if src is top and region == "preamble":
                hi = begin
            elif src is not top and region == "preamble":
                continue
            for mm in rx.finditer(t, lo, hi):
                d = detail(mm) if callable(detail) else detail
                report.add(rule, src.where(mm.start()), d)

    all_text = "\n".join(s.text for s in sources)

    if re.search(r"\\bm\s*\{", all_text) and "bm" not in packages:
        scan(r"\\bm\s*\{", "bm-missing")
    if re.search(r"\\begin\{longtable\*?\}", all_text) and "longtable" not in packages:
        scan(r"\\begin\{longtable\*?\}", "longtable-missing")
    if "\\includegraphics" in all_text and not {"graphics", "graphicx"} & set(packages):
        scan(r"\\includegraphics", "graphics-missing")
    if re.search(r"\\math(bb|frak)\b", all_text) and not (
            {"amsfonts", "amssymb"} & opts or {"amsfonts", "amssymb"} & set(packages)):
        scan(r"\\math(?:bb|frak)\b", "amsfonts-missing")

    # --- front matter -------------------------------------------------------
    body = text[begin:]
    mt = body.find("\\maketitle")
    if "\\title" not in body:
        report.add("title", top.rel)
    if not re.search(r"\\author\b", body):
        report.add("author", top.rel)
    if mt < 0:
        report.add("maketitle", top.rel)
    else:
        mt_abs = begin + mt
        front = text[begin:mt_abs]
        names = "|".join(FRONT_MATTER_MACROS)
        for src in sources:
            lo = mt_abs if src is top else 0
            for mm in re.finditer(rf"\\({names})\b|\\begin\{{abstract\}}", src.text[lo:]):
                report.add("after-maketitle", src.where(lo + mm.start()),
                           mm.group(0).lstrip("\\"))
        for mm in re.finditer(r"\\thanks\s*\{", front):
            content, _ = braced(front, mm.end() - 1)
            if "@" in content or re.search(r"https?://|www\.", content):
                report.add("thanks-misuse", top.where(begin + mm.start()))
        for mm in re.finditer(r"\\footnote\b", front):
            report.add("frontmatter-footnote", top.where(begin + mm.start()))
        for mm in re.finditer(r"\\(author|affiliation)\s*\{", front):
            content, _ = braced(front, mm.end() - 1)
            if re.search(r"\^|\\textsuperscript", content):
                report.add("manual-superscript", top.where(begin + mm.start()), mm.group(1))
        for mm in re.finditer(r"\\centering\b|\\begin\{center\}", front):
            report.add("frontmatter-centering", top.where(begin + mm.start()))
    scan(r"\\section\*?\s*\{\s*Abstract\s*\}", "abstract-env", flags=re.I, region="body")

    # --- body ---------------------------------------------------------------
    scan(r"\\(part|chapter|subparagraph)\b", "sectioning", detail=lambda m: m.group(1), region="body")
    scan(XREF_RE.pattern, "manual-xref", detail=lambda m: m.group(0).replace("~", " "), region="body")
    scan(r"\\section\*?\s*\{\s*Acknowledg", "ack-env", region="body")
    scan(r"\\(newcounter|setcounter|addtocounter|stepcounter|refstepcounter)\b", "counters",
         detail=lambda m: m.group(1))
    scan(r"\\(newfont|fontfamily|fontseries|fontshape|selectfont|usefont|symbol)\b", "font-decl",
         detail=lambda m: m.group(1))
    scan(r"\\(rm|it|bf|sl|sc|sf|tt|cal|mit)(?![A-Za-z@])", "old-fonts", detail=lambda m: m.group(1),
         region="body")
    scan(r"\\begin\{(list|trivlist)\}", "lists", detail=lambda m: m.group(1))
    scan(r"\\(newenvironment|renewenvironment)\b", "newenvironment", detail=lambda m: m.group(1))
    scan(r"\\(raisebox|parbox|rulebox|framebox|mbox|fbox|savebox|newsavebox|sbox|usebox|rule)(?![A-Za-z@])"
         r"|\\begin\{(minipage|lrbox)\}", "boxes", detail=lambda m: m.group(1) or m.group(2))
    scan(r"\\(marginpar|marginparwidth|marginparsep|marginparpush)(?![A-Za-z@])", "marginpar",
         detail=lambda m: m.group(1))
    scan(r"\\(def|edef|gdef)(?![A-Za-z@])", "low-level-def", detail=lambda m: m.group(1))
    scan(r"\\(genfrac|boxed|smash)(?![A-Za-z@])", "ams-exceptions", detail=lambda m: m.group(1))
    scan(r"\\begin\{picture\}", "picture")
    scan(r"(?<!\\url\{)(?<!\\href\{)https?://", "url", region="body")
    scan(r'(?<![\\"])"(?=[A-Za-z])', "quotes", region="body")
    # \bibliographystyle
    for src in sources:
        lo = begin if src is top else 0
        for mm in re.finditer(r"\\bibliographystyle\b", src.text[lo:]):
            report.add("bibstyle-body", src.where(lo + mm.start()))
    mm = re.search(r"\\bibliographystyle\s*\{([^}]*)\}", preamble)
    if mm and ("aps" in opts or not opts & SOCIETY_OPTIONS) and \
            mm.group(1).strip() not in ("apsrev4-2", "apsrmp4-2"):
        report.add("bibstyle-override", top.where(mm.start()), mm.group(1).strip())
    if not re.search(r"\\bibliography\s*\{", all_text):
        report.add("bibtex", top.rel)
    else:
        report.add("bbl-inline")

    # --- floats -------------------------------------------------------------
    for src in sources:
        t = src.text
        # footnotemark/footnotetext outside tables
        table_spans = [(m.start(), m.end()) for m in
                       re.finditer(r"\\begin\{(table|longtable)\*?\}.*?\\end\{\1\*?\}", t, re.S)]
        for mm in re.finditer(r"\\footnote(mark|text)\b", t):
            if not any(a <= mm.start() < b for a, b in table_spans):
                report.add("custom-footnotes", src.where(mm.start()))
        for mm in FLOAT_RE.finditer(t):
            kind, star, placement, inner = mm.group(1), mm.group(2), mm.group(3), mm.group(4)
            where = src.where(mm.start())
            if placement is not None:
                bad = set(placement.replace(" ", "")) - set("htbp!H")
                if bad:
                    report.add("placement", where, f"[{placement}]")
            if re.search(r"\\centering\b|\\begin\{center\}", inner):
                report.add("float-centering", where, kind + star)
            caps = []
            for cm in re.finditer(r"\\caption\s*(?:\[[^\]]*\])?\s*\{", inner):
                _, cend = braced(inner, cm.end() - 1)
                caps.append((cm.start(), cend))
            for lm in re.finditer(r"\\label\s*\{", inner):
                if not any(a <= lm.start() < b for a, b in caps):
                    # panel labels inside a nested minipage/panel are not float labels
                    report.add("label-in-caption", where, kind + star)
                    break
            if kind == "table" and "tabular" in inner and "ruledtabular" not in inner:
                report.add("ruledtabular", where)
        for mm in re.finditer(r"\\begin\{widetext\}(.*?)\\end\{widetext\}", t, re.S):
            if re.search(r"\\begin\{(figure|table)\}", mm.group(1)):
                report.add("widetext-float", src.where(mm.start()))
        for mm in re.finditer(r"\\begin\{longtable\*\}(.*?)\\end\{longtable\*\}", t, re.S):
            if "ruledtabular" in mm.group(1):
                report.add("longtable-ruled", src.where(mm.start()))
        for mm in re.finditer(r"\\(?:def\\[A-Za-z@]+|(?:re)?newcommand\*?\s*\{?\\[A-Za-z@]+\}?)[^\n]*?"
                              r"\\(begin|end)\{(figure|table)\*?\}", t):
            report.add("float-shortcut", src.where(mm.start()))

    if "float-shortcut" in report.findings and not {"endfloats", "endfloats*"} & opts:
        # AG XI ties the prohibition to the endfloats option.
        del report.findings["float-shortcut"]

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--latex", type=Path, default=DEFAULT_LATEX,
                        help="LaTeX root containing main.tex (default: versions/V2/latex)")
    parser.add_argument("--aps", action="store_true",
                        help="treat APS Author Guide 'must / not allowed' markup rules as errors "
                             "(submission to an APS journal)")
    args = parser.parse_args(argv)
    latex_dir = args.latex if args.latex.is_absolute() else ROOT / args.latex

    report = check(latex_dir, args.aps)
    print(f"check-revtex: {latex_dir}"
          f" (mode: {'APS submission' if args.aps else 'REVTeX 4.2; APS markup rules as warnings'})")
    out = report.render()
    if out:
        print(out)
    e, w, n = report.count("ERROR"), report.count("WARNING"), report.count("NOTE")
    print(f"\n{e} error rule(s), {w} warning rule(s), {n} note(s)")
    return 1 if e else 0


if __name__ == "__main__":
    sys.exit(main())
