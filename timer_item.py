import re
import threading
import time
import tkinter as tk
from timer_core import (
    HORN_NOTE_COLORS,
    format_time,
    format_warn_label,
    play_sound_spec,
)

TRANS_COLOR = "#010101"


def calc_grad_color(ratio):
    r = max(0.0, min(1.0, ratio))
    if r >= 0.5:
        t = (1.0 - r) / 0.5
        red = int(0 + 255 * t)
        grn = int(255 - 42 * t)
        blu = int(136 - 57 * t)
    elif r >= 0.2:
        t = (0.5 - r) / 0.3
        red = 255
        grn = int(213 - 70 * t)
        blu = int(79 - 79 * t)
    else:
        t = (0.2 - r) / 0.2
        red = 255
        grn = int(143 - 82 * t)
        blu = int(0 + 82 * t)
    return f"#{red:02x}{grn:02x}{blu:02x}"


def draw_outlined_text(canvas, x, y, text, font, fill, anchor="nw"):
    offsets = (
        (-1, -1), (0, -1), (1, -1),
        (-1, 0),           (1, 0),
        (-1, 1),  (0, 1),  (1, 1),
    )
    for dx, dy in offsets:
        canvas.create_text(
            x + dx, y + dy, text=text, font=font,
            fill="#000000", anchor=anchor,
        )
    return canvas.create_text(
        x, y, text=text, font=font, fill=fill, anchor=anchor
    )


class TimerItem:
    def __init__(self, parent, data, on_vis_change=None, horn_style="notes"):
        self.data = data
        self.on_vis_change = on_vis_change
        self.horn_style = horn_style
        self.mode = data.get("mode", "countdown")
        self.total_sec = data.get("seconds", 0)
        self.cd_sec = data.get("cd_seconds", 0)
        self.ext_sec = data.get("ext_seconds", 0)
        self.max_sec = data.get("max_seconds", self.total_sec)
        ws = data.get("warn_sec", 0)
        if ws == 0 and "warn_min" in data:
            ws = data["warn_min"] * 60
        self.warn_sec = ws

        old_s = data.get("sound", "標準(注意)")
        self.warn_sound = data.get("warn_sound", old_s)
        self.end_sound = data.get("end_sound", old_s)

        self.is_sw = self.mode == "stopwatch"
        self.is_sigil = self.mode == "zenith_sigil"
        self.is_horn = self.mode == "horn_melody"
        self.sigil_phase = "ready"
        self.horn_stage = 0
        self.active_denom = max(1, self.total_sec)

        val = 0.0 if self.is_sw else self.total_sec
        self.current = float(val)
        self.running = False
        self.last_tick = None
        self.finished = False
        self.warned = False
        self.overlay_mode = True
        self.time_color = self._default_color()
        self.bar_color = self._default_color()

        self.frame = tk.Frame(
            parent, bg="#222", padx=6, pady=3, bd=1, relief="solid"
        )
        if self.data.get("visible", True):
            self.frame.pack(fill="x", padx=6, pady=2)

        h_cv = 56 if self.is_sw else 74
        self.cv = tk.Canvas(
            self.frame, height=h_cv, bg="#222", highlightthickness=0
        )
        self.cv.pack(fill="x")
        self.cv.bind("<Configure>", lambda e: self.redraw())

        self.ctrl_bar = tk.Frame(self.frame, bg="#222")

        self.vis_btn = tk.Button(
            self.ctrl_bar,
            text="👁 表示中" if self.data.get("visible", True) else "🚫 非表示",
            command=self.toggle_visible,
            bg="#1565C0" if self.data.get("visible", True) else "#555555",
            fg="white",
            bd=0,
            padx=6,
            font=("Meiryo UI", 8),
            cursor="hand2",
        )
        self.vis_btn.pack(side="left")

        self.reset_btn = tk.Button(
            self.ctrl_bar, text="↺", command=self.reset,
            bg="#444", fg="white", bd=0, width=3,
        )
        self.reset_btn.pack(side="right", padx=2)

        self.btn = tk.Button(
            self.ctrl_bar, text="▶", command=self.toggle,
            bg="#2E7D32", fg="white", bd=0, width=3,
        )
        self.btn.pack(side="right")

    def _get_horn_notes(self):
        m = re.search(r"【([^】]*→[^】]*)】", self.data.get("name", ""))
        if m:
            parsed = [p.strip() for p in m.group(1).split("→") if p.strip()]
            if parsed:
                return parsed
        notes = self.data.get("notes", [])
        if notes and len(notes) >= 2:
            return list(notes)
        return []

    def toggle_visible(self):
        cur = self.data.get("visible", True)
        nxt = not cur
        self.data["visible"] = nxt
        if not nxt and self.running:
            self.pause()
        self._apply_visibility()
        if self.on_vis_change:
            self.on_vis_change()

    def _apply_visibility(self):
        is_vis = self.data.get("visible", True)
        self.vis_btn.config(
            text="👁 表示中" if is_vis else "🚫 非表示",
            bg="#1565C0" if is_vis else "#555555",
        )
        if self.overlay_mode:
            if is_vis:
                self.frame.pack(fill="x", padx=6, pady=2)
            else:
                self.frame.pack_forget()
        else:
            self.frame.pack(fill="x", padx=6, pady=2)
            bg = "#222" if is_vis else "#161616"
            self.frame.config(bg=bg)
            self.cv.config(bg=bg)
            self.ctrl_bar.config(bg=bg)
        self.redraw()

    def _default_color(self):
        if self.is_sw:
            return "#4FC3F7"
        if self.is_sigil:
            return "#00E5FF"
        if self.is_horn:
            return "#CE93D8"
        return "#00ff88"

    def set_overlay(self, enable):
        self.overlay_mode = enable
        is_vis = self.data.get("visible", True)
        if enable:
            bg = TRANS_COLOR
            self.frame.config(bg=bg, bd=0)
            self.cv.config(bg=bg)
            self.ctrl_bar.config(bg=bg)
            self.ctrl_bar.pack_forget()
            if is_vis:
                self.frame.pack(fill="x", padx=6, pady=2)
            else:
                self.frame.pack_forget()
        else:
            bg = "#222" if is_vis else "#161616"
            self.frame.config(bg=bg, bd=1)
            self.cv.config(bg=bg)
            self.ctrl_bar.config(bg=bg)
            self.frame.pack(fill="x", padx=6, pady=2)
            self.ctrl_bar.pack(fill="x", pady=(2, 0))
        self.redraw()

    def redraw(self):
        self.cv.delete("all")
        w = self.cv.winfo_width()
        if w <= 1:
            return

        is_vis = self.data.get("visible", True)
        raw_name = self.data["name"]
        notes = self._get_horn_notes() if self.is_horn else []

        if self.is_horn and self.horn_style == "notes" and notes:
            disp_base = re.sub(r"\s*【[^】]*→[^】]*】", "", raw_name).strip()
        else:
            disp_base = raw_name

        title = disp_base
        if not self.overlay_mode and not is_vis:
            title = f"[非表示中] {title}"
        elif self.is_sigil:
            tag = {
                "ready": " [使用可]",
                "active": " [効果中]",
                "cooldown": " [CT中 - 再使用不可]",
            }.get(self.sigil_phase, "")
            title = f"{title}{tag}"
        elif self.is_horn:
            tag = {
                0: " [待機]",
                1: " [1段階目]",
                2: " [重ね掛け]",
            }.get(self.horn_stage, "")
            title = f"{title}{tag}"

        title_col = "#FFFFFF" if is_vis else "#777777"
        tid = draw_outlined_text(
            self.cv, 4, 2, title,
            ("Meiryo UI", 9, "bold"), title_col, anchor="nw"
        )

        if self.is_horn and self.horn_style == "notes" and notes:
            bbox = self.cv.bbox(tid)
            nx = (bbox[2] + 8) if bbox else 140
            for n in notes:
                ncol = HORN_NOTE_COLORS.get(n, "#FFFFFF") if is_vis else "#666666"
                draw_outlined_text(
                    self.cv, nx, 0, "♪",
                    ("Meiryo UI", 11, "bold"), ncol, anchor="nw"
                )
                nx += 15

        hk = self.data.get("hotkey", "-")
        w_txt = ""
        if self.is_sigil:
            w_txt = f"(効果{self.total_sec}s/CT{self.cd_sec}s) "
        elif self.is_horn:
            w_txt = f"(初回{self.total_sec}s/+{self.ext_sec}s/上限{self.max_sec}s) "
        elif not self.is_sw and self.warn_sec > 0:
            w_txt = format_warn_label(self.warn_sec)

        hk_disp = f" [{hk}]" if hk else ""
        draw_outlined_text(
            self.cv, w - 4, 3, f"{w_txt}{hk_disp}".strip(),
            ("Meiryo UI", 8, "bold"), "#E0E0E0" if is_vis else "#666666", anchor="ne"
        )

        txt = format_time(self.current, show_ms=self.is_sw)
        t_col = self.time_color if is_vis else "#666666"
        draw_outlined_text(
            self.cv, 4, 25, txt,
            ("Consolas", 15, "bold"), t_col, anchor="nw"
        )

        denom = self.active_denom if self.is_horn else self.total_sec
        if self.is_sigil and self.sigil_phase == "cooldown":
            denom = self.cd_sec

        if not self.is_sw and denom > 0:
            bx1, by1, bx2, by2 = 5, 57, w - 5, 67
            self.cv.create_rectangle(
                bx1 - 2, by1 - 2, bx2 + 2, by2 + 2,
                fill="#111111", outline="#000000", width=2
            )
            if self.is_sigil and self.sigil_phase == "cooldown":
                elapsed = max(0.0, denom - self.current)
                ratio = max(0.0, min(1.0, elapsed / denom))
            else:
                ratio = max(0.0, min(1.0, self.current / denom))

            fill_w = int((bx2 - bx1) * ratio)
            if fill_w > 0:
                b_col = self.bar_color if is_vis else "#444444"
                self.cv.create_rectangle(
                    bx1, by1, bx1 + fill_w, by2,
                    fill=b_col, outline=""
                )
            if not self.is_sigil and 0 < self.warn_sec < denom:
                wx = bx1 + int((bx2 - bx1) * (self.warn_sec / denom))
                self.cv.create_line(
                    wx, by1, wx, by2, fill="#FFFFFF", width=2
                )

    def toggle(self):
        if self.is_sigil:
            self.reset()
            self.sigil_phase = "active"
            self.start()
            return

        if self.is_horn:
            if not self.running or self.finished:
                self.finished = False
                self.warned = False
                self.horn_stage = 1
                self.current = float(self.total_sec)
                self.active_denom = max(1, self.total_sec)
                self.start()
            else:
                self.horn_stage = 2
                cap = max(self.total_sec, self.max_sec)
                self.current = min(float(cap), self.current + self.ext_sec)
                self.active_denom = max(1, int(max(self.active_denom, self.current)))
                if self.current > self.warn_sec:
                    self.warned = False
                self.time_color = "#FFD54F"
                self.bar_color = "#FFD54F"
                self.redraw()
            return

        if self.finished:
            self.reset()
            self.start()
        elif self.running:
            self.pause()
        else:
            self.start()

    def start(self):
        if not self.running:
            self.running = True
            self.last_tick = time.monotonic()
            self.btn.config(text="⏸", bg="#C66900")
            self.redraw()

    def pause(self):
        if self.running:
            self.running = False
            self.btn.config(text="▶", bg="#2E7D32")
            self.redraw()

    def reset(self):
        self.running = False
        self.finished = False
        self.warned = False
        self.sigil_phase = "ready"
        self.horn_stage = 0
        self.active_denom = max(1, self.total_sec)
        val = 0.0 if self.is_sw else self.total_sec
        self.current = float(val)
        c = self._default_color()
        self.time_color = c
        self.bar_color = c
        self.btn.config(text="▶", bg="#2E7D32")
        self.redraw()

    def tick(self):
        if not self.running:
            return
        now = time.monotonic()
        dt = now - self.last_tick
        self.last_tick = now

        if self.is_sw:
            self.current += dt
            self.time_color = "#4FC3F7"
            self.redraw()
            return

        self.current -= dt

        if self.is_sigil:
            if self.sigil_phase == "active":
                if self.current <= 0:
                    threading.Thread(
                        target=self.notify_warn, daemon=True
                    ).start()
                    if self.cd_sec > 0:
                        self.sigil_phase = "cooldown"
                        self.current = float(self.cd_sec)
                        self.time_color = "#FF4081"
                        self.bar_color = "#D500F9"
                    else:
                        self._finish_sigil()
                else:
                    c = calc_grad_color(self.current / max(1, self.total_sec))
                    self.time_color = c
                    self.bar_color = c
                self.redraw()
                return

            if self.sigil_phase == "cooldown":
                if self.current <= 0:
                    self._finish_sigil()
                else:
                    self.time_color = "#FF4081"
                    self.bar_color = "#D500F9"
                self.redraw()
                return

        ws = self.warn_sec
        if ws > 0 and not self.warned and 0 < self.current <= ws:
            self.warned = True
            threading.Thread(
                target=self.notify_warn, daemon=True
            ).start()

        if self.current <= 0:
            self.current = 0
            self.running = False
            self.finished = True
            self.horn_stage = 0
            self.time_color = "#ff5252"
            self.bar_color = "#ff5252"
            self.btn.config(text="▶", bg="#2E7D32")
            self.redraw()
            threading.Thread(
                target=self.notify_end, daemon=True
            ).start()
        else:
            denom = self.active_denom if self.is_horn else max(1, self.total_sec)
            c = calc_grad_color(self.current / denom)
            if self.is_horn and self.horn_stage == 2 and (self.current / denom) > 0.5:
                c = "#FFD54F"
            self.time_color = c
            self.bar_color = c
            self.redraw()

    def _finish_sigil(self):
        self.running = False
        self.finished = False
        self.sigil_phase = "ready"
        self.current = float(self.total_sec)
        self.time_color = "#00E5FF"
        self.bar_color = "#00E5FF"
        self.btn.config(text="▶", bg="#2E7D32")
        threading.Thread(
            target=self.notify_end, daemon=True
        ).start()

    def notify_warn(self):
        play_sound_spec(self.warn_sound, repeat=1)

    def notify_end(self):
        play_sound_spec(self.end_sound, repeat=2)
