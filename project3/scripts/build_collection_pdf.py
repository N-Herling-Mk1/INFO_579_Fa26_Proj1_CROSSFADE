"""Build project3/deliverables/collection.pdf (Task 1): the short paragraph motivating the aggregate boundary.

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
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

rl_config.invariant = 1
ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "project3" / "deliverables" / "collection.pdf"
INK, DIM, RULE, WASH = (colors.HexColor(c) for c in ("#0f1b26", "#4a5a68", "#cfd9e2", "#f3f7fa"))

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontSize=17, leading=21, textColor=INK, spaceAfter=2)
SUB = ParagraphStyle("S", parent=ss["BodyText"], fontSize=9, leading=12, textColor=DIM, spaceAfter=10)
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontSize=11, leading=15.5, textColor=INK, spaceAfter=8)
CELL = ParagraphStyle("C", parent=BODY, fontSize=8.5, leading=10.5, spaceAfter=0)


def main():
    print("[1/3] reading collection.json", flush=True)
    docs = json.loads((ROOT / "project3" / "deliverables" / "collection.json").read_text(encoding="utf-8"))
    n_docs = len(docs)
    n_scores = sum(len(d["scores"]) for d in docs)
    n_probs = sum(len(s["probabilities"]) for d in docs for s in d["scores"])

    print("[2/3] laying out", flush=True)
    para = (
        "CROSSFADE places independent recordings <i>between</i> genres: each upload is scored by several BEARDOWN "
        "model versions, and each score is a ten-genre probability distribution with its entropy and divergence. "
        "We drew the aggregate boundary around the <b>track</b>, because that is the unit the business writes and "
        "reads as a whole. The ingest service writes a recording once, together with every model's score and that "
        "score's genre probabilities (<i>track</i> &rarr; <i>track_score</i> &rarr; <i>genre_probability</i>), and the "
        "two services that earn revenue read it back the same way: station matching takes one recording and its score "
        "under the station's model to test the blend and ambiguity window, and the artist product shows a recording "
        "with its artist and every model's verdict. Embedding those rows removes the three-table join from every "
        "station refill. The <i>artist</i>, <i>scoring_model</i> and <i>genre</i> rows are copied into each document; "
        "they are small reference rows that change rarely, so the duplication is cheap, and it lets payout runs filter "
        "by the artist's country and verification without a lookup. The aggregate stays bounded (a handful of scores "
        "per track, exactly ten probabilities per score). <i>play</i> is left out because it grows with every listen, "
        "which would make the document an unbounded array; listeners, stations and blends form a separate, "
        "listener-centred aggregate."
    )
    rows = [["Project 1 table", "In the document", "Foreign keys dropped"],
            ["track", "the document; track_id becomes _id", "artist_id"],
            ["artist", "artist{}", "none (artist_id is its PK)"],
            ["track_score", "scores[]", "track_id, model_id, genre_id"],
            ["scoring_model", "scores[].model{}", "none (model_id is its PK)"],
            ["genre", "scores[].top_genre{}, scores[].probabilities[].genre{}", "none (genre_id is its PK)"],
            ["genre_probability", "scores[].probabilities[]", "track_id, model_id, genre_id"]]
    tbl = Table([[Paragraph(c, CELL) for c in r] for r in rows], colWidths=[1.35 * inch, 3.15 * inch, 2.0 * inch])
    tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), WASH), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                             ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story = [
        Paragraph("CROSSFADE: the <font face='Courier'>tracks</font> aggregate", H1),
        Paragraph("INFO 579 Project 3, Task 1 &middot; info579_group_1 (Herling, Nathan; Pabari, Nidhi Nilesh)", SUB),
        Paragraph(para, BODY),
        Spacer(1, 4),
        tbl,
        Spacer(1, 6),
        Paragraph(f"collection.json: {n_docs} documents, {n_scores} embedded scores, {n_probs} embedded genre probabilities. "
                  "Every column of the six tables is kept except the foreign keys.", SUB),
    ]
    SimpleDocTemplate(str(OUT), pagesize=letter, leftMargin=inch, rightMargin=inch, topMargin=0.9 * inch,
                      bottomMargin=0.9 * inch, title="CROSSFADE tracks aggregate", author="info579_group_1").build(story)
    print(f"[3/3] wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1024:.1f} KB)", flush=True)


if __name__ == "__main__":
    main()
