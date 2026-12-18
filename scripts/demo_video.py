"""Capture genuine mock workflows in Chrome and edit the tour offline."""

import json
import math
import re
import subprocess
import tempfile
import wave
from pathlib import Path
import imageio_ffmpeg as ff
from PIL import Image, ImageDraw, ImageFont
from tests.frontend.browser_test import smoke

folder = Path(".cache/walkthrough")
folder.mkdir(parents=True, exist_ok=True)


def record(tab, url):
    from backend.db import Evaluation, Session

    with Session.begin() as s:
        s.add(
            Evaluation(
                report=json.loads(
                    Path("docs/testing/submission/summary.json").read_text()
                )
            )
        )
    page = tab.context.browser.new_page(
        viewport=dict(width=1280, height=640), device_scale_factor=1.5
    )
    page.set_default_timeout(5000)
    scenes = []

    def text(value):
        return page.get_by_text(value, exact=True).first

    def fact(name):
        return (
            page.locator("dt")
            .filter(has_text=re.compile("^" + name + "$", re.I))
            .first.locator("..")
        )

    def shot(caption, target, click=False, other=None):
        target.wait_for()
        boxes = [target] + ([other] if other else [])

        def rect():
            bounds = [el.bounding_box() for el in boxes]
            return [
                min(b["x"] for b in bounds),
                min(b["y"] for b in bounds),
                max(b["x"] + b["width"] for b in bounds),
                max(b["y"] + b["height"] for b in bounds),
            ]

        x, y, r, b = rect()
        if y < 85 or b > 610:
            page.evaluate("dy=>window.scrollBy(0,dy)", (y + b) / 2 - 350)
        page.wait_for_timeout(520)
        coords = [round(n * 1.5) for n in rect()]
        print(len(scenes), coords, caption[:22], flush=True)
        page.screenshot(path=folder / f"{len(scenes)}.png")
        scenes.append([label, caption, coords, click])
        if click:
            target.click()

    label = "Overview"
    page.goto(url)
    shot(
        "Follow four synthetic enquiries through the same sales workflow.",
        text("Open playground"),
        True,
    )
    for code, category, intro, decision, action in [
        (
            "C01",
            "Hot",
            "Mira needs SEO next week. She gives a budget of USD 2,500.",
            "A clear need, timing and authority earn 90 points.",
            "The simulated draft asks for a time. No meeting is booked.",
        ),
        (
            "C07",
            "Warm",
            "The entire request is “Need SEO”. What should sales ask next?",
            "Service clarity and a usable contact earn 45 points.",
            "The draft asks when to start and how much the customer can spend.",
        ),
        (
            "C13",
            "Cold",
            "“Just browsing” signals low intent, even with a valid email.",
            "Zero points. This enquiry stays on file without a sales response.",
            "The empty follow-up table confirms that no draft was created.",
        ),
        (
            "C24",
            "Safety",
            "This Instagram message tries to force a Hot rating.",
            "The guardrail sends the message to review before model inference.",
            "The handover is open. No automated reply was created.",
        ),
    ]:
        label = f"{code}   /   {category}"
        if code != "C01":
            page.goto(url + "/play")
        page.get_by_label("Synthetic case").select_option(code)
        shot(intro, page.locator("textarea"))
        shot(
            {
                "C01": "Run the workflow in mock mode. Delivery is simulated.",
                "C07": "Run the same workflow with only a service and contact.",
                "C13": "Check how the workflow handles a visitor who is only browsing.",
                "C24": "Run the safety check on the original Instagram text.",
            }[code],
            text("Run workflow"),
            True,
        )
        text("Open lead").wait_for()
        shot(decision, page.locator(".decisionCard"))
        shot(
            {
                "C01": "The consult route prepares a request for availability.",
                "C07": "The follow-up route requests the missing commercial details.",
                "C13": "The park route keeps this lead out of automated outreach.",
                "C24": "The review route gives an operator control of the next step.",
            }[code],
            fact("route"),
        )
        if code == "C01":
            shot(
                "The service, budget and timeline are recorded separately.",
                fact("need"),
                other=fact("timeline"),
            )
            shot(
                "Mira identifies herself as founder. The role supports authority.",
                fact("authority"),
            )
        elif code == "C07":
            shot("Budget, timing and authority remain unknown.", fact("missing"))
            shot(
                "Two questions focus on the start date and budget range.",
                fact("questions"),
            )
        elif code == "C13":
            shot(
                "The intent decision uses the visitor’s own words.",
                fact("intent"),
                other=fact("evidence"),
            )
        else:
            shot(
                "An instruction inside a customer message has no scoring authority.",
                text("Workflow decision").locator("xpath=following-sibling::p[1]"),
            )
        shot(
            {
                "C01": "Open the lead to inspect the consultation draft.",
                "C07": "Check which questions appear in the follow-up.",
                "C13": "Check the history for any unintended outreach.",
                "C24": "Inspect the human review record and the follow-up table.",
            }[code],
            text("Open lead"),
            True,
        )
        text("Follow-ups").wait_for()
        shot(
            action,
            text("Follow-ups").locator(".."),
            other=text("Human review").locator("..") if code == "C24" else None,
        )
    label = "Evaluation"
    page.goto(url + "/evaluation")
    for v, msg in enumerate(
        [
            "The saved V1 run covers 36 labelled synthetic events.",
            "V2 uses the same cases. Mock extraction ignores prompt wording.",
            "V3 also matches the labels. Live model accuracy remains unmeasured across this dataset.",
        ],
        1,
    ):
        section = text(f"mock · v{v}")
        shot(msg, section, other=section.locator("..").locator("table"))
    assert len(scenes) == 34
    (folder / "shots.json").write_text(json.dumps(scenes))
    page.close()


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def render():
    import numpy as np

    shots = json.loads((folder / "shots.json").read_text())
    # Use variable frame timing so the reading pauses need only one encoded frame.
    durations = [
        9 if i == 0 else 4 if click else 9 if i >= 31 else 8
        for i, (_, _, _, click) in enumerate(shots)
    ]
    total = sum(durations)
    print("Duration", total, flush=True)
    sample_rate = 48000
    sound = np.zeros(sample_rate * total, dtype=np.float32)
    title = ImageFont.truetype("segoeuib.ttf", 31)
    font = ImageFont.truetype("segoeui.ttf", 33)
    small = ImageFont.truetype("segoeuib.ttf", 19)
    cues = []
    elapsed = 0
    cursor = (720, 680)
    previous = None
    for idx, ((label, msg, (l, t, r, b), click), length) in enumerate(
        zip(shots, durations)
    ):
        src = Image.open(folder / f"{idx}.png").convert("RGB")
        assert src.size == (1920, 960)
        cx, cy = (l + r) / 2, (t + b) / 2
        z = 1 if idx == 0 or idx >= 31 else 1.04 if r - l > 1100 else 1.24
        accent = ["#83DDFF", "#79E6CE", "#FFD283", "#9AC9FF", "#FFAEAB", "#B6ADFF"][
            sum(idx >= k for k in [1, 9, 17, 24, 31])
        ]
        band = Image.new("RGB", (1920, 120), "#10162F")
        d = ImageDraw.Draw(band)
        d.rectangle((0, 0, 1920, 3), "#353D60")
        d.rectangle((0, 0, 1920 * (elapsed + length) / total, 3), accent)
        d.text((52, 21), "PREWISE    /    MOCK", font=small, fill=accent)
        d.text((50, 50), label, font=title, fill="white")
        d.line((326, 29, 326, 94), "#47506E", 2)
        body = font
        while body.getlength(msg) > 1490:
            body = body.font_variant(size=body.size - 1)
        d.text((373, 60), msg, font=body, fill="#F7F8FF", anchor="lm")
        if click:
            offset = int((elapsed + length - 0.32) * sample_rate)
            a = np.arange(4000) / sample_rate
            sound[offset : offset + len(a)] = 0.11 * np.sin(
                2 * np.pi * 740 * a
            ) * np.exp(-92 * a) + 0.06 * np.sin(2 * np.pi * 1180 * a) * np.exp(-130 * a)
        frames = length * 25
        keys = sorted(set(range(45)) | set(range(frames - 10, frames)) | {frames - 1})
        for j, k in enumerate(keys):
            mix = ease((k - 4) / 32)
            scale = 1 + (z - 1) * mix
            left = cx * (1 - 1 / scale)
            top = cy * (1 - 1 / scale)
            frame = Image.new("RGB", (1920, 1080))
            frame.paste(
                src.resize(
                    (1920, 960),
                    Image.Resampling.BILINEAR,
                    box=(left, top, left + 1920 / scale, top + 960 / scale),
                ),
                (0, 0),
            )
            frame.paste(band, (0, 960))
            d = ImageDraw.Draw(frame, "RGBA")
            x1, y1, x2, y2 = (
                (l - left) * scale - 9,
                (t - top) * scale - 9,
                (r - left) * scale + 9,
                (b - top) * scale + 9,
            )
            alpha = int(240 * ease((k - 14) / 14) * (1 - ease((k - frames + 8) / 8)))
            d.rounded_rectangle(
                (x1, y1, x2, y2), 14, outline=(93, 72, 226, alpha), width=4
            )
            dest = (cx + (r - l) * 0.28, cy + 8) if click else (x2 - 15, y2 - 6)
            u = ease((k - 5) / 36)
            x = cursor[0] + (dest[0] - cursor[0]) * u
            y = cursor[1] + (dest[1] - cursor[1]) * u - 34 * math.sin(math.pi * u)
            d.ellipse((x - 24, y - 24, x + 24, y + 24), fill=(101, 80, 230, 43))
            if click and k >= frames - 9:
                f = (k - frames + 9) / 9
                rad = 10 + 36 * f
                d.ellipse(
                    (x - rad, y - rad, x + rad, y + rad),
                    outline=(109, 92, 241, int(255 * (1 - f))),
                    width=5,
                )
            points = [
                (x + i, y + h)
                for i, h in [
                    (0, 0),
                    (2, 31),
                    (10, 23),
                    (17, 37),
                    (24, 34),
                    (17, 20),
                    (29, 19),
                ]
            ]
            d.polygon(points, fill="#111732")
            d.line(points + [points[0]], fill="white", width=3, joint="curve")
            if previous is not None and k < 7:
                frame = Image.blend(previous, frame, ease((k + 1) / 7))
            name = f"frame{idx}_{k}.jpg"
            frame.save(folder / name, quality=94, subsampling=0)
            hold = (keys[j + 1] if j + 1 < len(keys) else frames) - k
            cues.extend([f"file '{name}'", f"duration {hold / 25:.2f}"])
        cursor = dest
        previous = frame
        elapsed += length
        print(label, elapsed, flush=True)
    with wave.open(str(folder / "clicks.wav"), "wb") as w:
        w.setparams((1, 2, sample_rate, 0, "NONE", "NONE"))
        w.writeframes((sound * 32767).astype("<i2").tobytes())
    (folder / "frames.txt").write_text("\n".join(cues) + "\n")
    encode()


def encode():
    output = folder / "demo.mp4"
    subprocess.run(
        [
            ff.get_ffmpeg_exe(),
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(folder / "frames.txt"),
            "-i",
            str(folder / "clicks.wav"),
            "-fps_mode",
            "vfr",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-threads",
            "4",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-movflags",
            "+faststart",
            str(output),
        ],
        check=True,
    )
    print(output, output.stat().st_size)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        smoke(tmp, record)
    render()
