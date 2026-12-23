import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageTk

from execution_ui.simulator import ElevatorSimulator, SemanticError

try:
    from scanner.lexer import LexicalError, tokenize
except ImportError:
    LexicalError = Exception
    tokenize = None

try:
    from parser.parser import ElevatorParser, ParseError, format_parse_tree
except ImportError:
    ParseError = Exception
    ElevatorParser = None
    format_parse_tree = None


DEFAULT_TEMPLATE = """BUILDING 6 FLOORS;
ELEVATOR CAPACITY 5 MAX_WEIGHT 450;

CALL FLOOR 1;
OPEN DOOR;
BOARD 1 WEIGHT 80;
CLOSE DOOR;
"""

BASE_DIR = os.path.dirname(__file__)
PASSENGER_PATHS = [
    os.path.join(BASE_DIR, "passenger.png"),
    os.path.join(BASE_DIR, "passenger2.png"),
    os.path.join(BASE_DIR, "passenger3.png"),
]

# Endüstriyel Koyu Tema Renk Paleti
BG_APP = "#090d16"
BG_TOPBAR = "#0f172a"
BG_CARD = "#111827"
BG_PANEL = "#0f172a"
BG_INNER = "#0b1120"
BORDER = "#1e293b"
TEXT_LIGHT = "#f8fafc"
TEXT_MUTED = "#94a3b8"

CYAN = "#06b6d4"
CYAN_DARK = "#0891b2"
GREEN = "#10b981"
AMBER = "#f59e0b"
PINK = "#ec4899"
RED = "#ef4444"
BTN_DARK = "#1e293b"
BTN_HOVER = "#334155"
# (dolgu, kenarlık, yazı)
TREE_COLORS = {
    "root":    ("#3a1530", "#ec4899", "#fbcfe8"),
    "rule":    ("#0b2f3a", "#06b6d4", "#cffafe"),
    "keyword": ("#171c44", "#818cf8", "#e0e7ff"),
   "value":   ("#261738", "#c084fc", "#f5f3ff"),
    "punct":   ("#131a2a", "#475569", "#e2e8f0"),
}


def node_kind(label: str, is_root: bool = False) -> str:
    if is_root:
        return "root"
    if label.startswith("KW_"):
        return "keyword"
    if label.endswith("_LIT") or label in ("IDENT", "ID"):
        return "value"
    if label in ("SEMI", "COMMA", "LPAREN", "RPAREN"):
        return "punct"
    return "rule"

class IndustrialElevatorCanvas(tk.Frame):
    """Derinlikli sıcak kabin içi, detaylı kayar çelik kapılar ve 3 farklı çocuk yolcu."""

    def __init__(self, master: tk.Misc, **kwargs: Any):
        super().__init__(master, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1, **kwargs)
        self.total_floors = 6
        self.current_floor = 1
        self.visual_floor = 1.0
        self.target_floor = 1.0
        self.door_open = False
        self.door_open_ratio = 0.0
        self.passengers = 0
        self.emergency = False

        self.pax_photos: List[ImageTk.PhotoImage] = []
        self._load_pax_images()

        # Üst dijital kat göstergesi (▲ 1)
        top_disp = tk.Frame(self, bg=BG_CARD, pady=10)
        top_disp.pack(fill=tk.X)

        self.disp_box = tk.Frame(top_disp, bg="#050811", highlightbackground="#334155", highlightthickness=1, padx=18, pady=4)
        self.disp_box.pack()
        self.lbl_disp = tk.Label(self.disp_box, text="▲ 1", bg="#050811", fg=AMBER, font=("Consolas", 14, "bold"))
        self.lbl_disp.pack()

        self.canvas = tk.Canvas(self, bg="#0b1120", highlightthickness=0, width=280)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.canvas.bind("<Configure>", lambda _e: self._draw())
        self._animate()

    def _load_pax_images(self) -> None:
        self.pax_photos.clear()
        for path in PASSENGER_PATHS:
            if os.path.exists(path):
                try:
                    img = Image.open(path).convert("RGBA")
                    img = img.resize((46, 46), Image.Resampling.LANCZOS)
                    self.pax_photos.append(ImageTk.PhotoImage(img))
                except Exception as e:
                    print(f"{os.path.basename(path)} yüklenemedi: {e}")
            else:
                print(f"DOSYA BULUNAMADI: {path}")

    def update_state(self, snap: Dict[str, Any]) -> None:
        prev_floor = self.current_floor
        self.total_floors = max(1, int(snap.get("total_floors") or 1))
        self.current_floor = min(max(1, int(snap.get("current_floor") or 1)), self.total_floors)
        self.target_floor = float(self.current_floor)
        self.door_open = bool(snap.get("door_open", False))
        self.passengers = max(0, int(snap.get("passengers") or 0))
        self.emergency = bool(snap.get("emergency", False))

        arrow = "▲" if self.current_floor >= prev_floor else "▼"
        self.lbl_disp.configure(text=f"{arrow} {self.current_floor}", fg=RED if self.emergency else AMBER)

    def _animate(self) -> None:
        diff = self.target_floor - self.visual_floor
        self.visual_floor = self.visual_floor + diff * 0.18 if abs(diff) > 0.01 else self.target_floor

        target_door = 1.0 if self.door_open else 0.0
        dd = target_door - self.door_open_ratio
        self.door_open_ratio = self.door_open_ratio + dd * 0.22 if abs(dd) > 0.02 else target_door

        self._draw()
        self.after(30, self._animate)

    def _draw(self) -> None:
        c = self.canvas
        c.delete("all")
        w = max(240, c.winfo_width())
        h = max(360, c.winfo_height())

        top_y = 14
        bot_y = h - 14
        shaft_h = max(120, bot_y - top_y)
        floor_h = shaft_h / self.total_floors

        sx0, sx1 = 68, w - 76
        # Dış bina çerçevesi
        c.create_rectangle(10, top_y, w - 10, bot_y, fill="#162032", outline="#334155", width=2)
        # Şaft boşluğu
        c.create_rectangle(sx0, top_y, sx1, bot_y, fill="#060a12", outline="#475569", width=2)

        # Şaft kılavuz rayları
        c.create_line(sx0 + 3, top_y, sx0 + 3, bot_y, fill="#1e293b", width=2)
        c.create_line(sx1 - 3, top_y, sx1 - 3, bot_y, fill="#1e293b", width=2)

        # Çelik halatlar
        mid_x = (sx0 + sx1) / 2
        c.create_line(mid_x - 6, top_y, mid_x - 6, bot_y, fill="#334155", width=2)
        c.create_line(mid_x + 6, top_y, mid_x + 6, bot_y, fill="#334155", width=2)

        # Kat satırları ve pencereler (sadece sayı: 1, 2, 3...)
        for i in range(self.total_floors):
            fl = self.total_floors - i
            y0 = top_y + i * floor_h
            y1 = y0 + floor_h
            yc = (y0 + y1) / 2
            active = fl == self.current_floor

            c.create_line(10, y1, w - 10, y1, fill="#1e293b", width=2)

            badge_bg = CYAN if active else "#1e293b"
            badge_fg = "#050811" if active else TEXT_LIGHT
            c.create_rectangle(20, yc - 12, 54, yc + 12, fill=badge_bg, outline=CYAN if active else "#475569", width=1.5 if active else 1)
            c.create_text(37, yc, text=f"{fl}", fill=badge_fg, font=("Segoe UI", 10, "bold"))

            dot_col = CYAN if active else "#475569"
            c.create_oval(sx1 + 6, yc - 3, sx1 + 12, yc + 3, fill=dot_col, outline="")

            win_h = min(34, floor_h * 0.58)
            lit_left = fl % 3 == 1
            lit_right = fl in (self.current_floor, self.total_floors)
            c.create_rectangle(sx1 + 18, yc - win_h / 2, sx1 + 36, yc + win_h / 2,
                               fill="#facc15" if lit_left else "#0f172a", outline="#334155", width=1.5)
            c.create_rectangle(sx1 + 42, yc - win_h / 2, sx1 + 60, yc + win_h / 2,
                               fill="#facc15" if lit_right else "#0f172a", outline="#334155", width=1.5)

        # Hareketli kabin
        frac = self.total_floors - self.visual_floor
        cab_h = max(44, min(floor_h * 0.88, 86))
        cy0 = top_y + frac * floor_h + (floor_h - cab_h) / 2
        cy1 = cy0 + cab_h
        cx0, cx1 = sx0 + 6, sx1 - 6
        cab_w = cx1 - cx0

        # Üst halat makara / bağlantı aparatı
        c.create_rectangle(mid_x - 16, cy0 - 7, mid_x + 16, cy0 + 1, fill="#334155", outline="#64748b", width=1.2)
        c.create_oval(mid_x - 4, cy0 - 5, mid_x + 4, cy0 - 1, fill="#94a3b8", outline="")

        glow = RED if self.emergency else CYAN
        # Dış çelik çerçeve (neon cyan / acil durum kırmızı)
        c.create_rectangle(cx0, cy0, cx1, cy1, fill="#1e293b", outline=glow, width=2.5)

        # Kabin içi (sıcak krem/bej duvar + derinlik)
        in_x0, in_y0, in_x1, in_y1 = cx0 + 5, cy0 + 6, cx1 - 5, cy1 - 5
        c.create_rectangle(in_x0, in_y0, in_x1, in_y1, fill="#ede2ce" if not self.emergency else "#fee2e2", outline="#78716c", width=1)

        # Yan iç duvarlar (derinlik gölgelendirmesi)
        c.create_rectangle(in_x0, in_y0, in_x0 + 8, in_y1, fill="#d6c7ad", outline="")
        c.create_rectangle(in_x1 - 8, in_y0, in_x1, in_y1, fill="#d6c7ad", outline="")

        # Arka duvar dikey panel çizgileri
        c.create_line(mid_x - 18, in_y0 + 6, mid_x - 18, in_y1 - 6, fill="#d6c7ad", width=1)
        c.create_line(mid_x + 18, in_y0 + 6, mid_x + 18, in_y1 - 6, fill="#d6c7ad", width=1)

        # Tavan paneli ve sıcak LED ışık şeridi
        c.create_rectangle(in_x0, in_y0, in_x1, in_y0 + 6, fill="#b8a88e", outline="")
        c.create_rectangle(in_x0 + 16, in_y0 + 1, in_x1 - 16, in_y0 + 5, fill="#fef08a" if not self.emergency else "#fca5a5", outline="")

        # Arka tutunma barı (paslanmaz çelik tırabzan)
        rail_y = in_y1 - 22
        c.create_line(in_x0 + 6, rail_y, in_x1 - 6, rail_y, fill="#64748b", width=2.5)
        c.create_line(in_x0 + 6, rail_y - 1, in_x1 - 6, rail_y - 1, fill="#cbd5e1", width=1)

        # Zemin
        c.create_rectangle(in_x0, in_y1 - 6, in_x1, in_y1, fill="#a8a29e", outline="")

        # Çocuk yolcular (sabit 46x46, 5'ten fazlaysa +N rozeti)
        max_visible = 5
        shown = min(self.passengers, max_visible)
        if shown > 0 and self.pax_photos:
            inner_w = in_x1 - in_x0
            step = inner_w / (shown + 1)
            for k in range(shown):
                px = in_x0 + step * (k + 1)
                py = in_y1 - 25
                photo = self.pax_photos[k % len(self.pax_photos)]
                c.create_image(px, py, image=photo, anchor=tk.CENTER)

            extra = self.passengers - max_visible
            if extra > 0:
                bx1, by0 = in_x1 - 4, in_y0 + 10
                bx0, by1 = bx1 - 28, by0 + 16
                c.create_rectangle(bx0, by0, bx1, by1, fill=CYAN, outline="#050811", width=1)
                c.create_text((bx0 + bx1) / 2, (by0 + by1) / 2, text=f"+{extra}",
                              fill="#050811", font=("Segoe UI", 8, "bold"))

        # Detaylı kayar çelik kapılar
        half_w = cab_w / 2
        slide = half_w * 0.88 * self.door_open_ratio
        left_edge = cx0 + half_w - slide
        right_edge = cx0 + half_w + slide

        # Sol kapı kanadı
        if left_edge > cx0 + 2:
            c.create_rectangle(cx0 + 2, cy0 + 2, left_edge, cy1 - 2, fill="#334155", outline="#64748b", width=1.2)
            if left_edge - (cx0 + 2) > 12:
                c.create_line(cx0 + 8, cy0 + 8, cx0 + 8, cy1 - 8, fill="#475569", width=1.5)
                c.create_line(left_edge - 4, cy0 + 6, left_edge - 4, cy1 - 6, fill="#94a3b8", width=1)

        # Sağ kapı kanadı
        if right_edge < cx1 - 2:
            c.create_rectangle(right_edge, cy0 + 2, cx1 - 2, cy1 - 2, fill="#334155", outline="#64748b", width=1.2)
            if (cx1 - 2) - right_edge > 12:
                c.create_line(cx1 - 8, cy0 + 8, cx1 - 8, cy1 - 8, fill="#475569", width=1.5)
                c.create_line(right_edge + 4, cy0 + 6, right_edge + 4, cy1 - 6, fill="#94a3b8", width=1)


class ParseTreeTab(tk.Frame):
    """Koyu temalı, dirsekli bağlantılı etkileşimli Parse Tree görünümü."""

    def __init__(self, master: tk.Misc, **kwargs: Any):
        super().__init__(master, bg=BG_INNER, **kwargs)
        self.root: Optional[Any] = None
        self.zoom = 1.0
        self.selected: Optional[Any] = None
        self.boxes: List[Tuple[float, float, float, float, Any]] = []

        bar = tk.Frame(self, bg=BG_INNER, pady=6, padx=8)
        bar.pack(fill=tk.X)
        self.lbl_detail = tk.Label(
            bar, text="Düğüme tıklayarak kural, değer ve satır bilgisini görebilirsin.",
            bg=BG_CARD, fg=CYAN, font=("Consolas", 9), anchor="w", padx=10, pady=5,
            highlightbackground=BORDER, highlightthickness=1
        )
        self.lbl_detail.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        for txt, cmd in (("−", self.zoom_out), ("+", self.zoom_in), ("Sıfırla", self.reset)):
            tk.Button(bar, text=txt, command=cmd, bg=BTN_DARK, fg=TEXT_LIGHT, relief=tk.FLAT, padx=10, pady=4,
                      font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side=tk.LEFT, padx=2)

        self.canvas = tk.Canvas(self, bg="#060a12", highlightthickness=1, highlightbackground=BORDER)
        hsb = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.canvas.xview)
        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hsb.set, yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self._panning = False
        self._start = (0, 0)
        self.canvas.bind("<ButtonPress-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<ButtonRelease-1>", self._release)

    def zoom_in(self) -> None:
        self.zoom = min(1.8, round(self.zoom + 0.15, 2))
        self.draw(self.root)

    def zoom_out(self) -> None:
        self.zoom = max(0.6, round(self.zoom - 0.15, 2))
        self.draw(self.root)

    def reset(self) -> None:
        self.zoom = 1.0
        self.selected = None
        self.draw(self.root)

    def _press(self, e: tk.Event) -> None:
        self._panning = False
        self._start = (e.x, e.y)
        self.canvas.scan_mark(e.x, e.y)

    def _drag(self, e: tk.Event) -> None:
        if abs(e.x - self._start[0]) > 4 or abs(e.y - self._start[1]) > 4:
            self._panning = True
        self.canvas.scan_dragto(e.x, e.y, gain=1)

    def _release(self, e: tk.Event) -> None:
        if self._panning:
            return
        cx, cy = self.canvas.canvasx(e.x), self.canvas.canvasy(e.y)
        for x0, y0, x1, y1, node in reversed(self.boxes):
            if x0 <= cx <= x1 and y0 <= cy <= y1:
                self.selected = node
                nt = getattr(node, "node_type", "Node")
                val = getattr(node, "value", None)
                ln = getattr(node, "line", None)
                self.lbl_detail.configure(text=f"Seçili: {nt}  |  Değer: {val!r}  |  Satır: {ln}")
                self.draw(self.root)
                break

    def _width(self, node: Any, gap: float) -> float:
        ch = getattr(node, "children", None) or []
        return gap if not ch else sum(self._width(c, gap) for c in ch)

    def draw(self, root: Optional[Any]) -> None:
        self.root = root
        self.canvas.delete("all")
        self.boxes.clear()
        if root is None:
            self.canvas.create_text(280, 160, text="Henüz Parse Tree oluşturulmadı.", fill=TEXT_MUTED, font=("Segoe UI", 10))
            return

        nw, nh = 138 * self.zoom, 36 * self.zoom
        hgap, vgap = 156 * self.zoom, 74 * self.zoom
        pad = 36 * self.zoom

        def visit(n: Any, left: float, depth: int) -> Tuple[float, float]:
            ch = getattr(n, "children", None) or []
            cy = pad + depth * vgap
            if not ch:
                cx = left + hgap / 2
            else:
                pts = [visit(c, left + sum(self._width(p, hgap) for p in ch[:i]), depth + 1) for i, c in enumerate(ch)]
                cx = (pts[0][0] + pts[-1][0]) / 2
                mid_y = (cy + nh / 2 + pts[0][1] - nh / 2) / 2
                for px, py in pts:
                    self.canvas.create_line(
                        cx, cy + nh / 2,
                        cx, mid_y,
                        px, mid_y,
                        px, py - nh / 2,
                        fill="#475569", width=1.6, joinstyle=tk.ROUND
                    )

            nt = str(getattr(n, "node_type", "Node"))
            val = getattr(n, "value", None)
            kind = node_kind(nt, is_root=(depth == 0))
            fill, bd, fg_col = TREE_COLORS[kind]

            sel = n is self.selected
            if sel:
                fill, bd, fg_col = "#0e3a4c", CYAN, "#ffffff"

            x0, y0, x1, y1 = cx - nw / 2, cy - nh / 2, cx + nw / 2, cy + nh / 2
            self.canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline=bd, width=2.2 if sel else 1.5)
            self.canvas.create_line(x0 + 2, y0 + 1, x1 - 2, y0 + 1, fill=bd, width=2)
            self.boxes.append((x0, y0, x1, y1, n))

            txt = f"{nt}\n({val!r})" if val is not None else nt
            self.canvas.create_text(cx, cy, text=txt, fill=fg_col, justify=tk.CENTER,
                                    font=("Consolas", max(8, int(8.5 * self.zoom)), "bold"))
            return cx, cy

        visit(root, pad, 0)
        bb = self.canvas.bbox("all")
        if bb:
            self.canvas.configure(scrollregion=(bb[0] - 20, bb[1] - 20, bb[2] + 20, bb[3] + 20))


class ElevatorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Elevator Control Language • Simülatör (P7)")
        self.root.geometry("1320x740")
        self.root.configure(bg=BG_APP)

        self.snapshots: List[Dict[str, Any]] = []
        self.step_index = 0
        self.floor_cmd_mode = tk.StringVar(value="CALL")
        self.panel_visible = True

        self._setup_styles()
        self._build_topbar()
        self._build_body()

    def _setup_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Dark.TNotebook", background=BG_CARD, borderwidth=0)
        style.configure("Dark.TNotebook.Tab", background=BG_PANEL, foreground=TEXT_MUTED,
                        padding=[14, 7], font=("Segoe UI", 9, "bold"), borderwidth=0)
        style.map("Dark.TNotebook.Tab",
                  background=[("selected", CYAN)],
                  foreground=[("selected", "#050811")])

    def _build_topbar(self) -> None:
        bar = tk.Frame(self.root, bg=BG_TOPBAR, padx=14, pady=10, highlightbackground=BORDER, highlightthickness=1)
        bar.pack(fill=tk.X)

        tk.Button(bar, text="Dosya Seç ve Çalıştır", command=self.load_file,
                  bg=CYAN, activebackground=CYAN_DARK, fg="#050811", relief=tk.FLAT,
                  padx=14, pady=6, font=("Segoe UI", 10, "bold"), cursor="hand2").pack(side=tk.LEFT, padx=(0, 8))

        self.btn_prev = tk.Button(bar, text="← Önceki Adım", command=self.prev_step,
                                  bg=BTN_DARK, fg=TEXT_LIGHT, relief=tk.FLAT, padx=12, pady=6,
                                  font=("Segoe UI", 9, "bold"), state=tk.DISABLED, cursor="hand2")
        self.btn_prev.pack(side=tk.LEFT, padx=4)

        self.btn_next = tk.Button(bar, text="Sonraki Adım →", command=self.next_step,
                                  bg=BTN_DARK, fg=TEXT_LIGHT, relief=tk.FLAT, padx=12, pady=6,
                                  font=("Segoe UI", 9, "bold"), state=tk.DISABLED, cursor="hand2")
        self.btn_next.pack(side=tk.LEFT, padx=4)

        self.btn_toggle_panel = tk.Button(bar, text="✕ Kontrol Paneli", command=self.toggle_control_panel,
                                          bg=BTN_DARK, fg=CYAN, relief=tk.FLAT, padx=12, pady=6,
                                          highlightbackground=CYAN, highlightthickness=1,
                                          font=("Segoe UI", 9, "bold"), cursor="hand2")
        self.btn_toggle_panel.pack(side=tk.RIGHT)

        tk.Label(bar, text="ASANSÖR KONTROL DİLİ • SİMÜLATÖR (P7)", bg=BG_TOPBAR, fg=TEXT_LIGHT,
                 font=("Segoe UI", 11, "bold")).pack(side=tk.RIGHT, padx=16)

    def _build_kpi_card(self, parent: tk.Misc, title: str, accent: str) -> tk.Label:
        card = tk.Frame(parent, bg=BG_CARD, highlightbackground=BORDER, highlightthickness=1)
        card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
        tk.Frame(card, bg=accent, height=3).pack(fill=tk.X)
        inner = tk.Frame(card, bg=BG_CARD, padx=12, pady=8)
        inner.pack(fill=tk.BOTH, expand=True)
        tk.Label(inner, text=title, bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold"), anchor="w").pack(fill=tk.X)
        val = tk.Label(inner, text="-", bg=BG_CARD, fg=TEXT_LIGHT, font=("Segoe UI", 14, "bold"), anchor="w")
        val.pack(fill=tk.X, pady=(2, 0))
        return val

    def _build_body(self) -> None:
        self.main_frame = tk.Frame(self.root, bg=BG_APP, padx=12, pady=12)
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        # Sol Panel: Endüstriyel Asansör Şaftı
        self.elevator = IndustrialElevatorCanvas(self.main_frame)
        self.elevator.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))

        # Sağ Panel: Açılır/Kapanır İnteraktif Kontrol Paneli
        self.control_panel = tk.Frame(self.main_frame, width=300, bg=BG_CARD,
                                      highlightbackground=BORDER, highlightthickness=1, padx=12, pady=12)
        self.control_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(12, 0))
        self.control_panel.pack_propagate(False)
        self._build_control_panel()

        # Orta Panel: KPI Kartları + 3 Sekme
        center = tk.Frame(self.main_frame, bg=BG_APP)
        center.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        kpi_row = tk.Frame(center, bg=BG_APP)
        kpi_row.pack(fill=tk.X, pady=(0, 10))
        self.lbl_kpi_step = self._build_kpi_card(kpi_row, "ADIM", GREEN)
        self.lbl_kpi_floor = self._build_kpi_card(kpi_row, "KAT", CYAN)
        self.lbl_kpi_door = self._build_kpi_card(kpi_row, "KAPI", AMBER)
        self.lbl_kpi_load = self._build_kpi_card(kpi_row, "YÜK", PINK)

        self.notebook = ttk.Notebook(center, style="Dark.TNotebook")
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.txt_log = self._make_text_tab("Olay Günlüğü")
        self.txt_tokens = self._make_text_tab("Token Listesi")
        self.tree_tab = ParseTreeTab(self.notebook)
        self.notebook.add(self.tree_tab, text="Parse Tree (Görsel)")

    def _make_text_tab(self, title: str) -> tk.Text:
        frame = tk.Frame(self.notebook, bg=BG_INNER, padx=8, pady=8)
        self.notebook.add(frame, text=title)
        txt = tk.Text(frame, bg=BG_INNER, fg=TEXT_LIGHT, font=("Consolas", 10),
                      relief=tk.FLAT, padx=10, pady=8, state=tk.DISABLED)
        sb = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        txt.pack(fill=tk.BOTH, expand=True)
        return txt

    def _build_control_panel(self) -> None:
        cp = self.control_panel
        tk.Label(cp, text="İnteraktif Kontrol Paneli", bg=BG_CARD, fg=TEXT_LIGHT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))

        # Mod seçimi (Dış Çağrı / İç Seçim)
        mode_card = tk.Frame(cp, bg=BG_INNER, highlightbackground=BORDER, highlightthickness=1, padx=8, pady=6)
        mode_card.pack(fill=tk.X, pady=(0, 10))
        tk.Radiobutton(mode_card, text="Dış Çağrı (CALL)", variable=self.floor_cmd_mode, value="CALL",
                       bg=BG_INNER, fg=CYAN, selectcolor=BG_CARD, activebackground=BG_INNER,
                       activeforeground=CYAN, font=("Segoe UI", 8, "bold"), cursor="hand2").pack(side=tk.LEFT, padx=(0, 8))
        tk.Radiobutton(mode_card, text="İç Seçim (GO TO)", variable=self.floor_cmd_mode, value="GOTO",
                       bg=BG_INNER, fg=TEXT_LIGHT, selectcolor=BG_CARD, activebackground=BG_INNER,
                       activeforeground=TEXT_LIGHT, font=("Segoe UI", 8, "bold"), cursor="hand2").pack(side=tk.LEFT)

        # Kat Seçimi
        tk.Label(cp, text="KAT SEÇİMİ", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.floor_buttons_frame = tk.Frame(cp, bg=BG_CARD)
        self.floor_buttons_frame.pack(fill=tk.X, pady=(4, 12))
        tk.Label(self.floor_buttons_frame, text="Önce derle & çalıştır.", bg=BG_CARD, fg=TEXT_MUTED,
                 font=("Segoe UI", 8, "italic")).pack(anchor="w")

        # Yolcu & Kapı (kompakt ve zarif)
        tk.Label(cp, text="YOLCU & KAPI", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 4))
        pax_row = tk.Frame(cp, bg=BG_CARD)
        pax_row.pack(fill=tk.X, pady=(0, 6))

        self.btn_board = tk.Button(
            pax_row, text="+1 Yolcu", command=self.interactive_board,
            bg="#14293a", activebackground=CYAN_DARK, fg=CYAN, activeforeground="#050811",
            relief=tk.FLAT, highlightbackground="#1e3a5f", highlightthickness=1,
            pady=6, font=("Segoe UI", 9, "bold"), state=tk.DISABLED, cursor="hand2"
        )
        self.btn_board.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 3))

        self.btn_exit = tk.Button(
            pax_row, text="−1 Yolcu", command=self.interactive_exit,
            bg=BTN_DARK, activebackground=BTN_HOVER, fg=TEXT_LIGHT,
            relief=tk.FLAT, highlightbackground="#334155", highlightthickness=1,
            pady=6, font=("Segoe UI", 9, "bold"), state=tk.DISABLED, cursor="hand2"
        )
        self.btn_exit.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(3, 0))

        self.btn_toggle_door = tk.Button(
            cp, text="Kapıyı Aç / Kapat", command=self.interactive_toggle_door,
            bg=BTN_DARK, activebackground="#334155", fg=AMBER, activeforeground="#fef08a",
            relief=tk.FLAT, highlightbackground="#451a03", highlightthickness=1,
            pady=6, font=("Segoe UI", 9, "bold"), state=tk.DISABLED, cursor="hand2"
        )
        self.btn_toggle_door.pack(fill=tk.X, pady=(0, 6))

        # Emergency Stop butonu
        self.btn_emergency = tk.Button(
            cp, text="⚠  EMERGENCY STOP", command=self.interactive_emergency,
            bg="#3b0d14", activebackground=RED, fg="#fca5a5", activeforeground=TEXT_LIGHT,
            relief=tk.FLAT, highlightbackground=RED, highlightthickness=1,
            pady=6, font=("Segoe UI", 9, "bold"), cursor="hand2"
        )
        self.btn_emergency.pack(fill=tk.X, pady=(0, 12))

        # DSL Kaynak Kodu Editörü
        tk.Label(cp, text="DSL KAYNAK KODU", bg=BG_CARD, fg=TEXT_MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.txt_code = tk.Text(
            cp, bg=BG_INNER, fg=TEXT_LIGHT, insertbackground=CYAN,
            font=("Consolas", 9), height=9, relief=tk.FLAT, padx=8, pady=8,
            highlightbackground=BORDER, highlightthickness=1
        )
        self.txt_code.pack(fill=tk.BOTH, expand=True, pady=(4, 8))
        self.txt_code.insert("1.0", DEFAULT_TEMPLATE)

        tk.Button(
            cp, text="Editördeki Kodu Derle & Çalıştır", command=self.run_from_editor,
            bg=CYAN, activebackground=CYAN_DARK, fg="#050811", relief=tk.FLAT,
            pady=7, font=("Segoe UI", 9, "bold"), cursor="hand2"
        ).pack(fill=tk.X)

    def toggle_control_panel(self) -> None:
        if self.panel_visible:
            self.control_panel.pack_forget()
            self.btn_toggle_panel.configure(text="◂ Paneli Göster")
        else:
            self.control_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(12, 0))
            self.btn_toggle_panel.configure(text="✕ Kontrol Paneli")
        self.panel_visible = not self.panel_visible

    def _rebuild_floor_buttons(self, total_floors: int) -> None:
        for w in self.floor_buttons_frame.winfo_children():
            w.destroy()
        cols = 3
        for f in range(1, max(1, total_floors) + 1):
            b = tk.Button(
                self.floor_buttons_frame, text=f"{f}", width=6,
                bg=BG_INNER, activebackground=CYAN, fg=TEXT_LIGHT, activeforeground="#050811",
                relief=tk.FLAT, highlightbackground="#334155", highlightthickness=1,
                pady=5, font=("Segoe UI", 9, "bold"), cursor="hand2",
                command=lambda target=f: self.interactive_floor_action(target)
            )
            b.grid(row=(f - 1) // cols, column=(f - 1) % cols, padx=3, pady=3, sticky="ew")
        for c in range(cols):
            self.floor_buttons_frame.columnconfigure(c, weight=1)

        self.btn_board.config(state=tk.NORMAL)
        self.btn_exit.config(state=tk.NORMAL)
        self.btn_toggle_door.config(state=tk.NORMAL)
        self.btn_emergency.config(state=tk.NORMAL)

    def update_view(self) -> None:
        if not self.snapshots:
            return
        snap = self.snapshots[self.step_index]
        self.elevator.update_state(snap)

        tot = snap.get("total_floors") or 1
        fl = snap.get("current_floor") or 1
        door = "AÇIK" if snap.get("door_open") else "KAPALI"
        load = snap.get("load") or 0
        max_w = snap.get("max_weight") or 0
        pax = snap.get("passengers") or 0
        cap = snap.get("max_capacity") or 0

        self.lbl_kpi_step.configure(text=f"{self.step_index + 1} / {len(self.snapshots)}")
        self.lbl_kpi_floor.configure(text=f"{fl} / {tot}")
        self.lbl_kpi_door.configure(text=door, fg=AMBER if snap.get("door_open") else TEXT_LIGHT)
        self.lbl_kpi_load.configure(text=f"{load}/{max_w} kg ({pax}/{cap})")

        self.btn_prev.config(state=tk.NORMAL if self.step_index > 0 else tk.DISABLED)
        self.btn_next.config(state=tk.NORMAL if self.step_index < len(self.snapshots) - 1 else tk.DISABLED)

        # Aktif adımı Olay Günlüğü'nde vurgula ve otomatik kaydır
        self.txt_log.config(state=tk.NORMAL)
        self.txt_log.tag_remove("active_step", "1.0", tk.END)
        self.txt_log.tag_config(
            "active_step",
            background="#0e3a4c",
            foreground="#fef08a",
            font=("Consolas", 10, "bold")
        )
        line_no = self.step_index + 1
        self.txt_log.tag_add("active_step", f"{line_no}.0", f"{line_no}.end")
        self.txt_log.see(f"{line_no}.0")
        self.txt_log.config(state=tk.DISABLED)

    def next_step(self) -> None:
        if self.step_index < len(self.snapshots) - 1:
            self.step_index += 1
            self.update_view()

    def prev_step(self) -> None:
        if self.step_index > 0:
            self.step_index -= 1
            self.update_view()

    def interactive_floor_action(self, target_floor: int) -> None:
        if not self.snapshots:
            return
        cmd = f"CALL FLOOR {target_floor};" if self.floor_cmd_mode.get() == "CALL" else f"GO TO FLOOR {target_floor};"
        self._append_and_compile(cmd)

    def interactive_board(self) -> None:
        if self.snapshots:
            self._append_and_compile("BOARD 1 WEIGHT 80;")

    def interactive_exit(self) -> None:
        if self.snapshots:
            self._append_and_compile("EXIT 1 WEIGHT 80;")

    def interactive_toggle_door(self) -> None:
        if not self.snapshots:
            return
        cmd = "CLOSE DOOR;" if self.snapshots[-1].get("door_open") else "OPEN DOOR;"
        self._append_and_compile(cmd)

    def interactive_emergency(self) -> None:
        if self.snapshots:
            self._append_and_compile("EMERGENCY STOP;")

    def _append_and_compile(self, new_command: str) -> None:
        lines = [ln for ln in self.txt_code.get("1.0", tk.END).splitlines() if ln.strip()]
        if new_command.startswith("CALL "):
            # Eski CALL satırlarını temizle ki DISPATCH yeni çağrıyı eski çağrılarla karıştırmasın
            lines = [ln for ln in lines if not ln.strip().startswith("CALL ")]
        lines.append(new_command)
        new_code = "\n".join(lines) + "\n"
        if not self.compile_and_run(new_code, jump_to_end=True):
            self.txt_code.delete("1.0", tk.END)
            self.txt_code.insert("1.0", "\n".join(lines[:-1]) + "\n")

    def run_from_editor(self) -> None:
        code = self.txt_code.get("1.0", tk.END).strip()
        if not code:
            messagebox.showwarning("Uyarı", "Çalıştırılacak kod bulunamadı.")
            return
        self.compile_and_run(code, jump_to_end=False)

    def load_file(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt"), ("DSL Files", "*.dsl"), ("All Files", "*.*")])
        if not path:
            return
        with open(path, "r", encoding="utf-8") as f:
            self.compile_and_run(f.read(), jump_to_end=False)

    def _set_text(self, widget: tk.Text, content: str) -> None:
        widget.config(state=tk.NORMAL)
        widget.delete("1.0", tk.END)
        widget.insert(tk.END, content)
        widget.config(state=tk.DISABLED)

    def compile_and_run(self, source_code: str, jump_to_end: bool = False) -> bool:
        self.txt_code.delete("1.0", tk.END)
        self.txt_code.insert("1.0", source_code)
        self._set_text(self.txt_log, "")
        self._set_text(self.txt_tokens, "")

        if tokenize is None or ElevatorParser is None:
            messagebox.showerror("Modül Hatası", "Scanner veya Parser modülü bulunamadı.")
            return False

        try:
            tokens = tokenize(source_code)
            self._set_text(self.txt_tokens, "\n".join(str(t) for t in tokens))

            tree = ElevatorParser(tokens).parse()
            self.tree_tab.draw(tree)

            sim = ElevatorSimulator()
            sim.execute(tree)

            log_lines = "\n".join(f"•  {log}" for log in sim.logs)
            if format_parse_tree is not None:
                log_lines += "\n\n--- METİN PARSE TREE ---\n" + format_parse_tree(tree)
            self._set_text(self.txt_log, log_lines)

            self.snapshots = sim.snapshots
            self.step_index = len(self.snapshots) - 1 if jump_to_end else 0
            self._rebuild_floor_buttons(self.snapshots[-1].get("total_floors") or 1)
            self.update_view()
            return True

        except SemanticError as e:
            messagebox.showerror("Semantic Error", str(e))
            self._set_text(self.txt_log, f"SEMANTIC HATA:\n{e}")
            return False
        except LexicalError as e:
            self.tree_tab.draw(None)
            messagebox.showerror("Lexical Error", str(e))
            self._set_text(self.txt_log, f"LEXICAL HATA:\n{e}")
            return False
        except ParseError as e:
            self.tree_tab.draw(None)
            messagebox.showerror("Syntax / Parse Error", str(e))
            self._set_text(self.txt_log, f"SYNTAX HATA:\n{e}")
            return False
        except Exception as e:
            messagebox.showerror("Derleme Hatası", str(e))
            self._set_text(self.txt_log, f"HATA:\n{e}")
            return False


if __name__ == "__main__":
    root = tk.Tk()
    app = ElevatorApp(root)
    root.mainloop()