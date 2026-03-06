from flask import Flask, request, jsonify
import json, base64, re
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, PageBreak, HRFlowable)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
import io

app = Flask(__name__)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})

@app.route('/generate-pdf', methods=['POST'])
def generate_pdf():
    try:
        body = request.get_json(force=True)
        data     = body.get('data', {})
        dateStr  = body.get('dateStr', '')
        titre    = body.get('titre', 'Compte-rendu')
        fileName = body.get('fileName', 'session')
    except Exception as e:
        return jsonify({"error": f"Invalid JSON: {str(e)}"}), 400

    try:
        pdf_bytes = build_pdf(data, dateStr, titre, fileName)
        b64 = base64.b64encode(pdf_bytes).decode('utf-8')
        return jsonify({
            "pdfBase64": b64,
            "pdfFileName": f"{dateStr}_{fileName}_compte-rendu.pdf"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def build_pdf(data, dateStr, titre, fileName):
    buf = io.BytesIO()

    W, H = A4
    MARGIN = 2 * cm
    CW = W - 2 * MARGIN

    PRIMARY = colors.HexColor('#1E3A5F')
    ACCENT  = colors.HexColor('#2563EB')
    PURPLE  = colors.HexColor('#7C3AED')
    GREEN   = colors.HexColor('#059669')
    ORANGE  = colors.HexColor('#D97706')
    RED     = colors.HexColor('#DC2626')
    LIGHT   = colors.HexColor('#EFF6FF')
    LIGHT_G = colors.HexColor('#ECFDF5')
    LIGHT_O = colors.HexColor('#FFFBEB')
    LIGHT_R = colors.HexColor('#FEF2F2')
    GRAY    = colors.HexColor('#F8FAFC')
    TEXT    = colors.HexColor('#1E293B')
    SUB     = colors.HexColor('#64748B')
    BORDER  = colors.HexColor('#E2E8F0')

    def ps(n, **k): return ParagraphStyle(n, **k)

    S = {
        'body':    ps('b',  fontName='Helvetica', fontSize=10, textColor=TEXT,   leading=16, spaceAfter=4,  alignment=TA_JUSTIFY),
        'bi':      ps('bi', fontName='Helvetica', fontSize=10, textColor=TEXT,   leading=16, leftIndent=12, spaceAfter=4, alignment=TA_JUSTIFY),
        'speaker': ps('sp', fontName='Helvetica-Bold', fontSize=9, textColor=ACCENT, spaceBefore=12, spaceAfter=2),
        'dialog':  ps('dl', fontName='Helvetica', fontSize=9, textColor=TEXT,    leading=14, leftIndent=16, spaceAfter=4),
        'theme':   ps('th', fontName='Helvetica-Bold', fontSize=10, textColor=PURPLE, spaceBefore=12, spaceAfter=4),
        'bullet':  ps('bu', fontName='Helvetica', fontSize=10, textColor=TEXT,   leading=15, leftIndent=12, spaceAfter=3, bulletText='-'),
        'ml':      ps('ml', fontName='Helvetica-Bold', fontSize=9, textColor=PRIMARY),
        'mv':      ps('mv', fontName='Helvetica', fontSize=9, textColor=TEXT,    leading=13),
        'footer':  ps('fo', fontName='Helvetica', fontSize=8, textColor=SUB,     alignment=TA_CENTER),
        'at':      ps('at', fontName='Helvetica', fontSize=9, textColor=TEXT,    leading=13),
        'title':   ps('ti', fontName='Helvetica-Bold', fontSize=22, textColor=PRIMARY, spaceAfter=4, leading=28, alignment=TA_CENTER),
    }

    def badge(num, label, color=PRIMARY):
        t = Table([[Paragraph(f'<b>{num} - {label}</b>',
                    ParagraphStyle('bh', fontName='Helvetica-Bold', fontSize=10, textColor=colors.white))]],
                  colWidths=[CW])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), color),
            ('TOPPADDING',    (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('LEFTPADDING',   (0,0), (-1,-1), 14),
            ('RIGHTPADDING',  (0,0), (-1,-1), 14),
        ]))
        return t

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(SUB)
        canvas.drawString(MARGIN, 1.2*cm, 'Généré automatiquement - n8n + GPT-4.1')
        canvas.drawRightString(W - MARGIN, 1.2*cm, f'Page {doc.page}')
        if doc.page > 1:
            canvas.drawString(MARGIN, H - 1.3*cm, titre[:60])
            canvas.drawRightString(W - MARGIN, H - 1.3*cm, dateStr)
            canvas.setStrokeColor(BORDER)
            canvas.setLineWidth(0.5)
            canvas.line(MARGIN, H - 1.5*cm, W - MARGIN, H - 1.5*cm)
        canvas.restoreState()

    story = []
    pc = data.get('participants_contexte', {})

    # COVER
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph(titre, S['title']))
    story.append(Spacer(1, 0.3*cm))
    bt = Table([[Paragraph(
        f'<b>  {pc.get("type_session","Session")}  </b>',
        ParagraphStyle('btt', fontName='Helvetica-Bold', fontSize=10,
                       textColor=colors.white, alignment=TA_CENTER)
    )]], colWidths=[5*cm])
    bt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), ACCENT),
        ('TOPPADDING',    (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ]))
    story.append(Table([[bt]], colWidths=[CW]))
    story.append(Spacer(1, 0.8*cm))
    story.append(HRFlowable(width=CW, thickness=2, color=ACCENT, spaceAfter=0.8*cm))

    meta = [
        [Paragraph('Date',         S['ml']), Paragraph(dateStr, S['mv'])],
        [Paragraph('Objectif',     S['ml']), Paragraph(pc.get('objectif','Non précisé'), S['mv'])],
        [Paragraph('Participants', S['ml']), Paragraph(pc.get('participants','Non identifiés'), S['mv'])],
    ]
    mt = Table(meta, colWidths=[3.5*cm, CW - 3.5*cm])
    mt.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (0,-1), GRAY),
        ('GRID',          (0,0), (-1,-1), 0.5, BORDER),
        ('TOPPADDING',    (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING',   (0,0), (-1,-1), 10),
        ('RIGHTPADDING',  (0,0), (-1,-1), 10),
        ('VALIGN',        (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(mt)
    story.append(Spacer(1, 2*cm))
    story.append(Paragraph('Généré automatiquement - n8n - OpenAI Whisper - GPT-4.1', S['footer']))
    story.append(PageBreak())

    # S01
    story.append(badge('01', 'RÉSUMÉ EXÉCUTIF', PRIMARY)); story.append(Spacer(1, 0.3*cm))
    box = Table([[Paragraph(data.get('resume_executif','Non disponible'), S['body'])]], colWidths=[CW])
    box.setStyle(TableStyle([
        ('BACKGROUND',    (0,0), (-1,-1), LIGHT),
        ('TOPPADDING',    (0,0), (-1,-1), 14),
        ('BOTTOMPADDING', (0,0), (-1,-1), 14),
        ('LEFTPADDING',   (0,0), (-1,-1), 16),
        ('RIGHTPADDING',  (0,0), (-1,-1), 16),
        ('LINEAFTER',     (0,0), (0,-1),  3, ACCENT),
    ]))
    story.append(box)

    # S02
    story.append(Spacer(1, 0.5*cm)); story.append(badge('02', 'RÉSUMÉ COMPLET', ACCENT)); story.append(Spacer(1, 0.3*cm))
    for p in [x for x in data.get('resume_complet','').split('\n\n') if x.strip()]:
        story.append(Paragraph(p.strip(), S['bi'])); story.append(Spacer(1, 0.2*cm))

    # S03
    story.append(Spacer(1, 0.5*cm)); story.append(badge('03', 'IDÉES ET PROPOSITIONS', PURPLE)); story.append(Spacer(1, 0.3*cm))
    for theme in data.get('idees_propositions', []):
        story.append(Paragraph(f'> {theme["theme"]}', S['theme']))
        for idee in theme.get('idees', []):
            story.append(Paragraph(f'- {idee}', S['bullet']))
        story.append(Spacer(1, 0.2*cm))

    # S04
    story.append(Spacer(1, 0.5*cm)); story.append(badge('04', 'DÉCISIONS PRISES', GREEN)); story.append(Spacer(1, 0.3*cm))
    for dec in data.get('decisions', []):
        t = Table([[Paragraph('[OK]', S['body']), Paragraph(dec, S['body'])]], colWidths=[0.7*cm, CW - 0.7*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,-1), LIGHT_G),
            ('TOPPADDING',    (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('LEFTPADDING',   (0,0), (-1,-1), 8),
            ('RIGHTPADDING',  (0,0), (-1,-1), 8),
            ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ]))
        story.append(t); story.append(Spacer(1, 0.15*cm))

    # S05
    story.append(Spacer(1, 0.5*cm)); story.append(badge('05', 'ACTIONS À MENER', ORANGE)); story.append(Spacer(1, 0.3*cm))
    actions = data.get('actions', [])
    if actions:
        cw = [CW*0.44, CW*0.28, CW*0.28]
        rows = [[
            Paragraph('<b>Action</b>',      ParagraphStyle('th',  fontName='Helvetica-Bold', fontSize=9, textColor=colors.white)),
            Paragraph('<b>Responsable</b>', ParagraphStyle('th2', fontName='Helvetica-Bold', fontSize=9, textColor=colors.white)),
            Paragraph('<b>Échéance</b>',    ParagraphStyle('th3', fontName='Helvetica-Bold', fontSize=9, textColor=colors.white)),
        ]]
        for i, a in enumerate(actions):
            rows.append([
                Paragraph(a.get('action',''),      S['at']),
                Paragraph(a.get('responsable',''), S['at']),
                Paragraph(a.get('echeance',''),    S['at']),
            ])
        at = Table(rows, colWidths=cw)
        ts = [
            ('BACKGROUND', (0,0), (-1,0), ORANGE),
            ('GRID',       (0,0), (-1,-1), 0.5, BORDER),
            ('TOPPADDING',    (0,0), (-1,-1), 7),
            ('BOTTOMPADDING', (0,0), (-1,-1), 7),
            ('LEFTPADDING',   (0,0), (-1,-1), 8),
            ('RIGHTPADDING',  (0,0), (-1,-1), 8),
            ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ]
        for i in range(1, len(rows)):
            ts.append(('BACKGROUND', (0,i), (-1,i), colors.white if i % 2 == 0 else LIGHT_O))
        at.setStyle(TableStyle(ts))
        story.append(at)

    # S06
    story.append(Spacer(1, 0.5*cm)); story.append(badge('06', 'QUESTIONS OUVERTES', RED)); story.append(Spacer(1, 0.3*cm))
    for q in data.get('questions_ouvertes', []):
        t = Table([[Paragraph('[?]', S['body']),
                    Paragraph(q, ParagraphStyle('qi', fontName='Helvetica-Oblique', fontSize=10, textColor=TEXT, leading=15))]],
                  colWidths=[0.7*cm, CW - 0.7*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND',    (0,0), (-1,-1), LIGHT_R),
            ('TOPPADDING',    (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('LEFTPADDING',   (0,0), (-1,-1), 8),
            ('RIGHTPADDING',  (0,0), (-1,-1), 8),
            ('VALIGN',        (0,0), (-1,-1), 'TOP'),
        ]))
        story.append(t); story.append(Spacer(1, 0.15*cm))

    # S07
    story.append(PageBreak())
    story.append(badge('07', 'TRANSCRIPTION NETTOYÉE', SUB)); story.append(Spacer(1, 0.3*cm))
    for line in [l for l in data.get('transcription_nettoyee','').split('\n') if l.strip()]:
        if re.match(r'^[A-ZÀ-Ü][a-zà-ü]+ ?:', line):
            story.append(Paragraph(line, S['speaker']))
        else:
            story.append(Paragraph(line, S['dialog']))

    doc_pdf = SimpleDocTemplate(
        buf, pagesize=A4,
        rightMargin=MARGIN, leftMargin=MARGIN,
        topMargin=2.2*cm, bottomMargin=2*cm
    )
    doc_pdf.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return buf.getvalue()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
