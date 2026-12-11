import ctypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import sys
import threading
import webview


def get_app_data_dir():
    """Return a persistent per-user data directory in %APPDATA% (or ~/.lumina_study)."""
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    data_dir = os.path.join(base, "LuminaStudy")
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


DATA_FILE_PATH = os.path.join(get_app_data_dir(), "lumina_data.json")
_DATA_LOCK = threading.Lock()


def load_persisted_data():
    """Load saved Lumina key-value store from disk."""
    with _DATA_LOCK:
        if not os.path.exists(DATA_FILE_PATH):
            return {}
        try:
            with open(DATA_FILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}


def save_persisted_data(updates):
    """Merge updates into lumina_data.json atomically."""
    if not isinstance(updates, dict):
        return
    with _DATA_LOCK:
        current = {}
        if os.path.exists(DATA_FILE_PATH):
            try:
                with open(DATA_FILE_PATH, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        current = loaded
            except Exception:
                current = {}
        for k, v in updates.items():
            if v is None:
                current.pop(k, None)
            else:
                current[str(k)] = str(v)
        tmp_path = DATA_FILE_PATH + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(current, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, DATA_FILE_PATH)


def configure_windows_app_id():
    """Give the process a dedicated Windows AppUserModelID so the taskbar doesn't group it under Python."""
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Lumina.Desktop")
        except Exception:
            pass


def resource_path(relative_name):
    """Resolve asset paths for both normal Python execution and PyInstaller .exe builds."""
    candidates = []
    if getattr(sys, "_MEIPASS", None):
        candidates.append(os.path.join(sys._MEIPASS, relative_name))
    candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), relative_name))
    candidates.append(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), relative_name))
    candidates.append(os.path.abspath(relative_name))
    for path in candidates:
        if os.path.exists(path):
            return path
    return candidates[0]


def apply_windows_window_icon(window, icon_path):
    """Force-apply lumina.ico to the native Windows titlebar and taskbar icon."""
    if os.name != "nt" or not icon_path or not os.path.exists(icon_path):
        return
    try:
        user32 = ctypes.windll.user32
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x00000010
        LR_DEFAULTSIZE = 0x00000040

        hicon_small = user32.LoadImageW(None, icon_path, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        hicon_big = user32.LoadImageW(None, icon_path, IMAGE_ICON, 32, 32, LR_LOADFROMFILE | LR_DEFAULTSIZE)

        hwnd = None
        if getattr(window, "native", None) is not None and hasattr(window.native, "Handle"):
            hwnd = int(window.native.Handle.ToInt64())
        if not hwnd:
            hwnd = user32.FindWindowW(None, window.title)

        if hwnd:
            if hicon_small:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
            if hicon_big:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big)
    except Exception:
        pass


# Lumina Study Sanctuary single-file HTML interface
html_content = r"""
<!DOCTYPE html>
<html lang="en"><head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Lumina — Study &amp; Revision Sanctuary</title>
    <link rel="icon" href="/favicon.ico" type="image/x-icon">
    <style>
        :root {
            --bg-app: #0d1310;
            --bg-panel: rgba(20, 29, 25, 0.86);
            --bg-elevated: rgba(29, 41, 35, 0.92);
            --bg-input: rgba(12, 18, 15, 0.85);
            --border-subtle: rgba(167, 243, 208, 0.12);
            --border-strong: rgba(167, 243, 208, 0.25);
            --text-primary: #ecfdf5;
            --text-secondary: #a7c4b5;
            --text-muted: #6b8a7a;
            --accent: #34d399;
            --accent-hover: #10b981;
            --accent-soft: rgba(52, 211, 153, 0.15);
            --accent-glow: rgba(52, 211, 153, 0.22);
            --warm-gold: #fbbf24;
            --danger: #fb7185;
            --radius-lg: 18px;
            --radius-md: 12px;
            --radius-sm: 8px;
            --font-sans: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            --font-serif: Georgia, Cambria, "Times New Roman", Times, serif;
            --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
        }

        body.theme-espresso {
            --bg-app: #14100d;
            --bg-panel: rgba(30, 23, 19, 0.88);
            --bg-elevated: rgba(44, 34, 28, 0.94);
            --bg-input: rgba(18, 14, 11, 0.88);
            --border-subtle: rgba(253, 230, 138, 0.12);
            --border-strong: rgba(253, 230, 138, 0.26);
            --text-primary: #fef3c7;
            --text-secondary: #d6bfa9;
            --text-muted: #8c7563;
            --accent: #f59e0b;
            --accent-hover: #d97706;
            --accent-soft: rgba(245, 158, 11, 0.16);
            --accent-glow: rgba(245, 158, 11, 0.24);
            --warm-gold: #fcd34d;
        }

        body.theme-lavender {
            --bg-app: #110f1a;
            --bg-panel: rgba(26, 22, 41, 0.88);
            --bg-elevated: rgba(38, 32, 59, 0.94);
            --bg-input: rgba(15, 13, 24, 0.88);
            --border-subtle: rgba(216, 180, 254, 0.13);
            --border-strong: rgba(216, 180, 254, 0.28);
            --text-primary: #f5f3ff;
            --text-secondary: #c4b5fd;
            --text-muted: #7c6f9c;
            --accent: #a78bfa;
            --accent-hover: #8b5cf6;
            --accent-soft: rgba(167, 139, 250, 0.16);
            --accent-glow: rgba(167, 139, 250, 0.24);
            --warm-gold: #f472b6;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        html, body {
            height: 100%;
            background-color: var(--bg-app);
            color: var(--text-primary);
            font-family: var(--font-sans);
            overflow-x: hidden;
            transition: background-color 0.35s ease, color 0.35s ease;
        }

        body::before {
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            background:
                radial-gradient(circle at 12% 18%, var(--accent-glow), transparent 42%),
                radial-gradient(circle at 88% 82%, rgba(251, 191, 36, 0.08), transparent 45%);
            z-index: 0;
        }

        ::-webkit-scrollbar {
            width: 6px;
            height: 6px;
        }
        ::-webkit-scrollbar-track {
            background: transparent;
        }
        ::-webkit-scrollbar-thumb {
            background: var(--border-strong);
            border-radius: 999px;
        }

        .app-shell {
            position: relative;
            z-index: 1;
            display: flex;
            flex-direction: column;
            min-height: 100vh;
            max-width: 1580px;
            margin: 0 auto;
            padding: 14px;
            gap: 14px;
        }

        .glass {
            background: var(--bg-panel);
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-lg);
            box-shadow: 0 12px 32px rgba(0, 0, 0, 0.28);
        }

        /* Top Bar */
        .topbar {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            padding: 12px 18px;
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .brand-orb {
            width: 38px;
            height: 38px;
            border-radius: 12px;
            background: linear-gradient(135deg, var(--accent), var(--warm-gold));
            display: flex;
            align-items: center;
            justify-content: center;
            color: #0b110e;
            font-weight: 800;
            font-size: 18px;
            box-shadow: 0 6px 18px var(--accent-glow);
        }

        .brand-title {
            font-size: 17px;
            font-weight: 700;
            letter-spacing: -0.02em;
        }

        .brand-sub {
            font-size: 12px;
            color: var(--text-muted);
        }

        .mode-tabs {
            display: flex;
            background: var(--bg-input);
            padding: 4px;
            border-radius: 13px;
            border: 1px solid var(--border-subtle);
            gap: 4px;
        }

        .tab-btn {
            border: none;
            background: transparent;
            color: var(--text-secondary);
            padding: 8px 16px;
            border-radius: 10px;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
            display: flex;
            align-items: center;
            gap: 7px;
        }

        .tab-btn:hover {
            color: var(--text-primary);
        }

        .tab-btn.active {
            background: var(--accent);
            color: #09110d;
            box-shadow: 0 4px 12px var(--accent-glow);
        }

        .theme-switcher {
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .theme-pill {
            border: 1px solid var(--border-subtle);
            background: var(--bg-input);
            color: var(--text-secondary);
            padding: 6px 11px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 6px;
            transition: all 0.2s ease;
        }

        .theme-pill:hover, .theme-pill.active {
            border-color: var(--accent);
            color: var(--text-primary);
            background: var(--accent-soft);
        }

        .swatch {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            display: inline-block;
        }

        /* Main 3-Column Sanctuary Layout */
        .workspace-grid {
            display: grid;
            grid-template-columns: 270px 1fr 310px;
            gap: 14px;
            flex: 1;
            min-height: 0;
        }

        @media (max-width: 1120px) {
            .workspace-grid {
                grid-template-columns: 240px 1fr;
            }
            .desk-sidebar {
                grid-column: 1 / -1;
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            }
        }

        @media (max-width: 760px) {
            .workspace-grid {
                grid-template-columns: 1fr;
            }
        }

        .panel-col {
            display: flex;
            flex-direction: column;
            gap: 12px;
            padding: 16px;
        }

        .section-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
        }

        .section-label {
            font-size: 11px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--text-muted);
        }

        .btn-primary {
            border: none;
            background: var(--accent);
            color: #08110c;
            font-weight: 700;
            font-size: 12px;
            padding: 7px 13px;
            border-radius: var(--radius-sm);
            cursor: pointer;
            transition: transform 0.15s ease, background 0.2s ease;
        }

        .btn-primary:hover {
            background: var(--accent-hover);
        }

        .btn-primary:active {
            transform: scale(0.97);
        }

        .btn-ghost {
            border: 1px solid var(--border-subtle);
            background: var(--bg-input);
            color: var(--text-secondary);
            font-weight: 600;
            font-size: 12px;
            padding: 6px 11px;
            border-radius: var(--radius-sm);
            cursor: pointer;
            transition: all 0.18s ease;
        }

        .btn-ghost:hover {
            border-color: var(--border-strong);
            color: var(--text-primary);
            background: var(--bg-elevated);
        }

        .search-input, .text-input, .select-input {
            width: 100%;
            background: var(--bg-input);
            border: 1px solid var(--border-subtle);
            color: var(--text-primary);
            padding: 9px 12px;
            border-radius: var(--radius-md);
            font-size: 13px;
            outline: none;
            transition: border-color 0.2s ease;
        }

        .search-input:focus, .text-input:focus, .select-input:focus {
            border-color: var(--accent);
        }

        /* Sidebar Lists */
        .nav-list {
            display: flex;
            flex-direction: column;
            gap: 5px;
        }

        .nav-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 8px 11px;
            border-radius: var(--radius-md);
            border: 1px solid transparent;
            background: transparent;
            color: var(--text-secondary);
            font-size: 13px;
            font-weight: 500;
            cursor: pointer;
            text-align: left;
            transition: all 0.18s ease;
        }

        .nav-item:hover {
            background: var(--bg-elevated);
            color: var(--text-primary);
        }

        .nav-item.active {
            background: var(--accent-soft);
            border-color: var(--border-strong);
            color: var(--text-primary);
            font-weight: 600;
        }

        .badge-count {
            font-family: var(--font-mono);
            font-size: 11px;
            padding: 2px 7px;
            border-radius: 999px;
            background: var(--bg-input);
            color: var(--text-muted);
        }

        .notes-scroll {
            display: flex;
            flex-direction: column;
            gap: 8px;
            overflow-y: auto;
            max-height: 360px;
            padding-right: 2px;
        }

        .note-card {
            padding: 11px 12px;
            border-radius: var(--radius-md);
            background: var(--bg-input);
            border: 1px solid var(--border-subtle);
            cursor: pointer;
            transition: all 0.18s ease;
        }

        .note-card:hover {
            border-color: var(--border-strong);
            transform: translateY(-1px);
        }

        .note-card.active {
            border-color: var(--accent);
            background: var(--accent-soft);
        }

        .note-card-title {
            font-size: 13px;
            font-weight: 600;
            color: var(--text-primary);
            margin-bottom: 4px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .note-card-meta {
            display: flex;
            align-items: center;
            justify-content: space-between;
            font-size: 11px;
            color: var(--text-muted);
        }

        /* Center Editor Studio */
        .center-stage {
            display: flex;
            flex-direction: column;
            min-height: 560px;
        }

        .editor-toolbar {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            padding: 12px 16px;
            border-bottom: 1px solid var(--border-subtle);
        }

        .format-group {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 6px;
        }

        .tool-btn {
            border: 1px solid var(--border-subtle);
            background: var(--bg-input);
            color: var(--text-secondary);
            padding: 5px 10px;
            border-radius: 7px;
            font-size: 12px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.15s ease;
        }

        .tool-btn:hover {
            border-color: var(--accent);
            color: var(--text-primary);
        }

        .tool-btn.highlight-card-btn {
            background: var(--accent-soft);
            border-color: var(--border-strong);
            color: var(--accent);
        }

        .editor-body {
            flex: 1;
            display: flex;
            flex-direction: column;
            padding: 20px 24px;
            gap: 14px;
            overflow-y: auto;
        }

        .note-title-input {
            width: 100%;
            background: transparent;
            border: none;
            color: var(--text-primary);
            font-family: var(--font-serif);
            font-size: 26px;
            font-weight: 700;
            outline: none;
        }

        .note-title-input::placeholder {
            color: var(--text-muted);
        }

        .note-meta-bar {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 10px;
            padding-bottom: 12px;
            border-bottom: 1px solid var(--border-subtle);
        }

        .rich-editor {
            flex: 1;
            min-height: 320px;
            outline: none;
            font-size: 15px;
            line-height: 1.75;
            color: var(--text-primary);
        }

        .rich-editor:empty::before {
            content: attr(data-placeholder);
            color: var(--text-muted);
            pointer-events: none;
        }

        .rich-editor h2 {
            font-family: var(--font-serif);
            font-size: 20px;
            margin: 14px 0 6px;
            color: var(--accent);
        }

        .rich-editor ul {
            padding-left: 22px;
            margin: 8px 0;
        }

        .rich-editor li {
            margin-bottom: 4px;
        }

        .key-term {
            background: var(--accent-soft);
            color: var(--accent);
            padding: 1px 6px;
            border-radius: 5px;
            font-weight: 600;
            border-bottom: 1px solid var(--accent);
        }

        .callout-box {
            margin: 12px 0;
            padding: 12px 15px;
            border-left: 3px solid var(--warm-gold);
            background: rgba(251, 191, 36, 0.08);
            border-radius: 0 10px 10px 0;
            font-size: 14px;
        }

        .editor-footer {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 10px 18px;
            border-top: 1px solid var(--border-subtle);
            font-size: 12px;
            color: var(--text-muted);
        }

        /* Empty State */
        .empty-state {
            flex: 1;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 36px 24px;
            gap: 12px;
        }

        .empty-icon {
            width: 56px;
            height: 56px;
            border-radius: 16px;
            background: var(--accent-soft);
            border: 1px solid var(--border-strong);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 24px;
            color: var(--accent);
        }

        .empty-title {
            font-family: var(--font-serif);
            font-size: 21px;
            font-weight: 700;
            color: var(--text-primary);
        }

        .empty-desc {
            max-width: 380px;
            font-size: 13px;
            line-height: 1.6;
            color: var(--text-secondary);
        }

        /* Flashcards & Revision View */
        .revision-stage {
            flex: 1;
            display: flex;
            flex-direction: column;
            padding: 20px;
            gap: 18px;
        }

        .revision-header {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
        }

        .mastery-bar-wrap {
            background: var(--bg-input);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-md);
            padding: 12px 15px;
        }

        .mastery-track {
            height: 8px;
            background: rgba(255, 255, 255, 0.06);
            border-radius: 999px;
            overflow: hidden;
            margin-top: 8px;
        }

        .mastery-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--accent), var(--warm-gold));
            border-radius: 999px;
            transition: width 0.35s ease;
        }

        /* 3D Flip Card */
        .flashcard-arena {
            perspective: 1200px;
            flex: 1;
            min-height: 270px;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .flashcard-3d {
            width: 100%;
            max-width: 560px;
            height: 280px;
            position: relative;
            transform-style: preserve-3d;
            transition: transform 0.55s cubic-bezier(0.22, 1, 0.36, 1);
            cursor: pointer;
        }

        .flashcard-3d.flipped {
            transform: rotateY(180deg);
        }

        .card-face {
            position: absolute;
            inset: 0;
            backface-visibility: hidden;
            -webkit-backface-visibility: hidden;
            background: var(--bg-elevated);
            border: 1px solid var(--border-strong);
            border-radius: 22px;
            padding: 28px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            box-shadow: 0 18px 40px rgba(0, 0, 0, 0.32);
        }

        .card-face.back {
            transform: rotateY(180deg);
            background: linear-gradient(145deg, var(--bg-elevated), var(--accent-soft));
        }

        .card-tag {
            position: absolute;
            top: 16px;
            left: 20px;
            font-size: 11px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: var(--accent);
        }

        .card-text {
            font-family: var(--font-serif);
            font-size: 21px;
            line-height: 1.5;
            color: var(--text-primary);
        }

        .card-hint {
            position: absolute;
            bottom: 14px;
            font-size: 11px;
            color: var(--text-muted);
        }

        .card-controls {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: center;
            gap: 10px;
        }

        /* Cozy Study Desk Right Column */
        .desk-card {
            background: var(--bg-input);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-md);
            padding: 14px;
            display: flex;
            flex-direction: column;
            gap: 10px;
        }

        .pomo-clock {
            font-family: var(--font-mono);
            font-size: 34px;
            font-weight: 700;
            text-align: center;
            letter-spacing: -0.02em;
            padding: 8px 0;
            color: var(--text-primary);
        }

        .goal-badge {
            font-size: 11px;
            font-weight: 700;
            color: var(--accent);
            background: var(--accent-soft);
            border: 1px solid var(--border-strong);
            border-radius: 999px;
            padding: 2px 8px;
        }

        .lofi-station-row {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
        }

        .lofi-pill {
            border: 1px solid var(--border-subtle);
            background: var(--bg-panel);
            color: var(--text-secondary);
            padding: 4px 9px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.18s ease;
        }

        .lofi-pill:hover, .lofi-pill.active {
            border-color: var(--accent);
            background: var(--accent-soft);
            color: var(--text-primary);
        }

        .lofi-status-text {
            font-size: 11px;
            color: var(--text-muted);
            line-height: 1.4;
        }

        .checklist-items {
            display: flex;
            flex-direction: column;
            gap: 6px;
            max-height: 190px;
            overflow-y: auto;
        }

        .check-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            padding: 7px 9px;
            border-radius: 8px;
            background: var(--bg-panel);
            font-size: 12px;
        }

        .check-item label {
            display: flex;
            align-items: center;
            gap: 8px;
            cursor: pointer;
            flex: 1;
        }

        .check-item.done span {
            text-decoration: line-through;
            color: var(--text-muted);
        }

        /* Modals */
        .modal-backdrop {
            position: fixed;
            inset: 0;
            background: rgba(5, 8, 7, 0.78);
            backdrop-filter: blur(8px);
            display: none;
            align-items: center;
            justify-content: center;
            padding: 16px;
            z-index: 50;
        }

        .modal-backdrop.open {
            display: flex;
        }

        .modal-box {
            width: 100%;
            max-width: 440px;
            background: var(--bg-elevated);
            border: 1px solid var(--border-strong);
            border-radius: var(--radius-lg);
            padding: 20px;
            display: flex;
            flex-direction: column;
            gap: 14px;
            box-shadow: 0 24px 48px rgba(0, 0, 0, 0.45);
        }

        .toast-banner {
            position: fixed;
            bottom: 18px;
            right: 18px;
            background: var(--bg-elevated);
            border: 1px solid var(--accent);
            color: var(--text-primary);
            padding: 10px 16px;
            border-radius: 12px;
            font-size: 13px;
            font-weight: 600;
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35);
            opacity: 0;
            transform: translateY(10px);
            pointer-events: none;
            transition: all 0.25s ease;
            z-index: 60;
        }

        .toast-banner.show {
            opacity: 1;
            transform: translateY(0);
        }

        /* Aesthetic Splash Loading Screen */
        .lumina-loader {
            position: fixed;
            inset: 0;
            z-index: 9999;
            background: var(--bg-app);
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 18px;
            transition: opacity 0.65s cubic-bezier(0.22, 1, 0.36, 1), visibility 0.65s ease;
        }

        .lumina-loader::before {
            content: "";
            position: absolute;
            inset: 0;
            pointer-events: none;
            background:
                radial-gradient(circle at 50% 42%, var(--accent-glow), transparent 48%),
                radial-gradient(circle at 50% 62%, rgba(251, 191, 36, 0.08), transparent 52%);
        }

        .lumina-loader.fade-out {
            opacity: 0;
            visibility: hidden;
            pointer-events: none;
        }

        .loader-card {
            position: relative;
            z-index: 1;
            background: var(--bg-panel);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid var(--border-strong);
            border-radius: 26px;
            padding: 36px 46px;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 16px;
            box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45), 0 0 40px var(--accent-glow);
            animation: loaderFloat 2.8s ease-in-out infinite;
        }

        .loader-orb-wrap {
            position: relative;
            width: 68px;
            height: 68px;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .loader-ring {
            position: absolute;
            inset: -6px;
            border-radius: 22px;
            border: 1.5px solid var(--accent);
            opacity: 0.45;
            animation: loaderPulseRing 2s cubic-bezier(0.22, 1, 0.36, 1) infinite;
        }

        .loader-orb {
            width: 64px;
            height: 64px;
            border-radius: 20px;
            background: linear-gradient(135deg, var(--accent), var(--warm-gold));
            display: flex;
            align-items: center;
            justify-content: center;
            color: #0b110e;
            font-weight: 800;
            font-size: 30px;
            box-shadow: 0 10px 28px var(--accent-glow);
        }

        .loader-title {
            font-family: var(--font-serif);
            font-size: 24px;
            font-weight: 700;
            letter-spacing: -0.01em;
            color: var(--text-primary);
        }

        .loader-sub {
            font-size: 12px;
            color: var(--text-secondary);
            letter-spacing: 0.04em;
        }

        .loader-track {
            width: 210px;
            height: 5px;
            background: var(--bg-input);
            border: 1px solid var(--border-subtle);
            border-radius: 999px;
            overflow: hidden;
            margin-top: 4px;
        }

        .loader-bar {
            height: 100%;
            width: 0%;
            border-radius: 999px;
            background: linear-gradient(90deg, var(--accent), var(--warm-gold));
            animation: loaderFill 1.25s cubic-bezier(0.22, 1, 0.36, 1) forwards;
        }

        @keyframes loaderFill {
            0% { width: 8%; }
            55% { width: 74%; }
            100% { width: 100%; }
        }

        @keyframes loaderPulseRing {
            0% { transform: scale(0.95); opacity: 0.65; }
            70% { transform: scale(1.18); opacity: 0; }
            100% { transform: scale(1.18); opacity: 0; }
        }

        @keyframes loaderFloat {
            0%, 100% { transform: translateY(0px); }
            50% { transform: translateY(-4px); }
        }

        .hidden {
            display: none !important;
        }
    </style>
</head>
<body class="">
    <!-- Aesthetic Splash Loading Screen -->
    <div id="lumina-loader" class="lumina-loader" role="status" aria-live="polite">
        <div class="loader-card">
            <div class="loader-orb-wrap">
                <div class="loader-ring"></div>
                <div class="loader-orb">✦</div>
            </div>
            <div style="text-align:center;">
                <div class="loader-title">Lumina</div>
                <div class="loader-sub">Preparing your study sanctuary...</div>
            </div>
            <div class="loader-track">
                <div class="loader-bar"></div>
            </div>
        </div>
    </div>

    <div class="app-shell">
        <!-- Top Aesthetic Navigation Bar -->
        <header class="glass topbar">
            <div class="brand">
                <div class="brand-orb">✦</div>
                <div>
                    <div class="brand-title">Lumina</div>
                    <div class="brand-sub">Clean notes, custom flashcards &amp; cozy focus desk</div>
                </div>
            </div>

            <nav class="mode-tabs">
                <button type="button" id="tab-notes" class="tab-btn active">✎ Notes Studio</button>
                <button type="button" id="tab-cards" class="tab-btn">❐ Flashcards &amp; Quiz</button>
            </nav>

            <div class="theme-switcher">
                <button type="button" id="theme-botanical" class="theme-pill active" data-theme="botanical">
                    <span class="swatch" style="background:#34d399;"></span> Botanical
                </button>
                <button type="button" id="theme-espresso" class="theme-pill" data-theme="espresso">
                    <span class="swatch" style="background:#f59e0b;"></span> Espresso
                </button>
                <button type="button" id="theme-lavender" class="theme-pill" data-theme="lavender">
                    <span class="swatch" style="background:#a78bfa;"></span> Lavender
                </button>
            </div>
        </header>

        <!-- Main Workspace Grid -->
        <main class="workspace-grid">
            <!-- Left Column: Notes & Optional Custom Folders -->
            <aside class="glass panel-col">
                <div class="section-head">
                    <span class="section-label">My Notes</span>
                    <button type="button" id="btn-new-note" class="btn-primary">+ New Note</button>
                </div>

                <input type="text" id="note-search" class="search-input" placeholder="Search notes...">

                <!-- Optional Custom Folders (Starts empty with only "All Notes") -->
                <div class="section-head" style="margin-top: 4px;">
                    <span class="section-label">Folders (Optional)</span>
                    <button type="button" id="btn-open-folder-modal" class="btn-ghost" style="padding: 3px 8px; font-size: 11px;">+ Folder</button>
                </div>
                <div id="folders-list" class="nav-list"><button type="button" class="nav-item active"><span>All Notes</span><span class="badge-count">0</span></button></div>

                <div class="section-head" style="margin-top: 6px;">
                    <span class="section-label">Pages</span>
                    <span id="notes-total-badge" class="badge-count">0</span>
                </div>
                <div id="notes-list" class="notes-scroll"></div>
            </aside>

            <!-- Center Stage: Blank Canvas / Rich Note Editor OR Flashcards Deck -->
            <section class="glass center-stage">
                <!-- VIEW 1: NOTES EDITOR -->
                <div id="view-notes" style="display:flex; flex-direction:column; flex:1;">
                    <!-- Empty State when user has no notes yet -->
                    <div id="notes-empty-state" class="empty-state">
                        <div class="empty-icon">✎</div>
                        <div class="empty-title">Your blank study canvas</div>
                        <p class="empty-desc">
                            No pre-made clutter. Start writing a plain note, format key terms, or turn any highlighted line into your own flashcard.
                        </p>
                        <button type="button" id="btn-first-note" class="btn-primary" style="padding: 10px 18px; font-size: 13px;">+ Create Your First Note</button>
                    </div>

                    <!-- Active Note Editor -->
                    <div id="active-note-container" class="hidden" style="display:flex; flex-direction:column; flex:1;">
                        <div class="editor-toolbar">
                            <div class="format-group">
                                <button type="button" class="tool-btn" data-cmd="bold"><b>B</b></button>
                                <button type="button" class="tool-btn" data-cmd="italic"><i>I</i></button>
                                <button type="button" id="btn-insert-h2" class="tool-btn">H2</button>
                                <button type="button" class="tool-btn" data-cmd="insertUnorderedList">• List</button>
                                <button type="button" id="btn-wrap-key-term" class="tool-btn">Key Term</button>
                                <button type="button" id="btn-insert-callout" class="tool-btn">Callout</button>
                            </div>
                            <div class="format-group">
                                <button type="button" id="btn-highlight-card" class="tool-btn highlight-card-btn">+ Highlight to Flashcard</button>
                                <button type="button" id="btn-delete-note" class="tool-btn" style="color: var(--danger);">Delete</button>
                            </div>
                        </div>

                        <div class="editor-body">
                            <input type="text" id="note-title-field" class="note-title-input" placeholder="Untitled Note...">

                            <div class="note-meta-bar">
                                <select id="note-folder-select" class="select-input" style="width: auto; padding: 5px 10px; font-size: 12px;"><option value="">No Folder (Plain Note)</option></select>
                                <input type="text" id="note-tag-input" class="text-input" style="width: 190px; padding: 5px 10px; font-size: 12px;" placeholder="Optional tag (e.g. exam)...">
                            </div>

                            <div id="note-content-editor" class="rich-editor" contenteditable="true" data-placeholder="Start typing your notes here..."></div>
                        </div>

                        <div class="editor-footer">
                            <span id="word-count-label">0 words</span>
                            <span id="save-status-label">Saved just now</span>
                        </div>
                    </div>
                </div>

                <!-- VIEW 2: USER-CREATED FLASHCARDS & ACTIVE RECALL -->
                <div id="view-cards" class="revision-stage hidden">
                    <div class="revision-header">
                        <div>
                            <h2 style="font-family: var(--font-serif); font-size: 22px;">Your Flashcards</h2>
                            <p style="font-size: 12px; color: var(--text-muted);">Create your own revision cards or highlight text inside any note</p>
                        </div>
                        <div style="display:flex; gap:8px; flex-wrap:wrap;">
                            <button type="button" id="toggle-quiz-btn" class="btn-ghost">Active Recall Quiz</button>
                            <button type="button" id="btn-open-card-modal" class="btn-primary">+ Create Flashcard</button>
                        </div>
                    </div>

                    <div class="mastery-bar-wrap">
                        <div style="display:flex; justify-content:space-between; font-size:12px;">
                            <span style="font-weight:600;">Deck Mastery</span>
                            <span id="mastery-stats-text" style="color: var(--text-secondary); font-family: var(--font-mono);">0 / 0 mastered (0%)</span>
                        </div>
                        <div class="mastery-track">
                            <div id="mastery-fill-bar" class="mastery-fill" style="width: 0%;"></div>
                        </div>
                    </div>

                    <!-- Empty Flashcards State -->
                    <div id="cards-empty-state" class="empty-state">
                        <div class="empty-icon">❐</div>
                        <div class="empty-title">No flashcards yet</div>
                        <p class="empty-desc">
                            Build your own deck from scratch—add a question on the front and the answer on the back, or highlight a sentence in your notes.
                        </p>
                        <button type="button" id="btn-first-card" class="btn-primary" style="padding: 10px 18px; font-size: 13px;">+ Create Your First Flashcard</button>
                    </div>

                    <!-- 3D Flip Deck Stage -->
                    <div id="deck-stage" class="hidden" style="display:flex; flex-direction:column; gap:16px; flex:1;">
                        <div class="flashcard-arena">
                            <div id="flashcard-3d" class="flashcard-3d">
                                <div class="card-face front">
                                    <span id="card-topic-front" class="card-tag">Prompt</span>
                                    <div id="card-front-text" class="card-text">Front</div>
                                    <span class="card-hint">Click card to flip</span>
                                </div>
                                <div class="card-face back">
                                    <span class="card-tag">Answer</span>
                                    <div id="card-back-text" class="card-text">Back</div>
                                    <span class="card-hint">Click card to flip back</span>
                                </div>
                            </div>
                        </div>

                        <div class="card-controls">
                            <button type="button" id="btn-prev-card" class="btn-ghost">← Prev</button>
                            <span id="card-counter-label" style="font-family: var(--font-mono); font-size: 12px; color: var(--text-secondary);">1 / 1</span>
                            <button type="button" id="btn-next-card" class="btn-ghost">Next →</button>
                            <button type="button" id="btn-mark-mastered" class="btn-primary">Mark Mastered</button>
                            <button type="button" id="btn-delete-card" class="btn-ghost" style="color: var(--danger);">Delete Card</button>
                        </div>
                    </div>

                    <!-- Active Recall Quiz Mode -->
                    <div id="quiz-stage" class="hidden" style="display:flex; flex-direction:column; gap:14px; flex:1; justify-content:center; max-width:560px; width:100%; margin:0 auto;">
                        <div class="desk-card" style="padding:20px;">
                            <span class="section-label">Active Recall Prompt</span>
                            <div id="quiz-prompt-text" style="font-family: var(--font-serif); font-size: 20px; margin: 6px 0 12px;">Prompt</div>
                            <textarea id="quiz-answer-input" class="text-input" rows="3" placeholder="Type your answer from memory before checking..."></textarea>
                            <div style="display:flex; gap:8px; margin-top:10px;">
                                <button type="button" id="btn-reveal-quiz" class="btn-primary">Check Answer</button>
                                <button type="button" id="btn-next-quiz" class="btn-ghost">Skip / Next</button>
                            </div>
                            <div id="quiz-reveal-box" class="callout-box hidden" style="margin-top:12px;">
                                <div style="font-size:11px; font-weight:700; text-transform:uppercase; color:var(--warm-gold); margin-bottom:4px;">Correct Answer</div>
                                <div id="quiz-correct-text"></div>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            <!-- Right Column: Cozy Study Desk -->
        <aside class="glass panel-col desk-sidebar">
            <div class="section-head">
                <span class="section-label">Cozy Study Desk</span>
            </div>

            <!-- Pomodoro & Custom Timer -->
            <div class="desk-card">
                <div class="section-head">
                    <span style="font-size:12px; font-weight:700;">Focus Timer</span>
                    <div style="display:flex; gap:4px; align-items:center;">
                        <button type="button" class="btn-ghost preset-btn" data-mins="25" style="padding:3px 7px; font-size:11px;">25m</button>
                        <button type="button" class="btn-ghost preset-btn" data-mins="50" style="padding:3px 7px; font-size:11px;">50m</button>
                        <button type="button" class="btn-ghost preset-btn" data-mins="5" style="padding:3px 7px; font-size:11px;">5m</button>
                        <button type="button" id="btn-alarm-toggle" class="btn-ghost" style="padding:3px 7px; font-size:11px;" title="Toggle timer alarm sound">🔔 On</button>
                    </div>
                </div>
                <div id="pomo-display" class="pomo-clock">25:00</div>
                <div style="display:flex; gap:6px; align-items:center;">
                    <select id="alarm-style-select" class="select-input" style="padding:4px 8px; font-size:11px; width:auto;" aria-label="Timer alarm sound style" title="Timer alarm sound style">
                        <option value="chime">Soft Chime</option>
                        <option value="marimba">Warm Marimba</option>
                        <option value="bell">Study Bell</option>
                    </select>
                    <button type="button" id="btn-test-alarm" class="btn-ghost" style="padding:4px 8px; font-size:11px; margin-left:auto;">Test Alarm</button>
                    <button type="button" id="btn-stop-alarm" class="btn-primary hidden" style="padding:4px 8px; font-size:11px; background: var(--warm-gold); color: #09110d;">Stop Alarm</button>
                </div>
                <div style="display:flex; gap:6px; align-items:center;">
                    <input type="number" id="custom-timer-mins" class="text-input" style="padding:5px 8px; font-size:12px; width:64px; text-align:center;" min="0" max="999" value="15" aria-label="Custom minutes" title="Custom minutes">
                    <span style="font-size:11px; color:var(--text-muted);">m</span>
                    <input type="number" id="custom-timer-secs" class="text-input" style="padding:5px 8px; font-size:12px; width:64px; text-align:center;" min="0" max="59" value="0" aria-label="Custom seconds" title="Custom seconds">
                    <span style="font-size:11px; color:var(--text-muted);">s</span>
                    <button type="button" id="btn-custom-set" class="btn-ghost" style="padding:5px 9px; font-size:11px; margin-left:auto;">Set</button>
                    <button type="button" id="btn-custom-start" class="btn-primary" style="padding:5px 10px; font-size:11px;">Start</button>
                </div>
                <div style="display:flex; gap:8px;">
                    <button type="button" id="pomo-start-btn" class="btn-primary" style="flex:1;">Start Focus</button>
                    <button type="button" id="pomo-reset-btn" class="btn-ghost">Reset</button>
                </div>
            </div>

                <!-- Quick Study Session Intention -->
                <div class="desk-card">
                    <div class="section-head">
                        <span style="font-size:12px; font-weight:700;">Session Intention</span>
                        <span id="intention-status-badge" class="goal-badge">Ready</span>
                    </div>
                    <input type="text" id="session-intention-input" class="text-input" style="padding:7px 10px; font-size:12px;" placeholder="What is your #1 goal for this block?">
                    <div style="display:flex; gap:6px; align-items:center;">
                        <button type="button" id="btn-save-intention" class="btn-primary" style="padding:5px 10px; font-size:11px;">Set Goal</button>
                        <button type="button" id="btn-clear-intention" class="btn-ghost" style="padding:5px 9px; font-size:11px;">Clear</button>
                    </div>
                </div>

                <!-- Real Internet Lofi Radio & Stream Player -->
                <div class="desk-card">
                    <div class="section-head">
                        <span style="font-size:12px; font-weight:700;">Internet Lofi Radio</span>
                        <button type="button" id="lofi-play-btn" class="btn-primary" style="padding:3px 10px; font-size:11px;">Play Lofi</button>
                    </div>
                    <div class="lofi-station-row" id="lofi-stations">
                        <button type="button" class="lofi-pill active" data-station="chillhop">Chillhop Stream</button>
                        <button type="button" class="lofi-pill" data-station="lofi-girl-mix">Lofi Girl Mix</button>
                        <button type="button" class="lofi-pill" data-station="lofi-girl-live">Lofi Girl Radio</button>
                    </div>
                    <div style="display:flex; gap:6px; align-items:center;">
                        <input type="text" id="lofi-custom-url" class="text-input" style="padding:6px 9px; font-size:11px;" placeholder="Paste MP3/stream or YouTube URL...">
                        <button type="button" id="lofi-load-url-btn" class="btn-ghost" style="padding:6px 9px; font-size:11px;">Load</button>
                    </div>
                    <div class="sound-row">
                        <span>Lofi Volume</span>
                        <input type="range" id="vol-lofi" min="0" max="100" value="65">
                    </div>
                    <div id="lofi-status" class="lofi-status-text">Ready • Pick a station or paste an audio URL</div>
                    <div id="lofi-yt-embed-wrap" class="hidden" style="border-radius:8px; overflow:hidden; border:1px solid var(--border-subtle); background:#000;">
                        <iframe id="lofi-yt-iframe" width="100%" height="145" style="border:0; display:block;" referrerpolicy="strict-origin-when-cross-origin" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>
                    </div>
                    <audio id="lofi-audio-player" preload="none"></audio>
                </div>

                <!-- Empty User Study Checklist -->
                <div class="desk-card" style="flex:1;">
                    <div class="section-head">
                        <span style="font-size:12px; font-weight:700;">Study Checklist</span>
                        <span id="todo-count-label" style="font-size:11px; color:var(--text-muted);">0 tasks</span>
                    </div>
                    <form id="todo-form" style="display:flex; gap:6px;">
                        <input type="text" id="todo-input" class="text-input" style="padding:7px 10px; font-size:12px;" placeholder="Add a study task...">
                        <button type="submit" class="btn-primary">+</button>
                    </form>
                    <div id="todo-list" class="checklist-items"><div style="font-size: 11px; color: var(--text-muted); text-align: center; padding: 8px 0px;">No study tasks yet.</div></div>
                </div>
            </aside>
        </main>
    </div>

    <!-- Modal: Create Custom Folder (Optional) -->
    <div id="folder-modal" class="modal-backdrop">
        <div class="modal-box">
            <h3 style="font-family: var(--font-serif); font-size: 18px;">New Optional Folder</h3>
            <p style="font-size: 12px; color: var(--text-secondary);">Group notes if you want, or leave them as plain ungrouped notes.</p>
            <input type="text" id="new-folder-name" class="text-input" placeholder="Folder name...">
            <div style="display:flex; justify-content:flex-end; gap:8px;">
                <button type="button" id="btn-cancel-folder" class="btn-ghost">Cancel</button>
                <button type="button" id="btn-confirm-folder" class="btn-primary">Create Folder</button>
            </div>
        </div>
    </div>

    <!-- Modal: Create Flashcard -->
    <div id="card-modal" class="modal-backdrop">
        <div class="modal-box">
            <h3 style="font-family: var(--font-serif); font-size: 18px;">Create Flashcard</h3>
            <input type="text" id="card-label-input" class="text-input" placeholder="Optional label (e.g. Chapter 1, Vocab)...">
            <textarea id="card-front-input" class="text-input" rows="2" placeholder="Front: Question or term..."></textarea>
            <textarea id="card-back-input" class="text-input" rows="3" placeholder="Back: Answer or definition..."></textarea>
            <div style="display:flex; justify-content:flex-end; gap:8px;">
                <button type="button" id="btn-cancel-card" class="btn-ghost">Cancel</button>
                <button type="button" id="btn-confirm-card" class="btn-primary">Save Flashcard</button>
            </div>
        </div>
    </div>

    <div id="toast" class="toast-banner"></div>

    <script>
        // =========================================================================
        // SAFE STORAGE WRAPPER (Synced to local disk + localStorage on fixed port)
        // =========================================================================
        const memoryStorage = {};
        let syncTimer = null;
        let pendingSyncUpdates = {};

        function flushStorageToDisk() {
            const payload = pendingSyncUpdates;
            pendingSyncUpdates = {};
            if (Object.keys(payload).length === 0) return;
            try {
                fetch('/api/storage', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload),
                    keepalive: true
                }).catch(() => {});
            } catch (_) {}
        }

        function scheduleDiskSync(key, value) {
            pendingSyncUpdates[key] = String(value);
            clearTimeout(syncTimer);
            syncTimer = setTimeout(flushStorageToDisk, 200);
        }

        function safeGetStorage(key, fallback) {
            if (Object.prototype.hasOwnProperty.call(memoryStorage, key)) {
                return memoryStorage[key];
            }
            try {
                const val = window.localStorage.getItem(key);
                if (val !== null) {
                    memoryStorage[key] = val;
                    return val;
                }
            } catch (_) {}
            return fallback;
        }
        function safeSetStorage(key, value) {
            memoryStorage[key] = String(value);
            try {
                window.localStorage.setItem(key, String(value));
            } catch (_) {
                // Keep in memoryStorage if localStorage is restricted
            }
            scheduleDiskSync(key, value);
        }

        async function hydrateStorageFromDisk() {
            try {
                const res = await fetch('/api/storage', { cache: 'no-store' });
                if (!res.ok) return;
                const diskData = await res.json();
                if (diskData && typeof diskData === 'object') {
                    Object.keys(diskData).forEach(k => {
                        memoryStorage[k] = String(diskData[k]);
                        try {
                            window.localStorage.setItem(k, String(diskData[k]));
                        } catch (_) {}
                    });
                }
            } catch (_) {}
        }

        // =========================================================================
        // CLEAN INITIAL STATE (Zero pre-made subjects, notes, flashcards, or tasks)
        // =========================================================================
        const STORAGE_KEYS = {
            theme: 'lumina_clean_theme',
            folders: 'lumina_clean_folders',
            notes: 'lumina_clean_notes',
            cards: 'lumina_clean_cards',
            todos: 'lumina_clean_todos',
            customTimer: 'lumina_clean_custom_timer'
        };

        let currentTheme = safeGetStorage(STORAGE_KEYS.theme, 'botanical');
        let folders = JSON.parse(safeGetStorage(STORAGE_KEYS.folders, '[]'));
        let notes = JSON.parse(safeGetStorage(STORAGE_KEYS.notes, '[]'));
        let flashcards = JSON.parse(safeGetStorage(STORAGE_KEYS.cards, '[]'));
        let todos = JSON.parse(safeGetStorage(STORAGE_KEYS.todos, '[]'));
        let savedCustomTimer = JSON.parse(safeGetStorage(STORAGE_KEYS.customTimer, '{"mins":15,"secs":0}'));
        let savedLofiUrl = safeGetStorage('lumina_clean_lofi_url', '');
        let savedIntention = safeGetStorage('lumina_clean_session_intention', '');
        let alarmEnabled = safeGetStorage('lumina_clean_alarm_enabled', 'true') !== 'false';
        let alarmStyle = safeGetStorage('lumina_clean_alarm_style', 'chime');
        let selectedFolderFilter = 'ALL';
        let activeNoteId = notes.length > 0 ? notes[0].id : null;
        let currentCardIndex = 0;
        let isQuizMode = false;

        function setTheme(themeName) {
            currentTheme = themeName;
            document.body.className = '';
            if (themeName === 'espresso') {
                document.body.classList.add('theme-espresso');
            } else if (themeName === 'lavender') {
                document.body.classList.add('theme-lavender');
            }

            ['botanical', 'espresso', 'lavender'].forEach(name => {
                const pill = document.getElementById('theme-' + name);
                if (pill) {
                    pill.classList.toggle('active', name === themeName);
                }
            });

            safeSetStorage(STORAGE_KEYS.theme, themeName);
        }

        // =========================================================================
        // POMODORO & CUSTOM TIMER + STUDY CHECKLIST
        // =========================================================================
        let audioCtx = null;
        let pomoSeconds = 25 * 60;
        let lastPresetOrCustomSeconds = 25 * 60;
        let pomoRunning = false;
        let pomoInterval = null;
        let lastTickTime = null;
        let alarmLoopInterval = null;
        let alarmActive = false;

        function ensureAlarmAudioContext() {
            const AudioContextClass = window.AudioContext || window.webkitAudioContext;
            if (!AudioContextClass) return null;
            if (!audioCtx) {
                audioCtx = new AudioContextClass();
            }
            if (audioCtx.state === 'suspended') {
                audioCtx.resume();
            }
            return audioCtx;
        }

        function triggerAlarmPatternOnce(chosenStyle) {
            try {
                const ctx = ensureAlarmAudioContext();
                if (!ctx) return;

                const now = ctx.currentTime;
                const patterns = {
                    chime: {
                        type: 'triangle',
                        notes: [523.25, 659.25, 783.99, 1046.50],
                        stepSec: 0.24,
                        durSec: 0.9,
                        peakGain: 0.16
                    },
                    marimba: {
                        type: 'sine',
                        notes: [392.00, 493.88, 587.33, 783.99],
                        stepSec: 0.20,
                        durSec: 0.65,
                        peakGain: 0.20
                    },
                    bell: {
                        type: 'sine',
                        notes: [880.00, 880.00, 1174.66],
                        stepSec: 0.30,
                        durSec: 1.1,
                        peakGain: 0.14
                    }
                };

                const cfg = patterns[chosenStyle] || patterns.chime;
                cfg.notes.forEach((freq, i) => {
                    const startAt = now + i * cfg.stepSec;
                    const osc = ctx.createOscillator();
                    const env = ctx.createGain();
                    osc.type = cfg.type;
                    osc.frequency.setValueAtTime(freq, startAt);

                    env.gain.setValueAtTime(0.0001, startAt);
                    env.gain.exponentialRampToValueAtTime(cfg.peakGain, startAt + 0.03);
                    env.gain.exponentialRampToValueAtTime(0.0001, startAt + cfg.durSec);

                    osc.connect(env);
                    env.connect(ctx.destination);
                    osc.start(startAt);
                    osc.stop(startAt + cfg.durSec + 0.05);
                });
            } catch (_) {
                // Ignore audio errors if blocked by environment
            }
        }

        function updateStopAlarmButton() {
            const stopBtn = document.getElementById('btn-stop-alarm');
            if (stopBtn) {
                stopBtn.classList.toggle('hidden', !alarmActive);
            }
        }

        function stopTimerAlarm() {
            if (alarmLoopInterval) {
                clearInterval(alarmLoopInterval);
                alarmLoopInterval = null;
            }
            alarmActive = false;
            updateStopAlarmButton();
        }

        function startContinuousAlarm(styleOverride) {
            if (!alarmEnabled && !styleOverride) return;
            stopTimerAlarm();
            const chosenStyle = styleOverride || alarmStyle || 'chime';
            alarmActive = true;
            updateStopAlarmButton();

            triggerAlarmPatternOnce(chosenStyle);
            const intervalMs = chosenStyle === 'marimba' ? 1150 : (chosenStyle === 'bell' ? 1300 : 1350);
            alarmLoopInterval = setInterval(() => {
                if (!alarmActive) {
                    stopTimerAlarm();
                    return;
                }
                triggerAlarmPatternOnce(chosenStyle);
            }, intervalMs);
        }

        function updateAlarmUi() {
            const btn = document.getElementById('btn-alarm-toggle');
            const sel = document.getElementById('alarm-style-select');
            if (btn) {
                btn.textContent = alarmEnabled ? '🔔 On' : '🔕 Off';
                btn.classList.toggle('active', alarmEnabled);
            }
            if (sel) {
                sel.value = alarmStyle;
            }
            updateStopAlarmButton();
        }

        function toggleAlarmEnabled() {
            alarmEnabled = !alarmEnabled;
            safeSetStorage('lumina_clean_alarm_enabled', String(alarmEnabled));
            if (!alarmEnabled) {
                stopTimerAlarm();
                updateAlarmUi();
                showToast('Timer alarm muted');
            } else {
                updateAlarmUi();
                showToast('Timer alarm enabled');
            }
        }

        function stopTimerInterval() {
            if (pomoInterval) {
                clearInterval(pomoInterval);
                pomoInterval = null;
            }
            pomoRunning = false;
            lastTickTime = null;
        }

        function setPomoMinutes(mins) {
            stopTimerAlarm();
            stopTimerInterval();
            lastPresetOrCustomSeconds = mins * 60;
            pomoSeconds = lastPresetOrCustomSeconds;
            document.getElementById('pomo-start-btn').textContent = 'Start Focus';
            updatePomoDisplay();
            showToast('Timer set to ' + mins + ' minutes');
        }

        function applyCustomTimer(autoStart) {
            stopTimerAlarm();
            const minsEl = document.getElementById('custom-timer-mins');
            const secsEl = document.getElementById('custom-timer-secs');
            let mins = parseInt(minsEl.value, 10);
            let secs = parseInt(secsEl.value, 10);

            if (isNaN(mins) || mins < 0) mins = 0;
            if (isNaN(secs) || secs < 0) secs = 0;
            if (secs > 59) secs = 59;

            const totalSecs = mins * 60 + secs;
            if (totalSecs <= 0) {
                showToast('Enter at least 1 second for your custom timer');
                return;
            }

            minsEl.value = mins;
            secsEl.value = secs;
            savedCustomTimer = { mins, secs };
            safeSetStorage(STORAGE_KEYS.customTimer, JSON.stringify(savedCustomTimer));

            stopTimerInterval();
            lastPresetOrCustomSeconds = totalSecs;
            pomoSeconds = totalSecs;
            document.getElementById('pomo-start-btn').textContent = 'Start Focus';
            updatePomoDisplay();

            if (autoStart) {
                togglePomo();
                showToast('Custom timer started (' + formatTimerClock(totalSecs) + ')');
            } else {
                showToast('Custom timer set to ' + formatTimerClock(totalSecs));
            }
        }

        function togglePomo() {
            stopTimerAlarm();
            const btn = document.getElementById('pomo-start-btn');
            if (!pomoRunning) {
                if (pomoSeconds <= 0) {
                    pomoSeconds = lastPresetOrCustomSeconds > 0 ? lastPresetOrCustomSeconds : 25 * 60;
                }
                pomoRunning = true;
                lastTickTime = Date.now();
                btn.textContent = 'Pause';
                updatePomoDisplay();

                pomoInterval = setInterval(() => {
                    const now = Date.now();
                    const elapsed = Math.floor((now - lastTickTime) / 1000);
                    if (elapsed >= 1) {
                        lastTickTime += elapsed * 1000;
                        pomoSeconds = Math.max(0, pomoSeconds - elapsed);
                        updatePomoDisplay();
                        if (pomoSeconds <= 0) {
                            stopTimerInterval();
                            btn.textContent = 'Start Focus';
                            startContinuousAlarm();
                            showToast('Focus session complete — click Stop Alarm');
                        }
                    }
                }, 250);
            } else {
                stopTimerInterval();
                btn.textContent = 'Resume';
            }
        }

        function resetPomo() {
            stopTimerAlarm();
            stopTimerInterval();
            pomoSeconds = lastPresetOrCustomSeconds;
            document.getElementById('pomo-start-btn').textContent = 'Start Focus';
            updatePomoDisplay();
            showToast('Timer reset');
        }

        function formatTimerClock(totalSec) {
            const m = String(Math.floor(totalSec / 60)).padStart(2, '0');
            const s = String(totalSec % 60).padStart(2, '0');
            return m + ':' + s;
        }

        function updatePomoDisplay() {
            document.getElementById('pomo-display').textContent = formatTimerClock(pomoSeconds);
        }

        function switchView(viewName) {
            const notesView = document.getElementById('view-notes');
            const cardsView = document.getElementById('view-cards');
            const tabNotes = document.getElementById('tab-notes');
            const tabCards = document.getElementById('tab-cards');

            if (viewName === 'notes') {
                notesView.classList.remove('hidden');
                cardsView.classList.add('hidden');
                tabNotes.classList.add('active');
                tabCards.classList.remove('active');
            } else {
                notesView.classList.add('hidden');
                cardsView.classList.remove('hidden');
                tabCards.classList.add('active');
                tabNotes.classList.remove('active');
                renderFlashcards();
            }
        }

        function showToast(msg) {
            const toast = document.getElementById('toast');
            toast.textContent = msg;
            toast.classList.add('show');
            clearTimeout(toast._timer);
            toast._timer = setTimeout(() => toast.classList.remove('show'), 2600);
        }

        // =========================================================================
        // OPTIONAL FOLDERS & PLAIN NOTES
        // =========================================================================
        function openFolderModal() {
            document.getElementById('new-folder-name').value = '';
            document.getElementById('folder-modal').classList.add('open');
            document.getElementById('new-folder-name').focus();
        }

        function closeFolderModal() {
            document.getElementById('folder-modal').classList.remove('open');
        }

        function confirmCreateFolder() {
            const name = document.getElementById('new-folder-name').value.trim();
            if (!name) return;
            const folder = { id: 'fld_' + Date.now(), name };
            folders.push(folder);
            safeSetStorage(STORAGE_KEYS.folders, JSON.stringify(folders));
            closeFolderModal();
            renderSidebar();
            updateFolderDropdown();
            showToast('Folder "' + name + '" created');
        }

        function updateFolderDropdown() {
            const sel = document.getElementById('note-folder-select');
            const currentVal = sel.value;
            sel.innerHTML = '<option value="">No Folder (Plain Note)</option>';
            folders.forEach(f => {
                const opt = document.createElement('option');
                opt.value = f.id;
                opt.textContent = f.name;
                sel.appendChild(opt);
            });
            sel.value = currentVal;
        }

        function createNewNote() {
            const newNote = {
                id: 'note_' + Date.now(),
                title: '',
                content: '',
                folderId: selectedFolderFilter !== 'ALL' ? selectedFolderFilter : '',
                tag: '',
                updatedAt: new Date().toLocaleDateString([], { month: 'short', day: 'numeric' })
            };
            notes.unshift(newNote);
            activeNoteId = newNote.id;
            persistNotes();
            switchView('notes');
            renderSidebar();
            loadActiveNoteIntoEditor();
            document.getElementById('note-title-field').focus();
        }

        function persistNotes() {
            safeSetStorage(STORAGE_KEYS.notes, JSON.stringify(notes));
        }

        function renderSidebar() {
            const foldersEl = document.getElementById('folders-list');
            foldersEl.innerHTML = '';

            const allBtn = document.createElement('button');
            allBtn.type = 'button';
            allBtn.className = 'nav-item' + (selectedFolderFilter === 'ALL' ? ' active' : '');
            allBtn.innerHTML = '<span>All Notes</span><span class="badge-count">' + notes.length + '</span>';
            allBtn.addEventListener('click', () => {
                selectedFolderFilter = 'ALL';
                renderSidebar();
            });
            foldersEl.appendChild(allBtn);

            folders.forEach(f => {
                const count = notes.filter(n => n.folderId === f.id).length;
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'nav-item' + (selectedFolderFilter === f.id ? ' active' : '');
                btn.innerHTML = '<span>' + escapeHtml(f.name) + '</span><span class="badge-count">' + count + '</span>';
                btn.addEventListener('click', () => {
                    selectedFolderFilter = f.id;
                    renderSidebar();
                });
                foldersEl.appendChild(btn);
            });

            const query = document.getElementById('note-search').value.trim().toLowerCase();
            const filtered = notes.filter(n => {
                const matchesFolder = selectedFolderFilter === 'ALL' || n.folderId === selectedFolderFilter;
                const plainText = stripHtml(n.content).toLowerCase();
                const matchesSearch = !query ||
                    (n.title || '').toLowerCase().includes(query) ||
                    plainText.includes(query) ||
                    (n.tag || '').toLowerCase().includes(query);
                return matchesFolder && matchesSearch;
            });

            document.getElementById('notes-total-badge').textContent = filtered.length;
            const notesListEl = document.getElementById('notes-list');
            notesListEl.innerHTML = '';

            if (filtered.length === 0) {
                const hint = document.createElement('div');
                hint.style.cssText = 'font-size:12px; color:var(--text-muted); padding:12px 6px; text-align:center;';
                hint.textContent = notes.length === 0 ? 'No notes yet. Click "+ New Note" above.' : 'No matching notes.';
                notesListEl.appendChild(hint);
                return;
            }

            filtered.forEach(note => {
                const card = document.createElement('div');
                card.className = 'note-card' + (note.id === activeNoteId ? ' active' : '');
                const folderObj = folders.find(f => f.id === note.folderId);
                const metaLeft = folderObj ? folderObj.name : (note.tag ? '#' + note.tag : 'Plain note');
                card.innerHTML =
                    '<div class="note-card-title">' + escapeHtml(note.title || 'Untitled Note') + '</div>' +
                    '<div class="note-card-meta"><span>' + escapeHtml(metaLeft) + '</span><span>' + escapeHtml(note.updatedAt || '') + '</span></div>';
                card.addEventListener('click', () => {
                    activeNoteId = note.id;
                    switchView('notes');
                    renderSidebar();
                    loadActiveNoteIntoEditor();
                });
                notesListEl.appendChild(card);
            });
        }

        function loadActiveNoteIntoEditor() {
            const emptyState = document.getElementById('notes-empty-state');
            const editorWrap = document.getElementById('active-note-container');
            const note = notes.find(n => n.id === activeNoteId);

            if (!note) {
                emptyState.classList.remove('hidden');
                editorWrap.classList.add('hidden');
                return;
            }

            emptyState.classList.add('hidden');
            editorWrap.classList.remove('hidden');
            updateFolderDropdown();

            document.getElementById('note-title-field').value = note.title || '';
            document.getElementById('note-folder-select').value = note.folderId || '';
            document.getElementById('note-tag-input').value = note.tag || '';
            document.getElementById('note-content-editor').innerHTML = note.content || '';
            updateWordCount();
        }

        function saveCurrentNote() {
            const note = notes.find(n => n.id === activeNoteId);
            if (!note) return;

            note.title = document.getElementById('note-title-field').value;
            note.folderId = document.getElementById('note-folder-select').value;
            note.tag = document.getElementById('note-tag-input').value.trim();
            note.content = document.getElementById('note-content-editor').innerHTML;
            note.updatedAt = new Date().toLocaleDateString([], { month: 'short', day: 'numeric' });

            persistNotes();
            renderSidebar();
            updateWordCount();
            document.getElementById('save-status-label').textContent = 'Saved just now';
        }

        function deleteCurrentNote() {
            if (!activeNoteId) return;
            notes = notes.filter(n => n.id !== activeNoteId);
            activeNoteId = notes.length > 0 ? notes[0].id : null;
            persistNotes();
            renderSidebar();
            loadActiveNoteIntoEditor();
            showToast('Note deleted');
        }

        function updateWordCount() {
            const text = stripHtml(document.getElementById('note-content-editor').innerHTML).trim();
            const words = text ? text.split(/\s+/).length : 0;
            document.getElementById('word-count-label').textContent = words + (words === 1 ? ' word' : ' words');
        }

        // Rich Text Helpers
        function execFormat(cmd) {
            document.getElementById('note-content-editor').focus();
            document.execCommand(cmd, false, null);
            saveCurrentNote();
        }

        function insertHeading() {
            document.getElementById('note-content-editor').focus();
            document.execCommand('formatBlock', false, 'H2');
            saveCurrentNote();
        }

        function wrapKeyTerm() {
            const sel = window.getSelection();
            if (!sel.rangeCount || sel.isCollapsed) {
                showToast('Highlight a word or phrase first');
                return;
            }
            const text = sel.toString();
            document.execCommand('insertHTML', false, '<span class="key-term">' + escapeHtml(text) + '</span>&nbsp;');
            saveCurrentNote();
        }

        function insertCallout() {
            document.getElementById('note-content-editor').focus();
            document.execCommand('insertHTML', false, '<div class="callout-box">Key takeaway: </div><br>');
            saveCurrentNote();
        }

        function turnSelectionIntoCard() {
            const sel = window.getSelection();
            const selectedText = sel ? sel.toString().trim() : '';
            openCardModal();
            if (selectedText) {
                document.getElementById('card-back-input').value = selectedText;
                document.getElementById('card-front-input').focus();
            }
        }

        // =========================================================================
        // USER-CREATED FLASHCARDS & ACTIVE RECALL QUIZ
        // =========================================================================
        function openCardModal() {
            document.getElementById('card-label-input').value = '';
            document.getElementById('card-front-input').value = '';
            document.getElementById('card-back-input').value = '';
            document.getElementById('card-modal').classList.add('open');
            document.getElementById('card-front-input').focus();
        }

        function closeCardModal() {
            document.getElementById('card-modal').classList.remove('open');
        }

        function confirmCreateCard() {
            const label = document.getElementById('card-label-input').value.trim();
            const front = document.getElementById('card-front-input').value.trim();
            const back = document.getElementById('card-back-input').value.trim();

            if (!front || !back) {
                showToast('Enter both a front prompt and back answer');
                return;
            }

            flashcards.push({
                id: 'card_' + Date.now(),
                label: label || 'Flashcard',
                front,
                back,
                mastered: false
            });

            safeSetStorage(STORAGE_KEYS.cards, JSON.stringify(flashcards));
            currentCardIndex = flashcards.length - 1;
            closeCardModal();
            renderFlashcards();
            showToast('Flashcard added to your deck');
        }

        function renderFlashcards() {
            const total = flashcards.length;
            const masteredCount = flashcards.filter(c => c.mastered).length;
            const pct = total > 0 ? Math.round((masteredCount / total) * 100) : 0;

            document.getElementById('mastery-stats-text').textContent = masteredCount + ' / ' + total + ' mastered (' + pct + '%)';
            document.getElementById('mastery-fill-bar').style.width = pct + '%';

            const emptyEl = document.getElementById('cards-empty-state');
            const deckEl = document.getElementById('deck-stage');
            const quizEl = document.getElementById('quiz-stage');

            if (total === 0) {
                emptyEl.classList.remove('hidden');
                deckEl.classList.add('hidden');
                quizEl.classList.add('hidden');
                return;
            }

            emptyEl.classList.add('hidden');

            if (currentCardIndex >= total) currentCardIndex = 0;
            if (currentCardIndex < 0) currentCardIndex = total - 1;

            if (isQuizMode) {
                deckEl.classList.add('hidden');
                quizEl.classList.remove('hidden');
                loadQuizQuestion();
                return;
            }

            quizEl.classList.add('hidden');
            deckEl.classList.remove('hidden');

            const card = flashcards[currentCardIndex];
            document.getElementById('flashcard-3d').classList.remove('flipped');
            document.getElementById('card-topic-front').textContent = card.label || 'Prompt';
            document.getElementById('card-front-text').textContent = card.front;
            document.getElementById('card-back-text').textContent = card.back;
            document.getElementById('card-counter-label').textContent = (currentCardIndex + 1) + ' / ' + total;

            const masterBtn = document.getElementById('btn-mark-mastered');
            masterBtn.textContent = card.mastered ? 'Mastered \u2713' : 'Mark Mastered';
        }

        function flipCard() {
            document.getElementById('flashcard-3d').classList.toggle('flipped');
        }

        function nextCard() {
            if (flashcards.length === 0) return;
            currentCardIndex = (currentCardIndex + 1) % flashcards.length;
            renderFlashcards();
        }

        function prevCard() {
            if (flashcards.length === 0) return;
            currentCardIndex = (currentCardIndex - 1 + flashcards.length) % flashcards.length;
            renderFlashcards();
        }

        function toggleCardMastered() {
            if (flashcards.length === 0) return;
            flashcards[currentCardIndex].mastered = !flashcards[currentCardIndex].mastered;
            safeSetStorage(STORAGE_KEYS.cards, JSON.stringify(flashcards));
            renderFlashcards();
        }

        function deleteCurrentCard() {
            if (flashcards.length === 0) return;
            flashcards.splice(currentCardIndex, 1);
            safeSetStorage(STORAGE_KEYS.cards, JSON.stringify(flashcards));
            if (currentCardIndex >= flashcards.length) currentCardIndex = Math.max(0, flashcards.length - 1);
            renderFlashcards();
            showToast('Flashcard deleted');
        }

        function toggleQuizMode() {
            if (flashcards.length === 0) {
                showToast('Create at least one flashcard first');
                return;
            }
            isQuizMode = !isQuizMode;
            document.getElementById('toggle-quiz-btn').textContent = isQuizMode ? 'Back to Flip Deck' : 'Active Recall Quiz';
            renderFlashcards();
        }

        function loadQuizQuestion() {
            const card = flashcards[currentCardIndex];
            document.getElementById('quiz-prompt-text').textContent = card.front;
            document.getElementById('quiz-answer-input').value = '';
            document.getElementById('quiz-reveal-box').classList.add('hidden');
            document.getElementById('quiz-correct-text').textContent = card.back;
        }

        function revealQuizAnswer() {
            document.getElementById('quiz-reveal-box').classList.remove('hidden');
        }

        function nextQuizQuestion() {
            currentCardIndex = (currentCardIndex + 1) % flashcards.length;
            loadQuizQuestion();
        }

        function renderTodos() {
            const listEl = document.getElementById('todo-list');
            listEl.innerHTML = '';
            document.getElementById('todo-count-label').textContent = todos.length + (todos.length === 1 ? ' task' : ' tasks');

            if (todos.length === 0) {
                const empty = document.createElement('div');
                empty.style.cssText = 'font-size:11px; color:var(--text-muted); text-align:center; padding:8px 0;';
                empty.textContent = 'No study tasks yet.';
                listEl.appendChild(empty);
                return;
            }

            todos.forEach((item, idx) => {
                const row = document.createElement('div');
                row.className = 'check-item' + (item.done ? ' done' : '');
                const label = document.createElement('label');
                const cb = document.createElement('input');
                cb.type = 'checkbox';
                cb.checked = !!item.done;
                const span = document.createElement('span');
                span.textContent = item.text;
                label.appendChild(cb);
                label.appendChild(span);

                const delBtn = document.createElement('button');
                delBtn.type = 'button';
                delBtn.className = 'btn-ghost';
                delBtn.style.cssText = 'padding:2px 6px; font-size:10px; border:none;';
                delBtn.innerHTML = '&#10005;';

                cb.addEventListener('change', () => {
                    todos[idx].done = !todos[idx].done;
                    safeSetStorage(STORAGE_KEYS.todos, JSON.stringify(todos));
                    renderTodos();
                });
                delBtn.addEventListener('click', () => {
                    todos.splice(idx, 1);
                    safeSetStorage(STORAGE_KEYS.todos, JSON.stringify(todos));
                    renderTodos();
                });

                row.appendChild(label);
                row.appendChild(delBtn);
                listEl.appendChild(row);
            });
        }

        function addTodoItem(e) {
            if (e) e.preventDefault();
            const input = document.getElementById('todo-input');
            const text = input.value.trim();
            if (!text) return;
            todos.push({ text, done: false });
            safeSetStorage(STORAGE_KEYS.todos, JSON.stringify(todos));
            input.value = '';
            renderTodos();
        }

        // =========================================================================
        // SESSION INTENTION WIDGET
        // =========================================================================
        function renderSessionIntention() {
            const input = document.getElementById('session-intention-input');
            const badge = document.getElementById('intention-status-badge');
            if (!input || !badge) return;
            input.value = savedIntention || '';
            badge.textContent = savedIntention ? 'Focused' : 'Ready';
        }

        function saveSessionIntention() {
            const input = document.getElementById('session-intention-input');
            if (!input) return;
            savedIntention = input.value.trim();
            safeSetStorage('lumina_clean_session_intention', savedIntention);
            renderSessionIntention();
            showToast(savedIntention ? 'Session goal saved' : 'Session goal cleared');
        }

        function clearSessionIntention() {
            savedIntention = '';
            safeSetStorage('lumina_clean_session_intention', '');
            renderSessionIntention();
            showToast('Session goal cleared');
        }

        // =========================================================================
        // REAL INTERNET LOFI STREAM / YOUTUBE / MP3 PLAYER + BEAT FALLBACK
        // =========================================================================
        const LOFI_PRESETS = {
            'chillhop': {
                label: 'Chillhop Live Stream',
                audioUrl: 'https://streams.fluxfm.de/Chillhop/mp3-128/streams.fluxfm.de/',
                ytId: 'n61ULEU7CO0'
            },
            'lofi-girl-mix': {
                label: 'Lofi Girl — Beats to Relax/Study',
                audioUrl: '',
                ytId: 'n61ULEU7CO0'
            },
            'lofi-girl-live': {
                label: 'Lofi Girl — Study Radio',
                audioUrl: '',
                ytId: 'rFZHOHl-L8A'
            }
        };

        let activeLofiKey = 'chillhop';
        let lofiPlaying = false;
        let lofiFallbackTimer = null;
        let lofiBeatStep = 0;

        function extractYouTubeId(input) {
            if (!input) return null;
            const trimmed = input.trim();
            const shortMatch = trimmed.match(/youtu\.be\/([A-Za-z0-9_-]{6,})/);
            if (shortMatch) return shortMatch[1];
            const watchMatch = trimmed.match(/[?&]v=([A-Za-z0-9_-]{6,})/);
            if (watchMatch) return watchMatch[1];
            const embedMatch = trimmed.match(/youtube\.com\/embed\/([A-Za-z0-9_-]{6,})/);
            if (embedMatch) return embedMatch[1];
            return null;
        }

        function setLofiStatus(msg) {
            const el = document.getElementById('lofi-status');
            if (el) el.textContent = msg;
        }

        function stopLofiFallbackBeat() {
            if (lofiFallbackTimer) {
                clearInterval(lofiFallbackTimer);
                lofiFallbackTimer = null;
            }
        }

        function startLofiFallbackBeat() {
            stopLofiFallbackBeat();
            try {
                const AudioContextClass = window.AudioContext || window.webkitAudioContext;
                if (!audioCtx) audioCtx = new AudioContextClass();
                if (audioCtx.state === 'suspended') audioCtx.resume();

                const chords = [
                    [261.63, 311.13, 392.00, 466.16], // Cm7
                    [196.00, 233.08, 293.66, 392.00], // Gm7
                    [207.65, 261.63, 311.13, 392.00], // Abmaj7
                    [174.61, 207.65, 261.63, 349.23]  // Fm7
                ];
                lofiBeatStep = 0;

                lofiFallbackTimer = setInterval(() => {
                    if (!lofiPlaying || !audioCtx || audioCtx.state !== 'running') return;
                    const vol = (parseInt(document.getElementById('vol-lofi').value, 10) || 65) / 100;
                    if (vol <= 0.01) return;

                    const chord = chords[Math.floor(lofiBeatStep / 4) % chords.length];
                    const beatInBar = lofiBeatStep % 4;
                    const now = audioCtx.currentTime;

                    // Warm electric-piano chord on beat 0
                    if (beatInBar === 0) {
                        chord.forEach((freq, idx) => {
                            const osc = audioCtx.createOscillator();
                            const gain = audioCtx.createGain();
                            osc.type = 'sine';
                            osc.frequency.setValueAtTime(freq, now);
                            gain.gain.setValueAtTime(0.0001, now);
                            gain.gain.exponentialRampToValueAtTime(vol * 0.045, now + 0.06);
                            gain.gain.exponentialRampToValueAtTime(0.0001, now + 1.45);
                            osc.connect(gain);
                            gain.connect(audioCtx.destination);
                            osc.start(now + idx * 0.015);
                            osc.stop(now + 1.5);
                        });
                    }

                    // Soft low-end kick on beats 0 and 2
                    if (beatInBar === 0 || beatInBar === 2) {
                        const kickOsc = audioCtx.createOscillator();
                        const kickGain = audioCtx.createGain();
                        kickOsc.type = 'sine';
                        kickOsc.frequency.setValueAtTime(115, now);
                        kickOsc.frequency.exponentialRampToValueAtTime(42, now + 0.14);
                        kickGain.gain.setValueAtTime(vol * 0.12, now);
                        kickGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.16);
                        kickOsc.connect(kickGain);
                        kickGain.connect(audioCtx.destination);
                        kickOsc.start(now);
                        kickOsc.stop(now + 0.17);
                    }

                    // Soft lo-fi hat/snare pulse on beat 2
                    if (beatInBar === 2) {
                        const snareOsc = audioCtx.createOscillator();
                        const snareGain = audioCtx.createGain();
                        snareOsc.type = 'triangle';
                        snareOsc.frequency.setValueAtTime(210, now);
                        snareGain.gain.setValueAtTime(vol * 0.03, now);
                        snareGain.gain.exponentialRampToValueAtTime(0.0001, now + 0.08);
                        snareOsc.connect(snareGain);
                        snareGain.connect(audioCtx.destination);
                        snareOsc.start(now);
                        snareOsc.stop(now + 0.09);
                    }

                    lofiBeatStep += 1;
                }, 520);
            } catch (_) {
                // Ignore audio error in restricted environments
            }
        }

        function stopLofiPlayback() {
            lofiPlaying = false;
            stopLofiFallbackBeat();
            const audioEl = document.getElementById('lofi-audio-player');
            const ytWrap = document.getElementById('lofi-yt-embed-wrap');
            const ytIframe = document.getElementById('lofi-yt-iframe');
            const playBtn = document.getElementById('lofi-play-btn');

            if (audioEl) {
                audioEl.pause();
            }
            if (ytIframe) {
                ytIframe.src = '';
            }
            if (ytWrap) {
                ytWrap.classList.add('hidden');
            }
            if (playBtn) {
                playBtn.textContent = 'Play Lofi';
            }
        }

        function startLofiPlayback() {
            stopLofiPlayback();
            lofiPlaying = true;
            const playBtn = document.getElementById('lofi-play-btn');
            if (playBtn) playBtn.textContent = 'Stop';

            const vol = (parseInt(document.getElementById('vol-lofi').value, 10) || 65) / 100;
            const audioEl = document.getElementById('lofi-audio-player');
            const ytWrap = document.getElementById('lofi-yt-embed-wrap');
            const ytIframe = document.getElementById('lofi-yt-iframe');

            const customVal = (document.getElementById('lofi-custom-url').value || '').trim();
            const customYtId = extractYouTubeId(customVal);

            if (customYtId) {
                if (ytWrap && ytIframe) {
                    ytWrap.classList.remove('hidden');
                    const originParam = window.location.origin && window.location.origin.startsWith('http')
                        ? '&origin=' + encodeURIComponent(window.location.origin)
                        : '';
                    ytIframe.src = 'https://www.youtube.com/embed/' + encodeURIComponent(customYtId) + '?autoplay=1&rel=0' + originParam;
                }
                setLofiStatus('Playing YouTube lofi stream');
                return;
            }

            if (customVal) {
                audioEl.src = customVal;
                audioEl.volume = vol;
                setLofiStatus('Connecting to custom stream...');
                audioEl.play().then(() => {
                    setLofiStatus('Streaming custom lofi audio');
                }).catch(() => {
                    setLofiStatus('Stream blocked or offline — playing built-in lofi beat');
                    startLofiFallbackBeat();
                });
                return;
            }

            const preset = LOFI_PRESETS[activeLofiKey] || LOFI_PRESETS['chillhop'];
            const originParam = window.location.origin && window.location.origin.startsWith('http')
                ? '&origin=' + encodeURIComponent(window.location.origin)
                : '';
            if (preset.audioUrl) {
                audioEl.src = preset.audioUrl;
                audioEl.volume = vol;
                setLofiStatus('Connecting to ' + preset.label + '...');
                audioEl.play().then(() => {
                    setLofiStatus('Streaming: ' + preset.label);
                }).catch(() => {
                    if (preset.ytId && ytWrap && ytIframe) {
                        ytWrap.classList.remove('hidden');
                        ytIframe.src = 'https://www.youtube.com/embed/' + encodeURIComponent(preset.ytId) + '?autoplay=1&rel=0' + originParam;
                        setLofiStatus('Playing ' + preset.label + ' (YouTube)');
                    } else {
                        setLofiStatus('Offline stream — playing built-in lofi beat');
                        startLofiFallbackBeat();
                    }
                });
            } else if (preset.ytId && ytWrap && ytIframe) {
                ytWrap.classList.remove('hidden');
                ytIframe.src = 'https://www.youtube.com/embed/' + encodeURIComponent(preset.ytId) + '?autoplay=1&rel=0' + originParam;
                setLofiStatus('Playing ' + preset.label);
            } else {
                startLofiFallbackBeat();
                setLofiStatus('Playing built-in lofi beat');
            }
        }

        function toggleLofiPlayer() {
            if (lofiPlaying) {
                stopLofiPlayback();
                setLofiStatus('Paused');
            } else {
                startLofiPlayback();
            }
        }

        function selectLofiStation(stationKey) {
            activeLofiKey = stationKey;
            document.querySelectorAll('.lofi-pill').forEach(pill => {
                pill.classList.toggle('active', pill.getAttribute('data-station') === stationKey);
            });
            const preset = LOFI_PRESETS[stationKey];
            setLofiStatus('Selected: ' + (preset ? preset.label : stationKey));
            if (lofiPlaying) {
                startLofiPlayback();
            }
        }

        function updateLofiVolume() {
            const vol = (parseInt(document.getElementById('vol-lofi').value, 10) || 65) / 100;
            const audioEl = document.getElementById('lofi-audio-player');
            if (audioEl) {
                audioEl.volume = vol;
            }
        }

        // =========================================================================
        // UTILITIES, EVENT BINDINGS & BOOT
        // =========================================================================
        function escapeHtml(str) {
            return String(str)
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;');
        }

        function stripHtml(html) {
            const tmp = document.createElement('div');
            tmp.innerHTML = html || '';
            return tmp.textContent || tmp.innerText || '';
        }

        function bindAllEvents() {
            document.getElementById('tab-notes').addEventListener('click', () => switchView('notes'));
            document.getElementById('tab-cards').addEventListener('click', () => switchView('cards'));

            ['botanical', 'espresso', 'lavender'].forEach(name => {
                const pill = document.getElementById('theme-' + name);
                if (pill) pill.addEventListener('click', () => setTheme(name));
            });

            document.getElementById('btn-new-note').addEventListener('click', createNewNote);
            document.getElementById('btn-first-note').addEventListener('click', createNewNote);
            document.getElementById('note-search').addEventListener('input', renderSidebar);
            document.getElementById('btn-open-folder-modal').addEventListener('click', openFolderModal);

            document.querySelectorAll('.tool-btn[data-cmd]').forEach(btn => {
                btn.addEventListener('click', () => execFormat(btn.getAttribute('data-cmd')));
            });
            document.getElementById('btn-insert-h2').addEventListener('click', insertHeading);
            document.getElementById('btn-wrap-key-term').addEventListener('click', wrapKeyTerm);
            document.getElementById('btn-insert-callout').addEventListener('click', insertCallout);
            document.getElementById('btn-highlight-card').addEventListener('click', turnSelectionIntoCard);
            document.getElementById('btn-delete-note').addEventListener('click', deleteCurrentNote);

            document.getElementById('note-title-field').addEventListener('input', saveCurrentNote);
            document.getElementById('note-folder-select').addEventListener('change', saveCurrentNote);
            document.getElementById('note-tag-input').addEventListener('input', saveCurrentNote);
            document.getElementById('note-content-editor').addEventListener('input', saveCurrentNote);

            document.getElementById('toggle-quiz-btn').addEventListener('click', toggleQuizMode);
            document.getElementById('btn-open-card-modal').addEventListener('click', openCardModal);
            document.getElementById('btn-first-card').addEventListener('click', openCardModal);
            document.getElementById('flashcard-3d').addEventListener('click', flipCard);
            document.getElementById('btn-prev-card').addEventListener('click', prevCard);
            document.getElementById('btn-next-card').addEventListener('click', nextCard);
            document.getElementById('btn-mark-mastered').addEventListener('click', toggleCardMastered);
            document.getElementById('btn-delete-card').addEventListener('click', deleteCurrentCard);
            document.getElementById('btn-reveal-quiz').addEventListener('click', revealQuizAnswer);
            document.getElementById('btn-next-quiz').addEventListener('click', nextQuizQuestion);

            document.querySelectorAll('.preset-btn').forEach(btn => {
                btn.addEventListener('click', () => {
                    const mins = parseInt(btn.getAttribute('data-mins'), 10);
                    setPomoMinutes(mins);
                });
            });
            document.getElementById('btn-custom-set').addEventListener('click', () => applyCustomTimer(false));
            document.getElementById('btn-custom-start').addEventListener('click', () => applyCustomTimer(true));
            document.getElementById('btn-alarm-toggle').addEventListener('click', toggleAlarmEnabled);
            document.getElementById('alarm-style-select').addEventListener('change', (e) => {
                alarmStyle = e.target.value;
                safeSetStorage('lumina_clean_alarm_style', alarmStyle);
                if (alarmActive) {
                    startContinuousAlarm(alarmStyle);
                }
            });
            document.getElementById('btn-test-alarm').addEventListener('click', () => {
                startContinuousAlarm(alarmStyle);
                showToast('Playing ' + alarmStyle + ' alarm — click Stop Alarm to silence');
            });
            document.getElementById('btn-stop-alarm').addEventListener('click', () => {
                stopTimerAlarm();
                showToast('Alarm stopped');
            });
            document.getElementById('pomo-start-btn').addEventListener('click', togglePomo);
            document.getElementById('pomo-reset-btn').addEventListener('click', resetPomo);

            document.getElementById('btn-save-intention').addEventListener('click', saveSessionIntention);
            document.getElementById('btn-clear-intention').addEventListener('click', clearSessionIntention);
            document.getElementById('session-intention-input').addEventListener('keydown', e => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    saveSessionIntention();
                }
            });

            document.getElementById('lofi-play-btn').addEventListener('click', toggleLofiPlayer);
            document.querySelectorAll('.lofi-pill').forEach(pill => {
                pill.addEventListener('click', () => {
                    selectLofiStation(pill.getAttribute('data-station'));
                });
            });
            document.getElementById('lofi-load-url-btn').addEventListener('click', () => {
                const val = (document.getElementById('lofi-custom-url').value || '').trim();
                safeSetStorage('lumina_clean_lofi_url', val);
                startLofiPlayback();
            });
            document.getElementById('lofi-custom-url').addEventListener('keydown', e => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    const val = (document.getElementById('lofi-custom-url').value || '').trim();
                    safeSetStorage('lumina_clean_lofi_url', val);
                    startLofiPlayback();
                }
            });
            document.getElementById('vol-lofi').addEventListener('input', updateLofiVolume);

            document.getElementById('todo-form').addEventListener('submit', addTodoItem);

            document.getElementById('btn-cancel-folder').addEventListener('click', closeFolderModal);
            document.getElementById('btn-confirm-folder').addEventListener('click', confirmCreateFolder);
            document.getElementById('new-folder-name').addEventListener('keydown', e => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    confirmCreateFolder();
                }
            });

            document.getElementById('btn-cancel-card').addEventListener('click', closeCardModal);
            document.getElementById('btn-confirm-card').addEventListener('click', confirmCreateCard);

            document.getElementById('folder-modal').addEventListener('click', e => {
                if (e.target.id === 'folder-modal') closeFolderModal();
            });
            document.getElementById('card-modal').addEventListener('click', e => {
                if (e.target.id === 'card-modal') closeCardModal();
            });
        }

        function dismissLoaderScreen() {
            const loader = document.getElementById('lumina-loader');
            if (!loader) return;
            setTimeout(() => {
                loader.classList.add('fade-out');
                setTimeout(() => {
                    if (loader.parentNode) {
                        loader.parentNode.removeChild(loader);
                    }
                }, 700);
            }, 950);
        }

        function reloadStateFromStorage() {
            currentTheme = safeGetStorage(STORAGE_KEYS.theme, 'botanical');
            folders = JSON.parse(safeGetStorage(STORAGE_KEYS.folders, '[]'));
            notes = JSON.parse(safeGetStorage(STORAGE_KEYS.notes, '[]'));
            flashcards = JSON.parse(safeGetStorage(STORAGE_KEYS.cards, '[]'));
            todos = JSON.parse(safeGetStorage(STORAGE_KEYS.todos, '[]'));
            savedCustomTimer = JSON.parse(safeGetStorage(STORAGE_KEYS.customTimer, '{"mins":15,"secs":0}'));
            savedLofiUrl = safeGetStorage('lumina_clean_lofi_url', '');
            savedIntention = safeGetStorage('lumina_clean_session_intention', '');
            alarmEnabled = safeGetStorage('lumina_clean_alarm_enabled', 'true') !== 'false';
            alarmStyle = safeGetStorage('lumina_clean_alarm_style', 'chime');
            activeNoteId = notes.length > 0 ? notes[0].id : null;
        }

        async function bootApp() {
            await hydrateStorageFromDisk();
            reloadStateFromStorage();
            setTheme(currentTheme);
            updateAlarmUi();
            if (savedCustomTimer && typeof savedCustomTimer.mins === 'number' && typeof savedCustomTimer.secs === 'number') {
                document.getElementById('custom-timer-mins').value = savedCustomTimer.mins;
                document.getElementById('custom-timer-secs').value = savedCustomTimer.secs;
            }
            if (savedLofiUrl) {
                document.getElementById('lofi-custom-url').value = savedLofiUrl;
            }
            renderSessionIntention();
            updateLofiVolume();
            updatePomoDisplay();
            bindAllEvents();
            renderSidebar();
            loadActiveNoteIntoEditor();
            renderFlashcards();
            renderTodos();
            dismissLoaderScreen();
        }

        if (document.readyState === 'loading') {
            window.addEventListener('DOMContentLoaded', bootApp);
        } else {
            bootApp();
        }
    </script>

</body></html>
"""


class _LuminaRequestHandler(BaseHTTPRequestHandler):
    """Serve Lumina, /favicon.ico, and /api/storage over localhost on a consistent port."""

    def do_GET(self):
        if self.path == "/api/storage":
            payload = json.dumps(load_persisted_data(), ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if self.path == "/favicon.ico":
            icon_file = resource_path("lumina.ico")
            if os.path.exists(icon_file):
                with open(icon_file, "rb") as f:
                    icon_bytes = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/x-icon")
                self.send_header("Content-Length", str(len(icon_bytes)))
                self.end_headers()
                self.wfile.write(icon_bytes)
            else:
                self.send_response(204)
                self.end_headers()
            return

        body = html_content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path == "/api/storage":
            try:
                content_len = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(content_len) if content_len > 0 else b"{}"
                updates = json.loads(raw.decode("utf-8"))
                save_persisted_data(updates)
                resp = b'{"ok":true}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(resp)))
                self.end_headers()
                self.wfile.write(resp)
            except Exception:
                self.send_response(400)
                self.end_headers()
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        # Silence console HTTP logs in --noconsole builds
        return


def start_local_server():
    """Start a local HTTP server on a fixed port so browser origin & storage stay identical."""
    server = None
    for port in range(45891, 45910):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), _LuminaRequestHandler)
            break
        except OSError:
            continue
    if server is None:
        server = ThreadingHTTPServer(("127.0.0.1", 0), _LuminaRequestHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return f"http://127.0.0.1:{port}/", server


if __name__ == '__main__':
    configure_windows_app_id()
    icon_file = resource_path("lumina.ico")
    webview_profile_dir = os.path.join(get_app_data_dir(), "WebViewProfile")
    os.makedirs(webview_profile_dir, exist_ok=True)
    local_url, http_server = start_local_server()
    window = webview.create_window(
        'Lumina',
        url=local_url,
        width=1220,
        height=780
    )
    window.events.shown += lambda: apply_windows_window_icon(window, icon_path=icon_file) if False else apply_windows_window_icon(window, icon_file)
    try:
        start_kwargs = {"private_mode": False, "storage_path": webview_profile_dir}
        if os.path.exists(icon_file):
            start_kwargs["icon"] = icon_file
        try:
            webview.start(**start_kwargs)
        except TypeError:
            webview.start()
    finally:
        http_server.shutdown()
