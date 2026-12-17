"""Render the README animation from the recorded local replay. No EEG or keys needed."""

import re
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DOCS = Path(__file__).resolve().parents[1] / "docs"
WIDTH, HEIGHT = 1080, 508
INK = "#10151B"
WHITE = "#F4F5F7"
MINT = "#80EFCC"
AMBER = "#FFC16D"
MID = "#AAB9C7"
RAIL = "#2B3640"
CASE = "### Sequential replay · OpenNeuro ds004148 · spectral shape and phase"


def evidence():
    block = (DOCS / "LOCAL_TRANSACTIONS.md").read_text().split(CASE)[1].split("### ")[0]
    match = re.search(
        r"Enrolled (\d+)/(\d+)\. Heartbeats (\d+)\. Restored transfers (\d+)\.", block
    )
    if not match:
        raise ValueError("Missing sequential replay totals")
    enrolled, total, beats, paid = map(int, match.groups())
    if not 0 < paid <= beats <= enrolled <= total:
        raise ValueError("Inconsistent totals")
    lines = [line for line in block.splitlines() if re.match(r"^\| \d+ \|", line)]
    for detail, count in [
        ("| Authorized heartbeat | Accepted | 500 | 0 |", beats),
        ("| No payment submitted | Denied | 500 | 0 |", beats - paid),
        ("| 40 s | Transfer 10 | Accepted | 490 | 10 |", paid),
        ("| 90 s | Transfer 10 | Accepted | 490 | 10 |", paid),
        ("| 91 s | Identical transfer 10 | Rejected | 500 | 0 |", paid),
    ]:
        if sum(line.endswith(detail) for line in lines) != count:
            raise ValueError("Unexpected ledger rows")
    return enrolled, total, beats, paid


@cache
def font(size, style):
    mono = style == "mono"
    folder = Path("/System/Library/Fonts")
    if (folder / "HelveticaNeue.ttc").exists():
        family = "Menlo.ttc" if mono else "HelveticaNeue.ttc"
        return ImageFont.truetype(str(folder / family), size, index=int(style == "bold"))
    name = "DejaVuSans" + ("Mono" if mono else "") + ("-Bold" if style == "bold" else "")
    return ImageFont.truetype(name + ".ttf", size)


def frame(step, t, results):
    enrolled, total, beats, paid = results
    img = Image.new("RGB", (WIDTH, HEIGHT), INK)
    d = ImageDraw.Draw(img)

    def put(x, y, s, size=22, color=WHITE, style="regular", anchor="lm"):
        face = font(size, style)
        rect = d.textbbox((x, y), s, font=face, anchor=anchor)
        if rect[0] < 0 or rect[2] >= WIDTH:
            raise ValueError(f"Text overflows at {s}")
        d.text((x, y), s, font=face, fill=color, anchor=anchor)

    color = AMBER if step == 4 else MINT
    put(48, 43, "Noha", 29, WHITE, "bold")
    put(151, 44, "EEG REPLAY   /   LOCAL SOROBAN WASM", 18, MID, "mono")
    put(1032, 44, f"0{step + 1} / 05", 19, color, "mono", "rm")
    for i in range(5):
        x = 48 + 199 * i
        d.rectangle((x, 81, x + 187, 84), fill=RAIL)
        if i <= step:
            d.rectangle(
                (x, 81, x + int(187 * (1 if i < step else t)), 84),
                fill=MINT if i < 4 else AMBER,
            )
    if step < 2:
        put(
            48,
            143,
            ["A month after enrollment", "The vault asks again"][step],
            46,
            WHITE,
            "bold",
        )
        put(
            49,
            202,
            [
                "Two sessions on day one. A separate return visit supplies the EEG.",
                "After heartbeat confirmation, a fresh 40-second reading gates payment.",
            ][step],
            24,
            MID,
        )
        for row, (label, count) in enumerate(
            [
                ("Enrolled", enrolled),
                ("Heartbeat verified", beats),
                ("Restored and signed", paid),
            ]
        ):
            y = 272 + 58 * row
            active = row < 2 or step == 1
            put(49, y, label, 24, WHITE if active else MID)
            for k in range(total):
                x = 352 + k * 36
                d.rounded_rectangle(
                    (x, y - 13, x + 27, y + 13),
                    radius=4,
                    fill=MINT if active and k < count else RAIL,
                )
            put(
                1031,
                y,
                f"{count}/{total}" if active else "–",
                24,
                MINT if active else MID,
                "mono",
                "rm",
            )
    else:
        put(
            48,
            139,
            ["One signed payment", "Exactly 90 seconds", "One second later"][step - 2],
            46,
            WHITE,
            "bold",
        )
        put(
            49, 197, "Each test starts from the same 500 units and the same heartbeat.", 24, MID
        )
        for x, s in [
            (49, "HEARTBEAT AGE"),
            (365, "PAYMENT"),
            (687, "WALLET"),
            (886, "RECIPIENT"),
        ]:
            put(x, 254, s, 18, MID, "mono")
        for i, age in enumerate((40, 90, 91)):
            y = 300 + 49 * i
            current = i == step - 2
            focus = color if current else WHITE if i < step - 2 else MID
            put(49, y, f"+{age} seconds", 25, focus, "bold")
            if i <= step - 2:
                put(365, y, "Denied" if age == 91 else "Accepted", 25, focus, "bold")
                put(687, y, "500" if age == 91 else "490", 24, focus, "mono")
                put(886, y, "0" if age == 91 else "10", 24, focus, "mono")
            else:
                for x in [365, 687, 886]:
                    put(x, y, "–", 24, RAIL, "mono")
    d.line((48, 443, 1031, 443), fill=RAIL, width=2)
    put(
        49,
        474,
        "Recorded results   /   Simulated clock and assets   /   No live wearer",
        19,
        MID,
    )
    put(1031, 474, "make proof-paced", 18, WHITE, "mono", "rm")
    return img


def render():
    results = evidence()
    frames = []
    for step in range(5):
        for tick in range(1, 31):
            img = frame(step, tick / 30, results)
            if tick == 1:
                page = img.quantize(colors=112)
            frames.append(img.quantize(palette=page, dither=Image.Dither.NONE))
    frames[0].save(
        DOCS / "proof.gif",
        save_all=True,
        append_images=frames[1:],
        duration=200,
        loop=0,
        optimize=True,
    )


if __name__ == "__main__":
    render()
