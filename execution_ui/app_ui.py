import tkinter as tk
from tkinter import filedialog, messagebox
from execution_ui.simulator import ElevatorSimulator, SemanticError


DEFAULT_TEMPLATE = """BUILDING 6 FLOORS;
ELEVATOR CAPACITY 5 MAX_WEIGHT 450;

CALL FLOOR 1;
OPEN DOOR;
BOARD 1 WEIGHT 80;
CLOSE DOOR;
"""


class ElevatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Elevator Control Language - DSL Simulator (P7)")
        self.root.geometry("1220x680")

        self.snapshots = []
        self.step_index = 0
        self.floor_cmd_mode = tk.StringVar(value="CALL")

        # Üst Bar
        top_bar = tk.Frame(root, pady=10, padx=10, bg="#ffffff")
        top_bar.pack(fill=tk.X)

        tk.Button(
            top_bar,
            text="Dosya Seç ve Çalıştır",
            command=self.load_file,
            bg="#2563eb",
            fg="white",
            font=("Arial", 11, "bold")
        ).pack(side=tk.LEFT, padx=5)

        self.btn_prev = tk.Button(
            top_bar,
            text="<- Önceki Adım",
            command=self.prev_step,
            state=tk.DISABLED
        )
        self.btn_prev.pack(side=tk.LEFT, padx=5)

        self.btn_next = tk.Button(
            top_bar,
            text="Sonraki Adım ->",
            command=self.next_step,
            state=tk.DISABLED
        )
        self.btn_next.pack(side=tk.LEFT, padx=5)

        # Ana Gövde
        main_frame = tk.Frame(root, padx=10, pady=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Sol Panel: Bina Çizimi
        self.canvas = tk.Canvas(
            main_frame,
            width=300,
            height=540,
            bg="white",
            relief=tk.SOLID,
            borderwidth=1
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        # Orta Panel: Durum ve Event Log
        center_frame = tk.Frame(main_frame)
        center_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        self.lbl_status = tk.Label(
            center_frame,
            text="Durum: Dosya Seçin veya Sağdan Çalıştırın...",
            font=("Arial", 12, "bold"),
            anchor="w",
            justify=tk.LEFT
        )
        self.lbl_status.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            center_frame,
            text="Olay Günlüğü (Event Log) ve Derleyici Çıktıları:",
            font=("Arial", 10, "bold"),
            anchor="w"
        ).pack(fill=tk.X)

        self.txt_output = tk.Text(
            center_frame,
            font=("Consolas", 10),
            state=tk.DISABLED
        )
        self.txt_output.pack(fill=tk.BOTH, expand=True)

        # Sağ Panel: İnteraktif Kontrol Paneli ve Canlı Kod
        control_panel = tk.Frame(
            main_frame,
            width=320,
            bg="#f8fafc",
            relief=tk.GROOVE,
            borderwidth=1,
            padx=10,
            pady=10
        )
        control_panel.pack(side=tk.RIGHT, fill=tk.Y)
        control_panel.pack_propagate(False)

        tk.Label(
            control_panel,
            text="İnteraktif Kontrol Paneli",
            font=("Arial", 11, "bold"),
            bg="#f8fafc",
            fg="#0f172a"
        ).pack(anchor="w", pady=(0, 4))

        # CALL / GO TO Mod Seçimi
        mode_frame = tk.Frame(control_panel, bg="#f8fafc")
        mode_frame.pack(fill=tk.X, pady=(2, 4))

        tk.Radiobutton(
            mode_frame,
            text="Dış Çağrı (CALL)",
            variable=self.floor_cmd_mode,
            value="CALL",
            bg="#f8fafc",
            font=("Arial", 9, "bold"),
            fg="#0369a1"
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Radiobutton(
            mode_frame,
            text="İç Seçim (GO TO)",
            variable=self.floor_cmd_mode,
            value="GOTO",
            bg="#f8fafc",
            font=("Arial", 9, "bold"),
            fg="#1d4ed8"
        ).pack(side=tk.LEFT)

        self.floor_buttons_frame = tk.Frame(control_panel, bg="#f8fafc")
        self.floor_buttons_frame.pack(fill=tk.X, pady=(2, 8))

        tk.Label(
            self.floor_buttons_frame,
            text="Dosya yükleyin veya alttaki kodu çalıştırın.",
            font=("Arial", 9, "italic"),
            bg="#f8fafc",
            fg="#64748b"
        ).pack(anchor="w")

        # Yolcu ve Kapı Kontrolleri
        tk.Label(
            control_panel,
            text="Yolcu & Kapı Komutları (Kurallara Tabi):",
            font=("Arial", 9, "bold"),
            bg="#f8fafc",
            fg="#334155"
        ).pack(anchor="w", pady=(2, 2))

        action_frame = tk.Frame(control_panel, bg="#f8fafc")
        action_frame.pack(fill=tk.X, pady=(0, 8))

        self.btn_board = tk.Button(
            action_frame,
            text="+1 Yolcu (BOARD 1 WEIGHT 80)",
            command=self.interactive_board,
            bg="#16a34a",
            fg="white",
            font=("Arial", 9, "bold"),
            state=tk.DISABLED
        )
        self.btn_board.pack(fill=tk.X, pady=2)

        self.btn_exit = tk.Button(
            action_frame,
            text="-1 Yolcu (EXIT 1 WEIGHT 80)",
            command=self.interactive_exit,
            bg="#ea580c",
            fg="white",
            font=("Arial", 9, "bold"),
            state=tk.DISABLED
        )
        self.btn_exit.pack(fill=tk.X, pady=2)

        self.btn_toggle_door = tk.Button(
            action_frame,
            text="Kapıyı Aç / Kapat (OPEN / CLOSE DOOR)",
            command=self.interactive_toggle_door,
            bg="#475569",
            fg="white",
            font=("Arial", 9, "bold"),
            state=tk.DISABLED
        )
        self.btn_toggle_door.pack(fill=tk.X, pady=2)

        # Canlı DSL Kod Görünümü
        tk.Label(
            control_panel,
            text="Aktif DSL Kaynak Kodu (Düzenlenebilir):",
            font=("Arial", 9, "bold"),
            bg="#f8fafc",
            fg="#334155"
        ).pack(anchor="w", pady=(4, 2))

        self.txt_code = tk.Text(
            control_panel,
            font=("Consolas", 9),
            height=11,
            bg="#ffffff"
        )
        self.txt_code.pack(fill=tk.BOTH, expand=True, pady=(0, 6))
        self.txt_code.insert("1.0", DEFAULT_TEMPLATE)

        self.btn_run_editor = tk.Button(
            control_panel,
            text="Editördeki Kodu Derle & Çalıştır",
            command=self.run_from_editor,
            bg="#2563eb",
            fg="white",
            font=("Arial", 9, "bold")
        )
        self.btn_run_editor.pack(fill=tk.X)

    # Bina ve asansör çizimi
    def draw_building(self, snap):
        self.canvas.delete("all")
        total_floors = snap["total_floors"] or 1
        current_floor = snap["current_floor"]
        door_open = snap["door_open"]

        canvas_height = 510
        margin_top = 15
        usable_height = canvas_height - 30
        floor_height = usable_height / total_floors

        for f in range(1, total_floors + 1):
            y_bottom = margin_top + usable_height - (f - 1) * floor_height
            y_top = y_bottom - floor_height
            self.canvas.create_line(15, y_bottom, 285, y_bottom, fill="#cbd5e1", width=2)
            self.canvas.create_text(
                45,
                (y_top + y_bottom) / 2,
                text=f"{f}. Kat",
                font=("Arial", 10, "bold")
            )

        self.canvas.create_rectangle(
            95, margin_top, 245, margin_top + usable_height,
            outline="#64748b", width=2
        )
        cab_bottom = margin_top + usable_height - (current_floor - 1) * floor_height - 4
        cab_top = cab_bottom - floor_height + 8

        cab_color = "#f59e0b" if door_open else "#2563eb"
        door_text = "KAPI AÇIK" if door_open else "KAPI KAPALI"

        self.canvas.create_rectangle(
            105, cab_top, 235, cab_bottom,
            fill=cab_color, outline="#1e293b", width=2
        )
        self.canvas.create_text(
            170,
            (cab_top + cab_bottom) / 2,
            text=door_text,
            fill="white",
            font=("Arial", 9, "bold")
        )

    def _rebuild_floor_buttons(self, total_floors):
        for widget in self.floor_buttons_frame.winfo_children():
            widget.destroy()

        if not total_floors or total_floors < 1:
            return

        cols = 3
        for f in range(1, total_floors + 1):
            btn = tk.Button(
                self.floor_buttons_frame,
                text=f"{f}. Kat",
                width=7,
                bg="#e2e8f0",
                font=("Arial", 9, "bold"),
                command=lambda target=f: self.interactive_floor_action(target)
            )
            btn.grid(row=(f - 1) // cols, column=(f - 1) % cols, padx=3, pady=3, sticky="ew")

        self.btn_board.config(state=tk.NORMAL)
        self.btn_exit.config(state=tk.NORMAL)
        self.btn_toggle_door.config(state=tk.NORMAL)

    def update_view(self):
        if not self.snapshots:
            return
        snap = self.snapshots[self.step_index]
        self.draw_building(snap)

        self.lbl_status.config(
            text=f"Adım {self.step_index + 1}/{len(self.snapshots)}  |  "
                 f"Kat: {snap['current_floor']}/{snap['total_floors']}  |  "
                 f"Kapı: {'AÇIK' if snap['door_open'] else 'KAPALI'}  |  "
                 f"Yük: {snap['load']}/{snap['max_weight']} kg ({snap['passengers']}/{snap['max_capacity']} kişi)"
        )

        self.btn_prev.config(state=tk.NORMAL if self.step_index > 0 else tk.DISABLED)
        self.btn_next.config(state=tk.NORMAL if self.step_index < len(self.snapshots) - 1 else tk.DISABLED)

    def next_step(self):
        if self.step_index < len(self.snapshots) - 1:
            self.step_index += 1
            self.update_view()

    def prev_step(self):
        if self.step_index > 0:
            self.step_index -= 1
            self.update_view()

    # Saf DSL Komut Üreticiler
    def interactive_floor_action(self, target_floor):
        if not self.snapshots:
            return
        if self.floor_cmd_mode.get() == "CALL":
            self._append_and_compile(f"CALL FLOOR {target_floor};")
        else:
            self._append_and_compile(f"GO TO FLOOR {target_floor};")

    def interactive_board(self):
        if not self.snapshots:
            return
        self._append_and_compile("BOARD 1 WEIGHT 80;")

    def interactive_exit(self):
        if not self.snapshots:
            return
        self._append_and_compile("EXIT 1 WEIGHT 80;")

    def interactive_toggle_door(self):
        if not self.snapshots:
            return
        last_snap = self.snapshots[-1]
        cmd = "CLOSE DOOR;" if last_snap["door_open"] else "OPEN DOOR;"
        self._append_and_compile(cmd)

    def _append_and_compile(self, new_command):
        previous_code = self.txt_code.get("1.0", tk.END).strip()
        updated_code = f"{previous_code}\n{new_command}\n"
        success = self.compile_and_run(updated_code, jump_to_end=True)
        if not success:
            self.txt_code.delete("1.0", tk.END)
            self.txt_code.insert("1.0", previous_code + "\n")

    def run_from_editor(self):
        code = self.txt_code.get("1.0", tk.END).strip()
        if not code:
            messagebox.showwarning("Uyarı", "Çalıştırılacak kod bulunamadı.")
            return
        self.compile_and_run(code, jump_to_end=False)

    def load_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
        if not file_path:
            return

        with open(file_path, "r", encoding="utf-8") as f:
            source_code = f.read()

        self.compile_and_run(source_code, jump_to_end=False)

    def compile_and_run(self, source_code, jump_to_end=False):
        self.txt_code.delete("1.0", tk.END)
        self.txt_code.insert("1.0", source_code)

        self._clear_output()
        self._write_output("Derleme başlatıldı...\n" + "-" * 40 + "\n")

        try:
            from scanner.lexer import tokenize
            tokens = tokenize(source_code)
            self._write_output("=== 1. TOKEN LİSTESİ (SCANNER) ===\n")
            for tok in tokens:
                self._write_output(f"{tok}\n")

            from parser.parser import ElevatorParser, format_parse_tree
            parser = ElevatorParser(tokens)
            tree = parser.parse()
            self._write_output("\n=== 2. PARSE TREE (PARSER) ===\n")
            self._write_output(format_parse_tree(tree) + "\n")

            sim = ElevatorSimulator()
            sim.execute(tree)

            self._write_output("\n=== 3. EVENT LOG (EXECUTION) ===\n")
            for log in sim.logs:
                self._write_output(f"-> {log}\n")

            self.snapshots = sim.snapshots
            self.step_index = len(self.snapshots) - 1 if jump_to_end else 0
            self._rebuild_floor_buttons(self.snapshots[-1]["total_floors"])
            self.update_view()
            return True

        except SemanticError as e:
            messagebox.showerror("Semantic Error", str(e))
            self._write_output(f"\nSEMANTIC HATA: {e}\n")
            return False
        except Exception as e:
            messagebox.showerror("Derleme Hatası", str(e))
            self._write_output(f"\nHATA: {e}\n")
            return False

    def _clear_output(self):
        self.txt_output.config(state=tk.NORMAL)
        self.txt_output.delete("1.0", tk.END)
        self.txt_output.config(state=tk.DISABLED)

    def _write_output(self, text):
        self.txt_output.config(state=tk.NORMAL)
        self.txt_output.insert(tk.END, text)
        self.txt_output.see(tk.END)
        self.txt_output.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    app = ElevatorApp(root)
    root.mainloop()