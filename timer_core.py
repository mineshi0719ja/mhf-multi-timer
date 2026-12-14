import ctypes
import ctypes.wintypes
import json
import os
import time
import winsound

try:
    s = ctypes.windll.shcore
    s.SetProcessDpiAwareness(1)
except Exception:
    try:
        u = ctypes.windll.user32
        u.SetProcessDPIAware()
    except Exception:
        pass

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
psapi = ctypes.windll.psapi

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
LWA_COLORKEY = 0x00000001
LWA_ALPHA = 0x00000002
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

VK_SHIFT = 0x10
VK_CONTROL = 0x11
VK_MENU = 0x12
VK_LWIN = 0x5B

VK_MAP = {
    "F1": 0x70, "F2": 0x71,
    "F3": 0x72, "F4": 0x73,
    "F5": 0x74, "F6": 0x75,
    "F7": 0x76, "F8": 0x77,
    "F9": 0x78, "F10": 0x79,
    "F11": 0x7A, "F12": 0x7B,
    "0": 0x30, "1": 0x31,
    "2": 0x32, "3": 0x33,
    "4": 0x34, "5": 0x35,
    "6": 0x36, "7": 0x37,
    "8": 0x38, "9": 0x39,
    "NUM0": 0x60, "NUM1": 0x61,
    "NUM2": 0x62, "NUM3": 0x63,
    "NUM4": 0x64, "NUM5": 0x65,
    "NUM6": 0x66, "NUM7": 0x67,
    "NUM8": 0x68, "NUM9": 0x69,
    "INSERT": 0x2D,
    "DELETE": 0x2E,
    "HOME": 0x24,
    "END": 0x23,
    "PAGEUP": 0x21,
    "PAGEDOWN": 0x22,
}

SOUND_PRESETS = {
    "標準(注意)": 0x30,
    "情報(軽め)": 0x40,
    "警告(重め)": 0x10,
    "ビープ": 0x00,
}

# MHF-Z 狩猟笛 全持続旋律マスター（笛タイマー / 小部屋準拠）
# (旋律名, 譜面, 必要音色セット, 初回秒, 延長秒, 上限秒)
# ※「桃」は極ノ型・嵐ノ型の音色変換（桜音符）を指す
HORN_MELODIES = [
    # --- 自分強化 ---
    ("自分強化", "白→白", {"白"}, 180, 90, 180),
    ("自分強化", "紫→紫", {"紫"}, 180, 90, 180),
    ("自分強化", "桃→桃", {"桃"}, 180, 90, 180),
    # --- 攻撃力強化 ---
    ("攻撃力強化【小】", "白→赤→赤", {"白", "赤"}, 120, 90, 120),
    ("攻撃力強化【小】", "白→水→水", {"白", "水"}, 120, 90, 120),
    ("攻撃力強化【小】", "白→赤→桃", {"白", "赤", "桃"}, 120, 90, 120),
    ("攻撃力強化【大】", "紫→赤→赤", {"紫", "赤"}, 90, 60, 90),
    ("攻撃力強化【大】", "紫→水→水", {"紫", "水"}, 90, 60, 90),
    ("攻撃力強化【大】", "紫→赤→桃", {"紫", "赤", "桃"}, 90, 60, 90),
    ("攻撃力強化【大】", "桃→赤→桃", {"桃", "赤"}, 90, 60, 90),
    ("攻撃力強化【大】", "紫→水→桃", {"紫", "水", "桃"}, 90, 60, 90),
    # --- 防御力強化 ---
    ("防御力強化【小】", "白→青→青", {"白", "青"}, 120, 90, 120),
    ("防御力強化【小】", "白→赤→青", {"白", "赤", "青"}, 120, 90, 120),
    ("防御力強化【小】", "白→青→桃", {"白", "青", "桃"}, 120, 90, 120),
    ("防御力強化【大】", "紫→青→青", {"紫", "青"}, 90, 60, 90),
    ("防御力強化【大】", "紫→赤→青", {"紫", "赤", "青"}, 90, 60, 90),
    ("防御力強化【大】", "水→水→青", {"水", "青"}, 90, 60, 90),
    ("防御力強化【大】", "紫→青→桃", {"紫", "青", "桃"}, 90, 60, 90),
    ("防御力強化【大】", "桃→青→桃", {"桃", "青"}, 90, 60, 90),
    # --- スタミナ減少無効 ---
    ("スタミナ減少無効【小】", "白→青→白", {"白", "青"}, 90, 60, 90),
    ("スタミナ減少無効【小】", "白→黄→白", {"白", "黄"}, 90, 60, 90),
    ("スタミナ減少無効【大】", "紫→青→青", {"紫", "青"}, 150, 60, 150),
    ("スタミナ減少無効【大】", "水→青→青", {"水", "青"}, 150, 60, 150),
    ("スタミナ減少無効【大】", "紫→青→桃", {"紫", "青", "桃"}, 150, 60, 150),
    ("スタミナ減少無効【大】", "水→青→桃", {"水", "青", "桃"}, 150, 60, 150),
    # --- 風圧無効 ---
    ("風圧無効", "白→青→緑", {"白", "青", "緑"}, 180, 120, 180),
    ("風圧無効", "紫→青→緑", {"紫", "青", "緑"}, 180, 120, 180),
    ("風圧無効", "青→青→黄", {"青", "黄"}, 180, 120, 180),
    ("風圧無効", "白→青→桃", {"白", "青", "桃"}, 180, 120, 180),
    ("風圧完全無効", "紫→青→緑→紫", {"紫", "青", "緑"}, 180, 120, 180),
    ("風圧完全無効", "青→青→黄→紫", {"青", "黄", "紫"}, 180, 120, 180),
    ("風圧完全無効", "紫→青→緑→桃", {"紫", "青", "緑", "桃"}, 180, 120, 180),
    ("風圧完全無効", "青→黄→桃", {"青", "黄", "桃"}, 180, 120, 180),
    # --- 聴覚保護 ---
    ("聴覚保護【小】", "白→緑→白", {"白", "緑"}, 180, 120, 180),
    ("聴覚保護【小】", "紫→緑→紫", {"紫", "緑"}, 180, 120, 180),
    ("聴覚保護【小】", "水→水→赤", {"水", "赤"}, 180, 120, 180),
    ("聴覚保護【小】", "白→緑→桃", {"白", "緑", "桃"}, 180, 120, 180),
    ("聴覚保護【大】", "紫→緑→青→緑", {"紫", "緑", "青"}, 180, 120, 180),
    ("聴覚保護【大】", "水→水→緑→紫", {"水", "緑", "紫"}, 180, 120, 180),
    ("聴覚保護【大】", "紫→緑→桃", {"紫", "緑", "桃"}, 180, 120, 180),
    ("聴覚保護【大】", "水→緑→桃", {"水", "緑", "桃"}, 180, 120, 180),
    # --- 体力増加・回復速度 ---
    ("体力増加【小】", "赤→青→白", {"赤", "青", "白"}, 180, 120, 180),
    ("体力増加【中】", "赤→赤→水", {"赤", "水"}, 180, 120, 180),
    ("体力増加【中】", "赤→青→紫", {"赤", "青", "紫"}, 180, 120, 180),
    ("体力増加【大】", "赤→青→赤→紫", {"赤", "青", "紫"}, 180, 120, 180),
    ("体力増加【大】", "赤→青→桃", {"赤", "青", "桃"}, 180, 120, 180),
    ("回復速度【小】", "緑→緑→黄", {"緑", "黄"}, 120, 60, 180),
    ("回復速度【小】", "緑→緑→赤→白", {"緑", "赤", "白"}, 120, 60, 180),
    ("回復速度【大】", "緑→赤→緑→紫", {"緑", "赤", "紫"}, 180, 120, 180),
    ("回復速度【大】", "緑→黄→緑→紫", {"緑", "黄", "紫"}, 180, 120, 180),
    ("回復速度【大】", "緑→赤→桃", {"緑", "赤", "桃"}, 180, 120, 180),
    # --- 特殊・G級・極ノ型旋律 ---
    ("切れ味消費軽減", "紫→黄→紫", {"紫", "黄"}, 60, 90, 90),
    ("切れ味消費軽減", "紫→黄→桃", {"紫", "黄", "桃"}, 60, 90, 90),
    ("スタン強化", "紫→緑→紫", {"紫", "緑"}, 90, 90, 135),
    ("スタン強化", "紫→緑→桃", {"紫", "緑", "桃"}, 90, 90, 135),
    ("状態異常攻撃強化", "紫→青→紫", {"紫", "青"}, 90, 90, 135),
    ("状態異常攻撃強化", "紫→青→桃", {"紫", "青", "桃"}, 90, 90, 135),
    ("属性攻撃強化", "紫→黄→赤→黄", {"紫", "黄", "赤"}, 90, 60, 90),
    ("属性攻撃強化", "水→黄→赤→黄", {"水", "黄", "赤"}, 90, 60, 90),
    ("属性攻撃強化", "紫→赤→桃", {"紫", "赤", "桃"}, 90, 60, 90),
    ("属性攻撃強化", "黄→赤→桃", {"黄", "赤", "桃"}, 90, 60, 90),
    ("全状態異常無効", "紫→水→赤→水", {"紫", "水", "赤"}, 90, 60, 90),
    ("全状態異常無効", "紫→水→桃", {"紫", "水", "桃"}, 90, 60, 90),
    ("全状態異常無効", "水→赤→桃", {"水", "赤", "桃"}, 90, 60, 90),
    ("女神の抱擁", "紫→水→紫→水", {"紫", "水"}, 120, 60, 120),
    ("女神の抱擁", "紫→水→桃", {"紫", "水", "桃"}, 120, 60, 120),
    ("精霊王の加護", "紫→緑→黄→緑", {"紫", "緑", "黄"}, 120, 60, 120),
    ("精霊王の加護", "緑→黄→桃", {"緑", "黄", "桃"}, 120, 60, 120),
    ("耐震", "水→黄→水", {"水", "黄"}, 180, 120, 300),
    ("耐震", "紫→黄→緑→紫", {"紫", "黄", "緑"}, 180, 120, 300),
    ("耐震", "水→黄→桃", {"水", "黄", "桃"}, 180, 120, 300),
    ("耐震", "黄→緑→桃", {"黄", "緑", "桃"}, 180, 120, 300),
    ("麻痺無効", "紫→黄→紫", {"紫", "黄"}, 180, 120, 180),
    ("麻痺無効", "紫→黄→桃", {"紫", "黄", "桃"}, 180, 120, 180),
    ("気絶無効", "紫→黄→赤", {"紫", "黄", "赤"}, 180, 120, 180),
    ("気絶無効", "紫→青→桃", {"紫", "青", "桃"}, 180, 120, 180),
    ("気絶無効", "黄→赤→桃", {"黄", "赤", "桃"}, 180, 120, 180),
    ("睡眠無効", "水→青→黄", {"水", "青", "黄"}, 180, 120, 180),
    ("睡眠無効", "水→黄→桃", {"水", "黄", "桃"}, 180, 120, 180),
    ("毒無効", "水→緑→黄", {"水", "緑", "黄"}, 180, 120, 180),
    ("毒無効", "緑→黄→桃", {"緑", "黄", "桃"}, 180, 120, 180),
    ("千里眼", "青→青→水", {"青", "水"}, 30, 30, 60),
    ("千里眼", "青→水→桃", {"青", "水", "桃"}, 30, 30, 60),
    # --- 環境・各属性耐性 ---
    ("寒さ無効", "白→緑→白", {"白", "緑"}, 180, 120, 180),
    ("寒さ無効", "緑→緑→黄", {"緑", "黄"}, 180, 120, 180),
    ("暑さ無効", "白→赤→白", {"白", "赤"}, 180, 120, 180),
    ("暑さ無効", "赤→赤→黄", {"赤", "黄"}, 180, 120, 180),
    ("耐雪＆耐泥", "白→青→白", {"白", "青"}, 180, 120, 180),
    ("耐雪＆耐泥", "青→青→黄", {"青", "黄"}, 180, 120, 180),
    ("火耐性強化【小】", "黄→赤", {"黄", "赤"}, 60, 60, 60),
    ("火耐性強化【大】", "緑→赤→緑", {"緑", "赤"}, 120, 90, 120),
    ("水耐性強化【小】", "黄→青", {"黄", "青"}, 60, 60, 60),
    ("水耐性強化【大】", "緑→青→緑", {"緑", "青"}, 120, 90, 120),
    ("雷耐性強化【小】", "黄→緑", {"黄", "緑"}, 60, 60, 60),
    ("雷耐性強化【大】", "緑→黄→緑", {"緑", "黄"}, 120, 90, 120),
    ("氷耐性強化【小】", "黄→水", {"黄", "水"}, 60, 60, 60),
    ("氷耐性強化【大】", "緑→水→緑", {"緑", "水"}, 120, 90, 120),
    ("龍耐性強化【小】", "紫→黄→青", {"紫", "黄", "青"}, 60, 60, 60),
    ("龍耐性強化【大】", "紫→黄→青→紫", {"紫", "黄", "青"}, 120, 90, 120),
    ("龍耐性強化【大】", "黄→青→桃", {"黄", "青", "桃"}, 120, 90, 120),
]

HORN_NOTE_COLORS = {
    "白": "#F5F5F5",
    "紫": "#CE93D8",
    "桃": "#F48FB1",
    "赤": "#EF5350",
    "青": "#42A5F5",
    "緑": "#66BB6A",
    "黄": "#FFEE58",
    "水": "#4DD0E1",
}


def get_available_melodies(notes, goku_style=True):
    base_set = {n for n in notes if n and n != "-"}
    if not base_set:
        return []
    full_set = set(base_set)
    if goku_style:
        full_set.add("桃")

    best_by_name = {}
    order = []
    for name, seq, req, t1, t2, t3 in HORN_MELODIES:
        if not req.issubset(full_set):
            continue
        is_goku_only = not req.issubset(base_set)
        if name not in best_by_name:
            best_by_name[name] = (name, seq, t1, t2, t3, is_goku_only)
            order.append(name)
        else:
            prev = best_by_name[name]
            if prev[5] and not is_goku_only:
                best_by_name[name] = (name, seq, t1, t2, t3, is_goku_only)
    return [best_by_name[k] for k in order]


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "timer_config.json")

DEFAULT_CONFIG = {
    "always_on_top": True,
    "opacity": 0.85,
    "geometry": "+50+50",
    "timers": [
        {
            "name": "ストップウォッチ",
            "mode": "stopwatch",
            "seconds": 0,
            "warn_sec": 0,
            "warn_sound": "情報(軽め)",
            "end_sound": "標準(注意)",
            "hotkey": "Ctrl+1",
            "reset_key": "Shift+1",
            "visible": True,
        },
        {
            "name": "歌姫",
            "mode": "countdown",
            "seconds": 5400,
            "warn_sec": 600,
            "warn_sound": "情報(軽め)",
            "end_sound": "標準(注意)",
            "hotkey": "Ctrl+2",
            "reset_key": "Shift+2",
            "visible": True,
        },
        {
            "name": "団飯",
            "mode": "countdown",
            "seconds": 5400,
            "warn_sec": 600,
            "warn_sound": "情報(軽め)",
            "end_sound": "警告(重め)",
            "hotkey": "Ctrl+3",
            "reset_key": "Shift+3",
            "visible": True,
        },
    ],
}


def set_click_through(hwnd, enable, alpha=0.85):
    parent = user32.GetParent(hwnd)
    target = parent if parent else hwnd
    style = user32.GetWindowLongW(target, GWL_EXSTYLE)
    if enable:
        style |= WS_EX_LAYERED | WS_EX_TRANSPARENT
    else:
        style |= WS_EX_LAYERED
        style &= ~WS_EX_TRANSPARENT
    user32.SetWindowLongW(target, GWL_EXSTYLE, style)
    a_val = int(max(0.1, min(1.0, alpha)) * 255)
    user32.SetLayeredWindowAttributes(
        target, 0x00010101, a_val, LWA_COLORKEY | LWA_ALPHA
    )


def _get_exe_name_by_pid(pid_val):
    if not pid_val:
        return ""
    h_proc = kernel32.OpenProcess(
        PROCESS_QUERY_LIMITED_INFORMATION, False, pid_val
    )
    if not h_proc:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(260)
        size = ctypes.wintypes.DWORD(260)
        if kernel32.QueryFullProcessImageNameW(
            h_proc, 0, buf, ctypes.byref(size)
        ):
            return os.path.basename(buf.value).lower()
    finally:
        kernel32.CloseHandle(h_proc)
    return ""


def is_target_game_active(target_exe="client.exe"):
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return False
    pid = ctypes.wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return _get_exe_name_by_pid(pid.value) == target_exe.lower()


def is_target_game_running(target_exe="client.exe"):
    target_lower = target_exe.lower()
    arr_size = 2048
    pids = (ctypes.wintypes.DWORD * arr_size)()
    bytes_returned = ctypes.wintypes.DWORD()
    if not psapi.EnumProcesses(
        ctypes.byref(pids), ctypes.sizeof(pids), ctypes.byref(bytes_returned)
    ):
        return True
    count = bytes_returned.value // ctypes.sizeof(ctypes.wintypes.DWORD)
    for i in range(count):
        if _get_exe_name_by_pid(pids[i]) == target_lower:
            return True
    return False


def play_sound_spec(spec, repeat=1):
    if not spec:
        spec = "標準(注意)"
    try:
        if os.path.isfile(spec):
            flags = winsound.SND_FILENAME | winsound.SND_NODEFAULT
            winsound.PlaySound(spec, flags)
            return
        code = SOUND_PRESETS.get(spec, 0x30)
        for i in range(repeat):
            if i > 0:
                time.sleep(0.3)
            winsound.MessageBeep(code)
    except Exception:
        pass


def parse_hotkey(hotkey_str):
    if not hotkey_str:
        return None
    raw = hotkey_str.split("+")
    parts = [p.strip().upper() for p in raw if p.strip()]
    vks = []
    main_vk = None
    for p in parts:
        if p in ("CTRL", "CONTROL"):
            vks.append(VK_CONTROL)
        elif p == "SHIFT":
            vks.append(VK_SHIFT)
        elif p == "ALT":
            vks.append(VK_MENU)
        elif p == "WIN":
            vks.append(VK_LWIN)
        elif p in VK_MAP:
            main_vk = VK_MAP[p]
        elif len(p) == 1 and "A" <= p <= "Z":
            main_vk = ord(p)
        else:
            return None
    if main_vk is not None:
        vks.append(main_vk)
        return vks
    return None


def is_hotkey_pressed(vks):
    if not vks:
        return False
    for vk in vks:
        if not (user32.GetAsyncKeyState(vk) & 0x8000):
            return False

    ctrl_req = VK_CONTROL in vks
    shift_req = VK_SHIFT in vks
    alt_req = VK_MENU in vks

    ctrl_now = bool(user32.GetAsyncKeyState(VK_CONTROL) & 0x8000)
    shift_now = bool(user32.GetAsyncKeyState(VK_SHIFT) & 0x8000)
    alt_now = bool(user32.GetAsyncKeyState(VK_MENU) & 0x8000)

    return (
        (ctrl_req == ctrl_now)
        and (shift_req == shift_now)
        and (alt_req == alt_now)
    )


def format_time(sec, show_ms=False):
    sec = max(0.0, float(sec))
    total = int(sec)
    ms = int((sec - total) * 100)
    h = total // 3600
    m = (total % 3600) // 60
    s = total % 60
    if show_ms:
        return f"{h:02d}:{m:02d}:{s:02d}.{ms:02d}"
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def format_warn_label(ws):
    if ws <= 0:
        return ""
    m = ws // 60
    s = ws % 60
    if m > 0 and s > 0:
        return f"({m}分{s}秒前) "
    if m > 0:
        return f"({m}分前) "
    return f"({s}秒前) "


def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config_file(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
