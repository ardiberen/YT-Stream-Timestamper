"""Headless smoke test of the GUI with fake tkinter/customtkinter. Usage: smoke.py <fakes_dir> <app_dir>"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

FAKES, APPDIR = sys.argv[1], sys.argv[2]
sys.path[:0] = [FAKES, APPDIR]
tmp = tempfile.mkdtemp()
os.environ["XDG_CONFIG_HOME"] = os.path.join(tmp, "cfg")
os.environ["HOME"] = os.path.join(tmp, "home")
os.makedirs(os.path.join(tmp, "home", "Documents"))

import customtkinter as ctk  # fake
from tkinter import filedialog, messagebox  # fake

import core
core.rewrite_summaries = lambda key, model, items: [x["summary"] for x in items]  # no network
import settings


def pump(cond=lambda: False, timeout=5.0):
    end = time.time() + timeout
    while time.time() < end:
        ctk.run_after(limit=50)
        if cond():
            return True
        time.sleep(0.02)
    return cond()


def check(c, msg):
    if not c:
        raise AssertionError(msg)
    print("  ok -", msg)


# fakes for the network pieces
core.test_api_key = lambda key, model: (True, "Works.") if key == "GOODKEY" else (False, "Gemini rejected this API key.")
core.generate = lambda *a: "Timestamps:\n\n00:00:05 – Caller – Christian – Length: ~5 minutes\n"
core.download_text = lambda url, retries=3, stop=None: json.dumps(
    {"events": [{"tStartMs": 5000, "segs": [{"utf8": "hello"}]}]})
FETCHED = []


def fake_fetch(self, url):
    FETCHED.append(url)
    if "blockblockb" in url:
        raise RuntimeError("ERROR: [youtube] x: Sign in to confirm you're not a bot.")
    return {"title": "Bible Guy Debates | 05/12/26", "duration": 7200,
            "automatic_captions": {"en-orig": [{"ext": "json3", "url": "https://yt/timedtext?lang=en"}]}}


core.Runner._fetch_info = fake_fetch
_orig_sleep = core.Runner._sleep
core.Runner._sleep = lambda self, s: self._check_stop()

import updates
UPD = {"result": ("current", None)}
updates.check = lambda repo, cur: UPD["result"]

import app as appmod
appmod.GITHUB_REPO = "tester/stream-timestamper"  # as if built by GitHub

print("1. first launch")
a = appmod.App()
import ui_common as ui
check(os.path.exists(ui.ICON_ICO) and ui.icon_image(44) is not None, "icon files found and sidebar image loads")
check(not hasattr(a, "side_safe"), "no 'YouTube: no login used' line in the sidebar")
pump(lambda: a.wizard is not None)
w = a.wizard
check(w is not None and w._key() == "welcome", "wizard opens at Welcome")
check([k for k, _ in w.steps] == ["welcome", "gemini", "safety", "output", "tour"], "no cookies step")
w.next_btn.invoke()
a.v_key.set("BADKEY")
w.next_btn.invoke()
pump(lambda: not w._testing)
check(w._key() == "gemini", "bad key blocked")
a.v_key.set("GOODKEY")
w.next_btn.invoke()
pump(lambda: w._key() == "safety")
check(w._key() == "safety", "-> safety step")
w.next_btn.invoke()
check(w._key() == "output", "-> output step")
w.next_btn.invoke()
w.next_btn.invoke()
check(a.wizard is None and a.s["setup_done"], "wizard finished")
check(pump(lambda: a.s["last_update_check"] > 0), "startup update check ran (up to date)")
check(not a.banner.gridded, "no update banner when up to date")

print("1b. model notes")
check(a.s["model"] == "gemini-4-hydrogen", "default model is Gemini 4 Hydrogen")
notes = [l for l in a._model_notes if l.winfo_exists()]
check(notes and "Recommended" in notes[0].kw["text"], "model note under the model box")
a.v_model.set("gemini-4-argon")
check("Paid keys only" in notes[0].kw["text"], "note follows the chosen model")
a.v_model.set("my-custom-model")
check("Custom model" in notes[0].kw["text"], "custom model name gets a generic note")
a.v_model.set("gemini-4-hydrogen")

print("2. prompt chapters option")
a.fv["chapters"].set(True)
check("00:00 – Intro" in a.preview_box.buf, "chapters line in preview")
a.fv["intro_summary"].set(True)
check("00:00 – Intro – Intro summary" in a.preview_box.buf, "intro summary option changes the preview")
a.fv["intro_summary"].set(False)
check("Intro summary" not in a.preview_box.buf, "and back")
a.fv["chapters"].set(False)
a.fv["known_names"].set("Jon (host), Ardiberen (chatter)")
a.collect()
check(core.RunConfig.from_settings(a.s).known_names == "Jon (host), Ardiberen (chatter)",
      "Known names are saved and reach the run")
a.fv["known_names"].set("")
a.collect()

print("3. run with a link: logged out")
a.show_page("run")
a.urls_box.buf = "https://www.youtube.com/live/WbPksTZLcRA?si=abc"
a.v_dmin.set("0"); a.v_dmax.set("0")
a.start()
pump(lambda: a.btn_start.kw.get("state") == "normal", timeout=10)
check("1 saved" in a.status_lbl.kw["text"], "link run saved 1: " + a.status_lbl.kw["text"])
check(FETCHED, "YouTube was queried for the link")

print("3b. layout and logs")
from types import SimpleNamespace as _Ev
a._on_split_configure()
check(a._split_y() == 300 + 4, "handle starts just below the links card")
a._split_press(_Ev(y_root=500))
a._split_drag(_Ev(y_root=436))
check(a._split_y() == 240, "dragging the handle resizes the links area")
a._on_split_moved()
check(a.s["run_split"] == 0.4, "dragged handle position remembered")
a._split_drag(_Ev(y_root=-5000))
check(a._split_y() == 64, "can't drag the links area smaller than its minimum")
a._split_drag(_Ev(y_root=5000))
check(a._split_y() == 600 - 226, "can't squeeze the Activity area below its minimum")
a._split_toggle()
check(a._split_y() == 64, "double-click shrinks the links area")
a._split_toggle()
check(a._split_y() == 600 - 226, "double-click again brings it back")
a._place_split(240)
a._on_split_moved()
import runlog
logs = sorted(runlog.log_dir().glob("run-*.txt"))
check(len(logs) == 1 and "1 saved" in logs[0].read_text(encoding="utf-8"), "run log file written")
check("GOODKEY" not in logs[0].read_text(encoding="utf-8"), "API key not in the log file")
a.open_log_window()
lw = a.log_window
check(lw is not None and "1 saved" in lw.box.buf, "pop-out window shows the current log")
a._append_log("live line", "info")
check("live line" in lw.box.buf and "live line" in a.log_box.buf, "pop-out updates live")
a.open_log_window()
check(a.log_window is lw, "second click reuses the open window")
orig_place = a._place_split
moves = []
a._place_split = lambda y: (moves.append(y), orig_place(y))
a.urls_box.buf = "https://www.youtube.com/live/WbPksTZLcRA"
a.v_skip.set(False)
a.start()
pump(lambda: a.btn_start.kw.get("state") == "normal", timeout=10)
check(moves[:1] == [64] and moves[-1] == 240, "links shrink during a run and come back after: %r" % moves)
a._place_split = orig_place
a.v_skip.set(True)
check(len(list(runlog.log_dir().glob("run-*.txt"))) == 2, "one log file per run")

print("4. caption files")
vtt = Path(tmp, "Stream 12.vtt")
vtt.write_text("WEBVTT\n\n00:01:00.000 --> 00:01:02.000\ncaller joins\n", encoding="utf-8")
filedialog.RETURN["askopenfilenames"] = (str(vtt),)
a.add_caption_files()
check("1 file" in a.files_lbl.kw["text"], "file listed")
a.urls_box.buf = ""
FETCHED.clear()
a.start()
pump(lambda: a.btn_start.kw.get("state") == "normal", timeout=10)
check("1 saved" in a.status_lbl.kw["text"] and not FETCHED, "file run saved without touching YouTube")
a.clear_caption_files()

print("5. YouTube block -> stop, banner, cooldown")
a.urls_box.buf = "blockblockb\naaaaaaaaaaa"
FETCHED.clear()
messagebox.CALLS.clear()
a.start()
pump(lambda: a.btn_start.kw.get("state") == "normal", timeout=10)
check(len(FETCHED) == 1, "stopped after first block (no retries)")
check(any(k == "showwarning" for k, _ in messagebox.CALLS), "warning dialog shown")
check(a.banner.gridded and "isn't involved" in a.banner_lbl.kw["text"], "banner explains + offers caption files")
check(a.s["last_blocked"] > 0, "block time saved")
messagebox.ANSWERS["askyesno"] = False
a.urls_box.buf = "aaaaaaaaaaa"
FETCHED.clear()
a.start()
check(not FETCHED and (a.worker is None or not a.worker.is_alive()), "cool-down prompt: No = don't run")
messagebox.ANSWERS["askyesno"] = True

print("6. caption-files-only mode")
a.v_files_only.set(True)
a._refresh_files_only()
check(a.urls_box.kw.get("state") == "disabled", "links box disabled")
check(a.links_off_lbl.gridded, "Run page says links are turned off")
messagebox.CALLS.clear()
a.start()
check(messagebox.CALLS and "caption file" in messagebox.CALLS[-1][1], "asks for a caption file instead")
a.v_files_only.set(False)
a._refresh_files_only()

print("7. help window + settings")
a.show_caption_help()
a.v_max_run.set("abc")
messagebox.CALLS.clear()
check(a.collect() is None and messagebox.CALLS[-1][0] == "showerror", "bad number rejected")
a.v_max_run.set("15")

print("7b. tidier pages and the request counter")
check("requests today" in a.usage_lbl.kw["text"], "Run page shows today's Gemini requests: " + a.usage_lbl.kw["text"])
check(a.s["gemini_usage"]["counts"].get("gemini-4-hydrogen", 0) >= 3, "runs and key tests were counted")
check(not a.preview_box.master.gridded, "AI instructions preview starts folded")
a._apply_state(a.get_form(), True, "hand edited")
check(a.preview_box.master.gridded, "advanced (hand-edited) prompt opens the preview")
a._apply_state(a.get_form(), False)
a.v_merge.set("90")
a.collect()
check(a.s["merge_seconds"] == 60, "merge block length capped at 60 s")
a.v_merge.set("15")

print("7c. results: clickable times and clip list")
import ui_common
opened = []
ui_common.open_url = opened.append
res = [p for p in a._result_paths if p.endswith("[WbPksTZLcRA].txt")] if a._result_paths else []
a.show_page("results")
res = [p for p in a._result_paths if p.endswith("[WbPksTZLcRA].txt")]
check(res, "YouTube result is listed")
a.select_result(res[0])
vb = a.view_box
check(vb.tags.get("ts_link") == [("3.0", "3.8")], "the start time on the result line is a link: %r" % vb.tags.get("ts_link"))
vb.tag_binds[("ts0", "<Button-1>")](None)
check(opened == ["https://www.youtube.com/watch?v=WbPksTZLcRA&t=5s"], "clicking it opens the stream at that moment")
messagebox.ANSWERS["askyesno"] = False
a.save_clip_list()
csvs = list(Path(a.s["output_dir"]).glob("*clips.csv"))
check(len(csvs) == 1 and "t=5s" in csvs[0].read_text(encoding="utf-8-sig"), "clip list saved with links")
messagebox.ANSWERS["askyesno"] = True

print("7d. queue page and automatic runs")
import worklist
a.show_page("queue")
check("YouTube limited" in a.queue_status.kw["text"], "queue pauses after a YouTube block")
a.s["last_blocked"] = 0
a.refresh_queue()
check("On:" in a.queue_status.kw["text"], "queue page says automatic runs are on: " + a.queue_status.kw["text"])
worklist.add_waiting(a.s, "ccccccccccc", "Still live stream", time.time() - 7200)
worklist.check_all_now(a.s)
FETCHED.clear()
check(a._maybe_auto_run() is True, "a due waiting stream starts an automatic run")
pump(lambda: a.btn_start.kw.get("state") == "normal", timeout=10)
check(FETCHED and "ccccccccccc" in FETCHED[0], "the automatic run fetched the waiting stream")
check(worklist.waiting(a.s) == [], "done streams leave the waiting list")
check("Automatic run" in a.status_lbl.kw["text"], "status says it was automatic: " + a.status_lbl.kw["text"])
check(a._maybe_auto_run() is False, "nothing more to do: no run")
a.v_auto.set(False)
worklist.add_waiting(a.s, "ddddddddddd", "x", time.time() - 7200)
worklist.check_all_now(a.s)
check(a._maybe_auto_run() is False, "switched off: no automatic run")
a.v_auto.set(True)
a.s["waiting"] = []

print("7e. transcribe button without Whisper installed")
import transcribe as _tr
if not _tr.available():
    messagebox.CALLS.clear()
    a.transcribe_recording()
    check(messagebox.CALLS and "isn't included" in messagebox.CALLS[-1][1], "explains when Whisper isn't in this copy")

print("7f. transcribe prompt: speech model and what happens next")
asked = []
a._ask_choice = lambda title, msg, options, check=None, select=None: asked.append((msg, [k for k, _, _ in options], check, select)) or "cancel"
_avail = _tr.available
_tr.available = lambda: True  # the window only; it's cancelled, so nothing is transcribed
a.urls_box.buf = ""
a.transcribe_recording()
a.urls_box.buf = "https://youtu.be/aaaaaaaaaaa"
a.transcribe_recording()
check(asked[-1][1] == ["links", "file", "cancel"], "links in the box: offers them, a file, or cancel")
check(asked[0][1] == ["file", "cancel"], "no links: choose a file or cancel")
speech, then = asked[-1][3]
check(speech[1] is a.v_whisper and speech[2] == ["base", "small"], "base/small picker in the window")
check(then[2] == list(appmod.THEN_CHOICES.values()), "'Then:' offers Gemini, the AI chat text, or nothing")
check(then[1].get() == appmod.THEN_CHOICES["gemini"], "it starts on the Settings choice (Gemini)")
check(a.s.get("transcribe_then_timestamps", True) is True, "setting defaults to doing everything in one go")

def pick_then(value):
    def answer(title, msg, options, check=None, select=None):
        select[1][1].set(value)
        return "cancel"
    return answer
a._ask_choice = pick_then(appmod.THEN_CHOICES["chat"])
a.transcribe_recording()
check(a.s["ai_mode"] == "chat" and a.v_side_mode.get() == "AI chat" and a.s["transcribe_then_timestamps"],
      "picking the AI chat text is the same switch as Settings and the sidebar")
check(a.side_model.kw.get("state") == "disabled", "the sidebar's model pickers grey out for the AI chat")
a._ask_choice = pick_then(appmod.THEN_CHOICES["none"])
a.transcribe_recording()
check(a.s["transcribe_then_timestamps"] is False and a.s["ai_mode"] == "chat", "transcript only is remembered")
a._ask_choice = lambda title, msg, options, check=None, select=None: asked.append(select[1][1].get()) or "cancel"
a.transcribe_recording()
check(asked[-1] == appmod.THEN_CHOICES["none"], "next time it starts on transcript only")
a._ask_choice = pick_then(appmod.THEN_CHOICES["gemini"])
a.transcribe_recording()
check(a.s["ai_mode"] == "gemini" and a.v_then_ts.get(), "back to Gemini")
check(a.side_model.kw.get("state") == "normal", "the model pickers are back")
a._side_mode_changed("AI chat")
check(a.s["ai_mode"] == "chat" and a.v_ai_mode.get() == appmod.AI_MODES["chat"], "the sidebar switch changes "
      "Settings → AI too")
a.v_ai_mode.set(appmod.AI_MODES["gemini"])
check(a.v_side_mode.get() == "Gemini", "and Settings changes the sidebar switch")
a.persist()
_tr.available = _avail
a.urls_box.buf = ""

print("7g. a busy model: ask, use another, remember")
check(a.s["model_problem_choice"] == "backup", "switching to the backup is the default")
a.s["model_problem_choice"] = "ask"; a.v_problem.set(appmod.PROBLEM_CHOICES["ask"])
_gen = core.generate
used = []
def busy_gen(key, model, system, transcript):
    used.append(model)
    if model == a.s["model"]:
        raise RuntimeError("503 UNAVAILABLE. The model is overloaded.")
    return "Timestamps:\n\n00:00:05 – Caller – Length: ~5 minutes\n"
core.generate = busy_gen
_gj7 = core.generate_json
def busy_json(key, model, system, contents, thinking=True):  # the Flash-Lite helper (backup is Flash-Lite)
    used.append(model + " (data)")
    if model == a.s["model"]:
        raise RuntimeError("503 UNAVAILABLE. The model is overloaded.")
    return '{"segments": [{"start": "00:05:00", "end": "00:20:00", "name": "Ann", "detail": "", "summary": ""}]}'
core.generate_json = busy_json
asked = []
def answer(title, msg, options, check=None, select=None):
    asked.append((msg, [k for k, _, _ in options], select[2] if select else None))
    check[1].set(True)  # remember
    return "model"
a._ask_choice = answer
a.s["model_cooloff"] = {}
a.v_problem.set(appmod.PROBLEM_CHOICES["ask"])
a.v_max_retries = None
a.urls_box.buf = "https://youtu.be/eeeeeeeeeee"
FETCHED.clear()
a.v_skip.set(False)
a.start()
pump(lambda: a.btn_start.kw.get("state") == "normal", timeout=15)
check(asked and "busy right now" in asked[0][0], "asked what to do when the model stays busy")
check(asked[0][1] == ["model", "wait", "cancel"], "offers another model, wait, or cancel")
check(a.s["model"] not in (asked[0][2] or []), "the busy model isn't offered as the alternative")
lite = a.s["backup_model"] + " (data)"
check(used[-1] == lite, "the run carried on with the chosen model, using the Flash-Lite helper: " + used[-1])
check(a.s["model_problem_choice"] == "backup", "the choice was remembered")
check(a.s["model_cooloff"].get(a.s["model"], 0) > time.time(), "the busy model cools off for a while")
asked.clear(); used.clear()
a.start()
pump(lambda: a.btn_start.kw.get("state") == "normal", timeout=15)
check(not asked and used == [a.s["model"], a.s["model"], lite, lite],
      "next run: no question, the model picked in Settings still gets its 2 tries, then the remembered backup "
      "with the Flash-Lite helper's two requests: %r" % used)
a.s["model_problem_choice"] = "ask"; a.v_problem.set(appmod.PROBLEM_CHOICES["ask"]); a.s["model_cooloff"] = {}
a.v_host_segments.set(True); a.v_extra_calls.set(False); a._save_run_switches()
check(a.s["host_segments"] is True and a.s["extra_calls"] is False, "Run page switches are remembered")
check(core.RunConfig.from_settings(a.s).host_segments, "the run uses the Host segments switch")
check(a.s.get("extra_calls_at_end", True) and core.RunConfig.from_settings(a.s).extra_at_end,
      "extra calls go in their own list at the end by default")
a.v_extra_end.set(False); a.collect()
check(a.s["extra_calls_at_end"] is False and not core.RunConfig.from_settings(a.s).extra_at_end,
      "unticking it is saved and used (in time order, for chapters)")
a.v_extra_end.set(True); a.collect()
a.v_host_segments.set(False); a._save_run_switches()
old_model, old_backup = a.s["model"], a.s.get("backup_model", "")
a.v_model.set("gemini-3.8-flash"); a.v_backup.set("gemini-3.1-flash-lite"); a._side_models_changed()
check(a.s["model"] == "gemini-3.8-flash" and a.s["backup_model"] == "gemini-3.1-flash-lite",
      "models picked in the sidebar are saved")
a.v_model.set(old_model); a.v_backup.set(old_backup or appmod.NO_BACKUP); a._side_models_changed()
core.generate, core.generate_json = _gen, _gj7
a.v_skip.set(True)
a.urls_box.buf = ""

print("7h. backlog runs on its own model")
seen = []
core.generate = lambda key, model, system, transcript: seen.append(model) or "Timestamps:\n\n00:00:05 – A\n"
_gj = core.generate_json
core.generate_json = lambda key, model, system, contents, thinking=True: seen.append(model + " (data)") or \
    '{"segments": [{"start": "00:05:00", "end": "00:20:00", "name": "Ann", "detail": "", "summary": ""}]}'
a.s["last_blocked"] = 0
worklist.add_backlog(a.s, "https://www.youtube.com/@x/streams", "@x", [("fffffffffff", "Old one")])
check(a._maybe_auto_run() is True, "an automatic backlog run starts")
pump(lambda: a.btn_start.kw.get("state") == "normal", timeout=10)
check(seen == ["gemini-3.5-flash-lite (data)"] * 2, "the backlog used the backlog model, with the Lite helper's "
      "2 requests: %r" % seen)
core.generate_json = _gj
check(worklist.backlog(a.s)[0]["done"] == 1, "the backlog counts it as done")
a.s["backlog"] = []
core.generate = _gen

print("7i. AI chat by hand: copy the text out, paste the answer back")
import ui_common
clip = {"text": ""}
ui_common.write_clipboard = lambda w, t: clip.update(text=t) or True
ui_common.read_clipboard = lambda w: clip["text"]
sent = []
core.generate = lambda *a: sent.append(a) or "x"
a.v_key.set("")  # no Gemini key needed
a.v_ai_mode.set(appmod.AI_MODES[core.AI_MODE_BY_HAND])
a.urls_box.buf = "hhhhhhhhhhh"
a.v_skip.set(True)
a.start()
pump(lambda: a.btn_start.kw.get("state") == "normal", timeout=10)
check(a.s["ai_mode"] == "chat" and not sent, "no Gemini request and no key needed")
check("ready for the AI chat" in a.status_lbl.kw["text"], "status says ready for the AI chat: " + a.status_lbl.kw["text"])
check("Paste into AI chat (1)" in a.btn_view.kw["text"], "View results button points to it")
check(a.banner.gridded and "ready for the AI chat" in a.banner_lbl.kw["text"], "banner explains the next step")
a.show_page("results")
pkg = a._selected_result
check(pkg.endswith("[hhhhhhhhhhh]" + core.PACKAGE_SUFFIX), "the text for the AI chat is listed and selected: " + pkg)
check(a._package_bar.gridded and not a._result_bar.gridded, "Copy / Paste buttons shown instead of the result ones")
a.copy_package()
check("<<<TRANSCRIPT" in clip["text"] and "hello" in clip["text"], "Copy for AI chat puts prompt + transcript on "
      "the clipboard")
messagebox.CALLS.clear()
a.paste_answer()  # still the text for the AI chat on the clipboard
check(messagebox.CALLS and "copy the answer first" in messagebox.CALLS[-1][1] and os.path.exists(pkg),
      "pasting before copying the chat's answer explains what to do")
clip["text"] = ("Here you go:\n\nTimestamps:\n\n00:00:05 – Caller – Christian – Length: ~5 minutes\n\n\n.\n\n"
                "Notes:\n- The caller's name was unclear.\n- I counted the break as an announcement.\n")
messagebox.CALLS.clear()
a.paste_answer()
res = a._selected_result
check(messagebox.CALLS and "name was unclear" in messagebox.CALLS[-1][1], "the chat's notes are shown after pasting")
check(Path(res).with_name(Path(res).stem + core.NOTES_SUFFIX).exists(), "and saved next to the result")
check("unclear" not in Path(res).read_text(encoding="utf-8"), "and kept out of the timestamps")
check(res.endswith("[hhhhhhhhhhh].txt") and not os.path.exists(pkg), "the answer is saved as the result")
check(a._result_bar.gridded and not a._package_bar.gridded, "the normal result buttons are back")
check(a.view_box.tags.get("ts_link"), "its times are clickable")
check(Path(res).read_text(encoding="utf-8").startswith("Timestamps:"), "chat before the list was removed")
opened.clear()
a.v_chat_url.set("https://chatgpt.com")
a.open_chat()
a.v_chat_url.set("not a link")
a.open_chat()
check(opened == ["https://chatgpt.com", core.DEFAULT_CHAT_URL], "Open AI chat opens the chosen site (or the default "
      "for a bad link): %r" % opened)
a.v_ai_mode.set(appmod.AI_MODES[core.AI_MODE_GEMINI])
a.v_key.set("GOODKEY")
core.generate = _gen
a.urls_box.buf = ""

print("7j. Queue page: a waiting stream from a transcript file, or transcribed now")
a.v_ai_mode.set(appmod.AI_MODES[core.AI_MODE_BY_HAND])
a.v_key.set("")
a.s["waiting"] = []
worklist.add_waiting(a.s, "jjjjjjjjjjj", "Waiting stream")
a.show_page("queue")
labels = [w.kw.get("text") for w in a.waiting_rows.winfo_children()]
check("Transcribe now" in labels and "Use a transcript file…" in labels, "waiting streams get both buttons")
srt = Path(tmp, "my transcript.srt")
srt.write_text("1\n00:00:05,000 --> 00:00:09,000\nhello there\n", encoding="utf-8")
filedialog.RETURN["askopenfilename"] = str(srt)
a.waiting_from_file(worklist.waiting(a.s)[0])
pump(lambda: a.btn_start.kw.get("state") == "normal", timeout=10)
copied = Path(a._transcripts_dir(), "Waiting stream [jjjjjjjjjjj].srt")
check(copied.exists(), "the file is copied into Transcripts with the stream's name")
pkgs = [p for _, p in core.list_packages(a.s["output_dir"])]
check(any(p.endswith("Waiting stream [jjjjjjjjjjj]" + core.PACKAGE_SUFFIX) for p in pkgs),
      "it follows the current choice: the text for the AI chat is made: %r" % pkgs)
check(worklist.waiting(a.s) == [], "and the stream leaves the waiting list")
filedialog.RETURN["askopenfilename"] = ""
worklist.add_waiting(a.s, "kkkkkkkkkkk", "Live one")
started = []
_start, _ready, _avail = a.start, a._whisper_ready, _tr.available
a.start = lambda **kw: started.append(kw) or True
a._whisper_ready = lambda: True
_tr.available = lambda: True
_yes = messagebox.ANSWERS.get("askyesno")
messagebox.ANSWERS["askyesno"] = True
a.transcribe_waiting("kkkkkkkkkkk")
check(started == [{"whisper": True, "link_ids": ["kkkkkkkkkkk"]}], "Transcribe now transcribes just that stream: %r"
      % started)
check(any("AI chat" in c[1] for c in messagebox.CALLS[-1:]), "and says the AI chat text comes next")
a.start, a._whisper_ready, _tr.available = _start, _ready, _avail
messagebox.ANSWERS["askyesno"] = _yes
a.s["waiting"] = []
a.v_ai_mode.set(appmod.AI_MODES[core.AI_MODE_GEMINI])
a.v_key.set("GOODKEY")
a.show_page("run")

print("8. relaunch")
first_builtin = appmod.pb.BUILTIN_PREFIX + next(iter(appmod.pb.BUILTIN_PRESETS))
a.on_preset_chosen(first_builtin)
a.v_preset.set(first_builtin)
a.s["default_prompt"] = first_builtin  # "Start with this preset" ticked on a built-in preset
a.fv["known_names"].set("Jon (host), Ardiberen (chatter)")
a._on_close()
saved = json.loads(settings.settings_path().read_text())
check(saved["max_per_run"] == 15, "settings saved")
b = appmod.App()
pump()
check(b.wizard is None and not b.banner.gridded, "no wizard or banner on second launch")
check(b.fv["known_names"].get() == "Jon (host), Ardiberen (chatter)", "Known names kept after a restart with a "
      "start-up preset: %r" % b.fv["known_names"].get())
b.on_preset_chosen(appmod.pb.BUILTIN_PREFIX + list(appmod.pb.BUILTIN_PRESETS)[1])
check(b.fv["known_names"].get() == "Jon (host), Ardiberen (chatter)", "and when picking another preset")
print("9. update notice")
UPD["result"] = ("newer", "9.9.9")
messagebox.ANSWERS["askyesno"] = False
messagebox.CALLS.clear()
b.check_updates(manual=True)
check(pump(lambda: b.s["update_available"] == "9.9.9"), "manual check found 9.9.9")
check(b.banner.gridded and "9.9.9 is available" in b.banner_lbl.kw["text"], "update banner shown")
check(any(k == "askyesno" for k, _ in messagebox.CALLS), "asked whether to open the download page")
b.show_banner("YouTube is limiting requests from your internet connection", "error")
b._show_update_banner("9.9.9")
check("YouTube is limiting" in b.banner_lbl.kw["text"], "update notice doesn't cover a block warning")
b._on_close()
UPD["result"] = ("failed", None)
c = appmod.App()
pump(lambda: c.banner.gridded, timeout=3)
check(c.banner.gridded and "9.9.9" in c.banner_lbl.kw["text"], "remembered update shown on next launch")
c.v_check_updates.set(False)
c._on_close()
d = appmod.App()
pump(timeout=2)
check(not d.banner.gridded, "no notice when update checks are turned off")
appmod.GITHUB_REPO = ""
UPD["result"] = ("newer", "8.8.8")
e = appmod.App()
before = e.s["last_update_check"]
e.check_updates(manual=True)
pump(timeout=2)
check(e.s["last_update_check"] == before and e.s["update_available"] != "8.8.8",
      "local build (no repo): starts fine, never checks")
print("20. scrolling")
import ui_common as uic  # noqa: E402


class _Canvas:
    def __init__(self):
        self.y, self.moves = 0.0, []

    def yview(self):
        return (self.y / 2000, (self.y + 500) / 2000)

    def canvasy(self, _):
        return self.y

    def bbox(self, _):
        return (0, 0, 800, 2000)

    def winfo_height(self):
        return 500

    def winfo_id(self):
        return 0

    def yview_moveto(self, f):
        self.y = f * 2000
        self.moves.append(f)

    def update_idletasks(self):
        pass


class _Ev:
    def __init__(self, state=0, delta=-120):
        self.state, self.delta, self.num, self.widget = state, delta, 5, None


sf = object.__new__(uic.ScrollFrame)
sf._parent_canvas, sf._glide_target, sf._glide_job = _Canvas(), None, None
sf._wheel_is_mine = lambda w: True
sf.after = lambda ms, fn: None
sf._shift_pressed = True  # CustomTkinter's flag stuck after Shift was let go in another window
uic.SMOOTH_SCROLL = False
sf._on_wheel(_Ev())
check(sf._parent_canvas.y > 0, "the wheel still scrolls when CustomTkinter thinks Shift is held: %r" % sf._parent_canvas.y)
y = sf._parent_canvas.y
sf._on_wheel(_Ev(state=uic.SHIFT_MASK))
check(sf._parent_canvas.y == y, "Shift really held: no up-and-down scrolling")
n = len(sf._parent_canvas.moves)
sf._on_wheel(_Ev())
check(len(sf._parent_canvas.moves) == n + 1, "smooth scrolling off: one notch is one move")
uic.SMOOTH_SCROLL = True
sf._on_wheel(_Ev())
check(sf._glide_target is not None or sf._parent_canvas.moves, "smooth scrolling on: it glides")

lines = []


class _Box:
    def configure(self, **kw):
        pass

    def insert(self, _at, text, *tags):
        lines.extend(text.splitlines())

    def see(self, _):
        pass

    def index(self, _):
        return f"{len(lines) + 1}.0"

    def delete(self, a, b):
        del lines[:int(b.split(".")[0]) - 1]


for k in range(appmod.MAX_LOG_LINES + 300):
    appmod.append_log_line(_Box(), f"line {k}", "info")
check(len(lines) <= appmod.MAX_LOG_LINES + 201 and lines[-1] == f"line {appmod.MAX_LOG_LINES + 299}",
      "the log box is trimmed on long runs: %d lines" % len(lines))

print("\nALL SMOKE CHECKS PASSED")
