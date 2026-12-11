"""Build project3/deliverables/collection.pdf (Task 1): the business plan, then the paragraph motivating the aggregate boundary.

    python project3/scripts/build_collection_pdf.py        (needs: pip install reportlab)

Counts in the text are read from collection.json, so the PDF cannot drift from the collection.
"""
import json
import pathlib

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

rl_config.invariant = 1
ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "project3" / "deliverables" / "collection.pdf"
INK, DIM, RULE, WASH = (colors.HexColor(c) for c in ("#0f1b26", "#4a5a68", "#cfd9e2", "#f3f7fa"))

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=16, leading=20, textColor=INK, spaceAfter=2)
SUB = ParagraphStyle("S", parent=ss["BodyText"], fontSize=9, leading=12, textColor=DIM, spaceAfter=0)
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontSize=11, leading=15, textColor=INK, spaceAfter=5)
H2 = ParagraphStyle("H2", parent=ss["Heading3"], fontSize=11.5, leading=14, textColor=INK, spaceBefore=4, spaceAfter=3)
BUL = ParagraphStyle("BUL", parent=ss["BodyText"], fontSize=11, leading=15, textColor=INK, leftIndent=12, bulletIndent=2, spaceAfter=2)
CAP = ParagraphStyle("CAP", parent=ss["BodyText"], fontSize=8, leading=10, textColor=DIM, alignment=1)
CELL = ParagraphStyle("C", parent=BODY, fontSize=8.5, leading=10.5, spaceAfter=0)


# The three projects behind CROSSFADE, oldest first. Each image is scaled to the same height.
STRIP = [(ROOT / "project3" / "design" / "img" / "beardown_logo.png", "INFO 510"),
         (ROOT / "project3" / "design" / "img" / "forge_title.jpg", "INFO 698"),
         (ROOT / "assets" / "images" / "crossfade_hero.jpg", "INFO 579")]


def image_strip(height=0.6 * inch):
    cells, caps, widths = [], [], []
    for path, cap in STRIP:
        from reportlab.lib.utils import ImageReader
        w, h = ImageReader(str(path)).getSize()
        width = height * w / h
        cells.append(Image(str(path), width=width, height=height))
        caps.append(Paragraph(cap, CAP))
        widths.append(width + 0.12 * inch)
    t = Table([cells, caps], colWidths=widths)
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return t


def header():
    """Title and byline on the left, the three project images on the right, in one row."""
    title = [Paragraph("CROSSFADE: the <font face='Courier'>tracks</font> aggregate", H1),
             Paragraph("INFO 579 Project 3, Task 1<br/>info579_group_1 (Herling, Nathan; Pabari, Nidhi Nilesh)", SUB)]
    t = Table([[title, image_strip()]], colWidths=[4.2 * inch, 3.1 * inch])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (0, 0), 0),
                           ("RIGHTPADDING", (-1, 0), (-1, 0), 0)]))
    return t


def main():
    print("[1/3] reading collection.json", flush=True)
    docs = json.loads((ROOT / "project3" / "deliverables" / "collection.json").read_text(encoding="utf-8"))
    n_docs = len(docs)
    n_scores = sum(len(d["scores"]) for d in docs)
    n_probs = sum(len(s["probabilities"]) for d in docs for s in d["scores"])

    print("[2/3] laying out", flush=True)
    # Three parts, in this order (Dec 10, 2026): the business plan from Project 1, the boundary and its
    # motivation, and one sentence on where the collection sits in the business plan. The sentences are
    # mirrored, one per row, at the top of the site page project3/panels/aggregate.html.
    business = (
        "CROSSFADE is a streaming service for independent artists whose catalogue is indexed by where a recording "
        "sits <i>between</i> genres, not by a single genre label. "
        "Every upload is scored at ingest by versions of BEARDOWN, the genre classifier from INFO 510 that became five "
        "deployed versions in the INFO 698 capstone FORGE; each score is a ten-genre probability distribution. "
        "Listeners build stations from a target blend and an ambiguity window; artists are paid per stream. "
        "Projects 1 and 2 designed and built its relational database (ten tables, MySQL); Project 3 moves part of it "
        "into MongoDB."
    )
    boundary = (
        "We drew the aggregate boundary around the <b>track</b>: one document per recording, holding its artist and "
        "every model's score with its genre probabilities. "
        "A recording is written once, with all of its scores, when it is uploaded, and every station refill reads it "
        "back with its score under that station's model. "
        "Because those rows share one document, a refill no longer joins <i>track</i>, <i>track_score</i> and "
        "<i>genre_probability</i>. "
        "The <i>artist</i>, <i>scoring_model</i> and <i>genre</i> rows are copied in because they are small and "
        "change rarely or never; this also lets payout runs filter by an artist's country and verification without "
        "a lookup. "
        "Every array is bounded (one score per model, ten probabilities per score), so <i>play</i>, which grows with "
        "every listen, stays outside with the listener-side tables, in a separate aggregate."
    )
    fit = (
        "This collection is the catalogue behind the station service: a recording becomes one "
        "complete document the moment it is scored, so a track uploaded an hour ago can be matched to a station as "
        "readily as one with a million plays."
    )
    # The brief's three Task 1 requirements, stated explicitly (Dec 10, 2026), plus how we denormalized.
    # Mirrored word for word in the "The brief's requirements" block of project3/panels/aggregate.html.
    req_tables = (
        "<b>At least 3 related tables.</b> Six, each joined by Project 1 foreign keys: <i>track</i> &rarr; "
        "<i>artist</i>; <i>track_score</i> &rarr; <i>track</i>, <i>scoring_model</i>, <i>genre</i>; "
        "<i>genre_probability</i> &rarr; <i>track_score</i>, <i>genre</i>."
    )
    req_docs = (
        f"<b>At least 5 documents with fields and embedded documents.</b> {n_docs} documents, one per track: the "
        f"track's fields, an embedded <i>artist</i> document and a <i>scores</i> array ({n_scores} scores); each score "
        f"embeds its <i>model</i> and <i>top_genre</i> documents and 10 genre probabilities ({n_probs} in all), each "
        f"embedding its <i>genre</i>."
    )
    req_keys = (
        "<b>All fields, primary keys kept, foreign keys discarded.</b> Of the 36 columns, the 7 foreign-key columns "
        "are dropped and the other 29 kept. Standalone primary keys stay; the keys of <i>track_score</i> and "
        "<i>genre_probability</i> consist only of foreign keys, so they live on as <i>_id</i> + <i>model_id</i> "
        "(+ <i>genre_id</i>)."
    )
    denorm = (
        "<b>How we denormalized.</b> From <i>track</i> we followed each foreign key: many-to-one links became "
        "embedded copies of the referenced row (<i>artist</i>, <i>scoring_model</i>, <i>genre</i>), one-to-many links "
        "became arrays of embedded documents (<i>track_score</i>, <i>genre_probability</i>), and the foreign-key "
        "columns were dropped."
    )
    rows = [["Project 1 table", "Fields kept", "Primary key in the document", "FK columns dropped"],
            ["track", "6 of 7", "track_id &rarr; _id", "artist_id"],
            ["artist", "6 of 6", "artist.artist_id", "none"],
            ["track_score", "5 of 8", "(track_id, model_id) &rarr; _id + scores[].model.model_id", "track_id, model_id, genre_id"],
            ["scoring_model", "8 of 8", "scores[].model.model_id", "none"],
            ["genre_probability", "1 of 4", "(track_id, model_id, genre_id) &rarr; _id + model_id + genre.genre_id", "track_id, model_id, genre_id"],
            ["genre", "3 of 3", "top_genre.genre_id; probabilities[].genre.genre_id", "none"],
            ["<b>6 tables</b>", "<b>29 of 36</b>", "", "<b>7</b>"]]
    tbl = Table([[Paragraph(c, CELL) for c in r] for r in rows],
                colWidths=[1.25 * inch, 0.75 * inch, 3.6 * inch, 1.7 * inch])
    tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), WASH), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                             ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                             ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
    story = [
        header(),
        Paragraph("The business (Project 1)", H2),
        Paragraph(business, BODY),
        Paragraph("Aggregate boundary and motivation", H2),
        Paragraph(boundary, BODY),
        Paragraph("<b>Place in the business plan.</b> " + fit, BODY),
        Paragraph("The brief's requirements for Task 1", H2),
        Paragraph(req_tables, BUL, bulletText="\u2022"),
        Paragraph(req_docs, BUL, bulletText="\u2022"),
        Paragraph(req_keys, BUL, bulletText="\u2022"),
        Paragraph(denorm, BODY),
        tbl,
    ]
    SimpleDocTemplate(str(OUT), pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch, topMargin=0.5 * inch,
                      bottomMargin=0.5 * inch, title="CROSSFADE tracks aggregate", author="info579_group_1").build(story)
    print(f"[3/3] wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.1f} KB)", flush=True)


if __name__ == "__main__":
    main()
