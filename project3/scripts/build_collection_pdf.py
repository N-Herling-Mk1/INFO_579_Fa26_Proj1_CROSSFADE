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
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=17, leading=21, textColor=INK, spaceAfter=2)
SUB = ParagraphStyle("S", parent=ss["BodyText"], fontSize=9, leading=12, textColor=DIM, spaceAfter=10)
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontSize=11, leading=15.5, textColor=INK, spaceAfter=8)
H2 = ParagraphStyle("H2", parent=ss["Heading3"], fontSize=11.5, leading=14, textColor=INK, spaceBefore=4, spaceAfter=3)
CAP = ParagraphStyle("CAP", parent=ss["BodyText"], fontSize=8, leading=10, textColor=DIM, alignment=1)
CELL = ParagraphStyle("C", parent=BODY, fontSize=8.5, leading=10.5, spaceAfter=0)


# The three projects behind CROSSFADE, oldest first. Each image is scaled to the same height.
STRIP = [(ROOT / "project3" / "design" / "img" / "beardown_logo.png", "BEARDOWN<br/>INFO 510 &middot; genre classifier"),
         (ROOT / "project3" / "design" / "img" / "forge_title.jpg", "FORGE<br/>INFO 698 &middot; posterior observatory"),
         (ROOT / "assets" / "images" / "crossfade_hero.jpg", "CROSSFADE<br/>INFO 579 &middot; this project")]


def image_strip(height=0.7 * inch):
    cells, caps, widths = [], [], []
    for path, cap in STRIP:
        from reportlab.lib.utils import ImageReader
        w, h = ImageReader(str(path)).getSize()
        width = height * w / h
        cells.append(Image(str(path), width=width, height=height))
        caps.append(Paragraph(cap, CAP))
        widths.append(max(width + 0.25 * inch, 1.8 * inch))
    t = Table([cells, caps], colWidths=widths)
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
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
        "sits <i>between</i> genres rather than by a single genre label. "
        "Every upload is scored at ingest by versions of BEARDOWN, the genre classifier built in INFO 510 and extended "
        "into five deployed versions in the INFO 698 capstone FORGE; each score is a ten-genre probability "
        "distribution with its entropy and divergence. "
        "Listeners build stations from a target blend and an ambiguity window, and artists are paid a royalty per stream. "
        "Project 1 designed the relational database for this plan (ten tables) and Project 2 implemented it in MySQL; "
        "Project 3 moves part of it into MongoDB."
    )
    boundary = (
        "We drew the aggregate boundary around the <b>track</b>: one document per recording holds its artist, every "
        "model's score, each score's model and top genre, and the ten genre probabilities under each score, so six "
        "Project 1 tables become one <font face='Courier'>tracks</font> collection. "
        "The track is the unit the business writes and reads as a whole: ingest writes a recording once with all its "
        "scores (<i>track</i> &rarr; <i>track_score</i> &rarr; <i>genre_probability</i>), and station matching reads "
        "one recording with its score under the station's model, so embedding removes the three-table join from every "
        "station refill. "
        "The <i>artist</i>, <i>scoring_model</i> and <i>genre</i> rows are copied into each document because they are "
        "small and change rarely or never, which also lets payout runs filter by an artist's country and verification "
        "without a lookup. "
        "Every array is bounded (one score per model, exactly ten probabilities per score), so <i>play</i>, which grows "
        "with every listen, stays outside with the listener, station and blend tables as a separate, listener-centred "
        "aggregate."
    )
    fit = (
        "This collection is the catalogue behind the station service: a recording becomes one "
        "complete document the moment it is scored, so a track uploaded an hour ago can be matched to a station as "
        "readily as one with a million plays."
    )
    rows = [["Project 1 table", "In the document", "Foreign keys dropped"],
            ["track", "the document; track_id becomes _id", "artist_id"],
            ["artist", "artist{}", "none (artist_id is its PK)"],
            ["track_score", "scores[]", "track_id, model_id, genre_id"],
            ["scoring_model", "scores[].model{}", "none (model_id is its PK)"],
            ["genre", "scores[].top_genre{}, scores[].probabilities[].genre{}", "none (genre_id is its PK)"],
            ["genre_probability", "scores[].probabilities[]", "track_id, model_id, genre_id"]]
    tbl = Table([[Paragraph(c, CELL) for c in r] for r in rows], colWidths=[1.5 * inch, 3.6 * inch, 2.2 * inch])
    tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), WASH), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                             ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story = [
        Paragraph("CROSSFADE: the <font face='Courier'>tracks</font> aggregate", H1),
        Paragraph("INFO 579 Project 3, Task 1 &middot; info579_group_1 (Herling, Nathan; Pabari, Nidhi Nilesh)", SUB),
        Paragraph("The business (Project 1)", H2),
        image_strip(),
        Spacer(1, 4),
        Paragraph(business, BODY),
        Paragraph("Aggregate boundary and motivation", H2),
        Paragraph(boundary, BODY),
        Paragraph("<b>Place in the business plan.</b> " + fit, BODY),
        Spacer(1, 2),
        Paragraph("Tables and keys", H2),
        tbl,
        Spacer(1, 6),
        Paragraph(f"collection.json: {n_docs} documents, {n_scores} embedded scores, {n_probs} embedded genre probabilities. "
                  "Every column of the six tables is kept except the foreign keys; each dropped key's link survives as nesting or as the embedded row's own primary key.", SUB),
    ]
    SimpleDocTemplate(str(OUT), pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch, topMargin=0.5 * inch,
                      bottomMargin=0.5 * inch, title="CROSSFADE tracks aggregate", author="info579_group_1").build(story)
    print(f"[3/3] wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.1f} KB)", flush=True)


if __name__ == "__main__":
    main()
