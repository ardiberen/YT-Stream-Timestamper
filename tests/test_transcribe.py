"""Transcription plumbing (pieces, saving as it goes, resuming) with a fake Whisper model.

Needs PyAV and NumPy (installed with faster-whisper); skipped without them. No model download, no network."""
import math
import os
import struct
import sys
import tempfile
import threading
import unittest
import wave
from collections import namedtuple
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import core  # noqa: E402
import transcribe as tr  # noqa: E402

try:
    import av  # noqa: F401
    import numpy  # noqa: F401
    HAVE_AV = True
except ImportError:
    HAVE_AV = False

Seg = namedtuple("Seg", "start end text")


class FakeModel:
    """Says one line every 10 s of each piece it's given."""

    def __init__(self):
        self.calls = 0

    def transcribe(self, samples, **kw):
        self.calls += 1
        self.kw = kw
        secs = len(samples) / tr.SAMPLE_RATE
        return iter([Seg(t, t + 2, f"words at {t}") for t in range(0, int(secs), 10)]), None


def make_wav(path, seconds):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"".join(struct.pack("<h", int(3000 * math.sin(i / 10))) for i in range(seconds * 8000)))


class HelperTests(unittest.TestCase):
    def test_srt_time_and_paths(self):
        self.assertEqual(tr._srt_time(3725.5), "01:02:05,500")
        final, partial, prog = tr.output_paths("D:/rec/My Stream.mkv", "C:/out")
        self.assertEqual((final.name, partial.name, prog.name),
                         ("My Stream.srt", "My Stream.srt.partial", "My Stream.progress.json"))
        self.assertEqual(final.parent.name, "Transcripts")


@unittest.skipUnless(HAVE_AV, "PyAV/NumPy not installed")
class TranscribeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.rec = Path(self.tmp.name, "rec.wav")
        make_wav(self.rec, 95)
        self.out = Path(self.tmp.name, "out")
        self.old = tr.CHUNK_SECONDS
        tr.CHUNK_SECONDS = 30

    def tearDown(self):
        tr.CHUNK_SECONDS = self.old
        self.tmp.cleanup()

    def test_chunks_cover_the_whole_file(self):
        pieces = [(at, len(s) / tr.SAMPLE_RATE) for at, s in tr.iter_chunks(str(self.rec))]
        self.assertEqual([a for a, _ in pieces], [0, 30, 60, 90])
        self.assertAlmostEqual(sum(n for _, n in pieces), 95, delta=0.1)
        self.assertEqual([a for a, _ in tr.iter_chunks(str(self.rec), 60)], [60, 90])

    def test_straight_through(self):
        f = tr.transcribe(str(self.rec), str(self.out), model=FakeModel())
        lines = core.parse_caption_text(f.read_text(encoding="utf-8"), ".srt")
        self.assertEqual(lines[0], "[00:00:00] words at 0")
        self.assertEqual(lines[-1], "[00:01:30] words at 0")  # last piece starts at 90 s
        self.assertEqual(len(lines), 3 + 3 + 3 + 1)
        self.assertEqual(sorted(p.name for p in f.parent.iterdir()), ["rec.srt"])  # partial + progress cleaned up


    def test_hotwords(self):
        m = FakeModel()
        tr.transcribe(str(self.rec), str(self.out), model=m, hotwords="Jon, Ardiberen")
        self.assertEqual(m.kw.get("hotwords"), "Jon, Ardiberen")
        m = FakeModel()
        tr.transcribe(str(self.rec), str(self.out), model=m)
        self.assertNotIn("hotwords", m.kw)
    def test_stop_then_continue(self):
        stop = threading.Event()

        def progress(done, total):
            if done >= 60:
                stop.set()

        with self.assertRaises(tr.Stopped):
            tr.transcribe(str(self.rec), str(self.out), model=FakeModel(), progress=progress, stop=stop)
        self.assertEqual(tr.resume_point(str(self.rec), str(self.out)), 60)
        self.assertEqual([round(u["done_until"]) for u in tr.unfinished(str(self.out))], [60])
        m = FakeModel()
        logs = []
        f = tr.transcribe(str(self.rec), str(self.out), model=m, log=logs.append)
        self.assertEqual(m.calls, 2)  # only the pieces from 60 s on were redone
        self.assertTrue(logs and "00:01:00" in logs[0])
        text = f.read_text(encoding="utf-8")
        lines = core.parse_caption_text(text, ".srt")
        self.assertEqual(len(lines), 10)
        numbers = [ln for ln in text.splitlines() if ln.strip().isdigit()]
        self.assertEqual(numbers, [str(i) for i in range(1, 11)])  # cue numbers continue after resuming

    def test_changed_recording_starts_over(self):
        stop = threading.Event()
        with self.assertRaises(tr.Stopped):
            tr.transcribe(str(self.rec), str(self.out), model=FakeModel(),
                          progress=lambda d, t: d >= 30 and stop.set(), stop=stop)
        make_wav(self.rec, 50)  # a different file with the same name
        os.utime(self.rec, (1, 1))
        self.assertEqual(tr.resume_point(str(self.rec), str(self.out)), 0)

    def test_no_sound_track(self):
        bad = Path(self.tmp.name, "notes.txt")
        bad.write_text("hello", encoding="utf-8")
        with self.assertRaises(Exception):
            tr.transcribe(str(bad), str(self.out), model=FakeModel())


@unittest.skipUnless(HAVE_AV, "PyAV/NumPy not installed")
class LinkTranscribeTests(unittest.TestCase):
    """'Transcribe the links': audio download -> Whisper -> transcript kept -> Gemini -> result."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = self.tmp.name
        self.downloads, self.sent = [], []
        self.old = (core.generate, tr.load_model, tr.CHUNK_SECONDS)
        core.generate = lambda key, model, system, transcript: self.sent.append(transcript) or "00:00 – Intro\n"
        tr.load_model = lambda name, folder=None: FakeModel()
        tr.CHUNK_SECONDS = 30

    def tearDown(self):
        core.generate, tr.load_model, tr.CHUNK_SECONDS = self.old
        self.tmp.cleanup()

    def runner(self, duration=66, **kw):
        kw.setdefault("min_stream_minutes", 1)  # the fake stream is 66 s long; its fake audio 65 s
        cfg = core.RunConfig(api_key="k", model="m", prompt="p", output_dir=self.out, delay_min=0, delay_max=0,
                             use_whisper=True, **kw)
        logs = []
        r = core.Runner(cfg, "aaaaaaaaaaa", lambda m, l="info": logs.append(m), lambda *a: None, lambda m: None,
                        threading.Event())
        r._sleep = lambda s: None
        r._fetch_info = lambda url: {"title": "Big: Debate?", "duration": duration}

        def fake_download(vid, url, info, folder):
            folder.mkdir(parents=True, exist_ok=True)
            p = folder / f"{vid}.wav"
            make_wav(p, 65)
            self.downloads.append(vid)
            return p
        r._download_audio = fake_download
        return r, logs

    def test_link_to_result_in_one_go(self):
        r, logs = self.runner()
        sm = r.run()
        self.assertEqual(sm["done"], 1, logs)
        t = Path(self.out, "Transcripts")
        self.assertTrue((t / "Big Debate [aaaaaaaaaaa].srt").exists())
        self.assertEqual(list((t / "audio").iterdir()), [])  # the audio is deleted once transcribed
        self.assertTrue(Path(self.out, "Big Debate [aaaaaaaaaaa].txt").exists())
        self.assertTrue(self.sent and self.sent[0].startswith("[00:00:00] words at 0"))

    def test_partial_audio_waits_instead_of_making_timestamps(self):
        r, logs = self.runner(duration=7200)  # YouTube said 2 hours but gave 65 s of audio
        sm = r.run()
        self.assertEqual((sm["done"], sm["waiting"], sm["waiting_list"]), (0, 1, [("aaaaaaaaaaa", "Big: Debate?")]),
                         logs)
        t = Path(self.out, "Transcripts")
        self.assertEqual(list((t / "audio").iterdir()), [])  # the partial audio is deleted
        self.assertFalse((t / "Big Debate [aaaaaaaaaaa].srt").exists())  # no transcript, no result, nothing sent
        self.assertFalse(Path(self.out, "Big Debate [aaaaaaaaaaa].txt").exists())
        self.assertEqual(self.sent, [])
        self.assertTrue(any("only 00:01:05 of this 02:00:00 stream" in m for m in logs), logs)

    def test_existing_transcript_is_reused(self):
        self.runner()[0].run()
        r, logs = self.runner(skip_existing=False)
        self.assertEqual(r.run()["done"], 1)
        self.assertEqual(self.downloads, ["aaaaaaaaaaa"])  # downloaded and transcribed only once
        self.assertTrue(any("made earlier" in m for m in logs))

    def test_audio_from_an_interrupted_try_is_reused(self):
        folder = Path(self.out, "Transcripts", "audio")
        folder.mkdir(parents=True)
        make_wav(folder / "Big Debate [aaaaaaaaaaa].wav", 65)
        r, logs = self.runner()
        self.assertEqual(r.run()["done"], 1)
        self.assertEqual(self.downloads, [])
        self.assertTrue(any("downloaded earlier" in m for m in logs))

    def test_transcripts_only(self):
        r, logs = self.runner(transcribe_only=True)
        r.cfg.api_key, r.cfg.prompt = "", ""  # no Gemini key or prompt needed
        sm = r.run()
        self.assertEqual((sm["done"], sm["error"]), (1, ""), logs)
        self.assertEqual(self.sent, [])  # Gemini never asked
        self.assertTrue(Path(self.out, "Transcripts", "Big Debate [aaaaaaaaaaa].srt").exists())
        self.assertFalse(Path(self.out, "Big Debate [aaaaaaaaaaa].txt").exists())
        self.assertEqual([Path(p).name for p in sm["transcribed"]], ["Big Debate [aaaaaaaaaaa].srt"])
        r2, logs2 = self.runner(transcribe_only=True)
        self.assertEqual(r2.run()["skipped"], 1)  # already transcribed: not downloaded again
        self.assertEqual(self.downloads, ["aaaaaaaaaaa"])

    def _stop_mid_transcription(self, discard):
        import time as _t
        tr.CHUNK_SECONDS = 20
        slow = FakeModel()
        orig = slow.transcribe

        r, logs = self.runner()

        def slow_transcribe(samples, **kw):
            if slow.calls == 1:  # the first piece is saved; Stop arrives while the second is being worked on
                r.stop.set()
                _t.sleep(0.3)
            return orig(samples, **kw)
        slow.transcribe = slow_transcribe
        tr.load_model = lambda name, folder=None: slow
        if discard:
            r.discard.set()
        sm = r.run()
        self.assertTrue(sm["stopped"], logs)
        return Path(self.out, "Transcripts")

    def test_stop_and_delete_unfinished_parts(self):
        t = self._stop_mid_transcription(discard=True)
        self.assertEqual(list((t / "audio").iterdir()), [])  # the downloaded audio is gone
        self.assertEqual([p.name for p in t.iterdir() if p.is_file()], [])  # no partial transcript left
        self.assertEqual([p for p in Path(self.out).iterdir() if p.is_file()], [])  # no result either

    def test_stop_and_keep_continues_next_time(self):
        t = self._stop_mid_transcription(discard=False)
        self.assertTrue(list((t / "audio").iterdir()))  # kept for next time
        self.assertTrue(list(t.glob("*.progress.json")))
        r, logs = self.runner()
        self.assertEqual(r.run()["done"], 1)
        self.assertEqual(self.downloads, ["aaaaaaaaaaa"])  # not downloaded again
        self.assertTrue(any("Continuing from" in m for m in logs), logs)

    def test_caption_file_named_with_video_id_gets_a_linkable_result(self):
        srt = Path(self.out, "Old Stream [bbbbbbbbbbb].srt")
        srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nhi\n", encoding="utf-8")
        cfg = core.RunConfig(api_key="k", model="m", prompt="p", output_dir=self.out)
        core.Runner(cfg, "", lambda *a: None, lambda *a: None, lambda m: None, threading.Event(),
                    files=[str(srt)]).run()
        self.assertTrue(Path(self.out, "Old Stream [bbbbbbbbbbb].txt").exists())


def make_live_m4a(path, seconds, gap_after=None, gap=0):
    """A fragmented AAC recording like a live stream's audio (2-second pieces). With gap_after, the recording's
    times jump ahead by `gap` seconds after that many seconds, as if a piece were missing."""
    import av
    import numpy as np

    rate = 48000
    out = av.open(str(path), "w", format="mp4",
                  options={"movflags": "frag_keyframe+empty_moov+default_base_moof", "frag_duration": "2000000"})
    st = out.add_stream("aac", rate=rate)
    st.layout = "mono"
    data = (np.sin(np.arange(seconds * rate) / 20) * 0.3).astype(np.float32)

    def mux(packets):
        for pkt in packets:
            if gap_after is not None and pkt.pts is not None and pkt.pts >= gap_after * rate:
                pkt.pts += gap * rate  # the encoder numbers packets itself, so the gap is made here
                pkt.dts += gap * rate
            out.mux(pkt)

    for i in range(0, len(data), 1024):
        fr = av.AudioFrame.from_ndarray(data[i:i + 1024].reshape(1, -1), format="flt", layout="mono")
        fr.rate, fr.pts = rate, i
        mux(st.encode(fr))
    mux(st.encode(None))
    out.close()


def write_slowly(data: bytes, part: Path, final: Path, rec: dict, finished: threading.Event, step=4000):
    """Pretend to be the live download: the file grows piece by piece under its .part name, then is renamed."""
    import time

    for i in range(0, len(data), step):
        with open(part, "ab") as fh:
            fh.write(data[i:i + step])
        rec["paths"] = [part, final]
        time.sleep(0.003)
    os.replace(part, final)
    rec["paths"] = [final]
    finished.set()


@unittest.skipUnless(HAVE_AV, "PyAV/NumPy not installed")
class LiveStreamTests(unittest.TestCase):
    """A stream that's still live: read the recording while it's written, transcribe it as it comes in."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = self.tmp.name
        self.src = Path(self.out, "src.m4a")
        make_live_m4a(self.src, 65)

    def tearDown(self):
        self.tmp.cleanup()

    def follow(self, data, chunk=30):
        part, final = Path(self.out, "rec.m4a.part"), Path(self.out, "rec.m4a")
        rec, finished = {"paths": []}, threading.Event()
        t = threading.Thread(target=write_slowly, args=(data, part, final, rec, finished))
        t.start()
        reader = tr.GrowingFile(lambda: list(rec["paths"]), finished, poll=0.01)
        chunks = list(tr.iter_stream_chunks(reader, chunk))
        t.join()
        return chunks, reader

    def test_reads_a_recording_while_it_grows(self):
        chunks, reader = self.follow(self.src.read_bytes())
        self.assertEqual([at for at, _ in chunks], [0, 30, 60])
        total = sum(len(c) for _, c in chunks) / tr.SAMPLE_RATE
        self.assertAlmostEqual(total, 65, delta=0.2)
        self.assertEqual(reader.pos, self.src.stat().st_size)  # read to the end, across the rename

    def test_missing_piece_is_filled_with_silence(self):
        holey = Path(self.out, "holey.m4a")
        make_live_m4a(holey, 40, gap_after=20, gap=10)  # 40 s of sound over 50 s of stream time
        chunks, _ = self.follow(holey.read_bytes())
        total = sum(len(c) for _, c in chunks) / tr.SAMPLE_RATE
        self.assertAlmostEqual(total, 50, delta=0.3)

    def test_stop_while_waiting_for_more(self):
        stop, finished = threading.Event(), threading.Event()
        reader = tr.GrowingFile(lambda: [], finished, stop, poll=0.01)
        threading.Timer(0.05, stop.set).start()
        with self.assertRaises(tr.Stopped):
            reader.read(100)

    def test_transcribe_stream(self):
        final = Path(self.out, "Transcripts", "Live [aaaaaaaaaaa].srt")
        seen = []
        partial, got = tr.transcribe_stream(tr.iter_stream_chunks(str(self.src), 30), final, FakeModel(),
                                            progress=seen.append)
        self.assertEqual(partial.name, "Live [aaaaaaaaaaa].srt.partial")
        self.assertAlmostEqual(got, 65, delta=0.2)
        self.assertEqual([round(x) for x in seen], [30, 60, 65])
        lines = core.parse_caption_text(partial.read_text(encoding="utf-8"), ".srt")
        self.assertEqual(lines[-1], "[00:01:00] words at 0")


@unittest.skipUnless(HAVE_AV, "PyAV/NumPy not installed")
class LiveLinkTests(unittest.TestCase):
    """'Transcribe the links' with a stream that's still live: record from the start -> transcript -> result."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = self.tmp.name
        self.sent = []
        self.old = (core.generate, tr.load_model, tr.CHUNK_SECONDS)
        core.generate = lambda key, model, system, transcript: self.sent.append(transcript) or "00:00 – Intro\n"
        tr.load_model = lambda name, folder=None: FakeModel()
        src = Path(self.out, "src.m4a")
        make_live_m4a(src, 65)
        self.data = src.read_bytes()
        src.unlink()

    def tearDown(self):
        core.generate, tr.load_model, tr.CHUNK_SECONDS = self.old
        self.tmp.cleanup()

    def runner(self, record=None, use_whisper=True):
        cfg = core.RunConfig(api_key="k", model="m", prompt="p", output_dir=self.out, delay_min=0, delay_max=0,
                             use_whisper=use_whisper)
        logs = []
        r = core.Runner(cfg, "aaaaaaaaaaa", lambda m, l="info": logs.append(m), lambda *a: None, lambda m: None,
                        threading.Event())
        r._sleep = lambda s: None
        r._fetch_info = lambda url: {"title": "Live: Debate?", "live_status": "is_live"}

        def fake_record(vid, url, folder, rec, finished):
            write_slowly(self.data, folder / f"{vid}.m4a.part", folder / f"{vid}.m4a", rec, finished)

        r._record_live = record or fake_record
        return r, logs

    def test_live_link_to_result(self):
        r, logs = self.runner()
        sm = r.run()
        self.assertEqual((sm["done"], sm["waiting"]), (1, 0), logs)
        srt = Path(self.out, "Transcripts", "Live Debate [aaaaaaaaaaa].srt")
        self.assertTrue(srt.exists(), logs)
        self.assertEqual(list(Path(self.out, "Transcripts", "audio").iterdir()), [])  # the recording is deleted
        self.assertTrue(Path(self.out, "Live Debate [aaaaaaaaaaa].txt").exists())
        self.assertIn("[00:00:00] words at 0", self.sent[0])
        self.assertTrue(any("records it from the start" in m for m in logs))
        # under an hour of stream: no progress line per piece in the log (the status line shows those)
        self.assertFalse(any("live: transcribed up to" in m for m in logs), logs)

    def test_stream_that_cant_be_recorded_waits(self):
        def refuse(vid, url, folder, rec, finished):
            rec["error"] = RuntimeError("ERROR: Requested format is not available")
            finished.set()

        r, logs = self.runner(refuse)
        sm = r.run()
        self.assertEqual((sm["done"], sm["waiting"]), (0, 1), logs)
        self.assertEqual(sm["waiting_list"], [("aaaaaaaaaaa", "Live: Debate?")])
        self.assertTrue(any("may not allow rewinding" in m for m in logs), logs)
        self.assertEqual(self.sent, [])

    def test_youtube_block_while_recording_stops_the_run(self):
        def blocked(vid, url, folder, rec, finished):
            rec["error"] = RuntimeError("ERROR: Sign in to confirm you're not a bot")
            finished.set()

        r, _ = self.runner(blocked)
        self.assertTrue(r.run()["blocked"])

    def test_captions_run_still_waits_for_a_live_stream(self):
        r, logs = self.runner(use_whisper=False)
        sm = r.run()
        self.assertEqual(sm["waiting"], 1)
        self.assertTrue(any("Transcribe a recording" in m for m in logs), logs)


if __name__ == "__main__":
    unittest.main()
