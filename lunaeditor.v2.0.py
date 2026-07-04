import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import tkinter.font as tkFont
import re
import threading
import subprocess
import platform

APP_NAME = "Luna"
APP_VERSION = "2.0.0"
LARGE_FILE_THRESHOLD_BYTES = 5 * 1024 * 1024
APP_CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".Luna")
SESSION_FILE = os.path.join(APP_CONFIG_DIR, "session.ale")

# --- Dark Theme (Permanent) ---
THEME = {
    "BG_MAIN": "#1A1A1A",
    "BG_TEXT": "#0D0D0D",
    "FG_NORM": "#E8E8E8",
    "FG_NEON": "#00FF41",
    "FG_DIM": "#666666",
    "ACCENT": "#FF0055",
    "SELECT_BG": "#2A2A2A",
    "GUTTER_BG": "#161616",
    "GUTTER_FG": "#444444",
    "LINE_HIGHLIGHT": "#1F1F1F",
}

def get_theme(key):
    return THEME[key]

# --- Font Fallback Stack (initialized in Luna.__init__) ---
def get_editor_font(size=11):
    """Returns best available monospace font with fallback chain."""
    font_choices = [
        ("JetBrains Mono", size),
        ("Consolas", size),
        ("Courier New", size),
    ]

    available_fonts = tkFont.families()
    for font_name, font_size in font_choices:
        if font_name in available_fonts:
            return (font_name, font_size)

    return font_choices[-1]  # Fallback to Courier New

# Placeholder - set in Luna.__init__
FONT_EDITOR = ("Courier New", 11)
FONT_GUTTER = ("Courier New", 10)
FONT_MENU = ("Courier New", 9)

# --- File Type Icons/Indicators ---
FILE_ICONS = {
    '.py': '🐍', '.js': '⚡', '.html': '🌐', '.css': '🎨', '.json': '{}',
    '.md': '📝', '.sh': '💻', '.php': '🔗', '.java': '☕', '.go': '🚀',
    '.rs': '⚙️', '.c': 'C', '.cpp': '++', '.cs': '♯', '.sql': '🗄️',
    '.yaml': '⚙️', '.xml': '<>', '.ts': 'TS', '.tsx': 'T', '.vue': '💚',
    '.rb': '💎', '.kt': 'K', '.swift': '🍎', '.txt': '📄', '.toml': '⚒️'
}

def get_file_icon(filename):
    ext = os.path.splitext(filename)[1].lower()
    return FILE_ICONS.get(ext, '📄')

# --- Line Number Gutter ---
class LineNumberGutter(tk.Canvas):
    def __init__(self, parent, editor, scrollbar=None, **kwargs):
        kwargs.setdefault('bg', get_theme("GUTTER_BG"))
        super().__init__(parent, width=50, highlightthickness=0, **kwargs)
        self.editor = editor
        self.scrollbar = scrollbar
        self.editor.bind("<Configure>", self._on_editor_config, add=True)
        self.editor.bind("<MouseWheel>", self._on_scroll, add=True)
        self.editor.bind("<Button-4>", self._on_scroll, add=True)
        self.editor.bind("<Button-5>", self._on_scroll, add=True)
        self.editor.bind("<KeyRelease>", self._on_scroll, add=True)

    def set_scrollbar(self, scrollbar):
        self.scrollbar = scrollbar

    def _on_editor_config(self, event=None):
        self.after(10, self.redraw)

    def _on_scroll(self, event=None):
        self.after(5, self.redraw)

    def redraw(self):
        self.delete("all")
        try:
            line_count = int(self.editor.index(tk.END).split('.')[0])
            char_width = 7
            line_height = 18
            digit_width = char_width * len(str(line_count))
            self.config(width=digit_width + 15)

            visible_line = int(self.editor.index("@0,0").split('.')[0])
            visible_lines = int(self.editor.winfo_height() / line_height) + 2

            for i in range(visible_lines):
                line_num = visible_line + i
                if line_num > line_count:
                    break
                y = (i * line_height) + 5
                color = get_theme("FG_NEON") if line_num == visible_line else get_theme("GUTTER_FG")
                self.create_text(10, y, text=str(line_num), fill=color, font=FONT_GUTTER, anchor="w")
        except:
            pass

# --- Enhanced Syntax Highlighting ---
highlighting_schemes = {
    "python": [
        (r'#.*$', "comment"),
        (r'\b(if|elif|else|for|while|def|class|return|import|from|as|except|finally|raise|with|yield|global|try|pass|break|continue|lambda|async|await)\b', "keyword"),
        (r'\b(True|False|None|self|cls|print|len|str|int|range|list|dict|set|tuple|open|input|enumerate|zip)\b', "builtin"),
        (r'\b(self|cls)\b', "variable"),
        (r'"[^"]*"', "string"),
        (r"'[^']*'", "string"),
        (r'\b\d+\.\d+\b|\b\d+\b', "number"),
        (r'@\w+', "decorator"),
    ],
    "javascript": [
        (r'//.*$', "comment"),
        (r'/\*[\s\S]*?\*/', "comment"),
        (r'\b(function|const|let|var|if|else|for|while|do|switch|case|break|return|import|export|class|extends|async|await|new|this|super|throw|try|catch|finally)\b', "keyword"),
        (r'\b(undefined|null|true|false|console|window|document|Array|Object|String|Number|Promise)\b', "builtin"),
        (r'"[^"]*"', "string"),
        (r"'[^']*'", "string"),
        (r'`[^`]*`', "string"),
        (r'\b\d+\.\d+\b|\b\d+\b', "number"),
        (r'=>', "keyword"),
    ],
    "typescript": [
        (r'//.*$', "comment"),
        (r'/\*[\s\S]*?\*/', "comment"),
        (r'\b(function|const|let|var|if|else|for|while|interface|type|enum|module|namespace|public|private|protected|async|await|class|extends|implements|new|this|super|throw|try|catch|finally)\b', "keyword"),
        (r'\b(undefined|null|true|false|string|number|boolean|any|void|never)\b', "builtin"),
        (r'"[^"]*"', "string"),
        (r"'[^']*'", "string"),
        (r'`[^`]*`', "string"),
        (r'\b\d+\.\d+\b|\b\d+\b', "number"),
    ],
    "java": [
        (r'//.*$', "comment"),
        (r'/\*[\s\S]*?\*/', "comment"),
        (r'\b(public|private|protected|static|final|abstract|synchronized|class|interface|enum|extends|implements|import|package|if|else|for|while|do|switch|case|break|return|new|this|super|throw|try|catch|finally)\b', "keyword"),
        (r'\b(String|int|double|float|boolean|long|short|byte|char|void|Object|System|Thread|ArrayList|HashMap|Exception)\b', "builtin"),
        (r'"[^"]*"', "string"),
        (r"'[^']?'", "string"),
        (r'\b\d+\.\d+\b|\b\d+\b', "number"),
        (r'@[A-Za-z]+', "decorator"),
    ],
    "go": [
        (r'//.*$', "comment"),
        (r'/\*[\s\S]*?\*/', "comment"),
        (r'\b(package|import|func|type|struct|interface|const|var|if|else|for|switch|case|default|break|continue|return|go|defer|select|chan|range|fallthrough)\b', "keyword"),
        (r'\b(string|int|int8|int16|int32|int64|uint|uint8|uint16|uint32|uint64|float32|float64|bool|byte|rune|error|true|false|nil|len|cap|make|new|append|copy|close|delete|complex|real|imag|panic|recover)\b', "builtin"),
        (r'"[^"]*"', "string"),
        (r"`[^`]*`", "string"),
        (r"'[^']?'", "string"),
        (r'\b\d+\.\d+\b|\b\d+\b', "number"),
    ],
    "rust": [
        (r'//.*$', "comment"),
        (r'/\*[\s\S]*?\*/', "comment"),
        (r'\b(fn|let|mut|const|static|struct|enum|trait|impl|mod|use|crate|pub|unsafe|async|await|move|if|else|match|loop|for|while|break|continue|return|where|as|dyn|type)\b', "keyword"),
        (r'\b(String|str|i8|i16|i32|i64|i128|u8|u16|u32|u64|u128|f32|f64|bool|char|Option|Result|Vec|Box|Arc|Mutex)\b', "builtin"),
        (r'"[^"]*"', "string"),
        (r"'[^']?'", "string"),
        (r'r#?"[^"]*"', "string"),
        (r'\b\d+\.\d+\b|\b\d+\b', "number"),
    ],
    "cpp": [
        (r'//.*$', "comment"),
        (r'/\*[\s\S]*?\*/', "comment"),
        (r'\b(if|else|for|while|do|switch|case|break|continue|return|class|struct|union|enum|public|private|protected|virtual|const|static|void|int|float|double|char|bool|nullptr|new|delete|namespace|using|template|typename|inline)\b', "keyword"),
        (r'\b(std|cout|cin|endl|string|vector|map|set|queue|stack|pair|unique_ptr|shared_ptr)\b', "builtin"),
        (r'"[^"]*"', "string"),
        (r"'[^']*'", "string"),
        (r'\b\d+\.\d+\b|\b\d+\b', "number"),
    ],
    "csharp": [
        (r'//.*$', "comment"),
        (r'/\*[\s\S]*?\*/', "comment"),
        (r'\b(public|private|protected|internal|static|readonly|const|class|struct|interface|enum|namespace|using|new|virtual|override|abstract|sealed|partial|async|await|if|else|for|foreach|while|do|switch|case|break|continue|return|throw|try|catch|finally)\b', "keyword"),
        (r'\b(string|int|double|float|bool|byte|char|decimal|long|object|dynamic|var|void|List|Dictionary|Array|Task|Func|Action)\b', "builtin"),
        (r'"[^"]*"', "string"),
        (r"'[^']*'", "string"),
        (r'\b\d+\.\d+\b|\b\d+\b', "number"),
    ],
    "sql": [
        (r'--.*$', "comment"),
        (r'/\*[\s\S]*?\*/', "comment"),
        (r'\b(SELECT|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|TABLE|DATABASE|VIEW|INDEX|FROM|WHERE|JOIN|LEFT|RIGHT|INNER|OUTER|ON|GROUP|BY|ORDER|HAVING|LIMIT|OFFSET|DISTINCT|AND|OR|NOT|IN|EXISTS|BETWEEN|LIKE|IS|NULL|AS|WITH)\b', "keyword"),
        (r'\b(COUNT|SUM|AVG|MIN|MAX|CAST|CONVERT|ISNULL|COALESCE|ROW_NUMBER|RANK|DENSE_RANK|LAG|LEAD)\b', "builtin"),
        (r"'[^']*'", "string"),
        (r'\b\d+\.\d+\b|\b\d+\b', "number"),
    ],
    "json": [
        (r'"[^"]*"(?=\s*:)', "variable"),
        (r'"[^"]*"', "string"),
        (r'\b(true|false|null)\b', "keyword"),
        (r'-?\d+\.\d+|-?\d+', "number"),
    ],
    "yaml": [
        (r'#.*$', "comment"),
        (r'^[\w-]+(?=:)', "variable"),
        (r'"[^"]*"', "string"),
        (r"'[^']*'", "string"),
        (r'\b(true|false|null|yes|no)\b', "keyword"),
        (r'-\s+', "keyword"),
    ],
    "xml": [
        (r'<!--[\s\S]*?-->', "comment"),
        (r'<\?[\s\S]*?\?>', "keyword"),
        (r'<[^>]+>', "tag"),
        (r'"[^"]*"', "string"),
        (r"'[^']*'", "string"),
    ],
    "html": [
        (r'<(html|body|head|title|main|section|article|nav|header|footer)\b[^>]*>', "html_structural"),
        (r'<(h[1-6]|div|span|p|a|ul|ol|li)\b[^>]*>', "html_block"),
        (r'<(img|input|button|form|video|audio|canvas)\b[^>]*>', "html_media"),
        (r'<[^>]+>', "tag"),
        (r'class="[^"]+"', "attribute"),
        (r'id="[^"]+"', "id_name"),
        (r'"[^"]*"', "string"),
    ],
    "css": [
        (r'@(media|import|keyframes|font-face)\b', "keyword"),
        (r'\b(color|background-color|margin|padding|border|width|height|display|float|position|top|left|right|bottom|font-size|font-weight|text-align|line-height|box-shadow|text-shadow|transform|transition|animation)\b', "css_property"),
        (r'\b\d+(px|em|rem|vw|vh|%|s|ms)\b', "css_value"),
        (r'#([0-9a-fA-F]{3,8})', "css_hex"),
        (r'\.[a-zA-Z0-9_-]+', "class_name"),
        (r'#[a-zA-Z0-9_-]+', "id_name"),
        (r'/\*.*?\*/', "comment"),
    ],
    "bash": [
        (r'#.*$', "comment"),
        (r'^#!\s*/?(?:usr/)?bin/(?:env\s+)?\w+', "shebang"),
        (r'\b(if|then|else|elif|fi|for|do|done|while|function|export|return|case|esac|in|select|break|continue)\b', "keyword"),
        (r'\$\([^\)]*\)', "command_sub"),
        (r'\$\{?[a-zA-Z0-9_]+\}?', "variable"),
        (r'".*?"', "string"),
        (r"'.*?'", "string"),
        (r'\b(ls|grep|awk|sed|find|curl|wget|chmod|chown|mkdir|rmdir|cp|mv|rm|cat|echo|source|exit|ping|ssh|scp|ftp|tar|gzip|unzip|df|du|ps|kill|top|htop|netstat|iptables|systemctl|journalctl|sudo|apt|yum|dnf|git|man|whereis)\b', "bash_utility"),
    ],
    "markdown": [
        (r'^# .*$', "header1"),
        (r'^## .*$', "header2"),
        (r'^### .*$', "header3"),
        (r'\*\*.*?\*\*', "bold"),
        (r'\*.*?\*', "italic"),
        (r'\[.*?\]\(.*?\)', "link"),
        (r'```[\s\S]*?```', "code_block"),
    ],
    "php": [
        (r'<\?php', "tag"),
        (r'\?>', "tag"),
        (r'\b(function|class|if|else|elseif|endif|for|foreach|while|do|switch|case|break|continue|return|try|catch|namespace|use|public|private|protected|static)\b', "keyword"),
        (r'(\$[a-zA-Z0-9_]+)', "variable"),
        (r'".*?"', "string"),
        (r"'.*?'", "string"),
        (r'//.*$', "comment"),
        (r'/\*.*?\*/', "comment"),
    ],
    "text": [(r'.*', "text")],
}

file_extension_to_language = {
    '.py': 'python', '.js': 'javascript', '.ts': 'typescript', '.tsx': 'typescript',
    '.java': 'java', '.go': 'go', '.rs': 'rust', '.cpp': 'cpp', '.c': 'cpp',
    '.cs': 'csharp', '.sql': 'sql', '.json': 'json', '.yaml': 'yaml', '.yml': 'yaml',
    '.xml': 'xml', '.html': 'html', '.css': 'css', '.sh': 'bash', '.md': 'markdown',
    '.php': 'php', '.txt': 'text', '.toml': 'yaml',
}

# --- Ghost View: Tab for large files ---
class GhostViewTab(tk.Frame):
    def __init__(self, master, file_path, status_callback, **kwargs):
        super().__init__(master, bg=get_theme("BG_MAIN"), **kwargs)
        self.file_path = file_path
        self.status_callback = status_callback
        self.line_map = [0]
        self.is_indexing = True

        self.text_widget = tk.Text(self, wrap=tk.NONE, undo=False, font=FONT_EDITOR,
                                   bg=get_theme("BG_TEXT"), fg=get_theme("FG_NORM"),
                                   insertbackground=get_theme("FG_NEON"), selectbackground=get_theme("SELECT_BG"))
        self.vscroll = tk.Scrollbar(self, command=self._on_scroll)

        self.text_widget.config(yscrollcommand=self.vscroll.set)

        self.vscroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.text_widget.insert("1.0", f"Opening large file: {os.path.basename(file_path)}\n\nIndexing lines...")
        self.text_widget.config(state="disabled")

        threading.Thread(target=self._build_line_map, daemon=True).start()

    def _build_line_map(self):
        try:
            with open(self.file_path, 'rb') as f:
                while f.readline():
                    self.line_map.append(f.tell())
            self.is_indexing = False
            self.master.after(0, self._initial_load)
        except Exception as e:
            self.master.after(0, lambda: self.text_widget.config(state="normal"))
            self.master.after(0, lambda: self.text_widget.delete("1.0", tk.END))
            self.master.after(0, lambda: self.text_widget.insert("1.0", f"Could not read file:\n{e}"))
            self.master.after(0, lambda: self.text_widget.config(state="disabled"))

    def _initial_load(self):
        self.status_callback(f"Opened {os.path.basename(self.file_path)} in Read-Only mode ({len(self.line_map)} lines).")
        self.display_chunk(0)
        self.vscroll.config(command=self._on_scroll)

    def display_chunk(self, first_line):
        if self.is_indexing or first_line >= len(self.line_map):
            return

        lines_to_display = 400
        last_line = min(first_line + lines_to_display, len(self.line_map) - 1)

        content = ""
        try:
            with open(self.file_path, 'r', encoding='utf-8', errors='replace') as f:
                f.seek(self.line_map[first_line])
                for i in range(last_line - first_line):
                    content += f.readline()
        except Exception as e:
            content = f"Error reading file segment: {e}"

        self.text_widget.config(state="normal")
        self.text_widget.delete("1.0", tk.END)
        self.text_widget.insert("1.0", content)
        self.text_widget.config(state="disabled")

    def _on_scroll(self, action, *args):
        if action == "scroll":
            current_top_line = int(self.text_widget.index("@0,0").split('.')[0]) - 1
            if args[0] == "1":
                self.display_chunk(current_top_line + 20)
            elif args[0] == "-1":
                self.display_chunk(max(0, current_top_line - 20))
        self.text_widget.yview(action, *args)

    def is_ghost(self):
        return True

# --- Main Editor Class ---
class Luna:
    def __init__(self, master):
        global FONT_EDITOR, FONT_GUTTER, FONT_MENU

        self.master = master
        master.title(f"{APP_NAME} {APP_VERSION}")
        master.geometry("1400x800")
        master.protocol("WM_DELETE_WINDOW", self._on_closing)
        master.config(bg=get_theme("BG_MAIN"))

        # Initialize fonts now that root window exists
        FONT_EDITOR = get_editor_font(11)
        FONT_GUTTER = get_editor_font(10)
        FONT_MENU = get_editor_font(9)

        self._set_dark_titlebar()
        self._apply_ttk_theme()

        self.language = tk.StringVar(master)
        self.language.set("text")
        self.auto_indent_var = tk.BooleanVar(value=True)

        self.main_paned_window = tk.PanedWindow(master, orient=tk.HORIZONTAL, sashrelief=tk.RAISED, bg=get_theme("BG_MAIN"))
        self.main_paned_window.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        self.main_container = tk.Frame(self.main_paned_window, bg=get_theme("BG_MAIN"))
        self.main_paned_window.add(self.main_container, stretch="always")
        self.main_container.grid_rowconfigure(1, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        self.find_replace_frame = tk.Frame(self.main_container, bd=1, relief=tk.RAISED, bg=get_theme("BG_MAIN"))
        self.find_replace_visible = False
        self._create_find_replace_elements()

        self.notebook = ttk.Notebook(self.main_container)
        self.notebook.grid(row=1, column=0, sticky="nsew")
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self._new_file()

        self._typing_timer = None
        self._debounce_delay = 200
        self.find_start_index = "1.0"

        self._create_menus()

        self.status_bar = tk.Label(master, text="Ready", bd=1, relief=tk.SUNKEN, anchor=tk.W,
                                    bg=get_theme("BG_MAIN"), fg=get_theme("FG_NEON"), font=FONT_MENU)
        self.status_bar.pack(fill="x", side=tk.BOTTOM)

        self._restore_session()

        self.master.bind('<Control-f>', self._toggle_find_replace)
        self.master.bind('<Control-r>', self._run_code)
        self.master.bind('<Control-n>', lambda e: self._new_file())
        self.master.bind('<Control-w>', lambda e: self._close_current_tab())
        self.master.bind('<Control-q>', lambda e: self._on_closing())
        self.master.bind('<Control-Prior>', lambda e: self._cycle_tabs_directional(-1))
        self.master.bind('<Control-Next>', lambda e: self._cycle_tabs_directional(1))
        self.master.bind('<Control-Tab>', self._cycle_tabs)

    def _set_dark_titlebar(self):
        if platform.system() == "Windows":
            try:
                import ctypes
                self.master.update()
                DWMWA_USE_IMMERSIVE_DARK_MODE = 20
                set_window_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
                get_parent = ctypes.windll.user32.GetParent
                hwnd = get_parent(self.master.winfo_id())
                rendering_policy = ctypes.c_int(2)
                set_window_attribute(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, ctypes.byref(rendering_policy), ctypes.sizeof(rendering_policy))
            except Exception:
                pass

    def _apply_ttk_theme(self):
        style = ttk.Style()
        style.theme_use('default')
        style.configure("TNotebook", background=get_theme("BG_MAIN"), borderwidth=0)
        style.configure("TNotebook.Tab", background=get_theme("BG_MAIN"), foreground=get_theme("FG_DIM"),
                        padding=[15, 5], borderwidth=1, lightcolor=get_theme("BG_MAIN"), darkcolor=get_theme("BG_MAIN"))
        style.map("TNotebook.Tab", background=[("selected", get_theme("BG_TEXT"))],
                  foreground=[("selected", get_theme("FG_NEON"))])

    def update_status_bar(self, text):
        self.master.after(0, lambda: self.status_bar.config(text=text))

    def _save_session(self):
        open_files = []
        try:
            for tab_id in self.notebook.tabs():
                frame = self.notebook.nametowidget(tab_id)
                file_path = getattr(frame, 'current_file', None) or getattr(frame, 'file_path', None)
                if file_path and os.path.exists(file_path):
                    open_files.append(file_path)

            if open_files:
                os.makedirs(APP_CONFIG_DIR, exist_ok=True)
                with open(SESSION_FILE, "w", encoding="utf-8") as f:
                    f.write("\n".join(open_files))
            elif os.path.exists(SESSION_FILE):
                os.remove(SESSION_FILE)
        except Exception:
            pass

    def _restore_session(self):
        try:
            if not os.path.exists(SESSION_FILE):
                return
            with open(SESSION_FILE, "r", encoding="utf-8") as f:
                files_to_open = [line.strip() for line in f if line.strip()]
            if not files_to_open:
                return
            for file_path in files_to_open:
                if os.path.exists(file_path):
                    self._open_file(file_path)
        except Exception as e:
            self.update_status_bar(f"Could not restore session: {e}")

    def _create_menus(self):
        menu_cfg = {"bg": get_theme("BG_MAIN"), "fg": get_theme("FG_NORM"), "selectcolor": get_theme("ACCENT"),
                    "activebackground": get_theme("SELECT_BG"), "activeforeground": get_theme("FG_NEON")}
        self.menubar = tk.Menu(self.master, **menu_cfg)
        self.master.config(menu=self.menubar)

        self.file_menu = tk.Menu(self.menubar, tearoff=0, **menu_cfg)
        self.menubar.add_cascade(label="File", menu=self.file_menu)
        self.file_menu.add_command(label="New", command=self._new_file, accelerator="Ctrl+N")
        self.file_menu.add_command(label="Open...", command=self._open_file, accelerator="Ctrl+O")
        self.file_menu.add_command(label="Save", command=self._save_file, accelerator="Ctrl+S")
        self.file_menu.add_command(label="Save as...", command=self._save_file_as)
        self.file_menu.add_separator()
        self.file_menu.add_command(label="Close Tab", command=self._close_current_tab, accelerator="Ctrl+W")
        self.file_menu.add_command(label="Run", command=self._run_code, accelerator="Ctrl+R")
        self.file_menu.add_separator()
        self.file_menu.add_command(label="Quit", command=self._on_closing, accelerator="Ctrl+Q")

        self.edit_menu = tk.Menu(self.menubar, tearoff=0, **menu_cfg)
        self.menubar.add_cascade(label="Edit", menu=self.edit_menu)
        self.edit_menu.add_command(label="Undo", command=lambda: self._get_active_editor().edit_undo() if self._get_active_editor() else None, accelerator="Ctrl+Z")
        self.edit_menu.add_command(label="Redo", command=lambda: self._get_active_editor().edit_redo() if self._get_active_editor() else None, accelerator="Ctrl+Y")
        self.edit_menu.add_separator()
        self.edit_menu.add_command(label="Cut", command=lambda: self._get_active_editor().event_generate("<<Cut>>") if self._get_active_editor() else None, accelerator="Ctrl+X")
        self.edit_menu.add_command(label="Copy", command=lambda: self._get_active_editor().event_generate("<<Copy>>") if self._get_active_editor() else None, accelerator="Ctrl+C")
        self.edit_menu.add_command(label="Paste", command=lambda: self._get_active_editor().event_generate("<<Paste>>") if self._get_active_editor() else None, accelerator="Ctrl+V")
        self.edit_menu.add_command(label="Select All", command=lambda: self._get_active_editor().tag_add("sel", "1.0", tk.END) if self._get_active_editor() else None, accelerator="Ctrl+A")
        self.edit_menu.add_separator()
        self.edit_menu.add_command(label="Find/Replace", command=self._toggle_find_replace, accelerator="Ctrl+F")
        self.edit_menu.add_separator()
        self.edit_menu.add_checkbutton(label="Auto-Indent on Return", variable=self.auto_indent_var)

        self.master.bind("<Control-o>", lambda e: self._open_file())
        self.master.bind("<Control-s>", lambda e: self._save_file())

        language_menu = tk.Menu(self.menubar, tearoff=0, **menu_cfg)
        self.menubar.add_cascade(label="Language", menu=language_menu)
        for lang in sorted(highlighting_schemes.keys()):
            language_menu.add_radiobutton(label=lang.capitalize(), variable=self.language, value=lang, command=self._apply_highlighting)

    def _on_tab_changed(self, event):
        self._update_title()
        self._on_idle()
        self._configure_tags()

        editor = self._get_active_editor()
        if editor and not (hasattr(editor, 'is_ghost') and editor.is_ghost()):
            self.master.after(50, editor.focus_set)

    def _cycle_tabs_directional(self, direction):
        if not self.notebook.tabs():
            return
        num_tabs = self.notebook.index('end')
        current_index = self.notebook.index(self.notebook.select())
        new_index = (current_index + direction + num_tabs) % num_tabs
        self.notebook.select(new_index)

    def _cycle_tabs(self, event):
        self._cycle_tabs_directional(1)
        return "break"

    def _close_current_tab(self, event=None):
        if not self.notebook.winfo_children():
            return
        tab_id = self.notebook.select()
        frame = self.notebook.nametowidget(tab_id)
        if not (hasattr(frame, 'is_ghost') and frame.is_ghost()):
            if frame.text_widget.edit_modified():
                if messagebox.askyesno("Save", "Save changes before closing?"):
                    if not self._save_file():
                        return
                else:
                    self.notebook.forget(tab_id)
                    if not self.notebook.winfo_children():
                        self._new_file()
                    return
        self.notebook.forget(tab_id)
        if not self.notebook.winfo_children():
            self._new_file()

    def _get_active_editor(self):
        try:
            if not self.notebook.tabs():
                return None
            tab_id = self.notebook.select()
            if not tab_id:
                return None
            frame = self.notebook.nametowidget(tab_id)
            if hasattr(frame, 'is_ghost') and frame.is_ghost():
                return frame
            return frame.text_widget
        except:
            return None

    def _get_active_file_id(self):
        try:
            if not self.notebook.tabs():
                return None
            tab_id = self.notebook.select()
            if not tab_id:
                return None
            frame = self.notebook.nametowidget(tab_id)
            return getattr(frame, 'current_file', None) or getattr(frame, 'file_path', None)
        except:
            return None

    def _set_active_file_id(self, file_path):
        try:
            tab_id = self.notebook.select()
            if not tab_id:
                return
            frame = self.notebook.nametowidget(tab_id)
            frame.current_file = file_path
        except:
            pass

    def _update_title(self, event=None):
        file_path = self._get_active_file_id()
        title = os.path.basename(file_path) if file_path else "Untitled"
        editor = self._get_active_editor()
        if editor and not (hasattr(editor, 'is_ghost') and editor.is_ghost()) and editor.edit_modified():
            title += "*"
        self.master.title(f"{APP_NAME} {APP_VERSION} - {title}")

    def _run_code(self, event=None):
        file = self._get_active_file_id()
        if not file or not os.path.exists(file):
            messagebox.showwarning("Run Error", "File must be saved first.")
            return

        ext = os.path.splitext(file)[1].lower()
        cmd = None

        try:
            if ext == '.py':
                cmd = ['python', file]
            elif ext in ['.sh', '.bash']:
                cmd = ['bash', file]
            elif ext == '.ps1':
                cmd = ['powershell.exe', '-ExecutionPolicy', 'Bypass', '-File', file]
            elif ext == '.js':
                cmd = ['node', file]
            elif ext == '.ts':
                cmd = ['ts-node', file]
            elif ext == '.java':
                cmd = ['java', os.path.splitext(file)[0]]
            elif ext == '.go':
                cmd = ['go', 'run', file]
            elif ext == '.rs':
                cmd = ['cargo', 'run', '--manifest-path', file]
            elif ext == '.rb':
                cmd = ['ruby', file]
            elif ext == '.php':
                cmd = ['php', file]
            elif ext == '.cpp' or ext == '.c':
                cmd = ['gcc', file, '-o', os.path.splitext(file)[0], '&&', os.path.splitext(file)[0]]

            if cmd:
                subprocess.Popen(cmd)
                self.update_status_bar(f"Executing: {ext} {os.path.basename(file)}")
            else:
                messagebox.showinfo("Run", f"No run command available for {ext} files.")
        except Exception as e:
            messagebox.showerror("Run Error", f"Could not execute file:\n{str(e)}")

    def _create_find_replace_elements(self):
        lbl_cfg = {"bg": get_theme("BG_MAIN"), "fg": get_theme("FG_NEON"), "font": FONT_MENU}
        tk.Label(self.find_replace_frame, text="Find:", **lbl_cfg).pack(side=tk.LEFT, padx=(5, 0), pady=5)
        self.find_entry = tk.Entry(self.find_replace_frame, width=30, bg=get_theme("BG_TEXT"), fg=get_theme("FG_NORM"),
                                    insertbackground=get_theme("FG_NEON"))
        self.find_entry.pack(side=tk.LEFT, padx=(0, 5), pady=5)
        self.find_entry.bind('<Return>', lambda e: self._find_text())
        tk.Label(self.find_replace_frame, text="Replace:", **lbl_cfg).pack(side=tk.LEFT, padx=(5, 0), pady=5)
        self.replace_entry = tk.Entry(self.find_replace_frame, width=30, bg=get_theme("BG_TEXT"), fg=get_theme("FG_NORM"),
                                       insertbackground=get_theme("FG_NEON"))
        self.replace_entry.pack(side=tk.LEFT, padx=(0, 10), pady=5)

        btn_cfg = {"bg": "#333333", "fg": get_theme("FG_NEON"), "activebackground": get_theme("BG_TEXT"),
                   "activeforeground": get_theme("ACCENT"), "relief": tk.FLAT}
        self.find_button = tk.Button(self.find_replace_frame, text="Find Next", command=self._find_text, **btn_cfg)
        self.find_button.pack(side=tk.LEFT, padx=5, pady=5)
        self.replace_button = tk.Button(self.find_replace_frame, text="Replace", command=self._replace_text,
                                         state=tk.DISABLED, **btn_cfg)
        self.replace_button.pack(side=tk.LEFT, padx=5, pady=5)

        self.find_entry.bind('<KeyRelease>', self._update_find_replace_buttons)
        self.replace_entry.bind('<KeyRelease>', self._update_find_replace_buttons)
        tk.Button(self.find_replace_frame, text="✕", command=self._toggle_find_replace, bg=get_theme("ACCENT"),
                  fg=get_theme("FG_NORM"), relief=tk.FLAT, font=("Arial", 10)).pack(side=tk.RIGHT, padx=5, pady=5)

    def _update_find_replace_buttons(self, event=None):
        state = tk.NORMAL if self.find_entry.get().strip() else tk.DISABLED
        self.find_button.config(state=state)
        self.replace_button.config(state=state)

    def _toggle_find_replace(self, event=None):
        editor = self._get_active_editor()
        if not editor or (hasattr(editor, 'is_ghost') and editor.is_ghost()):
            return
        if self.find_replace_visible:
            self.find_replace_frame.grid_forget()
            editor.tag_remove("found_match", "1.0", tk.END)
            self.find_replace_visible = False
            self.find_start_index = "1.0"
        else:
            self.find_replace_frame.grid(row=0, column=0, sticky="ew")
            self.find_replace_visible = True
            self.find_entry.focus_set()
            self._update_find_replace_buttons()

    def _find_text(self, event=None):
        editor = self._get_active_editor()
        if not editor:
            return
        term = self.find_entry.get()
        if not term:
            return
        editor.tag_remove("found_match", "1.0", tk.END)
        count = tk.StringVar()
        idx = editor.search(term, self.find_start_index, tk.END, count=count, nocase=True)
        if idx:
            end = f"{idx}+{count.get()}c"
            editor.tag_add("found_match", idx, end)
            editor.tag_add("sel", idx, end)
            editor.see(idx)
            self.find_start_index = end
        else:
            self.find_start_index = "1.0"

    def _replace_text(self):
        editor = self._get_active_editor()
        if not editor:
            return
        try:
            ranges = editor.tag_ranges("found_match")
            if not ranges:
                return
            start, end = ranges[0], ranges[1]
            editor.delete(start, end)
            editor.insert(start, self.replace_entry.get())
            editor.tag_remove("found_match", start, end)
            self.find_start_index = editor.index(f"{start}+{len(self.replace_entry.get())}c")
            self._find_text()
        except:
            pass

    def _on_text_modified(self, event=None):
        self._update_title()

    def _debounced_key_release(self, event=None):
        editor = self._get_active_editor()
        if not editor or (hasattr(editor, 'is_ghost') and editor.is_ghost()):
            return
        self._update_cursor_position()
        self._highlight_matching_brackets()
        if self._typing_timer:
            self.master.after_cancel(self._typing_timer)
        self._typing_timer = self.master.after(self._debounce_delay, self._on_idle)

    def _perform_silent_edit(self, editor, edit_function):
        if not editor or (hasattr(editor, 'is_ghost') and editor.is_ghost()):
            return
        was_modified = editor.edit_modified()
        edit_function(editor)
        editor.edit_modified(was_modified)

    def _on_idle(self):
        editor = self._get_active_editor()
        if not editor or (hasattr(editor, 'is_ghost') and editor.is_ghost()):
            return
        self._perform_silent_edit(editor, self._apply_highlighting)
        self._typing_timer = None

    def _update_cursor_position(self, event=None):
        editor = self._get_active_editor()
        if not editor or (hasattr(editor, 'is_ghost') and editor.is_ghost()):
            return
        try:
            line, col = editor.index(tk.INSERT).split('.')
            total_lines = int(editor.index(tk.END).split('.')[0]) - 1
            self.update_status_bar(f"Line: {line}/{total_lines} | Column: {int(col) + 1}")
        except:
            self.update_status_bar("Ready")

    def _auto_indent(self, event):
        if not self.auto_indent_var.get():
            return None
        editor = event.widget
        if hasattr(editor, 'is_ghost') and editor.is_ghost():
            return None

        line_idx = editor.index("insert linestart")
        line_text = editor.get(line_idx, "insert")

        match = re.match(r'^([ \t]+)', line_text)
        whitespace = match.group(1) if match else ""

        editor.insert("insert", "\n" + whitespace)
        self._update_cursor_position()
        return "break"

    def _highlight_matching_brackets(self, event=None):
        editor = self._get_active_editor()
        if not editor or (hasattr(editor, 'is_ghost') and editor.is_ghost()):
            return
        editor.tag_remove("bracket_match", "1.0", tk.END)
        idx = editor.index(tk.INSERT)

        char = editor.get(f"{idx}-1c", idx)
        offset = "-1c"

        if not char or char not in "()[]{}":
            char = editor.get(idx, f"{idx}+1c")
            offset = "+0c"

        if char and char in "()[]{}":
            pairs = {"(": ")", ")": "(", "[": "]", "]": "[", "{": "}", "}": "{"}
            direction = "+1c" if char in "([{" else "-1c"
            stop = tk.END if char in "([{" else "1.0"
            backwards = char in ")]}"
            search_start = f"{idx}{offset}{direction}"

            match_idx = editor.search(pairs[char], search_start, stopindex=stop, backwards=backwards)
            if match_idx:
                editor.tag_add("bracket_match", f"{idx}{offset}", f"{idx}{offset}+1c")
                editor.tag_add("bracket_match", match_idx, f"{match_idx}+1c")

    def _configure_tags(self):
        editor = self._get_active_editor()
        if not editor:
            return
        if hasattr(editor, 'is_ghost') and editor.is_ghost():
            editor = editor.text_widget

        common_font = FONT_EDITOR
        try:
            editor.tag_configure("comment", foreground="#888888", font=(common_font[0], common_font[1], "italic"))
            editor.tag_configure("bold", font=(common_font[0], common_font[1], "bold"))
            editor.tag_configure("italic", font=(common_font[0], common_font[1], "italic"))
            editor.tag_configure("header1", foreground="#FF6B6B", font=(common_font[0], 14, "bold"))
            editor.tag_configure("header2", foreground="#FFA94D", font=(common_font[0], 12, "bold"))
            editor.tag_configure("header3", foreground="#FFD43B", font=(common_font[0], 11, "bold"))
            editor.tag_configure("code_block", foreground="#A78BFA", background=get_theme("GUTTER_BG"))
        except tk.TclError:
            pass

        tags = {
            "tag": "#32CD32",
            "attribute": "#00CED1",
            "id_name": "#DA70D6",
            "class_name": "#FFA500",
            "keyword": get_theme("ACCENT"),
            "variable": get_theme("FG_NEON"),
            "string": "#FFD700",
            "link": ("#1E90FF", True),
            "block": "#90EE90",
            "builtin": "#00CED1",
            "number": "#1E90FF",
            "decorator": "#9D4EDD",
            "text": get_theme("FG_NORM"),
            "found_match": None,
            "bracket_match": None,
            "command_sub": "#1E90FF",
            "html_structural": "#FF6B9D",
            "html_block": "#C06C84",
            "html_media": "#6A4C93",
            "css_property": "#1982C4",
            "css_value": "#8AC926",
            "css_hex": "#FF006E",
            "bash_utility": "#0077B6",
            "shebang": "#888888",
        }

        for name, style in tags.items():
            opts = {}
            if isinstance(style, tuple):
                opts['foreground'] = style[0]
                if style[1]:
                    opts['underline'] = True
            else:
                if name == "found_match":
                    opts['background'] = get_theme("ACCENT")
                    opts['foreground'] = get_theme("FG_NORM")
                elif name == "bracket_match":
                    opts['background'] = get_theme("ACCENT")
                    opts['foreground'] = get_theme("FG_NORM")
                else:
                    opts['foreground'] = style
            editor.tag_configure(name, **opts)

    def _apply_highlighting(self, editor=None):
        if editor is None:
            editor = self._get_active_editor()
        if not editor or (hasattr(editor, 'is_ghost') and editor.is_ghost()):
            return

        lang = self.language.get()
        scheme = highlighting_schemes.get(lang, highlighting_schemes["text"])
        for tag in editor.tag_names():
            if tag not in ["sel", "insert", "url_link", "found_match", "bracket_match"]:
                editor.tag_remove(tag, "1.0", tk.END)
        content = editor.get("1.0", tk.END)
        for pattern, tag_name in scheme:
            if pattern:
                try:
                    for m in re.finditer(pattern, content, re.MULTILINE):
                        editor.tag_add(tag_name, f"1.0+{m.start()}c", f"1.0+{m.end()}c")
                except re.error:
                    continue

    def _create_editor_widgets(self, parent_frame):
        # Container for gutter and editor
        editor_container = tk.Frame(parent_frame, bg=get_theme("BG_MAIN"))
        editor_container.pack(fill=tk.BOTH, expand=True)

        editor = tk.Text(editor_container, wrap=tk.WORD, undo=True, font=FONT_EDITOR,
                         bg=get_theme("BG_TEXT"), fg=get_theme("FG_NORM"),
                         insertbackground=get_theme("FG_NEON"), selectbackground=get_theme("SELECT_BG"),
                         padx=10, pady=5)

        vscroll = tk.Scrollbar(editor_container, command=editor.yview)
        editor.config(yscrollcommand=vscroll.set)

        gutter = LineNumberGutter(editor_container, editor, bg=get_theme("GUTTER_BG"))
        gutter.set_scrollbar(vscroll)

        gutter.pack(side=tk.LEFT, fill=tk.Y)
        editor.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        vscroll.pack(side=tk.RIGHT, fill=tk.Y)

        editor.bind("<KeyRelease>", self._debounced_key_release)
        editor.bind("<ButtonRelease-1>", self._update_cursor_position)
        editor.bind("<<Modified>>", self._on_text_modified)
        editor.bind("<Return>", self._auto_indent)

        editor.gutter = gutter

        # Trigger gutter redraw on scrollbar movement
        def on_vscroll(*args):
            editor.yview(*args)
            gutter.redraw()

        vscroll.config(command=on_vscroll)

        return editor

    def _new_file(self, event=None):
        frame = tk.Frame(self.notebook, bg=get_theme("BG_MAIN"))
        text_widget = self._create_editor_widgets(frame)
        frame.text_widget = text_widget
        frame.current_file = None
        self.notebook.add(frame, text="Untitled")
        self.master.update_idletasks()
        self.notebook.select(frame)
        self.master.after(50, text_widget.focus_set)
        text_widget.edit_modified(False)
        self._on_idle()
        self._configure_tags()

    def _open_file(self, file_path=None, event=None):
        if file_path is None:
            file_path = filedialog.askopenfilename()
        if not file_path:
            return

        try:
            file_size = os.path.getsize(file_path)
            if file_size > LARGE_FILE_THRESHOLD_BYTES:
                tab_title = os.path.basename(file_path)
                ghost_tab = GhostViewTab(self.notebook, file_path, self.update_status_bar)
                self.notebook.add(ghost_tab, text=f"👻 {tab_title}")
                self.master.update_idletasks()
                self.notebook.select(ghost_tab)
                self._on_tab_changed(None)
                return

            lang = file_extension_to_language.get(os.path.splitext(file_path)[1].lower(), 'text')
            self.language.set(lang)
            with open(file_path, "r", encoding="utf-8", errors='replace') as f:
                content = f.read()

            active_editor = self._get_active_editor()
            is_ghost = hasattr(active_editor, 'is_ghost') and active_editor.is_ghost()

            if active_editor and not is_ghost and not self._get_active_file_id() and not active_editor.get("1.0", tk.END).strip():
                active_editor.delete("1.0", tk.END)
                active_editor.insert("1.0", content)
                self._set_active_file_id(file_path)
                icon = get_file_icon(file_path)
                self.notebook.tab(self.notebook.select(), text=f"{icon} {os.path.basename(file_path)}")
                self.master.after(10, active_editor.focus_set)
                active_editor.edit_modified(False)
            else:
                frame = tk.Frame(self.notebook, bg=get_theme("BG_MAIN"))
                text_widget = self._create_editor_widgets(frame)
                text_widget.insert("1.0", content)
                frame.text_widget = text_widget
                frame.current_file = file_path
                icon = get_file_icon(file_path)
                self.notebook.add(frame, text=f"{icon} {os.path.basename(file_path)}")
                self.master.update_idletasks()
                self.notebook.select(frame)
                self.master.after(50, text_widget.focus_set)
                text_widget.edit_modified(False)

            self.update_status_bar(f"Opened: {file_path}")
            self._on_tab_changed(None)
        except Exception as e:
            messagebox.showerror("Open Error", f"Could not open file '{file_path}': {e}")

    def _save_file(self, event=None):
        file = self._get_active_file_id()
        editor = self._get_active_editor()
        if not editor or (hasattr(editor, 'is_ghost') and editor.is_ghost()):
            return False
        if file:
            try:
                with open(file, "w", encoding="utf-8") as f:
                    f.write(editor.get("1.0", tk.END))
                self.update_status_bar(f"Saved: {file}")
                editor.edit_modified(False)
                self._update_title()
                return True
            except Exception as e:
                messagebox.showerror("Save Error", f"Could not save file:\n{e}")
                return False
        else:
            return self._save_file_as()

    def _save_file_as(self, event=None):
        editor = self._get_active_editor()
        if not editor or (hasattr(editor, 'is_ghost') and editor.is_ghost()):
            return False
        path = filedialog.asksaveasfilename(defaultextension=".txt")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(editor.get("1.0", tk.END))
                self._set_active_file_id(path)
                icon = get_file_icon(path)
                self.notebook.tab(self.notebook.select(), text=f"{icon} {os.path.basename(path)}")
                self.update_status_bar(f"Saved as: {path}")
                editor.edit_modified(False)
                self._update_title()
                return True
            except Exception as e:
                messagebox.showerror("Save Error", f"Could not save file:\n{e}")
                return False
        return False

    def _on_closing(self, event=None):
        self._save_session()
        self.master.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = Luna(root)
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        app._open_file(sys.argv[1])
    root.mainloop()
