#!/usr/bin/env python3
"""Build a rights-clean vertical editing reel from declared Pexels footage."""

from __future__ import annotations

import json
import math
import os
import subprocess
import urllib.request
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
STOCK = Path(os.environ.get("REEL_STOCK_DIR", ROOT / "stock"))
FPS = 30
DURATION = 15.0
SAMPLE_RATE = 48_000
TRANSITION = 0.12
FONT_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Bold.ttf"

CLIPS = [
    ("autumn.mp4", 1.0, 1.5),
    ("elephant.mp4", 2.0, 2.0),
    ("drift.mp4", 3.2, 2.1),
    ("skydiving.mp4", 1.0, 2.0),
    ("snowboard.mp4", 8.0, 2.0),
    ("motocross.mp4", 2.0, 2.0),
    ("boxing.mp4", 3.0, 2.0),
]

OVERLAYS = [
    (0.0, 1.45, "SHORT-FORM", "THAT MOVES."),
    (1.55, 3.35, "HOOK.", "IN ONE SECOND."),
    (3.4, 5.35, "PACE.", "ON EVERY BEAT."),
    (5.4, 7.2, "FLOW.", "BETWEEN WORLDS."),
    (7.3, 9.15, "ENERGY.", "WITHOUT NOISE."),
    (9.2, 11.0, "IMPACT.", "WITH INTENT."),
    (11.05, 12.85, "STORY.", "IN EVERY CUT."),
]


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def ensure_sources() -> None:
    STOCK.mkdir(parents=True, exist_ok=True)
    sources = json.loads((ROOT / "stock-sources.json").read_text())["sources"]
    downloads = {item["file"]: item["download"] for item in sources}
    for name, _, _ in CLIPS:
        path = STOCK / name
        if not path.exists():
            print(f"Downloading declared Pexels source: {name}")
            urllib.request.urlretrieve(downloads[name], path)


def get_font() -> Path:
    local = BUILD / "Poppins-Bold.ttf"
    if not local.exists():
        urllib.request.urlretrieve(FONT_URL, local)
    return local


def make_overlay(path: Path, title: str, subtitle: str, font_path: Path) -> None:
    image = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.truetype(str(font_path), 118)
    subtitle_font = ImageFont.truetype(str(font_path), 38)
    x, y = 72, 1340
    title_box = draw.textbbox((0, 0), title, font=title_font, stroke_width=1)
    width = title_box[2] - title_box[0]
    draw.rounded_rectangle((x - 26, y - 24, min(1035, x + width + 34), y + 206), 16, fill=(4, 8, 14, 178))
    draw.rectangle((x - 26, y - 24, x - 10, y + 206), fill=(84, 255, 189, 255))
    draw.text((x, y), title, font=title_font, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 130))
    draw.text((x + 5, y + 145), subtitle, font=subtitle_font, fill=(84, 255, 189, 255))
    image.save(path)


def make_final_card(path: Path, font_path: Path) -> None:
    image = Image.new("RGB", (1080, 1920), (3, 8, 14))
    pixels = image.load()
    for y in range(1920):
        for x in range(1080):
            glow = max(0.0, 1.0 - math.hypot(x - 860, y - 300) / 900.0)
            pixels[x, y] = (int(3 + 12 * glow), int(8 + 40 * glow), int(14 + 32 * glow))
    draw = ImageDraw.Draw(image)
    big = ImageFont.truetype(str(font_path), 122)
    medium = ImageFont.truetype(str(font_path), 50)
    small = ImageFont.truetype(str(font_path), 34)
    draw.rectangle((72, 470, 92, 1250), fill=(84, 255, 189))
    draw.text((140, 520), "EZEQUIEL", font=big, fill="white")
    draw.text((140, 650), "GH", font=big, fill=(84, 255, 189))
    draw.text((145, 840), "VIDEO EDITING", font=medium, fill="white")
    draw.text((145, 930), "SHORT-FORM  •  ADS  •  PRODUCT", font=small, fill=(184, 201, 211))
    draw.rounded_rectangle((140, 1100, 780, 1215), 54, fill=(84, 255, 189))
    draw.text((205, 1130), "AVAILABLE FOR PAID TRIALS", font=small, fill=(2, 12, 12))
    draw.text((145, 1390), "@eze_gh", font=medium, fill="white")
    image.save(path, quality=95)


def add_kick(audio: np.ndarray, when: float, gain: float = 1.0) -> None:
    first = int(when * SAMPLE_RATE)
    length = min(int(0.28 * SAMPLE_RATE), len(audio) - first)
    if length <= 0:
        return
    t = np.arange(length) / SAMPLE_RATE
    phase = math.tau * (68.0 * t - 38.0 * t * t)
    signal = gain * np.sin(phase) * np.exp(-t * 15.0)
    audio[first:first + length, :] += signal[:, None] * 0.82


def add_hat(audio: np.ndarray, when: float, rng: np.random.Generator) -> None:
    first = int(when * SAMPLE_RATE)
    length = min(int(0.08 * SAMPLE_RATE), len(audio) - first)
    if length <= 1:
        return
    t = np.arange(length) / SAMPLE_RATE
    noise = rng.normal(0.0, 1.0, length)
    high = np.concatenate(([noise[0]], noise[1:] - 0.88 * noise[:-1]))
    signal = high * np.exp(-t * 52.0) * 0.11
    audio[first:first + length, 0] += signal
    audio[first:first + length, 1] += signal


def add_whoosh(audio: np.ndarray, when: float, rng: np.random.Generator) -> None:
    first = max(0, int((when - 0.28) * SAMPLE_RATE))
    length = min(int(0.42 * SAMPLE_RATE), len(audio) - first)
    t = np.arange(length) / SAMPLE_RATE
    progress = t / max(t[-1], 1e-6)
    noise = rng.normal(0.0, 1.0, length)
    sweep = np.sin(math.tau * (180 * t + 1200 * t * progress))
    signal = (0.035 * noise + 0.09 * sweep) * np.sin(np.pi * progress) ** 2
    audio[first:first + length, 0] += signal * 0.75
    audio[first:first + length, 1] += signal * 1.15


def render_audio(path: Path) -> None:
    audio = np.zeros((int(DURATION * SAMPLE_RATE), 2), dtype=np.float64)
    rng = np.random.default_rng(2088220790)
    notes = [130.81, 155.56, 196.00, 233.08]
    for index, when in enumerate(np.arange(1.25, 13.0, 0.25)):
        first = int(when * SAMPLE_RATE)
        length = min(int(0.22 * SAMPLE_RATE), len(audio) - first)
        t = np.arange(length) / SAMPLE_RATE
        freq = notes[index % len(notes)]
        synth = (np.sin(math.tau * freq * t) + 0.36 * np.sin(math.tau * 2 * freq * t)) * np.exp(-t * 11.0)
        level = 0.055 + min(0.05, when / 180.0)
        audio[first:first + length, 0] += synth * level * (0.8 if index % 2 else 1.0)
        audio[first:first + length, 1] += synth * level * (1.0 if index % 2 else 0.8)
    for when in np.arange(1.38, 13.0, 0.5):
        add_kick(audio, float(when), 0.82 if when < 5 else 1.0)
    for when in np.arange(5.0, 13.0, 0.25):
        add_hat(audio, float(when), rng)
    for when in (1.38, 3.26, 5.24, 7.12, 9.0, 10.88, 12.76):
        add_whoosh(audio, when, rng)
    peak = max(1e-9, float(np.max(np.abs(audio))))
    audio = np.clip(audio / peak * 0.86, -1.0, 1.0)
    with wave.open(str(path), "wb") as output:
        output.setnchannels(2)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes((audio * 32767).astype("<i2").tobytes())


def render_video(output: Path, overlays: list[Path], final_card: Path, audio: Path) -> None:
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for name, _, _ in CLIPS:
        command += ["-i", str(STOCK / name)]
    for overlay in overlays:
        command += ["-loop", "1", "-framerate", str(FPS), "-i", str(overlay)]
    command += ["-loop", "1", "-framerate", str(FPS), "-i", str(final_card), "-i", str(audio)]

    prep = (
        "fps=30,scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,setsar=1,eq=contrast=1.12:saturation=1.18:brightness=-0.02,"
        "unsharp=5:5:0.45,settb=AVTB"
    )
    filters: list[str] = []
    for index, (_, start, duration) in enumerate(CLIPS):
        filters.append(f"[{index}:v]trim=start={start}:duration={duration},setpts=PTS-STARTPTS,{prep}[v{index}]")
    final_index = len(CLIPS) + len(overlays)
    filters.append(
        f"[{final_index}:v]trim=duration=2.24,setpts=PTS-STARTPTS,"
        "scale=1080:1920,fade=t=in:st=0:d=0.12,settb=AVTB[v7]"
    )
    offsets = [1.38, 3.26, 5.24, 7.12, 9.0, 10.88, 12.76]
    transitions = ["fadeblack", "smoothleft", "radial", "hblur", "diagtl", "squeezeh", "fadeblack"]
    previous = "v0"
    for index, (offset, transition) in enumerate(zip(offsets, transitions), start=1):
        filters.append(
            f"[{previous}][v{index}]xfade=transition={transition}:duration={TRANSITION}:offset={offset}[x{index}]"
        )
        previous = f"x{index}"
    for index, (start, end, _, _) in enumerate(OVERLAYS):
        overlay_index = len(CLIPS) + index
        filters.append(f"[{overlay_index}:v]scale=1080:1920,format=rgba[o{index}]")
        filters.append(
            f"[{previous}][o{index}]overlay=0:0:eof_action=repeat:enable='between(t,{start},{end})'[t{index}]"
        )
        previous = f"t{index}"
    filters.append(f"[{previous}]format=yuv420p[vout]")
    audio_index = final_index + 1
    filters.append(f"[{audio_index}:a]atrim=duration=15,asetpts=PTS-STARTPTS,loudnorm=I=-14:TP=-1.2:LRA=7[aout]")
    command += [
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "[aout]", "-t", "15",
        "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-profile:v", "high",
        "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", str(output),
    ]
    run(command)


def main() -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    ensure_sources()
    font = get_font()
    overlays: list[Path] = []
    for index, (_, _, title, subtitle) in enumerate(OVERLAYS):
        path = BUILD / f"overlay-{index + 1:02d}.png"
        make_overlay(path, title, subtitle, font)
        overlays.append(path)
    final_card = BUILD / "final-card.jpg"
    make_final_card(final_card, font)
    audio = BUILD / "original-audio.wav"
    render_audio(audio)
    output = ROOT / "ezequiel-gh-vertical-editing-reel.mp4"
    render_video(output, overlays, final_card, audio)
    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(output),
        "-vf", "fps=1,scale=270:480,tile=5x3", "-frames:v", "1", str(BUILD / "contact-sheet.jpg"),
    ])
    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", "13.2", "-i", str(output),
        "-frames:v", "1", str(ROOT / "poster.jpg"),
    ])


if __name__ == "__main__":
    main()
