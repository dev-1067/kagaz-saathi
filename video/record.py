"""Records the narrated 1080p demo: the real app, real clicks, AI voiceover and subtitles.

    python video/record.py        (needs Google Chrome, and internet for the voice and fonts)
"""
import asyncio
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import edge_tts
import imageio_ffmpeg
from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORK = Path(tempfile.mkdtemp(prefix="kagazvideo"))
OUT = HERE / "Kagaz_Saathi_Demo_1080p.mp4"
PORT = 8404
BASE = f"http://127.0.0.1:{PORT}"
VOICE, RATE = "en-US-AndrewMultilingualNeural", "-4%"
MARKS = {}
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

MODEL = json.loads((ROOT / "results" / "model_report.json").read_text(encoding="utf-8"))
FROZEN = json.loads((ROOT / "results" / "blind7_report.json").read_text(encoding="utf-8"))
NOW, OLD = FROZEN["after"], FROZEN["before"]


def pc(v):
    return f"{v * 100:.0f}"


SAY = {
    "title": "This is Kagaz Saathi, from team HackBots. Got a strange message? Ask Kagzi first.",
    "problem": "In twenty twenty five, Indians lost over twenty two thousand crore rupees to cyber fraud. Many scams work for one simple reason. In that moment, the person has nobody to ask.",
    "landing": "Kagzi is that somebody. It is a web app that works on any phone, with no install and no sign up needed to try it.",
    "xray": "Here is a fake bank message. Kagzi calls it a scam, and the Scam X-ray highlights the exact words that gave it away. Tap a highlight, and you see the reason.",
    "signin": "A family signs in. This demo account belongs to a mother who reads Hindi.",
    "dashboard": "Her dashboard shows what was checked, what was caught, and the tricks she meets most.",
    "check": "She pastes a message from a so called inspector. The verdict, the reasons and the next steps arrive in Hindi, and the app can read them aloud.",
    "genuine": "A real one time password message is left alone. A checker that cries wolf is a checker people stop using.",
    "family": "Scammers say, do not tell anyone. Kagzi does the opposite. One tap writes an alert to her daughter, ready to send on WhatsApp.",
    "recover": "And if money has already gone, minutes matter. Kagzi gives the steps in order, starting with the nineteen thirty helpline, and writes the complaint for the police and the bank. These details never leave the device.",
    "drill": "Better still is practice. In two minutes, a parent learns to tell a scam from a real message, with the lesson after every answer.",
    "accuracy": f"Under the hood, a small trained model works with clear safety rules. We froze one hundred messages before our last round of work. Correct calls rose from {pc(OLD['correct_alarm'])} to {pc(NOW['correct_alarm'])} percent, and no real message was called a scam. We wrote these messages ourselves, so real life will be harder, and the app says so.",
    "dark": "It has a calm dark mode, and every screen fits a phone.",
    "aws": "It runs live on AWS. One Lambda function with a public address, DynamoDB for accounts and history, and a single template that deploys it all.",
    "close": "Kagaz Saathi. Ask Kagzi first.",
}

FONTS = '<link href="https://fonts.googleapis.com/css2?family=Mukta:wght@400;700&family=Fraunces:opsz,wght@9..144,700&display=swap" rel="stylesheet">'
CARD_CSS = FONTS + """<style>*{margin:0;box-sizing:border-box}body{width:100vw;height:100vh;overflow:hidden;font-family:'Mukta','Segoe UI',sans-serif;color:#241f19;
background:#f6f0e4;display:flex;flex-direction:column;justify-content:center;padding:0 100px}
.k{font-size:21px;letter-spacing:.16em;text-transform:uppercase;color:#b8590f;font-weight:700;animation:up .7s both}
h1{font-family:'Fraunces',Georgia,serif;font-size:78px;line-height:1.12;margin:18px 0 24px;animation:up .7s .15s both}h1 em{font-style:normal;color:#e0762a}
p{font-size:31px;line-height:1.45;color:#4a4236;max-width:1100px;animation:up .7s .35s both}small{position:absolute;left:100px;bottom:42px;font-size:18px;color:#7b7262}
.row{display:flex;gap:22px;margin-top:40px}.box{flex:1;background:#10241e;color:#f4f1e8;border-radius:22px;padding:30px;animation:up .7s both}
.box b{display:block;font-family:'Fraunces',Georgia,serif;font-size:30px;color:#f0b35e;margin-bottom:8px}.box span{font-size:23px;line-height:1.45}
@keyframes up{from{opacity:0;transform:translateY(22px)}to{opacity:1;transform:none}}</style>"""

CARDS = {
    "title": '<div class="k">Campus to Cloud Hackathon · sponsored by AWS · Techfest, IIT Bombay</div><h1>Kagaz Saathi<br><em>Ask Kagzi first.</em></h1><p>Check any message, bill or notice. Understand it in your language. Keep your family in the loop.</p><small>Team HackBots</small>',
    "problem": '<div class="k">The problem</div><h1><em>₹22,495 crore</em><br>lost to cyber fraud in 2025.</h1><p>"Do not tell anyone." "Your account closes in two hours." The person who gets it has nobody to ask.</p><small>Ministry of Home Affairs data, as reported by ThePrint. Sources differ on the exact figure.</small>',
    "aws": '<div class="k">Built on AWS</div><h1>Live, serverless, <em>Free Tier.</em></h1><div class="row"><div class="box"><b>Lambda</b><span>The whole app and API in one function behind a Function URL</span></div><div class="box" style="animation-delay:.7s"><b>DynamoDB</b><span>Accounts, sessions, checks, family and alerts in one table</span></div><div class="box" style="animation-delay:1.4s"><b>SAM and CloudWatch</b><span>One template to deploy, logs and metrics included</span></div></div><small>Region ap-southeast-2 (Sydney)</small>',
    "close": '<div class="k">Kagaz Saathi · कागज़ साथी</div><h1>Got a strange message?<br><em>Ask Kagzi first.</em></h1><p>Try it: the link is in the submission. Code: github.com/dev-1067/kagaz-saathi</p><small>Team HackBots · If money was lost, call 1930</small>',
}

OVERLAY = """
addEventListener('DOMContentLoaded', () => {
  if (!document.querySelector('.k') || document.querySelector('.nav,.shell,.formside')) {
    const c = document.createElement('div'); c.id = 'rec-cursor';
    c.style.cssText = 'position:fixed;width:24px;height:24px;margin:-12px 0 0 -12px;border-radius:50%;background:rgba(224,118,42,.55);border:2px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.4);z-index:99999;pointer-events:none;transition:left .5s ease,top .5s ease,transform .15s;';
    c.style.left = (sessionStorage.cx || 800) + 'px'; c.style.top = (sessionStorage.cy || 420) + 'px';
    document.body.appendChild(c);
    const s = document.createElement('style'); s.textContent = '.fx-cursor,.fx-dot{display:none!important}'; document.head.appendChild(s);
    addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; sessionStorage.cx = e.clientX; sessionStorage.cy = e.clientY }, true);
    addEventListener('mousedown', () => c.style.transform = 'scale(.7)', true);
    addEventListener('mouseup', () => c.style.transform = '', true);
  }
});
"""


def duration(path):
    err = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


async def speak():
    for name, text in SAY.items():
        for attempt in range(8):   # the free voice service sometimes drops a request
            try:
                audio, words = bytearray(), []
                async for part in edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary").stream():
                    if part["type"] == "audio":
                        audio += part["data"]
                    elif part["type"] == "WordBoundary":
                        words.append((part["offset"] / 1e7, (part["offset"] + part["duration"]) / 1e7, part["text"]))
                if not audio or not words:
                    raise edge_tts.exceptions.NoAudioReceived("empty reply")
                (WORK / f"{name}.mp3").write_bytes(bytes(audio))
                MARKS[name] = words
                break
            except Exception:
                if attempt == 7:
                    raise
                await asyncio.sleep(3 * (attempt + 1))


def lines(text, limit=76):
    out, at = [], 0
    for sentence in re.split(r"(?<=[.?!])\s+", text):
        rest = sentence
        while len(rest) > limit:
            aim = min(limit, len(rest) // 2 + 8) if len(rest) < 2 * limit else limit
            cut = rest.rfind(", ", 24, aim + 1) + 1 or rest.rfind(" ", 0, aim + 1)
            out.append(rest[:cut].strip())
            rest = rest[cut:].strip()
        out.append(rest)
    spans = []
    for piece in out:
        a = text.index(piece, at)
        at = a + len(piece)
        spans.append((a, at, piece))
    return spans


def cues(name):
    text, placed, at = SAY[name], [], 0
    for start, end, word in MARKS[name]:
        i = text.find(word, at)
        if i >= 0:
            placed.append((i, start, end))
            at = i + len(word)
    found = []
    for a, b, line in lines(text):
        times = [(start, end) for i, start, end in placed if a <= i < b]
        if times:
            found.append([times[0][0], times[-1][1], line])
    for k, cue in enumerate(found):
        cue[1] = min(cue[1] + 0.45, found[k + 1][0] if k + 1 < len(found) else cue[1] + 0.45)
    return found


class Film:
    def __init__(self, page):
        self.page, self.starts, self.lengths = page, {}, {k: duration(WORK / f"{k}.mp3") for k in SAY}
        self.name = None

    def scene(self, name):
        self.finish()
        self.name, self.starts[name] = name, time.time()
        print("scene", name, f"{self.lengths[name]:.1f}s", flush=True)

    def finish(self):
        if self.name:
            left = self.starts[self.name] + self.lengths[self.name] + 0.8 - time.time()
            if left > 0:
                self.page.wait_for_timeout(left * 1000)

    def wait(self, seconds):
        self.page.wait_for_timeout(seconds * 1000)

    def click(self, locator, pause=0.6):
        locator.evaluate("e => { const r = e.getBoundingClientRect(); if (r.top < 80 || r.bottom > innerHeight - 20) e.scrollIntoView({behavior: 'smooth', block: 'center'}) }")
        self.wait(0.5)
        box = locator.bounding_box()
        self.page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.wait(0.6)
        locator.click()
        self.wait(pause)

    def show(self, locator, wait=1.5, block="center"):
        locator.evaluate(f"e => e.scrollIntoView({{behavior: 'smooth', block: '{block}'}})")
        self.wait(wait)

    def top(self, wait=0.8):
        self.page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        self.wait(wait)


def card(film, page, name):
    film.finish()
    page.set_content(CARD_CSS + CARDS[name])
    page.evaluate("document.fonts.ready")
    film.scene(name)


def goto(film, page, path, ready):
    film.finish()
    page.goto(BASE + path)
    page.wait_for_selector(ready)
    page.evaluate("document.fonts.ready")


def story(film, page):
    card(film, page, "title")
    card(film, page, "problem")

    goto(film, page, "/", "#samples .chip")
    film.scene("landing")
    film.wait(2.5)
    film.show(page.locator("#how"), 2.2, "start")

    film.finish()
    film.show(page.locator("#try"), 1.2, "start")
    film.scene("xray")
    film.click(page.locator("#samples .chip").nth(1))
    page.wait_for_selector("#t-out .xm")
    film.show(page.locator("#t-out .xray"), 1.5)
    marks = page.locator("#t-out .xm")
    for i in range(min(3, marks.count())):
        film.click(marks.nth(i), 1.1)

    goto(film, page, "/signin", ".demos")
    film.scene("signin")
    film.wait(1.2)
    film.click(page.locator(".demos button[data-p='parent']"))
    page.wait_for_selector(".greet")

    film.scene("dashboard")
    film.wait(2.5)
    film.show(page.locator("tr.click").first, 2)
    film.top()

    film.finish()
    film.click(page.locator(".side nav a[data-p='check']"))
    page.wait_for_selector("#smp .chip")
    film.scene("check")
    film.click(page.locator("#smp .chip").nth(0))
    page.wait_for_selector("#out .vtitle")
    film.wait(1.5)
    film.show(page.locator("#out .xray"), 2)
    film.show(page.locator("#say"), 1)
    film.click(page.locator("#say"), 1.5)

    film.finish()
    film.top()
    film.scene("genuine")
    film.click(page.locator("#smp .chip").nth(2))
    expect(page.locator("#out .vhead")).to_be_visible()
    film.wait(1.5)
    film.show(page.locator("#out .vtitle"), 1.5)

    film.finish()
    film.top()
    film.click(page.locator("#smp .chip").nth(1))
    page.wait_for_selector("#alert")
    film.scene("family")
    film.wait(1.5)
    film.click(page.locator("#alert"), 1.8)
    page.wait_for_selector("#alert-wa")
    film.click(page.locator(".side nav a[data-p='family']"))
    page.wait_for_selector("#ff")

    film.finish()
    film.click(page.locator(".side nav a[data-p='recover']"))
    page.wait_for_selector("#rf")
    film.scene("recover")
    film.wait(2)
    page.locator("#r-amount").press_sequentially("15000", delay=90)
    page.locator("#r-bank").press_sequentially("State Bank of India", delay=30)
    page.locator("#r-to").press_sequentially("fraud@upi", delay=40)
    film.show(page.locator(".plan"), 1.5)
    film.click(page.locator(".plan input").first, 0.8)
    film.click(page.locator("#rf button[type='submit']"), 1)
    film.show(page.locator("#r-doc"), 2.5, "start")

    goto(film, page, "/app#/drill", ".bubble")
    film.scene("drill")
    film.wait(1.2)
    for _ in range(2):
        film.click(page.locator("[data-a='1']"), 1.8)
        film.click(page.locator("#dr-next"), 0.8)

    goto(film, page, "/app#/accuracy", "table.cm")
    film.scene("accuracy")
    film.wait(3)
    film.wait(2)
    film.show(page.get_by_role("heading", name=re.compile("Frozen set")), 1.5)

    goto(film, page, "/app#/dashboard", ".greet")
    film.scene("dark")
    film.click(page.locator("#theme-seg button[data-t='dark']"), 1.5)
    film.click(page.locator(".side nav a[data-p='check']"), 1)
    page.evaluate("localStorage.setItem('kz-theme', 'light')")

    card(film, page, "aws")
    card(film, page, "close")
    film.finish()
    film.wait(1)


def assemble(frames, film, t_end):
    t0 = film.starts["title"]
    frames = [f for f in frames if f[0] <= t_end]
    first = max((i for i, f in enumerate(frames) if f[0] <= t0 + 0.2), default=0)
    frames = frames[first:]
    rows = []
    for i, (t, path) in enumerate(frames):
        nxt = frames[i + 1][0] if i + 1 < len(frames) else t_end
        rows += [f"file '{path.as_posix()}'", f"duration {max(nxt - max(t, t0), 0.001):.4f}"]
    rows.append(f"file '{frames[-1][1].as_posix()}'")
    (WORK / "frames.txt").write_text("\n".join(rows))

    inputs, chains, labels = [], [], []
    for i, (name, start) in enumerate(film.starts.items(), 1):
        inputs += ["-i", str(WORK / f"{name}.mp3")]
        ms = int((start - t0 + 0.25) * 1000)
        chains.append(f"[{i}:a]adelay={ms}|{ms}[a{i}]")
        labels.append(f"[a{i}]")
    total = t_end - t0
    graph = ";".join(chains) + ";" + "".join(labels) + f"amix=inputs={len(labels)}:normalize=0,highpass=f=70,acompressor=threshold=-18dB:ratio=2.5:attack=8:release=160,loudnorm=I=-16:TP=-1.5:LRA=9,apad[a];" \
        f"[0:v]fps=30,scale=1920:1010:flags=lanczos:in_range=pc:out_range=tv,pad=1920:1080:0:0:color=0xefe8d8,ass=subs.ass,fade=t=in:d=0.5,fade=t=out:st={total - 0.8:.2f}:d=0.8,format=yuv420p[v]"
    timed = [(start - t0 + 0.25 + a, start - t0 + 0.25 + b, line) for name, start in film.starts.items() for a, b, line in cues(name)]

    def stamp(s, comma=True):
        h, m, sec = int(s // 3600), int(s % 3600 // 60), s % 60
        return f"{h:02d}:{m:02d}:{int(sec):02d},{int(sec % 1 * 1000):03d}" if comma else f"{h}:{m:02d}:{sec:05.2f}"

    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Segoe UI,40,&H00191F22,&H00000000,&H00000000,0,1,0,0,2,60,60,13,1

[Events]
Format: Layer, Start, End, Style, Text
"""
    nl = chr(10)
    events = [f"Dialogue: 0,{stamp(a, False)},{stamp(b, False)},Default,{line}" for a, b, line in timed]
    (WORK / "subs.ass").write_text(head + nl.join(events) + nl, encoding="utf-8")
    blocks = [nl.join((str(n), f"{stamp(a)} --> {stamp(b)}", line, "")) for n, (a, b, line) in enumerate(timed, 1)]
    OUT.with_suffix(".srt").write_text(nl.join(blocks), encoding="utf-8")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(WORK / "frames.txt"), *inputs,
                    "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "19",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-t", f"{total:.2f}", str(OUT)], check=True, cwd=WORK)
    print(f"wrote {OUT} ({total:.0f} s, {len(timed)} subtitle lines)")


def main():
    asyncio.run(speak())
    print("voice ready", round(sum(duration(WORK / f"{k}.mp3") for k in SAY)), "s", flush=True)
    env = {**os.environ, "KAGAZ_DB": str(WORK / "demo.db")}
    server = subprocess.Popen([sys.executable, "-m", "kagaz.server", "--port", str(PORT)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(BASE + "/api/samples", timeout=1)
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as p:
            # 1536x808 at 1.25x is 1920x1010: text stays readable, and 70 px below is left for subtitles
            browser = p.chromium.launch(channel="chrome", args=["--force-device-scale-factor=1.25", "--hide-scrollbars"])
            context = browser.new_context(no_viewport=True, color_scheme="light")
            page = context.new_page()
            cdp = context.new_cdp_session(page)
            cdp.send("Emulation.setDeviceMetricsOverride", {"width": 1536, "height": 808, "deviceScaleFactor": 1.25, "mobile": False})
            page.add_init_script(OVERLAY)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            frames = []

            def frame(event):
                path = WORK / f"f{len(frames):06d}.jpg"
                path.write_bytes(base64.b64decode(event["data"]))
                frames.append((event["metadata"]["timestamp"], path))
                cdp.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})

            cdp.on("Page.screencastFrame", frame)
            page.set_content(CARD_CSS + CARDS["title"])
            cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 94, "maxWidth": 1920, "maxHeight": 1080})
            page.wait_for_timeout(500)
            film = Film(page)
            story(film, page)
            t_end = time.time()
            cdp.send("Page.stopScreencast")
            browser.close()
            assert not errors, errors
    finally:
        server.terminate()
    assemble(frames, film, t_end)
    shutil.rmtree(WORK, ignore_errors=True)


if __name__ == "__main__":
    main()
