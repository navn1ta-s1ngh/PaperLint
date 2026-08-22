"""Generates the real ``.docx`` fixtures parser and rule-engine tests run
against.

Run from anywhere with the engine's dev dependencies installed:

    python packages/engine/tests/fixtures/generate_fixtures.py

Deterministic and byte-stable: fixed text content every run, and every
saved file's zip-entry timestamps are pinned (see ``_pin_zip_timestamps``)
-- python-docx otherwise stamps each part with the current time via
``zipfile``, which would make every regeneration produce a different
file despite identical logical content. (python-docx's own default
core-properties ``created``/``modified`` timestamps come from its
built-in template and are already fixed without any help here.)

No Pillow: the engine's dependency set is intentionally just
python-docx/lxml/PyYAML/pytest (spec §11), and python-docx doesn't need
Pillow to embed an image -- it has its own lightweight PNG header
reader. ``_minimal_png`` below hand-builds a tiny valid PNG with only
``struct``/``zlib`` (stdlib) so this script doesn't need a new
dependency just to give the parser something to find.
"""

from __future__ import annotations

import struct
import zipfile
import zlib
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

FIXTURES_DIR = Path(__file__).parent
EXAMPLES_DIR = Path(__file__).resolve().parents[4] / "examples"
_FIXED_ZIP_TIMESTAMP = (1980, 1, 1, 0, 0, 0)


def _pin_zip_timestamps(path: Path) -> None:
    with zipfile.ZipFile(path, "r") as src:
        entries = [(info, src.read(info.filename)) for info in src.infolist()]

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as dst:
        for info, data in entries:
            info.date_time = _FIXED_ZIP_TIMESTAMP
            dst.writestr(info, data)


def _save(doc: Document, path: Path) -> None:
    doc.save(path)
    _pin_zip_timestamps(path)


def _minimal_png(
    width: int = 8, height: int = 8, rgb: tuple[int, int, int] = (176, 48, 48)
) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data)
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    signature = b"\x89PNG\r\n\x1a\n"
    # 8-bit truecolor (RGB), no interlace
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    row = bytes(rgb) * width
    raw = b"".join(b"\x00" + row for _ in range(height))  # filter type 0 per scanline
    idat = zlib.compress(raw)
    return signature + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def _add_picture(doc: Document) -> None:
    png_path = FIXTURES_DIR / "_tmp_fixture_image.png"
    png_path.write_bytes(_minimal_png())
    doc.add_picture(str(png_path), width=Inches(2))
    png_path.unlink()


def _add_table(doc: Document, header: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(header))
    for col, text in enumerate(header):
        table.cell(0, col).text = text
    for row_idx, row in enumerate(rows, start=1):
        for col, text in enumerate(row):
            table.cell(row_idx, col).text = text


def _formatted_paragraph(
    doc: Document,
    text: str,
    *,
    font: str | None = None,
    size_pt: float | None = None,
    alignment: WD_ALIGN_PARAGRAPH | None = None,
    line_spacing: float | None = None,
):
    """A paragraph with explicit run/paragraph formatting set -- used
    where a fixture needs to exercise ``formatting_property`` (either
    confirming a correct value, or deliberately setting a wrong one).
    Paragraphs added via the plain ``doc.add_paragraph(text)`` elsewhere
    in this script leave formatting unset on purpose, relying on
    ``formatting_property``'s documented "skip if unset" behaviour
    (``checks/formatting_property.py``) -- most real body text in a
    real document is unstyled at the run level too.
    """

    p = doc.add_paragraph()
    if alignment is not None:
        p.alignment = alignment
    if line_spacing is not None:
        p.paragraph_format.line_spacing = line_spacing
    run = p.add_run(text)
    if font is not None:
        run.font.name = font
    if size_pt is not None:
        run.font.size = Pt(size_pt)
    return p


def _controlled_word_paragraph(word_count: int) -> str:
    """A paragraph of exactly ``word_count`` words, by construction --
    used so an abstract's length is exact and doesn't depend on anyone
    counting words in a paragraph by eye.
    """

    return " ".join(f"word{i}" for i in range(1, word_count + 1))


# --------------------------------------------------------------------------
# Phase 1A fixtures (parser only) -- unchanged content, only now routed
# through _save() for byte-stable output.
# --------------------------------------------------------------------------


def build_basic_document(path: Path) -> None:
    """Minimal document: title, one heading, two plain paragraphs. No
    images, tables, or references -- exercises the parser's baseline
    path without any of the heuristic classification steps.
    """

    doc = Document()
    doc.add_paragraph("Notes on a Short Test Document", style="Title")
    doc.add_paragraph("Overview", style="Heading 1")
    doc.add_paragraph(
        "This document exists only to exercise the parser's baseline path: "
        "a title, a single heading, and two ordinary paragraphs."
    )
    doc.add_paragraph("It intentionally contains no figures, tables, or references.")
    _save(doc, path)


def build_structured_paper(path: Path) -> None:
    """A synthetic paper exercising every block type the parser handles:
    title, multiple heading levels, mixed-formatting runs, a figure with
    a caption below it, a table with a caption above it, and a
    references section with several entries. See fixtures/README.md for
    the exact inventory this test suite asserts against.
    """

    doc = Document()

    doc.add_paragraph("A Study of Synthetic Fixtures for Deterministic Parsing", style="Title")

    doc.add_paragraph("Abstract", style="Heading 1")
    doc.add_paragraph(
        "This paper describes a small synthetic manuscript built only to "
        "give the PaperLint parser real structure to extract and verify "
        "against, covering headings, figures, tables, and references."
    )

    doc.add_paragraph("1. Introduction", style="Heading 1")
    intro = doc.add_paragraph()
    intro.add_run("This introduction contains a ")
    bold_run = intro.add_run("bold")
    bold_run.bold = True
    intro.add_run(" phrase and an ")
    italic_run = intro.add_run("italic")
    italic_run.italic = True
    intro.add_run(" phrase, to exercise run-level formatting extraction.")

    doc.add_paragraph("2. Methods", style="Heading 1")
    doc.add_paragraph("2.1 Dataset", style="Heading 2")
    doc.add_paragraph("The dataset section describes where the synthetic data came from.")
    doc.add_paragraph("2.2 Training", style="Heading 2")
    doc.add_paragraph("The training section describes how the synthetic model was trained.")

    _add_picture(doc)
    doc.add_paragraph("Figure 1: Training loss over epochs.")

    doc.add_paragraph("Table 1: Hyperparameters used in training.")
    _add_table(
        doc,
        header=["Hyperparameter", "Value", "Notes"],
        rows=[["Learning rate", "0.001", "constant"], ["Batch size", "32", "fixed"]],
    )

    doc.add_paragraph("3. Conclusion", style="Heading 1")
    doc.add_paragraph("The conclusion section summarizes the synthetic findings.")

    doc.add_paragraph("References", style="Heading 1")
    doc.add_paragraph('[1] A. Author, "A Paper About Nothing in Particular," J. Fixtures, 2020.')
    doc.add_paragraph(
        '[2] B. Writer and C. Coauthor, "Another Synthetic Reference," Proc. Fixture Conf., 2021.'
    )
    doc.add_paragraph(
        '[3] D. Contributor, "A Third Reference for Good Measure," Fixture Reports, 2022.'
    )

    _save(doc, path)


# --------------------------------------------------------------------------
# Phase 1C fixtures (rule engine) -- ieee-valid/ieee-invalid extended
# well beyond Phase 1B's abstract-length-only versions; elsevier-valid/
# elsevier-invalid are new. Every intentional violation in the
# *-invalid builders is comment-tagged with the rule id it trips (see
# specs/ieee-conference.yaml, specs/elsevier-generic.yaml).
# --------------------------------------------------------------------------


def build_ieee_valid_paper(path: Path) -> None:
    """Trips none of specs/ieee-conference.yaml's 25 executing rules.
    Every element a rule checks is present, correctly formed, and
    internally consistent -- see the inline comments below for which
    rule each element satisfies.
    """

    doc = Document()

    doc.add_paragraph(
        "An IEEE-Shaped Paper With a Fully Valid Structure and Complete Rule Coverage",
        style="Title",
    )
    # non-empty title -> satisfies IEEE-TITLE-001

    doc.add_paragraph("Abstract", style="Heading 1")
    # "Abstract" excluded from IEEE-HEAD-NUM-001 by params.exclude -- real
    # IEEE papers conventionally leave it unnumbered even though every
    # other level-1 heading here is
    _formatted_paragraph(
        doc,
        _controlled_word_paragraph(200),
        font="Times New Roman",
        size_pt=10,
        alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
        line_spacing=1.0,
    )
    # 200 words, inside [150, 250] -> satisfies IEEE-ABS-001
    # heading + non-empty content -> satisfies IEEE-SEC-ABSTRACT
    # Times New Roman/10pt/justified/single-spaced -> satisfies
    # IEEE-FMT-FONT-001, IEEE-FMT-SIZE-001, IEEE-FMT-ABSTRACT-ALIGN-001,
    # IEEE-FMT-LINESPACING-001 for this paragraph specifically

    doc.add_paragraph("Index Terms", style="Heading 1")
    doc.add_paragraph("deterministic linting, document parsing, formatting validation")
    # heading + non-empty content -> satisfies IEEE-SEC-KEYWORDS
    # (also excluded from IEEE-HEAD-NUM-001, same reasoning as Abstract)

    doc.add_paragraph("I. Introduction", style="Heading 1")
    _formatted_paragraph(
        doc,
        "Prior work established relevant baselines [1] for this task, and "
        "subsequent studies [2] extended the approach to new domains.",
        font="Times New Roman",
        size_pt=10,
        line_spacing=1.0,
    )
    # heading + non-empty content -> satisfies IEEE-SEC-INTRODUCTION
    # "I." numbering -> contributes to IEEE-HEAD-NUM-001
    # "[1]"/"[2]" are numeric citations first-occurring in ascending
    # order -> contributes to IEEE-CIT-ORDER-001, IEEE-CIT-UNDEFINED-001
    # no author-year-style citation anywhere -> satisfies IEEE-CIT-FORMAT-001

    doc.add_paragraph("II. Related Work", style="Heading 1")
    doc.add_paragraph("Related efforts established a third baseline [3] this paper builds on.")
    # "II." numbering, "Related Work" position in the order list after
    # "Introduction" -> contributes to IEEE-HEAD-NUM-001, IEEE-SEC-ORDER-001
    # "[3]" continues the ascending citation sequence (1, 2, 3)

    doc.add_paragraph("III. Methods", style="Heading 1")
    doc.add_paragraph("Dataset", style="Heading 2")
    # H1 -> H2, a skip of 1 (<= max_level_skip) -> satisfies IEEE-HEAD-001
    doc.add_paragraph("The dataset section builds on established practices for data collection.")

    doc.add_paragraph("IV. Results", style="Heading 1")
    doc.add_paragraph(
        "Figure 1 shows the model architecture, and Table 1 summarizes the "
        "hyperparameters used to produce it."
    )
    # "Figure 1"/"Table 1" mentioned in body text -> satisfies
    # IEEE-XREF-FIG-001, IEEE-XREF-TBL-001

    _add_picture(doc)
    doc.add_paragraph("Figure 1: Model architecture overview.")
    # figure has a caption at all -> satisfies IEEE-FIG-PRESENT-001
    # caption immediately follows the figure -> position "below" ->
    # satisfies IEEE-FIG-CAP-001 (required: below)

    doc.add_paragraph("Table 1: Hyperparameters used in the experiments.")
    _add_table(
        doc,
        header=["Hyperparameter", "Value"],
        rows=[["Learning rate", "0.001"], ["Batch size", "32"]],
    )
    # table has a caption at all -> satisfies IEEE-TBL-PRESENT-001
    # caption immediately precedes the table -> position "above" ->
    # satisfies IEEE-TBL-CAP-001 (required: above)

    doc.add_paragraph("V. Conclusion", style="Heading 1")
    doc.add_paragraph(
        "This paper summarized a valid IEEE-shaped structure with no rule violations."
    )
    # heading + non-empty content -> satisfies IEEE-SEC-CONCLUSION
    # "Abstract, Introduction, Related Work, Methods, Results, Conclusion"
    # all in that relative order -> satisfies IEEE-SEC-ORDER-001

    doc.add_paragraph("References", style="Heading 1")
    # "References" also excluded from IEEE-HEAD-NUM-001 -- conventionally
    # unnumbered even in a numbered-section IEEE paper
    doc.add_paragraph(
        '[1] A. Author, "A Reference Cited in the Introduction," J. Fixtures, '
        "2020. doi:10.1000/aaa111"
    )
    doc.add_paragraph(
        '[2] B. Writer, "A Second Reference Cited in the Introduction," '
        "Proc. Fixture Conf., 2021. doi:10.1000/bbb222"
    )
    doc.add_paragraph(
        '[3] C. Contributor, "A Third Reference Cited in Related Work," '
        "Fixture Reports, 2022. doi:10.1000/ccc333"
    )
    # heading + non-empty content -> satisfies IEEE-SEC-REFERENCES
    # every reference (1, 2, 3) is cited above, and every in-text
    # citation (1, 2, 3) matches a reference -> satisfies
    # IEEE-CIT-UNCITED-001 and IEEE-CIT-UNDEFINED-001
    # every reference has a year and a doi -> satisfies IEEE-REF-FIELDS-001

    _save(doc, path)


def build_ieee_invalid_paper(path: Path) -> None:
    """Trips a majority of specs/ieee-conference.yaml's 25 executing
    rules, each tagged with the rule id it's designed for in an inline
    comment. A handful are deliberately left satisfied (title, abstract
    presence, references presence, index terms) so this fixture also
    demonstrates that a document can fail some rules while cleanly
    passing others -- a lint run isn't pass/fail, it's a list.
    """

    doc = Document()

    doc.add_paragraph("An IEEE-Shaped Paper With Multiple Structural Violations", style="Title")

    doc.add_paragraph("Abstract", style="Heading 1")
    doc.add_paragraph(_controlled_word_paragraph(50))
    # 50 words < 150-word minimum -> trips IEEE-ABS-001
    # left unformatted (font/size/alignment/line-spacing all unset) --
    # formatting_property skips unset values, so this deliberately does
    # NOT trip the formatting rules; see IEEE-FMT-* below for what does

    # Index Terms omitted entirely -> trips IEEE-SEC-KEYWORDS

    # Introduction section omitted entirely -> trips IEEE-SEC-INTRODUCTION
    # (missing, not merely empty)

    doc.add_paragraph("Related Work", style="Heading 1")
    # unnumbered ("Related Work", not "II. Related Work") -> trips
    # IEEE-HEAD-NUM-001. Also appears before any recognized-and-matched
    # "Introduction" in the order list is seen at all in this fixture
    # (Introduction is missing), so it does not itself trip
    # IEEE-SEC-ORDER-001 -- that check only flags *relative* ordering
    # among sections that are present, per its own docstring.
    _formatted_paragraph(
        doc,
        "Prior work established a baseline approach [1] for this task, though "
        "some researchers (Smith, 2020) have proposed alternative methods "
        "worth comparing against.",
        font="Arial",
        size_pt=12,
    )
    # "(Smith, 2020)" is an author-year citation in an IEEE (numeric-style)
    # paper -> trips IEEE-CIT-FORMAT-001. "[1]" here is a legitimate
    # citation of reference [1] below, not itself a violation.
    # Arial/12pt (not Times New Roman/10pt) -> trips IEEE-FMT-FONT-001,
    # IEEE-FMT-SIZE-001

    doc.add_paragraph("Dataset Details", style="Heading 3")
    # H1 (Related Work) -> H3 with no H2 in between, a skip of 2 -> trips
    # IEEE-HEAD-001 (max_level_skip: 1)
    doc.add_paragraph(
        "This subsection references prior findings [47] that do not "
        "correspond to any entry in the reference list. A further citation "
        "[9] appears immediately afterward, out of ascending order."
    )
    # "[47]" and "[9]" both match no reference -> each trips
    # IEEE-CIT-UNDEFINED-001. First-occurrence order becomes 1, 47, 9 --
    # "9" appearing after "47" (a smaller number appearing later) breaks
    # ascending order -> trips IEEE-CIT-ORDER-001. Reference [2] below is
    # never mentioned anywhere in body text at all -> stays cleanly
    # uncited, trips IEEE-CIT-UNCITED-001

    doc.add_paragraph("Figure 1: Model architecture overview.")
    _add_picture(doc)
    # caption precedes the figure -> position "above", but
    # IEEE-FIG-CAP-001 requires "below" -> trips IEEE-FIG-CAP-001
    # (the figure does have *a* caption, so IEEE-FIG-PRESENT-001 passes)

    _add_table(
        doc,
        header=["Hyperparameter", "Value"],
        rows=[["Learning rate", "0.001"], ["Batch size", "32"]],
    )
    doc.add_paragraph("Table 1: Hyperparameters used in the experiments.")
    # caption follows the table -> position "below", but
    # IEEE-TBL-CAP-001 requires "above" -> trips IEEE-TBL-CAP-001

    _add_picture(doc)
    # a second figure with no caption paragraph anywhere nearby -> trips
    # IEEE-FIG-PRESENT-001. Never mentioned in body text either -> trips
    # IEEE-XREF-FIG-001. Table 1 is never mentioned in body text at all ->
    # trips IEEE-XREF-TBL-001.

    doc.add_paragraph("Conclusion", style="Heading 1")
    # heading present but immediately followed by References, with no
    # paragraph in between -> trips IEEE-SEC-CONCLUSION (empty, not
    # missing -- the heading itself is there)

    doc.add_paragraph("References", style="Heading 1")
    doc.add_paragraph('[1] A. Author, "A Reference Cited in Related Work," J. Fixtures, 2020.')
    doc.add_paragraph('[2] B. Writer, "A Reference Never Cited Anywhere," Proc. Fixture Conf.')
    # reference [2] has no matching in-text citation -> trips
    # IEEE-CIT-UNCITED-001. Reference [2] also has no publication year at
    # all -> trips IEEE-REF-FIELDS-001 (and has no doi either, but that's
    # optional_warn -- see the golden file for the resulting warning)

    _save(doc, path)


def build_elsevier_valid_paper(path: Path) -> None:
    """Trips none of specs/elsevier-generic.yaml's 15 executing rules."""

    doc = Document()

    doc.add_paragraph("An Elsevier-Shaped Paper With a Fully Valid Structure", style="Title")
    # non-empty title -> satisfies ELS-TITLE-001

    doc.add_paragraph("Abstract", style="Heading 1")
    # excluded from ELS-HEAD-NUM-001 by params.exclude
    doc.add_paragraph(_controlled_word_paragraph(200))
    # 200 words, inside [100, 300] -> satisfies ELS-ABS-001

    doc.add_paragraph("Keywords", style="Heading 1")
    # excluded from ELS-HEAD-NUM-001 by params.exclude
    doc.add_paragraph("deterministic linting, document parsing, citation matching")

    doc.add_paragraph("1. Introduction", style="Heading 1")
    _formatted_paragraph(
        doc,
        "Prior work (Smith, 2020) established relevant baselines, and "
        "subsequent studies (Jones and Lee, 2021) extended the approach.",
        font="Times New Roman",
        size_pt=10,
    )
    # both citations use author-year style, matching this template ->
    # satisfies ELS-CIT-FORMAT-001. Both references below are cited, and
    # both citations match a reference -> satisfies ELS-CIT-UNCITED-001,
    # ELS-CIT-UNDEFINED-001. Times New Roman/10pt -> satisfies
    # ELS-FMT-FONT-001. "1." numbering -> satisfies ELS-HEAD-NUM-001

    _add_picture(doc)
    doc.add_paragraph("Figure 1: Model architecture overview.")
    # figure has a caption, positioned below -> satisfies
    # ELS-FIG-PRESENT-001, ELS-FIG-CAP-001

    doc.add_paragraph("Table 1: Hyperparameters used in the experiments.")
    _add_table(
        doc,
        header=["Hyperparameter", "Value"],
        rows=[["Learning rate", "0.001"], ["Batch size", "32"]],
    )
    # caption positioned above -> satisfies ELS-TBL-CAP-001

    doc.add_paragraph("2. Conclusion", style="Heading 1")
    doc.add_paragraph(
        "This paper summarized a valid Elsevier-shaped structure with no rule violations."
    )
    # heading + non-empty content -> satisfies ELS-SEC-CONCLUSION

    doc.add_paragraph("References", style="Heading 1")
    # excluded from ELS-HEAD-NUM-001 by params.exclude
    doc.add_paragraph("Smith, J. (2020). A paper about baselines. Journal. doi:10.1000/aaa111")
    doc.add_paragraph(
        "Jones, A. and Lee, B. (2021). An extension of the approach. Journal. doi:10.1000/bbb222"
    )
    # every reference has a year and a doi -> satisfies ELS-REF-FIELDS-001

    _save(doc, path)


def build_elsevier_invalid_paper(path: Path) -> None:
    """Trips a majority of specs/elsevier-generic.yaml's 15 executing rules."""

    doc = Document()

    doc.add_paragraph("An Elsevier-Shaped Paper With Structural Violations", style="Title")

    doc.add_paragraph("Abstract", style="Heading 1")
    doc.add_paragraph(_controlled_word_paragraph(50))
    # 50 words < 100-word minimum -> trips ELS-ABS-001

    # Keywords omitted entirely -> trips ELS-SEC-KEYWORDS

    doc.add_paragraph("Introduction", style="Heading 1")
    # unnumbered ("Introduction", not "1. Introduction") -> trips
    # ELS-HEAD-NUM-001
    _formatted_paragraph(
        doc,
        "Prior work [1] established relevant baselines for this task.",
        font="Arial",
        size_pt=11,
    )
    # "[1]" is a numeric citation in an Elsevier (author-year style)
    # paper -> trips ELS-CIT-FORMAT-001. Arial/11pt (not Times New
    # Roman) -> trips ELS-FMT-FONT-001. This citation also matches no
    # reference under author-year matching (no reference contains both
    # a matching surname and year) -> trips ELS-CIT-UNDEFINED-001

    _add_picture(doc)
    # no caption anywhere nearby -> trips ELS-FIG-PRESENT-001

    doc.add_paragraph("Table 1: Hyperparameters used in the experiments.")
    _add_table(
        doc,
        header=["Hyperparameter", "Value"],
        rows=[["Learning rate", "0.001"], ["Batch size", "32"]],
    )
    # caption precedes the table -> position "above", which is actually
    # what ELS-TBL-CAP-001 requires -- this table is deliberately left
    # correct, showing not every element in an otherwise-invalid fixture
    # has to be wrong

    # Conclusion section omitted entirely -> trips ELS-SEC-CONCLUSION
    # (missing)

    doc.add_paragraph("References", style="Heading 1")
    doc.add_paragraph("Doe, R. A reference with no publication year at all.")
    # no reference is ever cited above (author-year matching finds no
    # in-text citations at all in this document) -> trips
    # ELS-CIT-UNCITED-001. No year present -> trips ELS-REF-FIELDS-001

    _save(doc, path)


# --------------------------------------------------------------------------
# Phase 2 fixture (2.0.e): parser edge cases -- not spec-driven like the
# ieee-*/elsevier-* builders above, this one exists purely to prove the
# parser doesn't crash or miscount on unusual-but-legal document shapes.
# "No figures" and "no references" are already covered by the existing
# basic-document.docx (Phase 1A) rather than duplicated here.
# --------------------------------------------------------------------------


def build_edge_case_document(path: Path) -> None:
    """Structural and Unicode edge cases the parser must survive without
    crashing or silently miscounting -- not a claim of *understanding*
    any of these correctly (spec: don't add support for unusual Word
    features, just don't break on them). See ``tests/test_parser_edge_cases.py``
    for what each section is asserted against.
    """

    doc = Document()

    doc.add_paragraph("Edge Case Coverage Document", style="Title")

    # An empty section: a heading with no content paragraph before the
    # next heading at all.
    doc.add_paragraph("Introduction", style="Heading 1")

    # Duplicate heading text at the same level -- must not merge, crash,
    # or collide on block_id.
    doc.add_paragraph("Introduction", style="Heading 1")
    doc.add_paragraph(
        "This is the second Introduction heading in the document, testing "
        "that duplicate heading text at the same level is handled without "
        "the two sections being merged or confused with one another."
    )

    doc.add_paragraph("Whitespace Handling", style="Heading 1")
    doc.add_paragraph("Word1\tWord2\tseparated by tabs, not spaces.")
    doc.add_paragraph("Word1  Word2 separated by non-breaking spaces.")
    doc.add_paragraph("Word1     Word2 separated by five repeated spaces.")
    doc.add_paragraph("Trailing whitespace test   ")
    doc.add_paragraph("")  # a fully empty paragraph

    doc.add_paragraph("Tables", style="Heading 1")
    doc.add_table(rows=1, cols=1)  # a single empty cell, no header
    _add_table(
        doc,
        header=["", ""],
        rows=[["", ""]],
    )  # every cell empty, header included

    doc.add_paragraph("Multiple Figures and Tables", style="Heading 1")
    _add_picture(doc)
    doc.add_paragraph("Figure 1: First figure in this section.")
    _add_picture(doc)
    doc.add_paragraph("Figure 2: Second figure in this section.")
    _add_table(doc, header=["A", "B"], rows=[["1", "2"]])
    doc.add_paragraph("Table 1: First table in this section.")
    _add_table(doc, header=["C", "D"], rows=[["3", "4"]])
    doc.add_paragraph("Table 2: Second table in this section.")

    doc.add_paragraph("Unicode Content", style="Heading 1")
    doc.add_paragraph("Accented Latin: café, naïve, résumé, and jalapeño are loanwords.")
    doc.add_paragraph("CJK, no inter-word spaces: 你好世界，这是一个测试。")
    doc.add_paragraph("Right-to-left Arabic: مرحبا بالعالم هذا اختبار.")
    doc.add_paragraph("Emoji: great progress today! \U0001f680\U0001f389✨")
    doc.add_paragraph("Combining characters: éclair, built from e + a combining acute accent.")

    _save(doc, path)


if __name__ == "__main__":
    build_basic_document(FIXTURES_DIR / "basic-document.docx")
    build_structured_paper(FIXTURES_DIR / "structured-paper.docx")
    build_ieee_valid_paper(FIXTURES_DIR / "ieee-valid.docx")
    build_ieee_invalid_paper(FIXTURES_DIR / "ieee-invalid.docx")
    build_elsevier_valid_paper(FIXTURES_DIR / "elsevier-valid.docx")
    build_elsevier_invalid_paper(FIXTURES_DIR / "elsevier-invalid.docx")
    build_edge_case_document(FIXTURES_DIR / "edge-cases.docx")
    print(f"Wrote fixtures to {FIXTURES_DIR}")

    # examples/ (Phase 1D): the exact same builders, saved under different
    # names, so the CLI demo files can never drift from the fixtures the
    # test suite already asserts against -- no hand-made example files.
    EXAMPLES_DIR.mkdir(exist_ok=True)
    build_ieee_valid_paper(EXAMPLES_DIR / "valid-paper.docx")
    build_ieee_invalid_paper(EXAMPLES_DIR / "invalid-paper.docx")
    print(f"Wrote examples to {EXAMPLES_DIR}")
