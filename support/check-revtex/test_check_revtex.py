"""Tests for check_revtex.py: each rule fires on a minimal example.

Run: python support/check-revtex/test_check_revtex.py
"""

import tempfile
import unittest
from pathlib import Path

import check_revtex as cr

GOOD = r"""\documentclass[aps,pra,preprint,letterpaper,amsmath,amssymb,floatfix]{revtex4-2}
\usepackage{graphicx}
\begin{document}
\title{T}
\author{A. Author}
\affiliation{Institute}
\begin{abstract}
Text.
\end{abstract}
\maketitle
\section{\label{sec:a}Intro}
See Fig.~\ref{fig:a} and Sec.~\ref{sec:a}.
\begin{figure}[H]
\includegraphics{a}
\caption{\label{fig:a}Caption.}
\end{figure}
\begin{table}[htbp]
\caption{\label{tab:a}Table.}
\begin{ruledtabular}
\begin{tabular}{ll} a & b \\ \end{tabular}
\end{ruledtabular}
\end{table}
\begin{acknowledgments}
Thanks.
\end{acknowledgments}
\bibliography{refs}
\end{document}
"""


def run(tex: str, aps: bool = False) -> cr.Report:
    with tempfile.TemporaryDirectory() as d:
        Path(d, "main.tex").write_text(tex, encoding="utf-8")
        return cr.check(Path(d), aps)


def levels(rep: cr.Report) -> dict:
    return {k: rep.level(k) for k in rep.findings}


class Rules(unittest.TestCase):
    def test_good_document_has_no_errors_or_warnings(self):
        rep = run(GOOD)
        self.assertEqual(rep.count("ERROR"), 0, rep.render())
        self.assertEqual(rep.count("WARNING"), 0, rep.render())

    def test_H_placement_is_not_an_error(self):
        self.assertNotIn("placement", run(GOOD).findings)

    def test_bad_placement(self):
        rep = run(GOOD.replace("[htbp]", "[htx]"))
        self.assertEqual(levels(rep)["placement"], "ERROR")

    def test_class(self):
        self.assertEqual(levels(run(GOOD.replace("revtex4-2", "article")))["class"], "ERROR")

    def test_a4paper_is_warning(self):
        rep = run(GOOD.replace("letterpaper", "a4paper"))
        self.assertEqual(levels(rep)["option-paper"], "WARNING")

    def test_unknown_option(self):
        rep = run(GOOD.replace("floatfix", "foo"))
        self.assertEqual(levels(rep)["option-unknown"], "WARNING")

    def test_clashing_package(self):
        rep = run(GOOD.replace(r"\usepackage{graphicx}", r"\usepackage{graphicx}\usepackage{cite}"))
        self.assertEqual(levels(rep)["pkg-clash"], "ERROR")

    def test_float_and_placeins(self):
        rep = run(GOOD.replace(r"\usepackage{graphicx}",
                               r"\usepackage{graphicx}\usepackage{float}\usepackage{placeins}"))
        self.assertEqual(levels(rep), {"pkg-float": "WARNING", "bbl-inline": "NOTE"})

    def test_bibliographystyle_in_body(self):
        rep = run(GOOD.replace(r"\bibliography{refs}", "\\bibliographystyle{plain}\n\\bibliography{refs}"))
        self.assertEqual(levels(rep)["bibstyle-body"], "ERROR")

    def test_bibliographystyle_in_preamble_is_allowed(self):
        rep = run(GOOD.replace(r"\begin{document}", "\\bibliographystyle{apsrev4-2}\n\\begin{document}"))
        self.assertNotIn("bibstyle-body", rep.findings)
        self.assertNotIn("bibstyle-override", rep.findings)

    def test_abstract_after_maketitle(self):
        tex = GOOD.replace("\\begin{abstract}\nText.\n\\end{abstract}\n\\maketitle",
                           "\\maketitle\n\\begin{abstract}\nText.\n\\end{abstract}")
        self.assertEqual(levels(run(tex))["after-maketitle"], "ERROR")

    def test_manual_xref_is_aps(self):
        tex = GOOD.replace(r"Sec.~\ref{sec:a}", "Section IV")
        self.assertEqual(levels(run(tex))["manual-xref"], "WARNING")
        self.assertEqual(levels(run(tex, aps=True))["manual-xref"], "ERROR")

    def test_label_outside_caption(self):
        tex = GOOD.replace(r"\caption{\label{fig:a}Caption.}", r"\caption{Caption.}\label{fig:a}")
        self.assertEqual(levels(run(tex))["label-in-caption"], "WARNING")

    def test_centering_in_float(self):
        tex = GOOD.replace(r"\includegraphics{a}", "\\centering\n\\includegraphics{a}")
        self.assertEqual(levels(run(tex))["float-centering"], "WARNING")

    def test_bm_without_package(self):
        tex = GOOD.replace("Text.", r"$\bm{x}$")
        self.assertEqual(levels(run(tex))["bm-missing"], "ERROR")

    def test_longtable_star_with_ruledtabular(self):
        tex = GOOD.replace(r"\usepackage{graphicx}", r"\usepackage{graphicx}\usepackage{longtable}").replace(
            r"\begin{acknowledgments}",
            "\\begin{longtable*}{ll}\n\\begin{ruledtabular}\\end{ruledtabular}\n\\end{longtable*}\n"
            "\\begin{acknowledgments}")
        self.assertEqual(levels(run(tex))["longtable-ruled"], "ERROR")

    def test_comments_are_ignored(self):
        tex = GOOD.replace(r"\usepackage{graphicx}", "\\usepackage{graphicx}\n% \\usepackage{cite}")
        self.assertNotIn("pkg-clash", run(tex).findings)


if __name__ == "__main__":
    unittest.main()
