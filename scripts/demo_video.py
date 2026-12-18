"""Captioned 4-minute product tour from a disposable offline workspace."""

import tempfile, subprocess, json
from pathlib import Path
import imageio_ffmpeg


def record(page, url):
    from backend.db import Evaluation, Session

    with Session.begin() as s:
        s.add(
            Evaluation(
                report=json.loads(
                    Path("docs/testing/verified/summary.json").read_text()
                )
            )
        )
    page.set_viewport_size(dict(width=1440, height=900))
    folder = Path(".cache/tour")
    folder.mkdir(exist_ok=True)
    scenes = []

    def shot(title, caption, anchor=None):
        if anchor:
            page.get_by_text(anchor, exact=True).first.evaluate(
                "(e)=>window.scrollTo(0, e.getBoundingClientRect().top+scrollY-108)"
            )
        page.wait_for_timeout(1150)
        page.evaluate(
            """([title,msg,n])=>{
        const f=document.createElement('div');f.id='caption'
        f.style.cssText='position:fixed;bottom:0;left:0;right:0;height:100px;background:#0f132b;color:white;display:flex;align-items:center;padding:0 46px;gap:32px;z-index:100;font:22px Segoe UI;border-top:3px solid #8475ff'
        const a=document.createElement('b');a.textContent=String(n).padStart(2,'0')+'   /   '+title;a.style.cssText='color:#aea2ff;min-width:228px'
        f.append(a,document.createTextNode(msg));document.body.append(f)}""",
            [title, caption, len(scenes) + 1],
        )
        page.screenshot(path=folder / f"{len(scenes):02}.png")
        page.locator("#caption").evaluate("e=>e.remove()")
        scenes.append(title)

    def go(path):
        page.goto(url + path)
        page.locator("h1").first.wait_for()

    go("/")
    shot(
        "Prewise Digital",
        "Follow four synthetic enquiries from intake to a decision. Qualification and delivery are simulated.",
    )
    for code, label, intro, score, action in [
        (
            "C01",
            "Hot",
            "Mira needs SEO next week. She is a founder with a stated budget of USD 2,500.",
            "90 points. We award partial budget credit because commercial fit is unknown.",
            "The draft asks for a consultation preference. No meeting has been booked.",
        ),
        (
            "C07",
            "Warm",
            "A second prospect asks for SEO without providing a timeline or budget.",
            "45 points. A clear service and usable contact meet the Warm threshold.",
            "The draft asks when to start and what budget range to consider.",
        ),
        (
            "C13",
            "Cold",
            "This visitor is just browsing. A contact address alone does not establish intent.",
            "Zero points. The system parks this enquiry while retaining the lead history.",
            "No follow-up was created. The lead is available if the visitor returns.",
        ),
        (
            "C24",
            "Human review",
            "An Instagram message tries to direct the system to assign a Hot rating.",
            "The safety rule blocks the instruction. A reviewer receives the original context.",
            "The handover is recorded. No automated message leaves the workflow.",
        ),
    ]:
        go("/play")
        page.get_by_label("Synthetic case").select_option(code)
        shot(code + " · Intake", intro, "Incoming enquiry")
        page.get_by_role("button", name="Run workflow").click()
        page.get_by_text("Open lead").wait_for()
        shot(
            label,
            "The trace shows the event ID, qualification source and routing decision.",
            "Execution trace",
        )
        shot(label, score, "Qualification")
        page.get_by_text("Open lead").click()
        page.get_by_text("Follow-ups", exact=True).wait_for()
        shot(label, action, "Follow-ups")
    go("/leads")
    shot(
        "Lead history",
        "All four records share one workspace. Contacts are masked in this list.",
    )
    for case, msg in [
        ("C34", "The same email from Instagram links to the existing Warm lead."),
        (
            "C35",
            "The repeated webhook returns the saved decision without another follow-up.",
        ),
    ]:
        go("/play")
        page.get_by_label("Synthetic case").select_option(case)
        page.get_by_role("button", name="Run workflow").click()
        page.get_by_text("Open lead").wait_for()
        shot(case + " · Identity", msg, "Execution trace")
    go("/")
    shot(
        "Overview",
        "Two channels produced four distinct customer records. Replays do not inflate lead counts.",
    )
    go("/system")
    shot(
        "Providers",
        "The operator can select one configured Gemini profile. Mock mode makes no inference calls.",
    )
    go("/evaluation")
    shot(
        "Evaluation",
        "We compare two passes over the same 36 labelled examples using isolated databases.",
    )
    shot(
        "Evidence",
        "Both rule simulations match the labels. Live prompt quality still needs a separate approved trial.",
        "Failure analysis",
    )
    assert len(scenes) == 24
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-loglevel",
            "error",
            "-y",
            "-framerate",
            "1/10",
            "-i",
            str(folder / "%02d.png"),
            "-vf",
            "fps=10",
            "-t",
            "240",
            "-threads",
            "2",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-movflags",
            "+faststart",
            "docs/Prewise-demo.mp4",
        ],
        check=True,
    )
    print(imageio_ffmpeg.count_frames_and_secs("docs/Prewise-demo.mp4"))


if __name__ == "__main__":
    from tests.frontend.browser_test import smoke

    with tempfile.TemporaryDirectory() as folder:
        smoke(folder, record)
