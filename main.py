import threading
import time
import tkinter as tk
from tkinter import messagebox
from timer_core import (
    APP_VERSION,
    is_hotkey_pressed,
    is_target_game_active,
    is_target_game_running,
    load_config,
    parse_hotkey,
    save_config_file,
    set_click_through,
)
from timer_ui import (
    TimerItem,
    show_settings_dialog,
)

WIN_W = 600
TRANS_COLOR = "#010101"


class MultiTimerApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"MultiTimer Overlay {APP_VERSION}")
        self.root.overrideredirect(True)
        self.root.configure(bg=TRANS_COLOR)
        self.root.minsize(WIN_W, 40)

        self.config = load_config()
        self.timer_items = []
        self.hk_stop_event = None
        self.overlay_mode = True
        self.is_visible = True
        self._drag_pos = (0, 0)
        self._game_was_running = False
        self._proc_check_counter = 0

        self.hdr = tk.Frame(root, bg="#111111", padx=8, pady=4)
        self.hdr.pack(fill="x")

        lbl_title = tk.Label(
            self.hdr,
            text=f"MultiTimer {APP_VERSION} (ドラッグ移動 / Ctrl+0で透過切替)",
            fg="#CCCCCC",
            bg="#111111",
            font=("Meiryo UI", 8, "bold"),
        )
        lbl_title.pack(side="left")

        for w in (self.hdr, lbl_title):
            w.bind("<ButtonPress-1>", self._start_drag)
            w.bind("<B1-Motion>", self._on_drag)
            w.bind("<ButtonRelease-1>", self._end_drag)

        tk.Button(
            self.hdr,
            text="×",
            command=self.on_close,
            bg="#8E2424",
            fg="white",
            bd=0,
            padx=6,
            font=("Meiryo UI", 8),
            cursor="hand2",
        ).pack(side="right", padx=(4, 0))

        tk.Button(
            self.hdr,
            text="⚙ 設定",
            command=self.open_settings,
            bg="#333333",
            fg="white",
            bd=0,
            padx=6,
            font=("Meiryo UI", 8),
            cursor="hand2",
        ).pack(side="right")

        self.container = tk.Frame(root, bg=TRANS_COLOR)
        self.container.pack(fill="both", expand=True, pady=2)

        self.rebuild_timers(init=True)
        self.start_hotkey_listener()
        self.set_overlay_mode(True, use_saved_pos=True)
        target_exe = self._get_target_exe()
        self._game_was_running = (
            is_target_game_running(target_exe) if target_exe else False
        )
        self.update_loop()

    def _get_target_exe(self):
        return self.config.get("target_exe", "client.exe").strip()

    def _start_drag(self, event):
        self._drag_pos = (event.x, event.y)

    def _on_drag(self, event):
        x = self.root.winfo_x() + event.x - self._drag_pos[0]
        y = self.root.winfo_y() + event.y - self._drag_pos[1]
        self.root.geometry(f"+{x}+{y}")

    def _end_drag(self, event):
        self.save_config()

    def set_overlay_mode(self, enable, use_saved_pos=False):
        was_edit = not self.overlay_mode
        self.overlay_mode = enable
        if enable:
            self.hdr.pack_forget()
        else:
            self.hdr.pack(fill="x", before=self.container)

        for item in self.timer_items:
            item.set_overlay(enable)

        self.apply_window_settings(use_saved_pos=use_saved_pos)
        if enable and was_edit and not use_saved_pos:
            self.save_config()

    def toggle_overlay_mode(self):
        self.set_overlay_mode(not self.overlay_mode, use_saved_pos=False)

    def save_config(self):
        if not self.is_visible:
            return
        x = self.root.winfo_x()
        y = self.root.winfo_y()
        self.config["geometry"] = f"+{x}+{y}"
        try:
            save_config_file(self.config)
        except Exception as e:
            messagebox.showerror("保存エラー", str(e))

    def apply_window_settings(self, use_saved_pos=False):
        top = self.config.get("always_on_top", True)
        alp = self.config.get("opacity", 0.85)
        self.root.attributes("-topmost", top)
        self.root.update_idletasks()
        set_click_through(self.root.winfo_id(), self.overlay_mode, alp)
        h = max(30, self.root.winfo_reqheight())

        if use_saved_pos:
            pos = self.config.get("geometry", "+50+50")
            if "+" in pos or "-" in pos:
                idx = min(
                    [i for i in (pos.find("+"), pos.find("-")) if i != -1]
                )
                xy = pos[idx:]
                self.root.geometry(f"{WIN_W}x{h}{xy}")
                return

        x = self.root.winfo_x()
        y = self.root.winfo_y()
        self.root.geometry(f"{WIN_W}x{h}+{x}+{y}")

    def _on_item_visibility_changed(self):
        self.apply_window_settings(use_saved_pos=False)
        self.save_config()

    def rebuild_timers(self, init=False):
        for item in self.timer_items:
            item.frame.destroy()
        self.timer_items.clear()

        disp_style = self.config.get("horn_display_style", "notes")
        for t_data in self.config.get("timers", []):
            item = TimerItem(
                self.container,
                t_data,
                on_vis_change=self._on_item_visibility_changed,
                horn_style=disp_style,
            )
            item.set_overlay(self.overlay_mode)
            self.timer_items.append(item)

        target_exe = self._get_target_exe()
        self._game_was_running = (
            is_target_game_running(target_exe) if target_exe else False
        )
        self.apply_window_settings(use_saved_pos=init)
        if not init:
            self.restart_hotkey_listener()

    def _sync_visibility_with_game(self):
        target_exe = self._get_target_exe()
        if not self.overlay_mode or not target_exe:
            should_show = True
        else:
            should_show = is_target_game_active(target_exe)

        if should_show and not self.is_visible:
            self.root.deiconify()
            self.is_visible = True
            self.apply_window_settings(use_saved_pos=True)
        elif not should_show and self.is_visible:
            self.root.withdraw()
            self.is_visible = False

    def _check_game_exit(self):
        target_exe = self._get_target_exe()
        if not target_exe:
            self._game_was_running = False
            return

        self._proc_check_counter += 1
        if self._proc_check_counter < 20:
            return
        self._proc_check_counter = 0

        running = is_target_game_running(target_exe)
        if running:
            self._game_was_running = True
        elif self._game_was_running and not running:
            self.on_close()

    def update_loop(self):
        self._check_game_exit()
        self._sync_visibility_with_game()
        for item in self.timer_items:
            item.tick()
        self.root.after(50, self.update_loop)

    def start_hotkey_listener(self):
        self.hk_stop_event = threading.Event()
        t = threading.Thread(
            target=self._hotkey_worker,
            args=(self.hk_stop_event,),
            daemon=True,
        )
        t.start()

    def restart_hotkey_listener(self):
        if self.hk_stop_event:
            self.hk_stop_event.set()
        self.start_hotkey_listener()

    def _hotkey_worker(self, stop_event):
        bindings = []
        vk_mode = parse_hotkey("Ctrl+0")
        if vk_mode:
            bindings.append((vk_mode, "mode", -1))

        for idx, item in enumerate(self.timer_items):
            vks_start = parse_hotkey(item.data.get("hotkey", ""))
            if vks_start:
                bindings.append((vks_start, "toggle", idx))

            vks_reset = parse_hotkey(item.data.get("reset_key", ""))
            if vks_reset:
                bindings.append((vks_reset, "reset", idx))

        prev_state = [False] * len(bindings)

        while not stop_event.is_set():
            for i, (vks, kind, idx) in enumerate(bindings):
                pressed = is_hotkey_pressed(vks)
                if pressed and not prev_state[i]:
                    if kind == "mode":
                        self.root.after(0, self.toggle_overlay_mode)
                    elif 0 <= idx < len(self.timer_items):
                        it = self.timer_items[idx]
                        if not it.data.get("visible", True):
                            prev_state[i] = pressed
                            continue
                        if kind == "toggle":
                            self.root.after(0, it.toggle)
                        elif kind == "reset":
                            self.root.after(0, it.reset)
                prev_state[i] = pressed
            time.sleep(0.02)

    def open_settings(self):
        def on_saved():
            self.rebuild_timers(init=False)
            self.save_config()

        show_settings_dialog(self.root, self.config, on_saved)

    def on_close(self):
        self.save_config()
        if self.hk_stop_event:
            self.hk_stop_event.set()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = MultiTimerApp(root)
    root.mainloop()
