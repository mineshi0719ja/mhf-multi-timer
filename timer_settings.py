import os
import re
import threading
import tkinter as tk
from tkinter import (
    filedialog,
    messagebox,
    ttk,
)
from timer_core import (
    APP_VERSION,
    HORN_NOTE_COLORS,
    SOUND_PRESETS,
    get_available_melodies,
    play_sound_spec,
)

FNT = ("Meiryo UI", 8)

MOD_VKS = {
    0x10, 0x11, 0x12,
    0x5B, 0x5C,
    0xA0, 0xA1, 0xA2,
    0xA3, 0xA4, 0xA5,
}

SPEC_VKS = {
    0x21: "PageUp",
    0x22: "PageDown",
    0x23: "End",
    0x24: "Home",
    0x2D: "Insert",
    0x2E: "Delete",
}


def vk_to_name(kc):
    if 0x30 <= kc <= 0x39:
        return chr(kc)
    if 0x41 <= kc <= 0x5A:
        return chr(kc)
    if 0x60 <= kc <= 0x69:
        return f"Num{kc - 0x60}"
    if 0x70 <= kc <= 0x7B:
        return f"F{kc - 0x6F}"
    return SPEC_VKS.get(kc, "")


def make_key_entry(parent, init_val):
    var = tk.StringVar(value=init_val)
    ent = tk.Entry(
        parent,
        textvariable=var,
        width=9,
        font=FNT,
        justify="center",
        cursor="hand2",
    )
    saved = {"val": init_val}

    def on_focus_in(e):
        saved["val"] = var.get()
        var.set("キー押下")
        ent.config(bg="#FFF9C4")

    def on_focus_out(e):
        if var.get() == "キー押下":
            var.set(saved["val"])
        ent.config(bg="white")

    def on_key(e):
        kc = e.keycode
        if kc in MOD_VKS:
            return "break"
        if kc in (0x08, 0x1B):
            var.set("")
            saved["val"] = ""
            ent.config(bg="white")
            return "break"

        mods = []
        st = e.state
        if st & 0x0004:
            mods.append("Ctrl")
        if st & 0x0001:
            mods.append("Shift")
        if st & 0x0008 or st & 0x20000:
            mods.append("Alt")

        k_name = vk_to_name(kc)
        if k_name:
            mods.append(k_name)
            res = "+".join(mods)
            var.set(res)
            saved["val"] = res
            ent.config(bg="white")
        return "break"

    ent.bind("<FocusIn>", on_focus_in)
    ent.bind("<FocusOut>", on_focus_out)
    ent.bind("<KeyPress>", on_key)
    return ent, var


def make_snd_ui(parent, win, init_val, opts):
    disp = init_val
    if os.path.isfile(init_val):
        disp = os.path.basename(init_val)
    v_s = tk.StringVar(value=disp)
    store = {"val": init_val}

    cb = ttk.Combobox(
        parent,
        textvariable=v_s,
        values=opts,
        width=7,
        font=FNT,
        state="readonly",
    )

    def on_pick(e):
        p = v_s.get()
        if p == "WAV指定...":
            fp = filedialog.askopenfilename(
                parent=win,
                title="WAV選択",
                filetypes=[("WAV", "*.wav")],
            )
            if fp:
                store["val"] = fp
                v_s.set(os.path.basename(fp))
            else:
                old = store["val"]
                if os.path.isfile(old):
                    old = os.path.basename(old)
                v_s.set(old)
        else:
            store["val"] = p

    cb.bind("<<ComboboxSelected>>", on_pick)

    def test_play():
        threading.Thread(
            target=play_sound_spec,
            args=(store["val"], 1),
            daemon=True,
        ).start()

    btn = tk.Button(
        parent,
        text="♪",
        command=test_play,
        bg="#37474F",
        fg="white",
        font=FNT,
        bd=0,
        width=2,
    )
    return cb, btn, store


def open_horn_builder(parent, on_add_melodies):
    dlg = tk.Toplevel(parent)
    dlg.title("音色から笛旋律を追加 (MHF-Z全持続旋律対応)")
    dlg.configure(bg="#181818")
    dlg.attributes("-topmost", True)
    dlg.grab_set()

    top = tk.Frame(dlg, bg="#181818")
    top.pack(fill="x", padx=10, pady=8)

    tk.Label(
        top,
        text="笛の音色（3色）を選択:",
        fg="white",
        bg="#181818",
        font=("Meiryo UI", 9, "bold"),
    ).pack(anchor="w", pady=(0, 4))

    note_row = tk.Frame(top, bg="#181818")
    note_row.pack(fill="x")

    n1_opts = ["紫", "白"]
    n23_opts = ["赤", "青", "緑", "黄", "水", "紫", "白"]

    v_n1 = tk.StringVar(value="紫")
    v_n2 = tk.StringVar(value="赤")
    v_n3 = tk.StringVar(value="青")

    badges = []
    for idx, (var, n_opts) in enumerate(
        [(v_n1, n1_opts), (v_n2, n23_opts), (v_n3, n23_opts)]
    ):
        box = tk.Frame(note_row, bg="#262626", padx=4, pady=3)
        box.pack(side="left", padx=3)
        tk.Label(
            box, text=f"音色{idx + 1}:", fg="#CCC", bg="#262626", font=FNT
        ).pack(side="left")
        dot = tk.Label(
            box,
            text="♪",
            fg=HORN_NOTE_COLORS.get(var.get(), "#FFF"),
            bg="#111",
            font=("Meiryo UI", 9, "bold"),
            width=2,
        )
        dot.pack(side="left", padx=2)
        badges.append((var, dot))
        cb = ttk.Combobox(
            box,
            textvariable=var,
            values=n_opts,
            width=3,
            font=FNT,
            state="readonly",
        )
        cb.pack(side="left")

    opt_row = tk.Frame(top, bg="#181818")
    opt_row.pack(fill="x", pady=(6, 0))

    v_goku = tk.BooleanVar(value=True)
    tk.Checkbutton(
        opt_row,
        text="極ノ型（音色変換：桃を含む）",
        variable=v_goku,
        fg="#F48FB1",
        bg="#181818",
        font=FNT,
        selectcolor="#333",
    ).pack(side="left", padx=(0, 8))

    v_meijin = tk.BooleanVar(value=True)
    tk.Checkbutton(
        opt_row,
        text="笛吹き名人（1.5倍）",
        variable=v_meijin,
        fg="#81D4FA",
        bg="#181818",
        font=FNT,
        selectcolor="#333",
    ).pack(side="left", padx=(0, 8))

    v_fw = tk.BooleanVar(value=False)
    tk.Checkbutton(
        opt_row,
        text="フィーチャーウェポン（2倍 / 重複3倍）",
        variable=v_fw,
        fg="#A5D6A7",
        bg="#181818",
        font=FNT,
        selectcolor="#333",
    ).pack(side="left")

    list_frame = tk.Frame(dlg, bg="#222222", padx=8, pady=6)
    list_frame.pack(fill="both", expand=True, padx=10, pady=4)

    chk_items = []

    def refresh_melodies(*args):
        for var, dot in badges:
            dot.config(fg=HORN_NOTE_COLORS.get(var.get(), "#FFF"))
        for w in list_frame.winfo_children():
            w.destroy()
        chk_items.clear()

        notes = [v_n1.get(), v_n2.get(), v_n3.get()]
        mels = get_available_melodies(notes, goku_style=v_goku.get())
        use_meijin = v_meijin.get()
        use_fw = v_fw.get()
        if use_meijin and use_fw:
            mult = 3.0
        elif use_fw:
            mult = 2.0
        elif use_meijin:
            mult = 1.5
        else:
            mult = 1.0

        if not mels:
            tk.Label(
                list_frame,
                text="該当する持続旋律がありません",
                fg="#AAA",
                bg="#222222",
                font=FNT,
            ).pack(pady=10)
            return

        tk.Label(
            list_frame,
            text="演奏可能な持続旋律（追加したいものにチェック）:",
            fg="#FFD54F",
            bg="#222222",
            font=FNT,
        ).pack(anchor="w", pady=(0, 4))

        for name, seq, t1, t2, t3, is_goku_only in mels:
            if mult > 1.0:
                bt1 = min(600, t1 if name == "自分強化" else int(t1 * mult))
                bt2 = min(600, t2 if name == "自分強化" else int(t2 * mult))
                if name == "自分強化" or "耐性UP" in name:
                    bt3 = t3
                else:
                    bt3 = min(600, int(t3 * mult))
            else:
                bt1, bt2, bt3 = t1, t2, t3
            note_list = [p.strip() for p in seq.split("→") if p.strip()]
            default_on = name != "自分強化"
            v_chk = tk.BooleanVar(value=default_on)

            row = tk.Frame(list_frame, bg="#222222")
            row.pack(fill="x", pady=1)

            g_tag = "[極] " if is_goku_only else ""
            tk.Checkbutton(
                row,
                text=f"{g_tag}{name}",
                variable=v_chk,
                fg="#F8BBD0" if is_goku_only else "white",
                bg="#222222",
                font=FNT,
                selectcolor="#333",
                anchor="w",
            ).pack(side="left")

            note_box = tk.Frame(row, bg="#161616", padx=4, pady=0)
            note_box.pack(side="left", padx=4)
            for n in note_list:
                tk.Label(
                    note_box,
                    text="♪",
                    fg=HORN_NOTE_COLORS.get(n, "#FFF"),
                    bg="#161616",
                    font=("Meiryo UI", 9, "bold"),
                ).pack(side="left")

            tk.Label(
                row,
                text=f"【{seq}】 (効果{bt1}s / 延長+{bt2}s / 上限{bt3}s)",
                fg="#BDBDBD",
                bg="#222222",
                font=FNT,
            ).pack(side="left")

            chk_items.append((v_chk, f"{name} 【{seq}】", note_list, bt1, bt2, bt3))

    for v in (v_n1, v_n2, v_n3, v_goku, v_meijin, v_fw):
        v.trace_add("write", refresh_melodies)

    refresh_melodies()

    bot = tk.Frame(dlg, bg="#181818")
    bot.pack(fill="x", padx=10, pady=8)

    def confirm():
        picked = []
        for v_chk, disp_name, note_list, t1, t2, t3 in chk_items:
            if v_chk.get():
                picked.append({
                    "mode": "horn_melody",
                    "name": disp_name,
                    "notes": note_list,
                    "seconds": t1,
                    "ext_seconds": t2,
                    "max_seconds": t3,
                    "warn_sec": 30,
                    "warn_sound": "情報(軽め)",
                    "end_sound": "警告(重め)",
                    "visible": True,
                })
        if not picked:
            messagebox.showinfo("確認", "1つ以上チェックを入れてください", parent=dlg)
            return
        on_add_melodies(picked)
        dlg.destroy()

    tk.Button(
        bot,
        text="キャンセル",
        command=dlg.destroy,
        bg="#444",
        fg="white",
        font=FNT,
        bd=0,
        padx=8,
    ).pack(side="left")

    tk.Button(
        bot,
        text="チェックした旋律を追加",
        command=confirm,
        bg="#0277BD",
        fg="white",
        font=FNT,
        bd=0,
        padx=10,
    ).pack(side="right")

    dlg.update_idletasks()
    sw = dlg.winfo_screenwidth()
    sh = dlg.winfo_screenheight()
    ww = dlg.winfo_reqwidth()
    wh = dlg.winfo_reqheight()
    dlg.geometry(f"+{max(20, (sw - ww) // 2)}+{max(20, (sh - wh) // 2)}")


def show_settings_dialog(root, config, on_saved):
    win = tk.Toplevel(root)
    win.title(f"設定 - MultiTimer {APP_VERSION}")
    win.configure(bg="#181818")
    win.attributes("-topmost", True)
    win.grab_set()

    opt = tk.Frame(win, bg="#181818")
    opt.pack(fill="x", padx=8, pady=(4, 2))

    v_top = tk.BooleanVar(value=config.get("always_on_top", True))
    tk.Checkbutton(
        opt,
        text="最前面",
        variable=v_top,
        fg="white",
        bg="#181818",
        font=FNT,
        selectcolor="#333",
    ).pack(side="left")

    style_box = tk.Frame(opt, bg="#181818")
    style_box.pack(side="left", padx=(8, 4))
    tk.Label(
        style_box, text="譜面表示:", fg="#CCC", bg="#181818", font=FNT
    ).pack(side="left")
    cur_style = config.get("horn_display_style", "notes")
    v_style = tk.StringVar(
        value="音符♪" if cur_style == "notes" else "文字(紫→赤)"
    )
    ttk.Combobox(
        style_box,
        textvariable=v_style,
        values=["音符♪", "文字(紫→赤)"],
        width=9,
        font=FNT,
        state="readonly",
    ).pack(side="left", padx=2)

    v_alp = tk.DoubleVar(value=config.get("opacity", 0.85))
    tk.Scale(
        opt,
        from_=0.3,
        to=1.0,
        resolution=0.05,
        orient="horizontal",
        variable=v_alp,
        bg="#181818",
        fg="white",
        font=FNT,
        highlightthickness=0,
        length=80,
    ).pack(side="right")

    exe_bar = tk.Frame(win, bg="#222222", padx=6, pady=4)
    exe_bar.pack(fill="x", padx=8, pady=(0, 4))

    tk.Label(
        exe_bar,
        text="連動EXE (空欄で常時表示):",
        fg="#81D4FA",
        bg="#222222",
        font=FNT,
    ).pack(side="left")

    v_exe = tk.StringVar(value=config.get("target_exe", "client.exe"))
    tk.Entry(
        exe_bar,
        textvariable=v_exe,
        width=18,
        font=FNT,
    ).pack(side="left", padx=4)

    def pick_exe():
        fp = filedialog.askopenfilename(
            parent=win,
            title="連動する実行ファイル(.exe)を選択",
            filetypes=[("実行ファイル", "*.exe"), ("すべて", "*.*")],
        )
        if fp:
            v_exe.set(os.path.basename(fp))

    tk.Button(
        exe_bar,
        text="参照...",
        command=pick_exe,
        bg="#37474F",
        fg="white",
        font=FNT,
        bd=0,
        padx=6,
        cursor="hand2",
    ).pack(side="left", padx=2)

    tk.Button(
        exe_bar,
        text="解除",
        command=lambda: v_exe.set(""),
        bg="#424242",
        fg="white",
        font=FNT,
        bd=0,
        padx=5,
        cursor="hand2",
    ).pack(side="left", padx=2)

    lst = tk.Frame(win, bg="#181818")
    lst.pack(fill="both", padx=8)

    rows = []
    opts = list(SOUND_PRESETS.keys()) + ["WAV指定..."]

    def repack_cards():
        for r in rows:
            if not r["del"]:
                r["card"].pack_forget()
        for r in rows:
            if not r["del"]:
                r["card"].pack(fill="x", pady=2)

    def move_row(target_obj, delta):
        active = [r for r in rows if not r["del"]]
        if target_obj not in active:
            return
        idx = active.index(target_obj)
        new_idx = idx + delta
        if new_idx < 0 or new_idx >= len(active):
            return
        full_i1 = rows.index(active[idx])
        full_i2 = rows.index(active[new_idx])
        rows[full_i1], rows[full_i2] = rows[full_i2], rows[full_i1]
        repack_cards()

    def add_row(d=None, top=False):
        mv = d.get("mode", "countdown") if d else "countdown"
        if mv == "stopwatch":
            ml = "SW"
        elif mv == "zenith_sigil":
            ml = "辿異シジル"
        elif mv == "horn_melody":
            ml = "笛旋律"
        else:
            ml = "タイマー"

        v_vis = tk.BooleanVar(value=d.get("visible", True) if d else True)
        v_m = tk.StringVar(value=ml)
        nm = d["name"] if d else "新規"
        v_n = tk.StringVar(value=nm)
        saved_notes = list(d.get("notes", [])) if d else []
        ts = d.get("seconds", 180) if d else 180
        v_min = tk.StringVar(value=str(ts // 60))
        v_sec = tk.StringVar(value=str(ts % 60))

        if mv == "zenith_sigil":
            sec2 = d.get("cd_seconds", 180) if d else 180
        elif mv == "horn_melody":
            sec2 = d.get("ext_seconds", 60) if d else 60
        else:
            sec2 = d.get("warn_sec", 0) if d else 0
            if sec2 == 0 and d and "warn_min" in d:
                sec2 = d["warn_min"] * 60

        v_wm = tk.StringVar(value=str(sec2 // 60))
        v_ws = tk.StringVar(value=str(sec2 % 60))

        sec3 = d.get("max_seconds", 90) if mv == "horn_melody" else d.get("warn_sec", 30) if d else 30
        v_mm = tk.StringVar(value=str(sec3 // 60))
        v_ms = tk.StringVar(value=str(sec3 % 60))

        old_s = d.get("sound", "標準(注意)") if d else "標準(注意)"
        w_init = d.get("warn_sound", old_s) if d else old_s
        e_init = d.get("end_sound", old_s) if d else old_s

        hk = d.get("hotkey", "") if d else ""
        rk = d.get("reset_key", "") if d else ""

        card = tk.Frame(
            lst,
            bg="#262626",
            padx=6,
            pady=4,
            bd=1,
            relief="solid",
        )

        r1 = tk.Frame(card, bg="#262626")
        r1.pack(fill="x", pady=1)

        tk.Checkbutton(
            r1,
            text="表示",
            variable=v_vis,
            fg="#81D4FA",
            bg="#262626",
            font=FNT,
            selectcolor="#333",
        ).pack(side="left", padx=(0, 2))

        cb_mode = ttk.Combobox(
            r1,
            textvariable=v_m,
            values=["タイマー", "SW", "辿異シジル", "笛旋律"],
            width=8,
            font=FNT,
            state="readonly",
        )
        cb_mode.pack(side="left", padx=2)

        tk.Entry(
            r1,
            textvariable=v_n,
            width=20,
            font=FNT,
        ).pack(side="left", padx=2)

        r2 = tk.Frame(card, bg="#262626")
        r2.pack(fill="x", pady=1)

        t1_txt = "初回:" if ml == "笛旋律" else ("効果:" if ml == "辿異シジル" else "時間:")
        lbl_t1 = tk.Label(r2, text=t1_txt, fg="#AAA", bg="#262626", font=FNT)
        lbl_t1.pack(side="left")
        tk.Entry(r2, textvariable=v_min, width=2, font=FNT).pack(side="left", padx=1)
        tk.Label(r2, text="分", fg="#AAA", bg="#262626", font=FNT).pack(side="left")
        tk.Entry(r2, textvariable=v_sec, width=2, font=FNT).pack(side="left", padx=1)
        tk.Label(r2, text="秒", fg="#AAA", bg="#262626", font=FNT).pack(side="left")

        t2_txt = " 延長:" if ml == "笛旋律" else (" CT:" if ml == "辿異シジル" else " 予告:")
        lbl_t2 = tk.Label(r2, text=t2_txt, fg="#AAA", bg="#262626", font=FNT)
        lbl_t2.pack(side="left", padx=(4, 0))
        tk.Entry(r2, textvariable=v_wm, width=2, font=FNT).pack(side="left", padx=1)
        tk.Label(r2, text="分", fg="#AAA", bg="#262626", font=FNT).pack(side="left")
        tk.Entry(r2, textvariable=v_ws, width=2, font=FNT).pack(side="left", padx=1)
        tk.Label(r2, text="秒", fg="#AAA", bg="#262626", font=FNT).pack(side="left")

        sub_t3 = tk.Frame(r2, bg="#262626")
        tk.Label(sub_t3, text=" 上限:", fg="#AAA", bg="#262626", font=FNT).pack(side="left", padx=(4, 0))
        tk.Entry(sub_t3, textvariable=v_mm, width=2, font=FNT).pack(side="left", padx=1)
        tk.Label(sub_t3, text="分", fg="#AAA", bg="#262626", font=FNT).pack(side="left")
        tk.Entry(sub_t3, textvariable=v_ms, width=2, font=FNT).pack(side="left", padx=1)
        tk.Label(sub_t3, text="秒", fg="#AAA", bg="#262626", font=FNT).pack(side="left")
        if ml == "笛旋律":
            sub_t3.pack(side="left")

        r3 = tk.Frame(card, bg="#262626")
        r3.pack(fill="x", pady=1)

        lbl_s1 = tk.Label(
            r3,
            text="効果切:" if ml == "辿異シジル" else "予告音:",
            fg="#AAA",
            bg="#262626",
            font=FNT,
        )
        lbl_s1.pack(side="left")
        cb_w, b_w, st_w = make_snd_ui(r3, win, w_init, opts)
        cb_w.pack(side="left", padx=1)
        b_w.pack(side="left", padx=(0, 4))

        lbl_s2 = tk.Label(
            r3,
            text="CT完了:" if ml == "辿異シジル" else "終了音:",
            fg="#AAA",
            bg="#262626",
            font=FNT,
        )
        lbl_s2.pack(side="left")
        cb_e, b_e, st_e = make_snd_ui(r3, win, e_init, opts)
        cb_e.pack(side="left", padx=1)
        b_e.pack(side="left")

        def on_mode_change(e):
            cur = v_m.get()
            is_sg = cur == "辿異シジル"
            is_hn = cur == "笛旋律"
            lbl_t1.config(text="初回:" if is_hn else ("効果:" if is_sg else "時間:"))
            lbl_t2.config(text=" 延長:" if is_hn else (" CT:" if is_sg else " 予告:"))
            lbl_s1.config(text="効果切:" if is_sg else "予告音:")
            lbl_s2.config(text="CT完了:" if is_sg else "終了音:")
            if is_hn:
                sub_t3.pack(side="left")
            else:
                sub_t3.pack_forget()

        cb_mode.bind("<<ComboboxSelected>>", on_mode_change)

        r4 = tk.Frame(card, bg="#262626")
        r4.pack(fill="x", pady=1)

        tk.Label(r4, text="開始/吹直:", fg="#AAA", bg="#262626", font=FNT).pack(side="left")
        eh, v_h = make_key_entry(r4, hk)
        eh.pack(side="left", padx=2)

        tk.Label(r4, text="戻す:", fg="#AAA", bg="#262626", font=FNT).pack(side="left", padx=(6, 0))
        er, v_r = make_key_entry(r4, rk)
        er.pack(side="left", padx=2)

        v_list = (
            v_vis, v_m, v_n, v_min, v_sec,
            v_wm, v_ws, v_mm, v_ms,
            st_w, st_e, v_h, v_r
        )
        obj = {
            "vs": v_list,
            "notes": saved_notes,
            "card": card,
            "del": False,
        }

        def drop():
            obj["del"] = True
            card.destroy()

        tk.Button(
            r1,
            text="×",
            command=drop,
            bg="#8E2424",
            fg="white",
            font=FNT,
            bd=0,
            width=2,
            cursor="hand2",
        ).pack(side="right", padx=(2, 0))

        tk.Button(
            r1,
            text="↓",
            command=lambda: move_row(obj, 1),
            bg="#424242",
            fg="white",
            font=FNT,
            bd=0,
            width=2,
            cursor="hand2",
        ).pack(side="right", padx=1)

        tk.Button(
            r1,
            text="↑",
            command=lambda: move_row(obj, -1),
            bg="#424242",
            fg="white",
            font=FNT,
            bd=0,
            width=2,
            cursor="hand2",
        ).pack(side="right", padx=1)

        if top:
            rows.insert(0, obj)
            repack_cards()
        else:
            card.pack(fill="x", pady=2)
            rows.append(obj)

    for t in config.get("timers", []):
        add_row(t)

    ctrl = tk.Frame(win, bg="#181818")
    ctrl.pack(fill="x", padx=8, pady=6)

    sw_d = {
        "mode": "stopwatch",
        "name": "SW",
        "seconds": 0,
        "warn_sec": 0,
        "warn_sound": "情報(軽め)",
        "end_sound": "標準(注意)",
        "visible": True,
    }
    tk.Button(
        ctrl,
        text="+上にSW",
        command=lambda: add_row(sw_d, True),
        bg="#00695C",
        fg="white",
        font=FNT,
        bd=0,
        padx=5,
    ).pack(side="left", padx=2)

    sigil_d = {
        "mode": "zenith_sigil",
        "name": "辿異シジル",
        "seconds": 90,
        "cd_seconds": 180,
        "warn_sound": "情報(軽め)",
        "end_sound": "標準(注意)",
        "visible": True,
    }
    tk.Button(
        ctrl,
        text="+辿異シジル",
        command=lambda: add_row(sigil_d),
        bg="#6A1B9A",
        fg="white",
        font=FNT,
        bd=0,
        padx=5,
    ).pack(side="left", padx=2)

    def on_melodies_picked(mel_list):
        for m in mel_list:
            add_row(m)

    tk.Button(
        ctrl,
        text="+音色から笛旋律",
        command=lambda: open_horn_builder(win, on_melodies_picked),
        bg="#0277BD",
        fg="white",
        font=FNT,
        bd=0,
        padx=5,
    ).pack(side="left", padx=2)

    tk.Button(
        ctrl,
        text="+追加",
        command=lambda: add_row(),
        bg="#1565C0",
        fg="white",
        font=FNT,
        bd=0,
        padx=5,
    ).pack(side="left", padx=2)

    def save():
        res = []
        for r in rows:
            if r["del"]:
                continue
            (
                vvis, vm, vn, vmi, vse,
                vwm, vws, vmm, vms,
                stw, ste, vh, vr
            ) = r["vs"]
            m_str = vm.get()
            sw = m_str == "SW"
            sg = m_str == "辿異シジル"
            hn = m_str == "笛旋律"
            try:
                mi = int(vmi.get() or 0)
                se = int(vse.get() or 0)
                wm = int(vwm.get() or 0)
                ws = int(vws.get() or 0)
                mm = int(vmm.get() or 0)
                ms = int(vms.get() or 0)
                tot = max(1, mi * 60 + se)
                sec2 = max(0, wm * 60 + ws)
                sec3 = max(1, mm * 60 + ms)
                if sw:
                    tot = 0
                    sec2 = 0
            except ValueError:
                messagebox.showerror("エラー", "数字で入力")
                return

            if sw:
                md = "stopwatch"
            elif sg:
                md = "zenith_sigil"
            elif hn:
                md = "horn_melody"
            else:
                md = "countdown"

            nm_clean = vn.get().strip() or "T"
            notes_out = list(r["notes"])
            m = re.search(r"【([^】]*→[^】]*)】", nm_clean)
            if m:
                notes_out = [p.strip() for p in m.group(1).split("→") if p.strip()]

            item_dict = {
                "name": nm_clean,
                "notes": notes_out,
                "mode": md,
                "seconds": tot,
                "warn_sec": 30 if hn else (0 if sg else sec2),
                "cd_seconds": sec2 if sg else 0,
                "ext_seconds": sec2 if hn else 0,
                "max_seconds": sec3 if hn else 0,
                "warn_sound": stw["val"],
                "end_sound": ste["val"],
                "hotkey": vh.get().strip(),
                "reset_key": vr.get().strip(),
                "visible": vvis.get(),
            }
            res.append(item_dict)

        config["always_on_top"] = v_top.get()
        config["opacity"] = v_alp.get()
        config["target_exe"] = v_exe.get().strip()
        config["horn_display_style"] = (
            "notes" if v_style.get() == "音符♪" else "text"
        )
        config["timers"] = res
        on_saved()
        win.destroy()

    tk.Button(
        ctrl,
        text="保存",
        command=save,
        bg="#2E7D32",
        fg="white",
        font=FNT,
        bd=0,
        padx=10,
    ).pack(side="right")

    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    ww = win.winfo_reqwidth()
    wh = win.winfo_reqheight()
    px = max(20, (sw - ww) // 2)
    py = max(20, (sh - wh) // 2)
    win.geometry(f"+{px}+{py}")
