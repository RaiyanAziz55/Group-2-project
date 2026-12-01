"""Reconcile the consolidated draft and match the Phase 1 report's house style."""

from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

SOURCE = Path('/Users/raiyanaziz/Downloads/TriGuard_Deliverables_1_and_2.docx')
OUT = Path(__file__).resolve().parents[1] / 'deliverables' / 'TriGuard_Deliverables_1_and_2_Revised.docx'
FIGURE = Path('/tmp/triguard_demo_architecture.png')
ARCH_FIGURE = Path('/tmp/triguard_production_architecture.png')
BLUE = '4472C4'


def replace(paragraph, value):
    paragraph.clear()
    paragraph.add_run(value)


def shading(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = tcpr.find(qn('w:shd'))
    if shd is None:
        shd = OxmlElement('w:shd')
        tcpr.append(shd)
    shd.set(qn('w:fill'), fill)


def set_border(paragraph):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = ppr.find(qn('w:pBdr'))
    if pbdr is None:
        pbdr = OxmlElement('w:pBdr')
        ppr.append(pbdr)
    bottom = OxmlElement('w:bottom')
    for key, value in {'val': 'single', 'sz': '6', 'space': '4', 'color': BLUE}.items():
        bottom.set(qn('w:' + key), value)
    pbdr.append(bottom)


def fill_table(table, rows):
    while len(table.rows) > len(rows):
        table._tbl.remove(table.rows[-1]._tr)
    for ri, values in enumerate(rows):
        if ri >= len(table.rows):
            table.add_row()
        for ci, value in enumerate(values):
            table.rows[ri].cells[ci].text = value


def make_figure():
    image = Image.new('RGB', (1500, 390), 'white')
    draw = ImageDraw.Draw(image)
    font_path = '/System/Library/Fonts/Supplemental/Arial.ttf'
    font = ImageFont.truetype(font_path, 27)
    small = ImageFont.truetype(font_path, 20)
    boxes = [
        (40, 110, 280, 255, 'Browser', 'HTML / CSS / JS'),
        (400, 110, 660, 255, 'Python API', 'Policy + workflow'),
        (780, 40, 1080, 130, 'Blue', 'Telemetry → incident'),
        (780, 150, 1080, 240, 'Red', 'Exposure → path'),
        (780, 260, 1080, 350, 'Green', 'Plan → verification'),
        (1200, 110, 1460, 255, 'Audit', 'Hash-linked records'),
    ]
    for x1, y1, x2, y2, title, subtitle in boxes:
        draw.rounded_rectangle((x1, y1, x2, y2), radius=10, fill='#F2F2F2', outline='#999999', width=2)
        draw.text((x1 + 20, y1 + 16), title, font=font, fill='#222222')
        draw.text((x1 + 20, y1 + 57), subtitle, font=small, fill='#555555')
    for x1, y1, x2, y2 in [(280, 182, 400, 182), (660, 182, 780, 85), (660, 182, 780, 195), (660, 182, 780, 305), (1080, 195, 1200, 182)]:
        draw.line((x1, y1, x2, y2), fill='#4472C4', width=4)
        draw.polygon([(x2, y2), (x2-14, y2-7), (x2-14, y2+7)], fill='#4472C4')
    image.save(FIGURE)

    image = Image.new('RGB', (1800, 560), 'white')
    draw = ImageDraw.Draw(image)
    blocks = [
        (35, 160, 315, 310, 'Sources', 'Telemetry, assets'),
        (390, 160, 690, 310, 'Data layer', 'Validate and store'),
        (765, 160, 1080, 310, 'Agent workflows', 'Blue / Red / Green'),
        (1155, 160, 1450, 310, 'Control layer', 'Scope and policy'),
        (1525, 160, 1770, 310, 'Tools', 'Approved actions'),
        (1155, 25, 1450, 115, 'Analyst', 'Review and approve'),
        (1155, 370, 1450, 470, 'Audit', 'Record and monitor'),
    ]
    for x1, y1, x2, y2, label, detail in blocks:
        draw.rounded_rectangle((x1, y1, x2, y2), radius=10, fill='#F2F2F2', outline='#999999', width=2)
        draw.text((x1 + 18, y1 + 20), label, font=font, fill='#222222')
        draw.text((x1 + 18, y1 + 65), detail, font=small, fill='#555555')
    for x1, y1, x2, y2 in [(315, 235, 390, 235), (690, 235, 765, 235), (1080, 235, 1155, 235), (1450, 235, 1525, 235), (1300, 115, 1300, 160), (1300, 310, 1300, 370)]:
        draw.line((x1, y1, x2, y2), fill='#4472C4', width=4)
        draw.polygon([(x2, y2), (x2 - 14, y2 - 7), (x2 - 14, y2 + 7)] if y1 == y2 else [(x2, y2), (x2 - 7, y2 - 14), (x2 + 7, y2 - 14)], fill='#4472C4')
    image.save(ARCH_FIGURE)


def main():
    OUT.parent.mkdir(exist_ok=True)
    make_figure()
    doc = Document(SOURCE)
    p, t = doc.paragraphs, doc.tables

    # Reconcile labels, actual prototype evidence, and planning claims.
    corrections = {
        0: 'Phase 2 Report: Project TriGuard',
        2: 'Deliverables #1 and #2 — Consolidated Project Report',
        13: 'Constraints. Eight weeks (40 working days); $300,000 cost baseline including a $24,000 contingency reserve (8% of baseline); Performance is constrained, Time is enhanced, Cost is accepted.',
        14: 'Sections marked (D1) condense Deliverable #1; sections marked (D2) extend the high-level design for Deliverable #2. The schema, pipeline and PERT analysis describe the proposed full platform. Section 18 identifies the narrower working sandbox demonstration.',
        48: 'Part B — Architecture, Data & Diagrams',
        44: 'Critical path: 40 working days. B and C run in parallel and are both critical under the most-likely estimates. Only F (Blue agent) has seven days of slack. The PERT expected critical-path length is about 42 days; see Section 15.',
        54: '8. Level-0 Data Flow Diagram (D2)',
        55: 'Level 0 decomposes context process 0 into six processes (1.0–6.0) and four data stores (DS1–DS4). The source graphic uses the alternate “Level-1” label; this report follows the requested Level-0 convention. Every action on the IT environment and every management policy change passes through process 5.0, which checks scope, least privilege, and human approval.',
        58: 'Figure 3. Level-0 DFD (decomposition of context process 0)',
        61: 'Telemetry and inventory enter a raw intake area for traceability. Ingestion validates, normalizes, deduplicates and redacts records before loading the curated store (schema-on-write). Blue and Red use those records to produce findings; Green prepares a plan, while the control layer governs approved actions and records the outcome. The diagram is the proposed production flow; the classroom demo uses synthetic in-memory records.',
        69: '11. High-Level TriGuard Architecture (D2)',
        70: 'In the proposed platform, sources feed a shared data layer; Blue, Red and Green exchange evidence-based findings through an orchestrated workflow. A separate control layer checks scope and policy, requests analyst approval when needed, and records decisions before scoped tools act. The audit component monitors outcomes. These are logical components, not a claim that production connectors or AI models are implemented in the demo.',
        72: 'Figure 6. Proposed TriGuard production architecture',
        76: 'Bottom-up planning estimate: labour = hours × assumed blended rate; cloud and tools are provisional allowances. Vendor quotes are not attached.',
        90: 'High severity risks require immediate controls and weekly review; Medium risks are monitored. Twelve of the eighteen registered risks are High, concentrated around agent scope, unsafe actions, missed threats, and schedule pressure.',
        91: '15. Schedule Risk Analysis — PERT (D2)',
        92: 'PERT uses the optimistic, most-likely and pessimistic activity estimates in Section 5. For each activity, expected duration = (o + 4m + p) / 6. The expected critical path is A → B → D → E → G → H → I → J; summing its expected durations gives 42.0 working days. This is a planning estimate, not an observed delivery time.',
        96: 'Finding. The 40-day target is two days shorter than the 42-day expected path. Activity C runs in parallel with B and has a nearly equal expected duration, so delay in either can affect the merge into D. The most-likely plan remains 40 days, but it has no schedule buffer on the critical path.',
        97: 'Response. Keep the 40-day target visible, review critical activities at each sprint gate, and ask the sponsor to approve a two-day schedule buffer or a feasible overlap of independent work if needed. Safety testing and approval gates must not be compressed to recover time. Cost contingency remains a separate allowance for identified risks.',
        102: 'The submitted working prototype is a local Python standard-library server (app.py) with synthetic data. It demonstrates role and scope checks, incident correlation, a two-step attack path, remediation approval, sandbox verification, stop control, and hash-linked audit records. It does not implement every requirement in the full-platform SRS.',
        104: '17.1 Static code checks',
        105: 'The earlier draft described scanner results for a different prototype. Those outputs are not reproducible from the submitted repository. The checks below are the ones run on the current source.',
        109: '17.2 Dynamic tests',
        110: 'Five Python unittest cases exercise policy decisions, scoring, approval before change, rejection and stop behavior, and audit tamper detection (tests/test_app.py).',
        112: 'Result: 5 tests passed, 0 failed. No coverage percentage, false-positive rate, or security-scanner score is claimed for this prototype. The next phase needs authenticated approvals, persistent audit storage, adversarial input tests, and real connector evaluation.',
        113: '18. Working Sandbox Demo (D2)',
        114: 'The runnable demonstration replaces the disabled HTML skeleton. A browser interface calls a Python API with in-memory scenario state. Blue correlates three synthetic events into INC-104; Red chains two exposures into PATH-07; Green proposes RP-31. A human approves or rejects the high-impact plan, and a separate sandbox action verifies the simulated outcome. The scope guard blocks outside IPs, the stop control halts agent actions, and the audit trail links records by SHA-256 hash. No live security system is connected.',
        116: 'Figure 8. Architecture of the runnable TriGuard classroom sandbox',
    }
    for index, value in corrections.items():
        replace(p[index], value)
    # The source inserted hard page breaks before Parts B and C, leaving large gaps.
    for index in (47, 73, 93, 94, 95):
        p[index]._element.getparent().remove(p[index]._element)

    # Replace unexecuted ELT queries with the proposed high-level architecture.
    t[11]._element.getparent().remove(t[11]._element)
    p[71].clear()
    p[71].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p[71].add_run().add_picture(str(ARCH_FIGURE), width=Inches(6.35))
    replace(p[85], 'Figure 7. Risk breakdown structure')

    # Keep the D1-style budget presentation while removing ambiguous reserve authority.
    t[5].cell(6, 1).text = 'Eight weeks (40 working days), four phases, starting on charter approval'
    t[5].cell(7, 1).text = 'Cost baseline $300,000 (including $24,000 contingency). The $30,000 management reserve is held by the sponsor; PM cost approval up to $330,000 requires documented reserve release when applicable.'
    t[13].cell(4, 2).text = 'Sponsor releases reserve; PM manages approved variance'
    t[13].cell(4, 3).text = 'Unknown risks; approval within the 10% variance tolerance does not itself release the reserve'
    t[13].cell(5, 2).text = 'PM within approved reserve; sponsor above limit'
    t[13].cell(5, 3).text = 'Spending above $330,000 requires sponsor approval'
    t[6].cell(9, 0).text = 'Maintain risk register and PERT schedule analysis (D2)'
    fill_table(t[17], [
        ['PERT measure', 'Result', 'Interpretation'],
        ['Most-likely plan', '40.0 working days', 'Original target'],
        ['Expected critical path', '42.0 working days', 'A → B → D → E → G → H → I → J'],
        ['Schedule gap', '2.0 working days', 'Expected path exceeds target'],
        ['Near-critical branch', 'C: 5.2 days; B: 5.3 days', 'Both feed activity D'],
    ])
    t[18].cell(3, 1).text = 'The 40-day most-likely plan becomes a 42-day expected critical path under PERT'
    t[18].cell(3, 2).text = 'Use three-point estimates and review the near-critical B/C merge at each sprint gate'
    t[18].cell(4, 1).text = 'The $24,000 contingency is a planning allowance for identified risks, not a simulated confidence bound'
    t[18].cell(4, 2).text = 'Keep contingency and sponsor-held management reserve distinct; validate cost assumptions before approval'

    # Replace historical, unverified scanner tables with actual submitted checks.
    for index in (20, 21):
        t[index]._element.getparent().remove(t[index]._element)
    fill_table(t[19], [[
        'Source under test: app.py — authorize() checks role rights and CIDR scope; Demo.decide() records the human decision; Demo.verify() rechecks policy before changing only sandbox state.'
    ]])
    fill_table(t[22], [
        ['Current source check', 'Observed result'],
        ['node --check web/app.js', 'JavaScript syntax valid'],
        ['python3 -m py_compile app.py', 'Python source compiles'],
    ])
    fill_table(t[23], [
        ['Test', 'Purpose', 'Result'],
        ['test_scope_and_approval', 'In-scope validation needs approval; outside scope, wrong role, and invalid IP are denied', 'Pass'],
        ['test_risk_factors', 'Weighted score and invalid factor validation', 'Pass'],
        ['test_approval_is_required_before_change', 'Change blocked before approval; verified only after approval', 'Pass'],
        ['test_rejection_and_stop_prevent_change', 'Rejected plan and stopped system cannot apply a change', 'Pass'],
        ['test_tamper_is_detected', 'Modified audit record breaks hash-chain verification', 'Pass'],
    ])
    t[18].cell(5, 1).text = 'The earlier draft reported a scanner finding, but its source and output are not bundled with this prototype'
    t[18].cell(5, 2).text = 'Report only checks that can be reproduced from the submitted code; add security scanning to CI in the next phase'

    for row, cells in {
        3: ('Schedule risk', 'PERT three-point estimates', 'Expected critical path calculated from the network table'),
        4: ('Data', 'Curated data store (proposed)', 'Schema-on-write design; not connected to the current demo'),
        5: ('Static checks', 'Node.js syntax check', 'web/app.js syntax verified; scanner results not claimed'),
        6: ('Dynamic tests', 'Python 3 unittest', 'Five tests for policy, workflow, scoring, and audit integrity'),
        7: ('Web demo', 'Python 3 HTTP server; HTML5, CSS3, JavaScript', 'Working local sandbox with synthetic scenario'),
        9: ('CI', 'GitHub Actions (proposed)', 'No CI workflow is bundled with this prototype'),
    }.items():
        for ci, value in enumerate(cells):
            t[24].cell(row, ci).text = value

    # Replace the old skeleton screenshot with a diagram of the current application.
    p[115].clear()
    p[115].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p[115].add_run().add_picture(str(FIGURE), width=Inches(6.35))

    # Phase 1 visual language: Calibri body, black headings, blue rule, gray tables.
    section = doc.sections[0]
    section.different_first_page_header_footer = True
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(0.9)
    section.left_margin = section.right_margin = Inches(1)
    normal = doc.styles['normal']
    normal.font.name = 'Calibri'
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor(32, 32, 32)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.08
    for name, size, before, after in [('Heading 1', 16, 16, 8), ('Heading 2', 12, 10, 5)]:
        style = doc.styles[name]
        style.font.name = 'Calibri'
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
    for para in p:
        if para.style.name == 'Heading 1':
            set_border(para)
        is_caption = para.text.startswith('Figure ')
        for run in para.runs:
            if run._r.xpath('.//w:drawing'):
                continue
            run.font.name = 'Calibri'
            if para.style.name.startswith('Heading'):
                run.font.size = None
                run.font.color.rgb = RGBColor(0, 0, 0)
            elif is_caption:
                run.font.size = Pt(9)
                run.font.italic = True
                run.font.color.rgb = RGBColor(85, 85, 85)
            elif para not in p[:8]:
                run.font.size = Pt(10.5)
        if is_caption:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.keep_with_next = False
        if para.text.startswith('Part ') and para.style.name == 'Heading 1':
            para.paragraph_format.page_break_before = False
    p[117].paragraph_format.page_break_before = True
    for index, para in enumerate(p[:8]):
        for run in para.runs:
            run.font.name = 'Calibri'
            run.font.color.rgb = RGBColor(0, 0, 0)
            if index == 0:
                run.font.size = Pt(22)
                run.bold = True
            elif index == 1:
                run.font.size = Pt(12)
                run.bold = True
            elif index == 2:
                run.font.size = Pt(10.5)
                run.bold = False

    for index, table in enumerate(doc.tables):
        table.autofit = True
        for ri, row in enumerate(table.rows):
            for cell in row.cells:
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                if table != t[16]:
                    shading(cell, '999999' if ri == 0 and len(table.rows) > 1 else ('F2F2F2' if ri % 2 == 0 else 'FFFFFF'))
                for para in cell.paragraphs:
                    para.paragraph_format.space_after = Pt(2)
                    para.paragraph_format.line_spacing = 1.02
                    for run in para.runs:
                        run.font.name = 'Calibri'
                        run.font.size = Pt(9 if table != t[19] else 8.5)
                        run.font.color.rgb = RGBColor(0, 0, 0)
                        if ri == 0 and len(table.rows) > 1:
                            run.bold = True
            if ri == 0 and len(table.rows) > 1:
                trpr = row._tr.get_or_add_trPr()
                header = OxmlElement('w:tblHeader')
                header.set(qn('w:val'), 'true')
                trpr.append(header)

    footer = section.footer.paragraphs[0]
    replace(footer, 'Agentic AI Cybersecurity Platform — Project Report  |  Page ')
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), 'PAGE')
    footer._p.append(field)
    for run in footer.runs:
        run.font.name = 'Calibri'
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(115, 115, 115)

    doc.save(OUT)
    print(OUT)


if __name__ == '__main__':
    main()
