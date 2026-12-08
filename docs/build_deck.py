"""Builds the pitch deck. Numbers come from results/*.json, screenshots from docs/deck_shots.

    python docs/build_deck.py
"""
import io
import json
from pathlib import Path

import qrcode
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
SHOTS = DOCS / "deck_shots"
CFG = json.loads((DOCS / "config.json").read_text(encoding="utf-8"))
REPO = "https://github.com/dev-1067/kagaz-saathi"
FROZEN = json.loads((ROOT / "results" / "blind7_report.json").read_text(encoding="utf-8"))
NOW, OLD = FROZEN["after"], FROZEN["before"]
MODEL = json.loads((ROOT / "results" / "model_report.json").read_text(encoding="utf-8"))

PAPER, INK, SOFT, MUTE = "F6F0E4", "241F19", "4A4236", "7B7262"
DARK, GREEN, SAFFRON, GOLD = "10241E", "1F5F4A", "E0762A", "F0B35E"
WHITE, LINE, RED, REDBG, MINT = "FFFFFF", "E5DAC4", "C22F42", "FDE9EC", "E4F2EA"
HEAD, BODY, DEVA = "Georgia", "Segoe UI", "Nirmala UI"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


def rgb(c):
    return RGBColor.from_string(c)


def slide(bg=PAPER, notes=""):
    s = prs.slides.add_slide(prs.slide_layouts[5])   # "Title Only", so every slide has a real title
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(bg)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def runs(paragraph, parts, size, color, bold=False, font=BODY):
    if isinstance(parts, str):
        parts = [(parts, {})]
    for text, o in parts:
        r = paragraph.add_run()
        r.text = text
        f = r.font
        f.size, f.bold, f.italic = Pt(o.get("size", size)), o.get("bold", bold), o.get("italic", False)
        f.color.rgb = rgb(o.get("color", color))
        f.name = o.get("font", font)
        props = r._r.get_or_add_rPr()
        for tag in ("a:cs",):   # Devanagari needs the complex-script face too
            el = props.find(qn(tag))
            if el is None:
                el = props.makeelement(qn(tag), {})
                props.append(el)
            el.set("typeface", DEVA)


def fill_frame(tf, lines, size, color, bold, font, align, spacing, after):
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment, p.line_spacing, p.space_after = align, spacing, Pt(after)
        runs(p, line, size, color, bold, font)


def text(s, x, y, w, h, lines, size=18, color=INK, bold=False, font=BODY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.05, after=0):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    fill_frame(tf, [lines] if isinstance(lines, str) else lines, size, color, bold, font, align, spacing, after)
    return box


def title(s, words, kicker, color=INK, kick=SAFFRON, y=0.78, w=12.1, size=34):
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.6), Inches(y), Inches(w), Inches(0.75)
    tf = t.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.clear()
    fill_frame(tf, [words], size, color, True, HEAD, PP_ALIGN.LEFT, 1.0, 0)
    text(s, 0.6, y - 0.38, w, 0.3, kicker.upper(), 13, kick, True)


def card(s, x, y, w, h, fill=WHITE, line=LINE, radius=0.12, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    c = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        c.adjustments[0] = min(radius / min(w, h), 0.5)
    c.fill.solid()
    c.fill.fore_color.rgb = rgb(fill)
    if line:
        c.line.color.rgb, c.line.width = rgb(line), Pt(1)
    else:
        c.line.fill.background()
    c.shadow.inherit = False
    return c


def label(c, lines, size=16, color=INK, bold=False, align=PP_ALIGN.CENTER, font=BODY):
    tf = c.text_frame
    tf.margin_left = tf.margin_right = Inches(0.1)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    fill_frame(tf, [lines] if isinstance(lines, str) else lines, size, color, bold, font, align, 1.0, 0)


def badge(s, x, y, n, fill=SAFFRON, d=0.5):
    c = card(s, x, y, d, d, fill, None, shape=MSO_SHAPE.OVAL)
    label(c, str(n), 17, WHITE, True)


def picture(s, name, x, y, w, h, crop=None, border=LINE):
    """Fills the w x h box with the screenshot, cropping from the given part (fractions of the image)."""
    im = Image.open(SHOTS / name).convert("RGB")
    if crop:
        im = im.crop((int(crop[0] * im.width), int(crop[1] * im.height), int(crop[2] * im.width), int(crop[3] * im.height)))
    want = w / h
    if im.width / im.height > want:
        im = im.crop((0, 0, int(im.height * want), im.height))
    else:
        im = im.crop((0, 0, im.width, int(im.width / want)))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    pic = s.shapes.add_picture(buf, Inches(x), Inches(y), Inches(w), Inches(h))
    if border:
        pic.line.color.rgb, pic.line.width = rgb(border), Pt(1.25)
    pic._element.nvPicPr.cNvPr.set("descr", f"Screenshot of Kagaz Saathi: {name[:-4]}")
    return pic


def phone(s, name, x, y, w, h):
    card(s, x, y, w, h, "1B1B1B", None, 0.32)
    picture(s, name, x + 0.09, y + 0.09, w - 0.18, h - 0.18, (0, 0.082, 1, 1), None)


def arrow(s, x1, y1, x2, y2, color=SAFFRON):
    a = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    a.line.color.rgb, a.line.width = rgb(color), Pt(2.5)
    end = a.line._get_or_add_ln()
    tail = end.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    end.append(tail)


def qr(s, url, x, y, size):
    buf = io.BytesIO()
    qrcode.make(url, box_size=12, border=2).save(buf, "PNG")
    pic = s.shapes.add_picture(buf, Inches(x), Inches(y), Inches(size), Inches(size))
    pic._element.nvPicPr.cNvPr.set("descr", f"QR code for {url}")


pc = lambda v: f"{v * 100:.0f}%"
flagged = round(NOW["scam_flagged_rate"] * NOW["n"] / 2)

# 1 ── title
s = slide(DARK, "Hello. I am Devaansh from team HackBots. Kagaz Saathi means 'paper companion'. The idea in one line: got a strange message? Ask Kagzi first.")
title(s, "Kagaz Saathi", "Campus to Cloud Hackathon  ·  sponsored by AWS  ·  Techfest, IIT Bombay", WHITE, GOLD, y=1.75, w=8.2, size=66)
text(s, 0.6, 3.0, 8, 0.6, "कागज़ साथी", 32, GOLD, True, DEVA)
text(s, 0.6, 3.85, 7.8, 0.9, "Got a strange message? Ask Kagzi first.", 28, WHITE, False, HEAD)
text(s, 0.6, 4.6, 7.4, 1.0, "Scam check in plain words, in your language, with your family in the loop.", 19, "BFD3C9")
c = card(s, 0.6, 5.85, 2.55, 0.55, SAFFRON, None)
label(c, "Live on AWS", 16, WHITE, True)
text(s, 3.4, 5.96, 5, 0.4, "Team HackBots  ·  Devaansh Sharma, TCET Mumbai", 15, "BFD3C9")
phone(s, "phone_hi.png", 9.35, 0.45, 3.2, 6.6)

# 2 ── problem
s = slide(notes="Indians lost over 22 thousand crore rupees to cyber fraud in 2025. Digital arrest, fake KYC, fake electricity cut-off. They all rely on fear and secrecy. The victim has nobody to ask in that moment.")
title(s, "The scam wins when you have nobody to ask", "The problem")
card(s, 0.6, 1.85, 5.6, 4.95, DARK, None, 0.2)
text(s, 1.0, 2.35, 5.0, 1.1, "₹22,495", 76, GOLD, True, HEAD)
text(s, 1.0, 3.55, 4.9, 0.6, "crore lost to cyber fraud in 2025", 22, WHITE, True)
text(s, 1.0, 4.45, 4.8, 1.4, "Fear, a deadline and one instruction: do not tell anyone. Parents, grandparents and first-job students are on their own when it arrives.", 18, "BFD3C9", spacing=1.15)
text(s, 1.0, 6.3, 5.0, 0.3, "Source: MHA data as reported by ThePrint (theprint.in)", 11, "8FA79B")
traps = [("“You are under digital arrest. Stay on the video call. Do not tell anyone.”", "Fake police or CBI"),
         ("“Your account will be blocked today. Update KYC at sbi-kyc-update.in”", "Look-alike bank link"),
         ("“Electricity will be cut at 9:30 tonight. Call this number now.”", "Panic deadline"),
         ("“Earn ₹3,000 a day by liking videos. Pay a small fee to unlock.”", "Task job trap")]
for i, (msg, kind) in enumerate(traps):
    y = 1.85 + i * 1.26
    card(s, 6.55, y, 6.2, 1.12)
    text(s, 6.85, y + 0.13, 5.7, 0.6, msg, 16, INK, spacing=1.0)
    text(s, 6.85, y + 0.76, 5.7, 0.3, kind.upper(), 11, RED, True)

# 3 ── solution
s = slide(notes="Kagzi is the somebody. Paste or share the message. You get a verdict with reasons, clear next steps in your language, and one tap to tell your family. No install, no sign-up to try.")
title(s, "Kagzi is the somebody you ask", "The solution", w=8.4)
steps = [("Paste, share or photograph", "SMS, WhatsApp forward, bill or notice. No sign-up to try."),
         ("See the verdict and why", "Scam, be careful or genuine, with the words that gave it away."),
         ("Know what to do next", "Plain steps in English, Hindi or Marathi, read aloud if you want."),
         ("Tell your family", "One tap writes the alert. The secrecy the scammer asked for is broken.")]
for i, (h, d) in enumerate(steps):
    y = 1.85 + i * 1.28
    card(s, 0.6, y, 8.1, 1.12)
    badge(s, 0.9, y + 0.31, i + 1, GREEN)
    text(s, 1.65, y + 0.15, 6.8, 0.4, h, 22, INK, True, HEAD)
    text(s, 1.65, y + 0.62, 6.9, 0.4, d, 16, SOFT)
phone(s, "phone_hi.png", 9.45, 0.45, 3.2, 6.6)

# 4 ── X-ray
s = slide(notes="This is the Scam X-ray. It does not just say scam. It marks the words that did it, and each mark links to a reason. A person learns the pattern, so the next one is easier to spot.")
title(s, "Scam X-ray shows the words that gave it away", "What makes the answer believable")
card(s, 0.6, 1.8, 7.5, 5.15)
picture(s, "xray.png", 0.85, 2.05, 7.0, 7.0 * 294 / 882, border=None)
picture(s, "reasons.png", 0.85, 4.8, 7.0, 7.0 * 218 / 882, border=None)
points = [("Not a black box", "Every highlight is tied to a numbered reason. Tap one and the other lights up."),
          ("Teaches while it protects", "The user sees the trick: the deadline, the threat, the fake web address."),
          ("Honest when unsure", "A middle verdict, “be careful”, instead of a confident guess.")]
for i, (h, d) in enumerate(points):
    y = 1.9 + i * 1.7
    badge(s, 8.55, y, i + 1)
    text(s, 9.25, y + 0.02, 3.5, 0.8, h, 20, INK, True, HEAD)
    text(s, 9.25, y + (0.8 if len(h) > 22 else 0.5), 3.5, 0.9, d, 15, SOFT, spacing=1.1)

# 5 ── beyond the verdict
s = slide(notes="Detection alone is not enough. If money has gone, Kagzi gives the first-hour plan and writes the complaint. Before anything happens, families can practise with real-versus-scam rounds. And the family page closes the loop.")
title(s, "Help before, during and after the scam", "More than a detector")
cols = [("Before", "Practice: scam or real?", "Eight quick rounds with the lesson after each answer. A score to share with parents.", "drill.png", (0.2, 0.2, 0.745, 0.88)),
        ("During", "Family in the loop", "Add a daughter or son once. One tap prepares the WhatsApp alert.", "family.png", (0.2, 0.2, 0.6, 0.7)),
        ("After", "Money already gone?", "1930 first, then steps by payment type and a ready complaint. Nothing leaves the device.", "recover.png", (0.6, 0.13, 0.985, 0.77))]
for i, (when, h, d, shot, crop) in enumerate(cols):
    x = 0.6 + i * 4.12
    card(s, x, 1.8, 3.9, 5.15)
    picture(s, shot, x + 0.18, 1.98, 3.54, 2.75, crop)
    text(s, x + 0.25, 4.95, 3.4, 0.3, when.upper(), 12, SAFFRON, True)
    text(s, x + 0.25, 5.27, 3.5, 0.45, h, 20, INK, True, HEAD)
    text(s, x + 0.25, 5.85, 3.45, 1.0, d, 15, SOFT, spacing=1.1)

# 6 ── product
s = slide(notes="This is the household dashboard: what was checked, what was caught, and the tricks this family meets most. It is a full product with accounts, history and settings, in light and dark mode.")
title(s, "A working product, not a mock-up", "Household dashboard")
picture(s, "dashboard.png", 0.6, 1.8, 8.9, 5.2)
facts = [("3", "languages with voice: English, हिन्दी, मराठी"), ("16", "message types: 10 scam, 6 genuine"), ("41", "automated tests, plus a full browser run"), ("1930", "helpline one tap away on every risky result")]
for i, (n, d) in enumerate(facts):
    y = 1.8 + i * 1.32
    card(s, 9.8, y, 2.93, 1.18)
    text(s, 10.0, y + 0.08, 2.6, 0.55, n, 28, GREEN, True, HEAD)
    text(s, 10.0, y + 0.64, 2.6, 0.5, d, 12.5, SOFT, spacing=1.0)

# 7 ── model
s = slide(notes=f"Two layers. A small trained classifier reads the message type, and clear safety rules check things like OTP requests and look-alike links. We froze 100 messages before the last round of work: correct calls went from {pc(OLD['correct_alarm'])} to {pc(NOW['correct_alarm'])}, with no real message called a scam. I wrote those messages, so real-world numbers will be lower.")
title(s, f"{pc(NOW['correct_alarm'])} correct on 100 messages it never saw", "How it decides, and how well")
boxes = [("Message", "SMS, forward, notice", WHITE, INK), ("Trained model", "Character and word features, logistic regression, 16 types", MINT, INK),
         ("Safety rules", "OTP asks, pay-first, secrecy, look-alike links", "FBEBD8", INK), ("Verdict + reasons", "Scam · Be careful · Looks genuine", DARK, WHITE)]
for i, (h, d, fill, fg) in enumerate(boxes):
    x = 0.6 + i * 3.12
    card(s, x, 1.8, 2.7, 1.55, fill, None if fill != WHITE else LINE)
    text(s, x + 0.2, 1.97, 2.35, 0.4, h, 18, fg, True, HEAD)
    text(s, x + 0.2, 2.45, 2.35, 0.8, d, 13, fg if fill == DARK else SOFT, spacing=1.05)
    if i < 3:
        arrow(s, x + 2.74, 2.57, x + 3.08, 2.57)
card(s, 0.6, 3.65, 4.55, 3.3, DARK, None, 0.2)
text(s, 0.95, 3.9, 4, 0.35, "Correct calls, same 100 messages", 15, "BFD3C9", True)
text(s, 0.95, 4.4, 1.7, 0.8, pc(OLD["correct_alarm"]), 40, "8FA79B", True, HEAD)
arrow(s, 2.35, 4.82, 2.9, 4.82, GOLD)
text(s, 3.1, 4.2, 2.0, 1.0, pc(NOW["correct_alarm"]), 58, GOLD, True, HEAD)
text(s, 0.95, 5.2, 1.4, 0.3, "before", 13, "8FA79B")
text(s, 3.12, 5.28, 1.4, 0.3, "now", 13, GOLD)
text(s, 0.95, 5.85, 3.95, 0.9, f"Trained on {MODEL['train_size']:,} messages in English, Hinglish and Hindi. Runs in plain Python, no GPU.", 14, WHITE, spacing=1.1)
rows = [("On 100 frozen messages", "Before", "Now"),
        ("Scams flagged (scam or be careful)", pc(OLD["scam_flagged_rate"]), pc(NOW["scam_flagged_rate"])),
        ("Scams called “scam” outright", pc(OLD["scam_caught_as_scam_rate"]), pc(NOW["scam_caught_as_scam_rate"])),
        ("Real messages left alone", pc(OLD["genuine_clean_rate"]), pc(NOW["genuine_clean_rate"])),
        ("Real messages called “scam”", pc(OLD["genuine_false_scam_rate"]), pc(NOW["genuine_false_scam_rate"]))]
table = s.shapes.add_table(len(rows), 3, Inches(5.4), Inches(3.65), Inches(7.33), Inches(2.75)).table
for j, w in enumerate((4.73, 1.3, 1.3)):
    table.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    for j, value in enumerate(row):
        cell = table.cell(i, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb(GREEN if i == 0 else WHITE if i % 2 else "FBF8F1")
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.18)
        tf = cell.text_frame
        tf.clear()
        fill_frame(tf, [value], 15 if i == 0 else 16, WHITE if i == 0 else INK, i == 0 or j == 2, BODY, PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER, 1.0, 0)
text(s, 5.4, 6.55, 7.33, 0.45, f"{flagged} of 50 scams flagged. We wrote the test messages ourselves, so expect lower numbers in real life.", 12.5, MUTE)

# 8 ── architecture
s = slide(notes="The whole thing is serverless on AWS. The browser calls a Lambda Function URL. One Lambda serves the pages and the API and runs the model. DynamoDB keeps accounts, history and family. SAM deploys it in one command, CloudWatch has the logs.")
title(s, "Serverless on AWS, one template to deploy", "Architecture")


def node(x, y, w, h, head, sub, fill=WHITE, fg=INK, sub_color=SOFT):
    card(s, x, y, w, h, fill, None if fill != WHITE else LINE)
    text(s, x + 0.12, y + 0.2, w - 0.24, 0.4, head, 19, fg, True, HEAD, PP_ALIGN.CENTER)
    text(s, x + 0.15, y + 0.68, w - 0.3, h - 0.75, sub, 13.5, sub_color, align=PP_ALIGN.CENTER, spacing=1.05)


card(s, 3.65, 1.75, 9.1, 4.35, "EFE7D5", None, 0.25)
text(s, 3.95, 1.92, 5, 0.3, "AWS CLOUD  ·  ap-southeast-2", 12, MUTE, True)
node(0.6, 2.95, 2.55, 1.9, "Phone or laptop", "Web app, installs like an app, share-menu ready")
node(3.95, 2.95, 2.35, 1.9, "Function URL", "Public HTTPS address, no API server to manage")
node(6.85, 2.45, 2.75, 2.9, "AWS Lambda", "Python: pages, API, trained model, safety rules, Scam X-ray", DARK, WHITE, "BFD3C9")
node(10.15, 2.2, 2.35, 1.65, "DynamoDB", "Accounts, sessions, checks, family, alerts")
node(10.15, 4.15, 2.35, 1.65, "CloudWatch", "Logs and metrics")
arrow(s, 3.2, 3.9, 3.9, 3.9)
arrow(s, 6.33, 3.9, 6.8, 3.9)
arrow(s, 9.63, 3.2, 10.1, 3.05)
arrow(s, 9.63, 4.6, 10.1, 4.9)
extras = [("AWS SAM", "Whole stack described in one file and deployed from it"), ("Security", "PBKDF2 password hashes, HttpOnly session cookie, rate limits"), ("Privacy", "Trying it needs no account and saves nothing")]
for i, (h, d) in enumerate(extras):
    x = 0.6 + i * 4.12
    card(s, x, 6.3, 3.9, 0.85)
    text(s, x + 0.2, 6.38, 3.5, 0.3, h, 14, GREEN, True)
    text(s, x + 0.2, 6.68, 3.55, 0.45, d, 11.5, SOFT, spacing=1.0)

# 9 ── difference
s = slide(notes="Spam filters label senders. Government portals are for reporting. A general chatbot can explain, but you must know what to ask. Kagzi is built for this one moment: verdict, reasons, next steps, family and recovery in one place.")
title(s, "Built for the one moment that matters", "How it is different")
rows = [("What the person needs", "Spam filter or caller ID", "Government portals", "General AI chatbot", "Kagzi"),
        ("Check a forwarded message", "Partly", "No", "Yes", "Yes"),
        ("Shows which words are the trick", "No", "No", "If asked", "Always"),
        ("Hindi and Marathi, read aloud", "Rarely", "Partly", "Yes", "Yes"),
        ("Alerts a family member", "No", "No", "No", "One tap"),
        ("Plan after money is lost", "No", "Takes reports", "General advice", "Steps + draft"),
        ("Practice for parents", "No", "Reading material", "If asked", "Built in")]
table = s.shapes.add_table(len(rows), 5, Inches(0.6), Inches(1.85), Inches(12.13), Inches(4.4)).table
for j, w in enumerate((3.73, 2.2, 2.1, 2.1, 2.0)):
    table.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    for j, value in enumerate(row):
        cell = table.cell(i, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb(DARK if i == 0 else MINT if j == 4 else WHITE)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.18)
        tf = cell.text_frame
        tf.clear()
        fill_frame(tf, [value], 15 if i == 0 else 16, GOLD if i == 0 and j == 4 else WHITE if i == 0 else GREEN if j == 4 else INK if j == 0 else SOFT,
                   i == 0 or j in (0, 4), BODY, PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER, 1.0, 0)
text(s, 0.6, 6.5, 12.1, 0.4, "A general view of each category, not of any single product. They are useful; Kagzi puts the whole moment in one place.", 13, MUTE)

# 10 ── scale, limits, roadmap
s = slide(notes="Serverless means it grows with use and costs almost nothing when idle. The honest limits: test messages were written by us, there is no screenshot reading yet, and it advises, it cannot block. Next: screenshot reading, WhatsApp, real data with consent, more languages.")
title(s, "Ready to grow, honest about limits", "Scale, limits and next steps")
blocks = [("Why it scales", GREEN, ["No server to run: Lambda adds copies as traffic grows", "DynamoDB on demand, pay per request", "Model is a small file, no GPU and no per-check AI fee", "Idle cost is close to zero at prototype scale"]),
          ("Honest limits", RED, ["Test messages were written by us, not collected from the public", "New scam styles can slip through", "Photos are read in the browser; blurry ones can misread", "It advises; it cannot block a call or a payment"]),
          ("What comes next", SAFFRON, ["Sharper photo reading with Amazon Textract", "Check inside WhatsApp", "Learn from consented, anonymised reports", "Send family alerts through Amazon SNS", "More Indian languages"])]
for i, (h, color, items) in enumerate(blocks):
    x = 0.6 + i * 4.12
    card(s, x, 1.8, 3.9, 5.15)
    c = card(s, x + 0.25, 2.05, 3.4, 0.62, color, None)
    label(c, h, 19, WHITE, True, font=HEAD)
    for k, item in enumerate(items):
        y = 2.95 + k * 0.78
        card(s, x + 0.3, y + 0.09, 0.13, 0.13, color, None, shape=MSO_SHAPE.OVAL)
        text(s, x + 0.6, y, 3.05, 0.75, item, 14.5, INK, spacing=1.05)

# 11 ── close
s = slide(DARK, "Try it now on your phone with this code. The one line to remember: got a strange message, ask Kagzi first. If money is already lost, call 1930. Thank you.")
title(s, "Ask Kagzi first.", "Try it now", WHITE, GOLD, y=1.55, w=7.6, size=60)
text(s, 0.6, 2.8, 7.4, 1.2, "One parent who pauses, checks and tells the family is one scam that fails.", 24, "BFD3C9", font=HEAD, spacing=1.15)
c = card(s, 0.6, 4.4, 7.2, 0.85, SAFFRON, None)
label(c, "If money is already lost: call 1930", 22, WHITE, True)
text(s, 0.6, 5.65, 8, 0.35, "Code: github.com/dev-1067/kagaz-saathi", 16, WHITE)
text(s, 0.6, 6.08, 8, 0.35, "Team HackBots  ·  Devaansh Sharma  ·  Thank you", 16, "8FA79B")
card(s, 8.85, 1.2, 3.9, 5.0, WHITE, None, 0.2)
qr(s, CFG["live_url"], 9.15, 1.45, 3.3)
text(s, 8.85, 4.95, 3.9, 0.4, "Scan to open the live app", 18, INK, True, HEAD, PP_ALIGN.CENTER)
text(s, 9.1, 5.42, 3.4, 0.6, "Runs on AWS Lambda. No install, no sign-up needed to try.", 12, SOFT, align=PP_ALIGN.CENTER)

out = DOCS / "Kagaz_Saathi_Pitch_Deck.pptx"
prs.save(out)
print("wrote", out, len(prs.slides), "slides")
