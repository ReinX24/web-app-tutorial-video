"""Narrate, render, and check a screen-recorded web app tutorial."""
import argparse
import asyncio
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
import textwrap
import sys

from tutorial_words import ASS_HEADER, align, blocks, dialogue, highlight, layout, prepare, replace_phrases

LEAD = 0.10
PREROLL = 0.45
TAIL_PAD = 0.50
SRT_TIME = r"\d{2,}:\d{2}:\d{2},\d{3}"


@dataclass(frozen=True)
class Cue:
    start: float
    end: float
    text: str


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def ffmpeg(*args, cwd=None):
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                    *map(str, args)], cwd=cwd, check=True)


def probe(path):
    result = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        text=True,
    )
    return json.loads(result)


def duration(metadata):
    return finite_seconds(metadata["format"]["duration"])


def finite_seconds(value):
    seconds = float(value)
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError(f"Invalid time in seconds: {value}")
    return seconds


def scene_ids(entries):
    ids = [entry["id"] for entry in entries]
    if not ids or any(
        not isinstance(identity, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", identity) for identity in ids
    ) or len(set(ids)) != len(ids):
        raise ValueError("Use at least one scene and give each scene a unique filename-safe ID.")
    return ids


def read_cues(path):
    def seconds(stamp):
        hours, minutes, rest = stamp.replace(",", ".").split(":")
        return int(hours) * 3600 + int(minutes) * 60 + float(rest)

    chunks = re.split(r"\n[ \t]*\n", path.read_text(encoding="utf-8-sig").strip())
    cues = []
    for index, chunk in enumerate(chunks, 1):
        match = re.fullmatch(rf"(\d+)\n({SRT_TIME}) --> ({SRT_TIME})\n(.+)", chunk, re.S)
        if not match or int(match[1]) != index:
            raise ValueError(f"Invalid SRT cue {index} in {path.name}.")
        start, end = seconds(match[2]), seconds(match[3])
        if end <= start or not match[4].strip():
            raise ValueError(f"Empty or reversed SRT cue {index} in {path.name}.")
        cues.append(Cue(start, end, match[4]))
    return cues


def stamp(seconds):
    ms = round(seconds * 1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def write_cues(path, cues):
    path.write_text(
        "".join(f"{i}\n{stamp(c.start)} --> {stamp(c.end)}\n{c.text}\n\n"
                for i, c in enumerate(cues, 1)),
        encoding="utf-8",
    )


async def narrate(args):
    try:
        import edge_tts
    except ModuleNotFoundError as error:
        raise ValueError("Install edge-tts in your Python environment to synthesize narration.") from error

    entries = read_json(args.narration)
    scene_ids(entries)
    args.work_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    for entry in entries:
        identity, text = entry["id"], entry["text"].strip()
        if not text:
            raise ValueError(f"Scene {identity} has no narration.")
        audio = args.work_dir / f"{identity}.mp3"
        captions = args.work_dir / f"{identity}.srt"
        display, spoken = prepare(text)
        events = []
        timings = args.work_dir / f"{identity}.words.json"
        partial = audio.with_suffix(".partial.mp3")
        try:
            with partial.open("wb") as stream:
                voice = edge_tts.Communicate(" ".join(spoken), args.voice, rate=args.rate,
                                             boundary="WordBoundary")
                async for event in voice.stream():
                    if event["type"] == "audio":
                        stream.write(event["data"])
                    elif event["type"] == "WordBoundary":
                        events.append(event)
            words = align(display, spoken, events)
            write_json(timings, words)
            write_cues(captions, [Cue(b[0]["start"], b[-1]["end"], layout(b)) for b in blocks(words)])
            read_cues(captions)
            partial.replace(audio)
        finally:
            partial.unlink(missing_ok=True)
        seconds = duration(probe(audio))
        manifest.append(dict(id=identity, audio=audio.name, captions=captions.name,
                             words=timings.name, duration=seconds))
        print(f"{identity}: {seconds:.2f}s", flush=True)
    write_json(args.work_dir / "manifest.json", manifest)


def format_caption(cue, replacements):
    text = " ".join(cue.text.split())
    for old, new in replacements.items():
        text = re.sub(re.escape(old), lambda _: new, text, flags=re.IGNORECASE)
    lines = textwrap.wrap(text, width=56)
    if len(lines) <= 2:
        return ["\n".join(lines)]
    words = text.split()
    if len(lines) == 3 and len(words) > 1:
        midpoint = min(range(1, len(words)),
                       key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
        halves = [textwrap.wrap(" ".join(part), width=56) for part in (words[:midpoint], words[midpoint:])]
        if all(len(part) <= 2 for part in halves):
            return ["\n".join(part) for part in halves]
    return ["\n".join(lines[i:i + 2]) for i in range(0, len(lines), 2)]


def timed_cues(source, start, length, replacements):
    previous_end = 0.0
    for cue in source:
        # Sentence boundaries from some speech engines overlap by a few milliseconds.
        left = max(cue.start, previous_end)
        right = min(cue.end, length)
        if right <= left:
            raise ValueError("A caption has no time left after aligning it with its narration.")
        text_blocks = format_caption(cue, replacements)
        total = sum(len(block) for block in text_blocks)
        if not total:
            raise ValueError("A caption replacement removed all text from a cue.")
        cursor = left
        for block in text_blocks:
            stop = cursor + (right - left) * len(block) / total
            yield Cue(start + cursor, start + stop, block)
            cursor = stop
        previous_end = right


def verify(video, srt):
    details = probe(video)
    video_streams = [s for s in details["streams"] if s["codec_type"] == "video"]
    audio_streams = [s for s in details["streams"] if s["codec_type"] == "audio"]
    if not any((s["codec_name"], s["width"], s["height"]) == ("h264", 1920, 1080)
               for s in video_streams) or not any(s["codec_name"] == "aac" for s in audio_streams):
        raise ValueError("Expected 1920×1080 H.264 video with AAC audio.")
    length = duration(details)
    cues = read_cues(srt)
    elapsed = 0.0
    for index, cue in enumerate(cues, 1):
        if cue.start < elapsed or cue.end > length + 0.05 or len(cue.text.splitlines()) > 2:
            raise ValueError(f"Overlapping, out-of-range, or oversized SRT cue {index}.")
        elapsed = cue.end
    ffmpeg("-xerror", "-i", video, "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-")
    print(f"Verified {length:.2f}s, 1080p H.264/AAC, {len(cues)} caption cues.")


def render(args):
    capture, manifest = read_json(args.capture), read_json(args.manifest)
    timings = capture["timings"]
    if scene_ids(timings) != scene_ids(manifest):
        raise ValueError("The capture and narration manifest need the same scenes in the same order.")
    starts = [finite_seconds(scene["start"]) for scene in timings]
    end = finite_seconds(capture["end"])
    scene_ends = starts[1:] + [end]
    if any(stop <= start for start, stop in zip(starts, scene_ends)):
        raise ValueError("Scene timestamps must increase and end before the capture end.")
    video = (args.capture.parent / capture["video"]).resolve()
    recorded_end = duration(probe(video))
    if end > recorded_end + TAIL_PAD:
        raise ValueError("The recorded video ends before its capture manifest does.")
    replacements = read_json(args.caption_map) if args.caption_map else {}
    if not isinstance(replacements, dict) or any(
        not key or not isinstance(value, str) or not value.strip() for key, value in replacements.items()
    ):
        raise ValueError("Caption replacements need nonempty phrases and replacement text.")
    destination = args.output.resolve()
    if destination.suffix.lower() != ".mp4":
        raise ValueError("The output filename must end with .mp4.")
    sidecar = destination.with_suffix(".srt")
    if destination.exists() or sidecar.exists():
        raise ValueError("Output already exists. Render to a fresh staging filename.")
    if destination == video:
        raise ValueError("Use a separate filename for the output and source recording.")

    destination.parent.mkdir(parents=True, exist_ok=True)
    trim_start = max(0, starts[0] - PREROLL)
    with tempfile.TemporaryDirectory(prefix="tutorial-render-", dir=destination.parent) as temporary:
        work = Path(temporary)
        clips, cues, events = [], [], []
        silence = starts[0] - trim_start
        if silence > 0.001:
            ffmpeg("-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{silence:.3f}", work / "lead.wav")
            clips.append("lead.wav")
        for index, (scene, start, stop) in enumerate(zip(manifest, starts, scene_ends)):
            audio = args.manifest.parent / scene["audio"]
            length = duration(probe(audio))
            window = stop - start
            if length + LEAD > window:
                raise ValueError(f"Scene {scene['id']} needs {length + LEAD:.2f}s for narration, "
                                 f"but the recording gives it {window:.2f}s. Extend the scene.")
            local = f"scene-{index:03}.wav"
            ffmpeg("-i", audio, "-af", "adelay=100,apad", "-t", f"{window:.3f}",
                   "-ar", "48000", "-ac", "1", work / local)
            clips.append(local)
            offset = start - trim_start + LEAD
            if scene.get("words"):
                words = read_json(args.manifest.parent / scene["words"])
                if not words:
                    raise ValueError(f"Missing word timings for {scene['id']}.")
                previous = 0
                for word in words:
                    word["start"] = max(previous, finite_seconds(word["start"]))
                    previous = word["end"] = min(length, finite_seconds(word["end"]))
                    if previous <= word["start"] or not word["text"].strip():
                        raise ValueError(f"Invalid word timing for {scene['id']}.")
                for block in blocks(replace_phrases(words, replacements)):
                    cues.append(Cue(offset + block[0]["start"], offset + block[-1]["end"], layout(block)))
                    events.extend(highlight(block, offset))
            else:
                print(f"Warning: {scene['id']} has no word timestamps. Static captions only.", file=sys.stderr)
                for cue in timed_cues(read_cues(args.manifest.parent / scene["captions"]),
                                      offset, length, replacements):
                    cues.append(cue)
                    events.append(dialogue(cue.start, cue.end, layout([{"text": cue.text}], False)))
        if cues[-1].end > recorded_end - trim_start + 0.05:
            raise ValueError("The recording ends before the final narration caption.")
        (work / "audio.txt").write_text("\n".join(f"file '{clip}'" for clip in clips) + "\n", encoding="ascii")
        srt = work / "captions.srt"
        write_cues(srt, cues)
        (work / "captions.ass").write_text(ASS_HEADER + "".join(events), encoding="utf-8")
        staged = work / "episode.mp4"
        filters = (
            f"trim=start={trim_start:.3f}:end={end:.3f},setpts=PTS-STARTPTS,fps=25,"
            "scale=1728:972:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            "pad=1920:1080:(ow-iw)/2:(972-ih)/2:color=0x111827,setsar=1,"
            f"tpad=stop_mode=clone:stop_duration={TAIL_PAD},"
            "ass=captions.ass"
        )
        ffmpeg("-i", video, "-f", "concat", "-safe", "1", "-i", "audio.txt",
               "-map", "0:v:0", "-map", "1:a:0", "-vf", filters, "-af", "loudnorm=I=-17:TP=-1.5:LRA=7",
               "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-ar", "48000", "-b:a", "128k", "-movflags", "+faststart",
               "-t", f"{end - trim_start:.3f}", staged, cwd=work)
        verify(staged, srt)
        staged.rename(destination)
        try:
            srt.rename(sidecar)
        except OSError:
            destination.unlink()
            raise
    print(f"Saved {destination} and {sidecar.name}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    voice = commands.add_parser("narrate", help="Synthesize per-scene voice and captions.")
    voice.add_argument("narration", type=Path)
    voice.add_argument("--work-dir", type=Path, required=True)
    voice.add_argument("--voice", required=True)
    voice.add_argument("--rate", default="-15%", help="Narration speed (default %(default)s).")
    video = commands.add_parser("render", help="Render scene narration and captions into a staged MP4.")
    video.add_argument("capture", type=Path)
    video.add_argument("manifest", type=Path)
    video.add_argument("--output", type=Path, required=True)
    video.add_argument("--caption-map", type=Path)
    check = commands.add_parser("verify", help="Decode the MP4 and check its SRT.")
    check.add_argument("video", type=Path)
    check.add_argument("--srt", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "narrate":
            asyncio.run(narrate(args))
        elif args.command == "render":
            render(args)
        else:
            verify(args.video, args.srt or args.video.with_suffix(".srt"))
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"tutorial_media: {error}\n")


if __name__ == "__main__":
    main()

