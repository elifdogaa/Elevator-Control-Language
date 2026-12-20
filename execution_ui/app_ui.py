import tkinter as tk
from tkinter import filedialog, ttk
from typing import Any, Dict, List, Optional, Tuple

from shared.models import ParseTreeNode, Token

try:
    from scanner.lexer import LexicalError, tokenize  # type: ignore
except ImportError:
    LexicalError = Exception  # type: ignore
    tokenize = None  # type: ignore

try:
    from parser.parser import ElevatorParser, ParseError  # type: ignore
except ImportError:
    ParseError = Exception  # type: ignore
    ElevatorParser = None  # type: ignore

try:
    from simulator import ElevatorSimulator, SemanticError  # type: ignore
except ImportError:
    try:
        from executor import ElevatorSimulator, SemanticError  # type: ignore
    except ImportError:
        SemanticError = Exception  # type: ignore
        ElevatorSimulator = None  # type: ignore


SAMPLE_DSL = """BUILDING 5 FLOORS;
ELEVATOR CAPACITY 5 MAX_WEIGHT 350;

CALL FLOOR 3;
GO TO FLOOR 3;
OPEN DOOR;
BOARD 2 WEIGHT 140;
CLOSE DOOR;
GO TO FLOOR 5;
OPEN DOOR;
EXIT 1 WEIGHT 70;
CLOSE DOOR;
"""

BG_APP = "#111827"
BG_CARD = "#1f2937"
BG_CANVAS = "#0f172a"
TEXT_LIGHT = "#f9fafb"
TEXT_SOFT = "#9ca3af"
BLUE_BTN = "#3b82f6"
GREEN_OK = "#22c55e"
AMBER_WARN = "#f59e0b"
RED_ERR = "#ef4444"

PASSENGER_PALETTE = [
    ("#4ade80", "#166534"),  # yeşil
    ("#f472b6", "#9d174d"),  # pembe
    ("#34d399", "#065f46"),  # nane yeşili
    ("#fb7185", "#9f1239"),  # gül pembesi
    ("#a3e635", "#3f6212"),  # limon yeşili
]

HAIR_PALETTE = [
    "#451a03",  # koyu kahve
    "#92400e",  # kestane
    "#1e1b4b",  # gece siyahı
    "#b45309",  # karamel
    "#831843",  # mürdüm
]


class CartoonElevatorWidget(tk.Frame):
    """Çizgi film tarzı karakterli, akıcı kat geçişi ve kapı animasyonu olan asansör."""

    def __init__(self, master: tk.Misc, on_dsl_action: Any = None, **kwargs: Any):
        super().__init__(master, bg=BG_CARD, padx=12, pady=12, **kwargs)
        self.on_dsl_action = on_dsl_action

        self.floors = 5
        self.current_floor = 1
        self.visual_floor = 1.0
        self.target_floor = 1.0
        self.door_open = False
        self.door_open_ratio = 0.0  # 0.0 = kapalı, 1.0 = tam açık
        self.passengers = 1
        self.load = 70
        self.capacity = 5
        self.max_weight = 350
        self.emergency = False
        self.anim_tick = 0
        self.floor_btns: Dict[int, tk.Button] = {}

        self._build_ui()
        self._build_floor_buttons()
        self._animate_loop()

    def _build_ui(self) -> None:
        top = tk.Frame(self, bg=BG_CANVAS, padx=10, pady=8)
        top.pack(fill=tk.X)

        self.lbl_floor = tk.Label(
            top, text="KAT 1", bg=BG_CANVAS, fg="#38bdf8",
            font=("Segoe UI", 13, "bold")
        )
        self.lbl_floor.pack(side=tk.LEFT)

        self.lbl_info = tk.Label(
            top, text="1 kişi • 70/350 kg", bg=BG_CANVAS, fg=GREEN_OK,
            font=("Segoe UI", 10, "bold")
        )
        self.lbl_info.pack(side=tk.RIGHT)

        row = tk.Frame(self, bg=BG_CARD)
        row.pack(fill=tk.BOTH, expand=True, pady=(10, 8))

        self.canvas = tk.Canvas(
            row, bg="#e0f2fe", highlightthickness=2, highlightbackground="#334155", width=210
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        self.canvas.bind("<Configure>", lambda _e: self._draw_scene())

        panel = tk.Frame(row, bg=BG_CARD, width=155)
        panel.pack(side=tk.RIGHT, fill=tk.Y)
        panel.pack_propagate(False)

        tk.Label(
            panel, text="Kat Tuşları", bg=BG_CARD, fg=TEXT_LIGHT,
            font=("Segoe UI", 9, "bold")
        ).pack(pady=(0, 4))

        self.btn_grid = tk.Frame(panel, bg=BG_CARD)
        self.btn_grid.pack(pady=(0, 8))

        tk.Button(
            panel, text="Kapı Aç", bg="#166534", fg="#dcfce7", relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"), pady=5, command=self.cmd_open_door
        ).pack(fill=tk.X, pady=2)

        tk.Button(
            panel, text="Kapı Kapat", bg="#92400e", fg="#fef3c7", relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"), pady=5, command=self.cmd_close_door
        ).pack(fill=tk.X, pady=2)

        pax_bar = tk.Frame(panel, bg=BG_CARD)
        pax_bar.pack(fill=tk.X, pady=(6, 2))
        tk.Button(
            pax_bar, text="+ Bin", bg="#1e40af", fg=TEXT_LIGHT, relief=tk.FLAT,
            font=("Segoe UI", 8, "bold"), pady=5, command=self.cmd_board
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        tk.Button(
            pax_bar, text="- İn", bg="#374151", fg=TEXT_LIGHT, relief=tk.FLAT,
            font=("Segoe UI", 8, "bold"), pady=5, command=self.cmd_exit
        ).pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(2, 0))

        tk.Button(
            panel, text="Acil Durdur", bg="#7f1d1d", fg="#fecaca", relief=tk.FLAT,
            font=("Segoe UI", 8, "bold"), pady=5, command=self.cmd_emergency
        ).pack(fill=tk.X, pady=(4, 0))

        self.lbl_msg = tk.Label(
            self, text="Hazır — kat tuşlarına basabilirsin.", bg=BG_CARD,
            fg=TEXT_SOFT, font=("Segoe UI", 9), anchor="w"
        )
        self.lbl_msg.pack(fill=tk.X)

    def _build_floor_buttons(self) -> None:
        for w in self.btn_grid.winfo_children():
            w.destroy()
        self.floor_btns.clear()

        for idx, fl in enumerate(range(self.floors, 0, -1)):
            r, c = divmod(idx, 2)
            b = tk.Button(
                self.btn_grid, text=f"{fl}", width=4, bg="#374151", fg=TEXT_LIGHT,
                relief=tk.FLAT, font=("Segoe UI", 10, "bold"), pady=4,
                command=lambda target=fl: self.cmd_go_floor(target)
            )
            b.grid(row=r, column=c, padx=3, pady=3)
            self.floor_btns[fl] = b
        self._refresh_labels()

    def _refresh_labels(self) -> None:
        self.lbl_floor.configure(text=f"KAT {self.current_floor}")
        over = self.passengers > self.capacity or self.load > self.max_weight
        self.lbl_info.configure(
            text=f"{self.passengers}/{self.capacity} kişi • {self.load}/{self.max_weight} kg",
            fg=RED_ERR if over else GREEN_OK,
        )
        for fl, btn in self.floor_btns.items():
            btn.configure(bg=BLUE_BTN if fl == self.current_floor else "#374151")

    def _emit(self, code_line: str) -> None:
        if callable(self.on_dsl_action):
            self.on_dsl_action(code_line)

    def cmd_go_floor(self, floor_num: int) -> None:
        if self.emergency:
            self.lbl_msg.configure(text="Acil durdurma açık! Önce sıfırla.", fg=RED_ERR)
            return
        if self.door_open:
            self.lbl_msg.configure(text="Kapı açıkken hareket etmez! Önce kapıyı kapat.", fg=AMBER_WARN)
            return
        if not (1 <= floor_num <= self.floors):
            self.lbl_msg.configure(text=f"Kat {floor_num} geçersiz (1-{self.floors}).", fg=RED_ERR)
            return
        self.current_floor = floor_num
        self.target_floor = float(floor_num)
        self.lbl_msg.configure(text=f"Kat {floor_num} yönüne gidiyor...", fg="#38bdf8")
        self._emit(f"CALL FLOOR {floor_num};\nGO TO FLOOR {floor_num};\n")
        self._refresh_labels()

    def cmd_open_door(self) -> None:
        self.door_open = True
        self.lbl_msg.configure(text=f"Kat {self.current_floor}: Kapı açıldı.", fg=GREEN_OK)
        self._emit("OPEN DOOR;\n")
        self._refresh_labels()

    def cmd_close_door(self) -> None:
        self.door_open = False
        self.lbl_msg.configure(text=f"Kat {self.current_floor}: Kapı kapandı.", fg=AMBER_WARN)
        self._emit("CLOSE DOOR;\n")
        self._refresh_labels()

    def cmd_board(self) -> None:
        if not self.door_open:
            self.lbl_msg.configure(text="Yolcu binmesi için kapıyı aç.", fg=AMBER_WARN)
            return
        if self.passengers + 1 > self.capacity or self.load + 70 > self.max_weight:
            self.lbl_msg.configure(text="Kapasite veya ağırlık sınırı dolu!", fg=RED_ERR)
            return
        self.passengers += 1
        self.load += 70
        self.lbl_msg.configure(text="1 sevimli yolcu bindi (+70 kg).", fg=GREEN_OK)
        self._emit("BOARD 1 WEIGHT 70;\n")
        self._refresh_labels()

    def cmd_exit(self) -> None:
        if not self.door_open:
            self.lbl_msg.configure(text="Yolcu inmesi için kapıyı aç.", fg=AMBER_WARN)
            return
        if self.passengers <= 0:
            self.lbl_msg.configure(text="Kabinde yolcu yok.", fg=TEXT_SOFT)
            return
        self.passengers -= 1
        self.load = max(0, self.load - 70)
        self.lbl_msg.configure(text="1 yolcu indi (-70 kg).", fg="#38bdf8")
        self._emit("EXIT 1 WEIGHT 70;\n")
        self._refresh_labels()

    def cmd_emergency(self) -> None:
        self.emergency = not self.emergency
        if self.emergency:
            self.lbl_msg.configure(text="ACİL DURDURMA DEVREDE!", fg=RED_ERR)
            self._emit("EMERGENCY STOP;\n")
        else:
            self.lbl_msg.configure(text="Normal çalışmaya dönüldü.", fg=GREEN_OK)
        self._refresh_labels()

    def set_from_step(self, st: Dict[str, Any]) -> None:
        need_rebuild = False
        if "floors" in st and max(1, int(st["floors"])) != self.floors:
            self.floors = max(1, int(st["floors"]))
            need_rebuild = True
        if "floor" in st:
            self.current_floor = min(max(1, int(st["floor"])), self.floors)
            self.target_floor = float(self.current_floor)
        if "door_open" in st:
            self.door_open = bool(st["door_open"])
        if "passengers" in st:
            self.passengers = max(0, int(st["passengers"]))
        if "load" in st:
            self.load = max(0, int(st["load"]))
        if "capacity" in st:
            self.capacity = max(1, int(st["capacity"]))
        if "max_weight" in st:
            self.max_weight = max(1, int(st["max_weight"]))
        if "emergency" in st:
            self.emergency = bool(st["emergency"])
        if "msg" in st:
            self.lbl_msg.configure(text=str(st["msg"]), fg=RED_ERR if self.emergency else "#38bdf8")

        if need_rebuild:
            self._build_floor_buttons()
        else:
            self._refresh_labels()

    def _animate_loop(self) -> None:
        self.anim_tick += 1
        diff = self.target_floor - self.visual_floor
        if abs(diff) > 0.01:
            self.visual_floor += diff * 0.18
        else:
            self.visual_floor = self.target_floor

        target_door = 1.0 if self.door_open else 0.0
        door_diff = target_door - self.door_open_ratio
        if abs(door_diff) > 0.02:
            self.door_open_ratio += door_diff * 0.22
        else:
            self.door_open_ratio = target_door

        self._draw_scene()
        self.after(30, self._animate_loop)

    def _draw_person(self, c: tk.Canvas, px: float, base_y: float, scale: float, idx: int, moving: bool) -> None:
        outfit_fill, outfit_outline = PASSENGER_PALETTE[idx % len(PASSENGER_PALETTE)]
        hair_color = HAIR_PALETTE[idx % len(HAIR_PALETTE)]
        bob = int(2.2 * (1 if (self.anim_tick // 7 + idx) % 2 == 0 else -1)) if moving else 0
        y = base_y + bob

        head_r = max(4.2, 6.2 * scale)
        body_w = max(8.0, 12.0 * scale)
        body_h = max(9.5, 14.5 * scale)
        leg_h = max(5.0, 7.5 * scale)

        leg_swing = int(2.0 * (1 if (self.anim_tick // 6 + idx) % 2 == 0 else -1)) if moving else 0
        c.create_line(px - 3.0 * scale, y - leg_h, px - 3.0 * scale - leg_swing, y, fill="#1e293b", width=2.2)
        c.create_line(px + 3.0 * scale, y - leg_h, px + 3.0 * scale + leg_swing, y, fill="#1e293b", width=2.2)

        by0 = y - leg_h - body_h
        by1 = y - leg_h
        c.create_rectangle(
            px - body_w / 2, by0, px + body_w / 2, by1,
            fill=outfit_fill, outline=outfit_outline, width=1.6
        )

        c.create_line(px - body_w / 2, by0 + 3, px - body_w / 2 - 3.5 * scale, by1 - 2, fill=outfit_outline, width=1.8)
        c.create_line(px + body_w / 2, by0 + 3, px + body_w / 2 + 3.5 * scale, by1 - 2, fill=outfit_outline, width=1.8)

        hy = by0 - head_r + 0.5
        style_idx = idx % 4

        # Uzun saçlı karakterlerde başın arkasında saç katmanı
        if style_idx in (1, 3):
            hair_drop = head_r * (1.75 if style_idx == 3 else 1.25)
            c.create_oval(
                px - head_r * 1.15, hy - head_r * 0.6,
                px + head_r * 1.15, hy + hair_drop,
                fill=hair_color, outline=hair_color, width=1
            )

        c.create_oval(
            px - head_r, hy - head_r, px + head_r, hy + head_r,
            fill="#ffe4e6" if idx % 2 == 1 else "#dcfce7", outline="#1e293b", width=1.5
        )

        # Üst saç / perçem / topuz
        if style_idx == 0:
            c.create_arc(
                px - head_r * 1.05, hy - head_r * 1.25, px + head_r * 1.05, hy + head_r * 0.2,
                start=0, extent=180, fill=hair_color, outline=hair_color
            )
        elif style_idx == 1:
            c.create_arc(
                px - head_r * 1.1, hy - head_r * 1.2, px + head_r * 1.1, hy + head_r * 0.35,
                start=0, extent=180, fill=hair_color, outline=hair_color
            )
            bun_r = head_r * 0.45
            c.create_oval(px - bun_r, hy - head_r * 1.55, px + bun_r, hy - head_r * 0.75, fill=hair_color, outline=hair_color)
        elif style_idx == 2:
            c.create_rectangle(
                px - head_r * 1.02, hy - head_r * 1.12, px + head_r * 1.02, hy - head_r * 0.25,
                fill=hair_color, outline=hair_color
            )
        else:
            c.create_arc(
                px - head_r * 1.12, hy - head_r * 1.25, px + head_r * 1.12, hy + head_r * 0.3,
                start=0, extent=180, fill=hair_color, outline=hair_color
            )

        c.create_oval(px - head_r * 0.75, hy + 0.5, px - head_r * 0.35, hy + 2.4, fill="#fda4af", outline="")
        c.create_oval(px + head_r * 0.35, hy + 0.5, px + head_r * 0.75, hy + 2.4, fill="#fda4af", outline="")
        c.create_oval(px - 2.3, hy - 1.4, px - 0.9, hy + 0.2, fill="#0f172a", outline="")
        c.create_oval(px + 0.9, hy - 1.4, px + 2.3, hy + 0.2, fill="#0f172a", outline="")

    def _draw_scene(self) -> None:
        c = self.canvas
        c.delete("all")
        w = max(180, c.winfo_width())
        h = max(260, c.winfo_height())

        ground_y = h - 22
        c.create_rectangle(0, ground_y, w, h, fill="#86efac", outline="")
        top_y = 20
        shaft_h = max(120, ground_y - top_y)
        floor_h = shaft_h / self.floors

        sx0, sx1 = 36, w - 18
        c.create_rectangle(sx0, top_y, sx1, ground_y, fill="#f8fafc", outline="#1e293b", width=3)

        for i in range(self.floors):
            fl = self.floors - i
            y_top = top_y + i * floor_h
            y_bot = y_top + floor_h
            c.create_line(sx0, y_bot, sx1, y_bot, fill="#cbd5e1", width=2)
            active = fl == self.current_floor
            c.create_text(
                18, (y_top + y_bot) / 2, text=f"{fl}",
                fill="#0284c7" if active else "#475569",
                font=("Segoe UI", 10, "bold")
            )

        frac_from_top = self.floors - self.visual_floor
        cab_h = max(36, min(floor_h * 0.88, 84))
        cab_y0 = top_y + frac_from_top * floor_h + (floor_h - cab_h) / 2
        cab_y1 = cab_y0 + cab_h
        cab_x0 = sx0 + 10
        cab_x1 = sx1 - 10
        cab_w = max(40, cab_x1 - cab_x0)

        cab_color = "#fecdd3" if self.emergency else "#fef9c3"
        border_color = "#dc2626" if self.emergency else "#ca8a04"
        c.create_rectangle(cab_x0, cab_y0, cab_x1, cab_y1, fill=cab_color, outline=border_color, width=2.5)

        shown = min(self.passengers, 5)
        moving = abs(self.target_floor - self.visual_floor) > 0.05
        if shown > 0:
            slot_w = cab_w / (shown + 1)
            scale = max(0.72, min(1.15, cab_h / 68.0))
            for idx in range(shown):
                px = cab_x0 + slot_w * (idx + 1)
                self._draw_person(c, px, cab_y1 - 4, scale, idx, moving)

        half_w = cab_w / 2
        slide = half_w * 0.82 * self.door_open_ratio
        left_door_x1 = cab_x0 + half_w - slide
        right_door_x0 = cab_x0 + half_w + slide

        if left_door_x1 > cab_x0 + 2:
            c.create_rectangle(cab_x0 + 2, cab_y0 + 2, left_door_x1, cab_y1 - 2, fill="#60a5fa", outline="#1d4ed8", width=1.5)
        if right_door_x0 < cab_x1 - 2:
            c.create_rectangle(right_door_x0, cab_y0 + 2, cab_x1 - 2, cab_y1 - 2, fill="#60a5fa", outline="#1d4ed8", width=1.5)


class ParseTreeTab(tk.Frame):
    """Geniş ve rahat incelenebilen Parse Tree ekranı."""

    def __init__(self, master: tk.Misc, **kwargs: Any):
        super().__init__(master, bg=BG_CARD, padx=10, pady=10, **kwargs)
        self.root: Optional[ParseTreeNode] = None
        self.zoom: float = 1.0
        self.selected: Optional[ParseTreeNode] = None
        self.boxes: List[Tuple[float, float, float, float, ParseTreeNode]] = []

        bar = tk.Frame(self, bg=BG_CARD)
        bar.pack(fill=tk.X, pady=(0, 6))

        tk.Label(
            bar, text="Parse Tree Görünümü", bg=BG_CARD, fg=TEXT_LIGHT,
            font=("Segoe UI", 10, "bold")
        ).pack(side=tk.LEFT)

        tk.Button(bar, text="Sıfırla", bg="#374151", fg=TEXT_LIGHT, relief=tk.FLAT, padx=8, command=self.reset).pack(side=tk.RIGHT, padx=2)
        tk.Button(bar, text="+", bg="#374151", fg=TEXT_LIGHT, relief=tk.FLAT, padx=8, command=self.zoom_in).pack(side=tk.RIGHT, padx=2)
        tk.Button(bar, text="−", bg="#374151", fg=TEXT_LIGHT, relief=tk.FLAT, padx=8, command=self.zoom_out).pack(side=tk.RIGHT, padx=2)

        self.lbl_detail = tk.Label(
            self, text="Düğüme tıklayarak kural, değer ve satır bilgisini görebilirsin.",
            bg=BG_CANVAS, fg="#38bdf8", font=("Consolas", 9), anchor="w", padx=8, pady=5
        )
        self.lbl_detail.pack(fill=tk.X, pady=(0, 6))

        self.canvas = tk.Canvas(self, bg=BG_CANVAS, highlightthickness=1, highlightbackground="#334155")
        hsb = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.canvas.xview)
        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hsb.set, yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self._panning = False
        self._start_xy = (0, 0)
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
        self._start_xy = (e.x, e.y)
        self.canvas.scan_mark(e.x, e.y)

    def _drag(self, e: tk.Event) -> None:
        if abs(e.x - self._start_xy[0]) > 4 or abs(e.y - self._start_xy[1]) > 4:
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
                ch_n = len(getattr(node, "children", None) or [])
                self.lbl_detail.configure(
                    text=f"Düğüm: {nt}  |  Değer: {val!r}  |  Satır: {ln}  |  Çocuk: {ch_n}"
                )
                self.draw(self.root)
                break

    def _width(self, node: ParseTreeNode, gap: float) -> float:
        ch = getattr(node, "children", None) or []
        return gap if not ch else sum(self._width(c, gap) for c in ch)

    def draw(self, root: Optional[ParseTreeNode]) -> None:
        self.root = root
        self.canvas.delete("all")
        self.boxes.clear()
        if root is None:
            self.canvas.create_text(
                320, 180, text="Henüz Parse Tree yok.", fill=TEXT_SOFT, font=("Segoe UI", 10)
            )
            return

        nw, nh = 140 * self.zoom, 34 * self.zoom
        hgap, vgap = 158 * self.zoom, 74 * self.zoom
        pad = 36 * self.zoom

        def visit(n: ParseTreeNode, left: float, depth: int) -> Tuple[float, float]:
            ch = getattr(n, "children", None) or []
            cy = pad + depth * vgap
            if not ch:
                cx = left + hgap / 2
            else:
                pts = [visit(c, left + sum(self._width(prev, hgap) for prev in ch[:i]), depth + 1) for i, c in enumerate(ch)]
                cx = (pts[0][0] + pts[-1][0]) / 2
                for px, py in pts:
                    self.canvas.create_line(cx, cy + nh / 2, px, py - nh / 2, fill="#475569", width=1.6)

            sel = n is self.selected
            leaf = len(ch) == 0
            fill = "#92400e" if sel else ("#1e3a8a" if leaf else "#1e293b")
            bd = "#fbbf24" if sel else ("#60a5fa" if leaf else "#38bdf8")

            x0, y0, x1, y1 = cx - nw / 2, cy - nh / 2, cx + nw / 2, cy + nh / 2
            self.canvas.create_rectangle(x0, y0, x1, y1, fill=fill, outline=bd, width=2 if sel else 1.5)
            self.boxes.append((x0, y0, x1, y1, n))

            nt = str(getattr(n, "node_type", "Node"))
            val = getattr(n, "value", None)
            txt = f"{nt}: {val}" if val is not None else nt
            if len(txt) > 21:
                txt = txt[:19] + "…"
            self.canvas.create_text(cx, cy, text=txt, fill=TEXT_LIGHT, font=("Consolas", max(8, int(9 * self.zoom)), "bold"))
            return cx, cy

        visit(root, pad, 0)
        bb = self.canvas.bbox("all")
        if bb:
            self.canvas.configure(scrollregion=(bb[0] - 20, bb[1] - 20, bb[2] + 20, bb[3] + 20))


class CleanElevatorApp(tk.Tk):
    """2 ana bölmeden oluşan sade, düzenli ve anlaşılır derleyici + asansör arayüzü."""

    def __init__(self) -> None:
        super().__init__()
        self.title("P7 — Smart Elevator Control")
        self.geometry("1260x760")
        self.configure(bg=BG_APP)
        self.steps: List[Dict[str, Any]] = []
        self.step_idx: int = 0

        self._style()
        self._build_layout()
        self.editor.insert("1.0", SAMPLE_DSL)
        self.run_pipeline()

    def _style(self) -> None:
        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        st.configure("TNotebook", background=BG_APP, borderwidth=0)
        st.configure("TNotebook.Tab", background=BG_CARD, foreground=TEXT_SOFT, padding=[14, 7], font=("Segoe UI", 9, "bold"))
        st.map("TNotebook.Tab", background=[("selected", BLUE_BTN)], foreground=[("selected", TEXT_LIGHT)])

    def _build_layout(self) -> None:
        left = tk.Frame(self, bg=BG_APP, width=410)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(12, 6), pady=12)
        left.pack_propagate(False)

        self.elevator = CartoonElevatorWidget(left, on_dsl_action=self._append_dsl)
        self.elevator.pack(fill=tk.BOTH, expand=True)

        right = ttk.Notebook(self)
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 12), pady=12)

        code_tab = tk.Frame(right, bg=BG_CARD, padx=12, pady=12)
        right.add(code_tab, text="Kod & Çalıştır")

        ctrl = tk.Frame(code_tab, bg=BG_CARD)
        ctrl.pack(fill=tk.X, pady=(0, 8))

        tk.Button(
            ctrl, text="▶ Çalıştır", bg=BLUE_BTN, fg=TEXT_LIGHT, relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"), padx=14, pady=6, command=self.run_pipeline
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            ctrl, text="Dosya Aç", bg="#374151", fg=TEXT_LIGHT, relief=tk.FLAT,
            font=("Segoe UI", 9), padx=10, pady=6, command=self.open_file
        ).pack(side=tk.LEFT, padx=2)

        tk.Button(
            ctrl, text="◀ Adım", bg="#374151", fg=TEXT_LIGHT, relief=tk.FLAT,
            font=("Segoe UI", 9), padx=8, pady=6, command=self.prev_step
        ).pack(side=tk.LEFT, padx=(10, 2))

        tk.Button(
            ctrl, text="Adım ▶", bg="#374151", fg=TEXT_LIGHT, relief=tk.FLAT,
            font=("Segoe UI", 9), padx=8, pady=6, command=self.next_step
        ).pack(side=tk.LEFT, padx=2)

        self.sync_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            ctrl, text="Tuşları koda ekle", variable=self.sync_var,
            bg=BG_CARD, fg=TEXT_SOFT, selectcolor=BG_CANVAS, activebackground=BG_CARD,
            activeforeground=TEXT_LIGHT, font=("Segoe UI", 8)
        ).pack(side=tk.RIGHT)

        self.editor = tk.Text(
            code_tab, bg=BG_CANVAS, fg=TEXT_LIGHT, insertbackground="#38bdf8",
            relief=tk.FLAT, font=("Consolas", 10), padx=10, pady=10, height=16, undo=True
        )
        self.editor.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        self.output_box = tk.Text(
            code_tab, bg=BG_CANVAS, fg=TEXT_LIGHT, relief=tk.FLAT,
            font=("Consolas", 9), padx=10, pady=8, height=7, state=tk.DISABLED
        )
        self.output_box.pack(fill=tk.X)

        self.tree_tab = ParseTreeTab(right)
        right.add(self.tree_tab, text="Parse Tree")

    def _append_dsl(self, line: str) -> None:
        if self.sync_var.get():
            self.editor.insert(tk.END, line)
            self.editor.see(tk.END)

    def _set_output(self, text: str, err: bool = False) -> None:
        self.output_box.configure(state=tk.NORMAL)
        self.output_box.delete("1.0", tk.END)
        self.output_box.tag_config("e", foreground=RED_ERR)
        self.output_box.tag_config("o", foreground=GREEN_OK)
        self.output_box.insert(tk.END, text, "e" if err else "o")
        self.output_box.configure(state=tk.DISABLED)

    def open_file(self) -> None:
        path = filedialog.askopenfilename(filetypes=[("DSL / Text", "*.txt *.dsl"), ("All Files", "*.*")])
        if not path:
            return
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        self.editor.delete("1.0", tk.END)
        self.editor.insert("1.0", content)
        self.run_pipeline()

    def _steps_from_tree(self, root: ParseTreeNode) -> List[Dict[str, Any]]:
        res: List[Dict[str, Any]] = []
        floors, cap, max_w = 5, 5, 350
        fl, door, pax, load = 1, False, 0, 0

        def walk(n: ParseTreeNode) -> None:
            nonlocal floors, cap, max_w, fl, door, pax, load
            nt = getattr(n, "node_type", "")
            ch = getattr(n, "children", None) or []
            nums = [
                int(getattr(c, "value"))
                for c in ch
                if getattr(c, "node_type", "") == "INT_LIT" and str(getattr(c, "value", "")).isdigit()
            ]

            if nt == "BuildingDecl" and nums:
                floors = nums[0]
                res.append({"msg": f"Bina: {floors} kat", "floors": floors, "floor": fl, "door_open": door, "passengers": pax, "load": load, "capacity": cap, "max_weight": max_w})
                return
            if nt == "ElevatorDecl" and len(nums) >= 2:
                cap, max_w = nums[0], nums[1]
                res.append({"msg": f"Asansör: {cap} kişi, {max_w} kg", "floors": floors, "floor": fl, "door_open": door, "passengers": pax, "load": load, "capacity": cap, "max_weight": max_w})
                return
            if nt in ("CallStmt", "MoveStmt") and nums:
                target = nums[0]
                if not door:
                    fl = target
                res.append({"msg": f"{nt} -> Kat {target}", "floors": floors, "floor": fl, "door_open": door, "passengers": pax, "load": load, "capacity": cap, "max_weight": max_w})
                return
            if nt == "DoorStmt":
                door = any(getattr(c, "node_type", "") == "KW_OPEN" for c in ch)
                res.append({"msg": "Kapı açıldı" if door else "Kapı kapandı", "floors": floors, "floor": fl, "door_open": door, "passengers": pax, "load": load, "capacity": cap, "max_weight": max_w})
                return
            if nt == "BoardStmt" and len(nums) >= 2:
                pax += nums[0]
                load += nums[1]
                res.append({"msg": f"+{nums[0]} yolcu bindi (+{nums[1]} kg)", "floors": floors, "floor": fl, "door_open": door, "passengers": pax, "load": load, "capacity": cap, "max_weight": max_w})
                return
            if nt == "ExitStmt" and len(nums) >= 2:
                pax = max(0, pax - nums[0])
                load = max(0, load - nums[1])
                res.append({"msg": f"-{nums[0]} yolcu indi (-{nums[1]} kg)", "floors": floors, "floor": fl, "door_open": door, "passengers": pax, "load": load, "capacity": cap, "max_weight": max_w})
                return
            if nt == "EmergencyStmt":
                res.append({"msg": "EMERGENCY STOP!", "floors": floors, "floor": fl, "door_open": door, "passengers": pax, "load": load, "capacity": cap, "max_weight": max_w, "emergency": True})
                return
            for c in ch:
                walk(c)

        walk(root)
        return res

    def run_pipeline(self) -> None:
        src = self.editor.get("1.0", tk.END)
        if tokenize is None or ElevatorParser is None:
            self._set_output("Scanner veya Parser modülü bulunamadı.", err=True)
            return

        try:
            tokens: List[Token] = tokenize(src)
        except LexicalError as exc:
            self.tree_tab.draw(None)
            self._set_output(str(exc), err=True)
            return

        try:
            tree = ElevatorParser(tokens).parse()
        except ParseError as exc:
            self.tree_tab.draw(None)
            self._set_output(str(exc), err=True)
            return

        self.tree_tab.draw(tree)

        self.steps = []
        self.step_idx = 0
        try:
            if ElevatorSimulator is not None:
                sim = ElevatorSimulator()
                out = sim.run(tree) if hasattr(sim, "run") else sim.execute(tree)
                if isinstance(out, list) and out:
                    self.steps = out
            if not self.steps:
                self.steps = self._steps_from_tree(tree)
        except SemanticError as exc:
            self._set_output(str(exc), err=True)
            return

        self._set_output(f"Başarılı: {len(tokens)} token, {len(self.steps)} adım hazır.")
        if self.steps:
            self._apply_step(0)

    def _apply_step(self, i: int) -> None:
        self.step_idx = max(0, min(i, len(self.steps) - 1))
        st = self.steps[self.step_idx]
        self.elevator.set_from_step(st)
        self._set_output(f"Adım {self.step_idx + 1}/{len(self.steps)}: {st.get('msg', '')}")

    def next_step(self) -> None:
        if self.step_idx + 1 < len(self.steps):
            self._apply_step(self.step_idx + 1)

    def prev_step(self) -> None:
        if self.step_idx - 1 >= 0:
            self._apply_step(self.step_idx - 1)


if __name__ == "__main__":
    CleanElevatorApp().mainloop()
