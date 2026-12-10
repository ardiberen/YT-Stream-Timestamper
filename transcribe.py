"""Turn a recording on this PC (video or audio file) into a caption file with Whisper. No GUI code.

* Runs on this PC with faster-whisper (no YouTube contact, no Gemini requests).
* The recording is decoded and transcribed 10 minutes at a time, so memory stays small even for a 7-hour stream.
* Each finished piece is written to "<name>.srt.partial" straight away, with a small progress file next to it. If
  the app is closed (or Stop is pressed), the next try continues from the last finished piece.
* When it's done, the partial file becomes "<name>.srt": a normal caption file the app (or anything else) reads.
* A stream that's still live can be followed: the recording is read while it's being written (GrowingFile) and
  transcribed 10 minutes at a time as it comes in, so the transcript is ready right when the stream ends.
* The speech model is downloaded from Hugging Face the first time a model size is used (the app asks first) and
  kept in the app's settings folder. Nothing else is downloaded.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Callable, Iterator, Optional

SAMPLE_RATE = 16000
CHUNK_SECONDS = 600
MODELS = {  # name -> (approximate download size, short description)
    "base": ("about 140 MB", "fast: about 20 min for a 7-hour stream on a typical PC"),
    "small": ("about 460 MB", "more accurate, about twice as slow"),
}
DEFAULT_MODEL = "base"
MEDIA_EXTS = (".mp4", ".mkv", ".mov", ".flv", ".webm", ".ts", ".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus",
              ".flac", ".wma", ".avi")


class Stopped(Exception):
    """Stop was pressed; the work so far is kept and continues next time."""


def available() -> bool:
    try:
        import faster_whisper  # noqa: F401

        return True
    except Exception:  # noqa: BLE001
        return False


def models_dir() -> Path:
    import settings as store

    p = store.app_dir() / "models"
    p.mkdir(parents=True, exist_ok=True)
    return p


def model_downloaded(name: str, folder: Optional[Path] = None) -> bool:
    try:
        from faster_whisper.utils import download_model

        download_model(name, local_files_only=True, cache_dir=str(folder or models_dir()))
        return True
    except Exception:  # noqa: BLE001
        return False


def _quiet_hub() -> None:
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")


def load_model(name: str, folder: Optional[Path] = None):
    _quiet_hub()
    from faster_whisper import WhisperModel

    return WhisperModel(name, device="cpu", compute_type="int8", download_root=str(folder or models_dir()))


# ---------------------------------------------------------------- output files
def output_paths(recording: str, out_dir: str) -> tuple[Path, Path, Path]:
    """(final .srt, .srt.partial, .progress.json) for a recording."""
    stem = Path(recording).stem
    folder = Path(out_dir, "Transcripts")
    return folder / f"{stem}.srt", folder / f"{stem}.srt.partial", folder / f"{stem}.progress.json"


def _source_id(recording: str) -> dict:
    st = os.stat(recording)
    return {"source": os.path.abspath(recording), "size": st.st_size, "mtime": int(st.st_mtime)}


def resume_point(recording: str, out_dir: str) -> float:
    """Seconds already transcribed for this exact file (0 = start fresh)."""
    _, partial, progress = output_paths(recording, out_dir)
    try:
        info = json.loads(progress.read_text(encoding="utf-8"))
        same = {k: info.get(k) for k in ("source", "size", "mtime")} == _source_id(recording)
        if same and partial.exists():
            return float(info.get("done_until", 0))
    except (OSError, ValueError):
        pass
    return 0.0


def discard_partial(recording: str, out_dir: str) -> None:
    """Delete an unfinished transcript of `recording` (Stop + 'delete the unfinished parts')."""
    _, partial, progress = output_paths(recording, out_dir)
    for p in (partial, progress):
        try:
            p.unlink()
        except OSError:
            pass


def unfinished(out_dir: str) -> list[dict]:
    """Interrupted transcriptions in this output folder: [{"source", "done_until", "duration"}]."""
    out = []
    folder = Path(out_dir, "Transcripts")
    try:
        files = list(folder.glob("*.progress.json"))
    except OSError:
        return out
    for p in files:
        try:
            info = json.loads(p.read_text(encoding="utf-8"))
            if os.path.isfile(info.get("source", "")):
                out.append(info)
        except (OSError, ValueError):
            pass
    return out


def _srt_time(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _cue_count(partial: Path) -> int:
    try:
        return sum(1 for line in partial.read_text(encoding="utf-8").splitlines() if "-->" in line)
    except OSError:
        return 0


# ---------------------------------------------------------------- decoding
def media_duration(recording: str) -> Optional[float]:
    import av

    with av.open(recording, metadata_errors="ignore") as c:
        return float(c.duration / av.time_base) if c.duration else None


def iter_chunks(recording: str, start: float = 0.0, chunk_seconds: int = 0) -> Iterator:
    """Yield (chunk start seconds, float32 mono 16 kHz samples), CHUNK_SECONDS at a time, from `start`."""
    import av
    import numpy as np

    chunk_seconds = chunk_seconds or CHUNK_SECONDS
    need = chunk_seconds * SAMPLE_RATE
    with av.open(recording, metadata_errors="ignore") as c:
        streams = [s for s in c.streams if s.type == "audio"]
        if not streams:
            raise ValueError("This file has no sound track.")
        stream = streams[0]
        if start > 0:
            c.seek(int(start * av.time_base), backward=True, any_frame=False)
        resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
        buf: list = []
        have = 0
        at = start

        def take(frames):
            nonlocal have
            for rf in frames or []:
                arr = rf.to_ndarray().reshape(-1)
                buf.append(arr)
                have += len(arr)

        for frame in c.decode(stream):
            t = frame.time
            if t is not None and start > 0 and t + frame.samples / max(1, frame.sample_rate) <= start:
                continue  # before the resume point (the seek lands on the keyframe before it)
            take(resampler.resample(frame))
            while have >= need:
                allarr = np.concatenate(buf)
                yield at, allarr[:need].astype(np.float32) / 32768.0
                rest = allarr[need:]
                buf[:] = [rest]
                have = len(rest)
                at += chunk_seconds
        take(resampler.resample(None))
        if have:
            yield at, np.concatenate(buf).astype(np.float32) / 32768.0


# ---------------------------------------------------------------- the job
def _transcribe_piece(model, at: float, samples, n: int, language: str, stop: Optional[threading.Event],
                      hotwords: str = ""):
    """One piece of audio starting at `at` seconds -> (caption entries in .srt form, the last entry number).
    hotwords: names to listen for (the Prompt page's Known names), so they're spelled the same way."""
    kw = {"hotwords": hotwords} if hotwords else {}
    segments, _info = model.transcribe(samples, language=language or None, vad_filter=True, beam_size=1,
                                       condition_on_previous_text=False, **kw)
    lines = []
    for seg in segments:
        if stop is not None and stop.is_set():
            raise Stopped()  # this piece isn't saved; it's redone next time
        text = seg.text.strip()
        if text:
            n += 1
            lines.append(f"{n}\n{_srt_time(at + seg.start)} --> {_srt_time(at + seg.end)}\n{text}\n")
    return lines, n


def transcribe(recording: str, out_dir: str, model=None, model_name: str = DEFAULT_MODEL, language: str = "",
               progress: Callable[[float, Optional[float]], None] = lambda done, total: None,
               stop: Optional[threading.Event] = None, log: Callable[[str], None] = lambda m: None,
               hotwords: str = "") -> Path:
    """Transcribe (or continue transcribing) `recording`. Returns the finished .srt path.

    Raises Stopped if `stop` is set; everything finished so far is kept for next time."""
    final, partial, progress_file = output_paths(recording, out_dir)
    final.parent.mkdir(parents=True, exist_ok=True)
    start = resume_point(recording, out_dir)
    if start <= 0:
        partial.write_text("", encoding="utf-8")
    else:
        log(f"Continuing from {_srt_time(start)[:8]} (the earlier part is already saved).")
    total = media_duration(recording)
    model = model or load_model(model_name)
    n = _cue_count(partial)
    progress(start, total)
    chunks = iter_chunks(recording, start)
    try:
        for at, samples in chunks:
            if stop is not None and stop.is_set():
                raise Stopped()
            lines, n = _transcribe_piece(model, at, samples, n, language, stop, hotwords)
            done = at + len(samples) / SAMPLE_RATE
            with open(partial, "a", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + ("\n" if lines else ""))
            tmp = progress_file.with_suffix(".tmp")
            tmp.write_text(json.dumps({**_source_id(recording), "done_until": done, "duration": total,
                                       "model": model_name}), encoding="utf-8")
            os.replace(tmp, progress_file)
            progress(done, total)
    finally:
        chunks.close()  # let go of the recording right away (Windows can't delete a file that's still open)
    os.replace(partial, final)
    try:
        progress_file.unlink()
    except OSError:
        pass
    return final


# ---------------------------------------------------------------- a stream that's still live
class GrowingFile:
    """Reads a recording that is still being written (a live stream being downloaded), like `tail -f`: at the end
    of what's there so far it waits for more, until `finished` is set. Only read() is offered, so the decoder
    reads it front to back as a stream and never seeks.

    The file is opened for each read and closed again, so the downloader can rename it when it's done (Windows
    can't rename a file another program has open). `locate()` gives the paths it may be under right now, e.g. the
    download's ".part" name and then its final name."""

    def __init__(self, locate: Callable[[], list], finished: threading.Event,
                 stop: Optional[threading.Event] = None, poll: float = 1.0):
        self.locate, self.finished, self.stop, self.poll = locate, finished, stop, poll
        self.pos = 0
        self.waiting = False  # True while it has read everything recorded so far (it has caught up)

    def _read_at(self, n: int) -> bytes:
        for p in self.locate() or []:
            try:
                with open(p, "rb") as fh:
                    fh.seek(self.pos)
                    return fh.read(n)
            except (FileNotFoundError, PermissionError):
                continue  # renamed (or being renamed) just now: try the next name
        return b""

    def read(self, n: int = 65536) -> bytes:
        n = n if n and n > 0 else 65536
        while True:
            if self.stop is not None and self.stop.is_set():
                raise Stopped()
            done = self.finished.is_set()  # checked before reading, so the last bytes written are never missed
            data = self._read_at(n)
            if data:
                self.pos += len(data)
                self.waiting = False
                return data
            if done:
                return b""
            self.waiting = True
            time.sleep(self.poll)


GAP_SECONDS = 1.5  # a jump in the recording's own times longer than this is filled with silence


def iter_stream_chunks(source, chunk_seconds: int = 0) -> Iterator:
    """Like iter_chunks, for a recording read front to back as it comes in (a GrowingFile). Times start at the
    first sound in the recording. If a piece of the recording is missing (its times jump ahead), the gap is
    filled with silence, so later captions still line up with the stream."""
    import av
    import numpy as np

    chunk_seconds = chunk_seconds or CHUNK_SECONDS
    need = chunk_seconds * SAMPLE_RATE
    with av.open(source, metadata_errors="ignore") as c:
        streams = [s for s in c.streams if s.type == "audio"]
        if not streams:
            raise ValueError("This recording has no sound track.")
        stream = streams[0]
        resampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
        buf: list = []
        have = 0  # samples waiting in buf
        sent = 0  # samples already given out
        t0 = None

        def add(arr):
            nonlocal have
            buf.append(arr)
            have += len(arr)

        def take(frames):
            for rf in frames or []:
                add(rf.to_ndarray().reshape(-1))

        for frame in c.decode(stream):
            t = frame.time
            if t is not None:
                if t0 is None:
                    t0 = t
                gap = (t - t0) - (sent + have) / SAMPLE_RATE
                if gap > GAP_SECONDS:
                    add(np.zeros(int(gap * SAMPLE_RATE), dtype=np.int16))
            take(resampler.resample(frame))
            while have >= need:
                allarr = np.concatenate(buf)
                yield sent / SAMPLE_RATE, allarr[:need].astype(np.float32) / 32768.0
                rest = allarr[need:]
                buf[:] = [rest]
                have = len(rest)
                sent += need
        take(resampler.resample(None))
        if have:
            yield sent / SAMPLE_RATE, np.concatenate(buf).astype(np.float32) / 32768.0


def transcribe_stream(chunks: Iterator, final: Path, model, language: str = "",
                      progress: Callable[[float], None] = lambda done: None,
                      stop: Optional[threading.Event] = None, hotwords: str = "") -> tuple[Path, float]:
    """Transcribe pieces as they come in (iter_stream_chunks) into "<final>.partial", saving each piece straight
    away. -> (the .partial file, seconds of audio transcribed). The caller renames it to `final` once the whole
    recording is in. Raises Stopped if `stop` is set."""
    final = Path(final)
    partial = final.with_name(final.name + ".partial")
    partial.parent.mkdir(parents=True, exist_ok=True)
    partial.write_text("", encoding="utf-8")
    n, done = 0, 0.0
    try:
        for at, samples in chunks:
            if stop is not None and stop.is_set():
                raise Stopped()
            lines, n = _transcribe_piece(model, at, samples, n, language, stop, hotwords)
            with open(partial, "a", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + ("\n" if lines else ""))
            done = at + len(samples) / SAMPLE_RATE
            progress(done)
    finally:
        close = getattr(chunks, "close", None)
        if close:
            close()
    return partial, done


def selftest() -> list[str]:
    """Check that everything transcribing needs is really inside this copy of the app (used by the release
    build on the finished exe). No model download. Returns problems; empty = fine."""
    import math
    import struct
    import tempfile
    import wave

    problems = []
    try:
        import ctranslate2  # noqa: F401
        import numpy as np
        from faster_whisper.vad import VadOptions, get_speech_timestamps

        with tempfile.TemporaryDirectory() as d:
            wav = Path(d, "tone.wav")
            with wave.open(str(wav), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(16000)
                w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(i / 7))) for i in range(16000 * 3)))
            chunks = list(iter_chunks(str(wav), 0, 2))
            if [round(len(c) / SAMPLE_RATE, 1) for _, c in chunks] != [2.0, 1.0]:
                problems.append(f"audio decoding gave unexpected pieces: {[len(c) for _, c in chunks]}")
            get_speech_timestamps(np.concatenate([c for _, c in chunks]), VadOptions())  # loads the VAD model
    except Exception as e:  # noqa: BLE001
        problems.append(f"transcribing: {type(e).__name__}: {e}")
    return problems
