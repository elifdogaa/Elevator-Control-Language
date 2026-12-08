import tkinter as tk
from tkinter import filedialog,messagebox
from execution_ui.simulator import ElevatorSimulator, SemanticError
#Framelari ayırdım ve içeriklerini hizaladım
class ElevatorApp:
    def __init__(self,root):
        self.root = root
        self.root.title("Elevator Control Language- DSL Simulator (P7)")
        self.root.geometry("1050x650")
        
        self.snapshots= []
        self.step_index = 0
        
        top_bar = tk.Frame(root, pady=10,padx=10,bg="#ffffff")
        top_bar.pack(fill=tk.X)
        tk.Button(
            top_bar,
            text="Dosya Seç ve Çalıştır",
            command=self.load_file,
            bg="#2563eb", 
            fg="white",
            font=("Arial",11,"bold")).pack(side=tk.LEFT,padx=5)
        self.btn_prev = tk.Button(
            top_bar,
            text = "<- Önceki Adım",
            command=self.prev_step,
            state=tk.DISABLED
        )
        self.btn_prev.pack(side=tk.LEFT,padx=5)
        self.btn_next =tk.Button(
            top_bar,
            text="Sonraki Adım->",
            command=self.next_step,
            state=tk.DISABLED
            
        )
        self.btn_next.pack(side=tk.LEFT,padx=5)
        
        
        main_frame = tk.Frame(root,padx=10,pady=10)
        main_frame.pack(fill=tk.BOTH,expand=True)
        
        self.canvas= tk.Canvas(
            main_frame,
            width=320,
            height=520,
            bg="white",
            relief= tk.SOLID,
            borderwidth=1
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.Y,padx=(0,10))
        
        right_frame = tk.Frame(main_frame)
        right_frame.pack(side=tk.LEFT,fill=tk.BOTH,expand=True)
        
        self.lbl_status= tk.Label(
            right_frame,
            text="Durum: Dosya Bekleniyor...",
            font=("Arial",13,"bold"),
            anchor="w",
            justify=tk.LEFT
        )
        self.lbl_status.pack(
            fill=tk.X,pady=(0,10)
        )
        
        tk.Label(
            right_frame,
            text="Olay Günlüğü (Event Log) ve Derleyici Çıktıları:",
            font=("Arial",11,"bold"),
            anchor="w",
            ).pack(fill=tk.X)
        self.txt_output= tk.Text(
            right_frame,
            font=("Consolas",11),
            
            state=tk.DISABLED
            
        )
        self.txt_output.pack(fill=tk.BOTH,expand=True)
# bina ve asansör çizimi
    def draw_building(self,snap):
        """O anki fotoğraf karesine (snap) göre binayı ve kabini çizer"""
        self.canvas.delete("all")
        total_floors= snap["total_floors"] or 1
        current_floor = snap["current_floor"]
        door_open = snap["door_open"]

        canvas_height= 500
        margin_top=10
        usable_height= canvas_height - 20
        floor_height = usable_height / total_floors
        
        for  f in range(1,total_floors+1):
            y_bottom= margin_top + usable_height -(f-1) * floor_height
            y_top= y_bottom- floor_height
            self.canvas.create_line(
                20,y_bottom,
                300,y_bottom,
                fill="#cbd5e1",
                width=2
            )
            self.canvas.create_text(
                40,
                (y_top+ y_bottom)/2,
                text=f"{f}. Kat",
                font=("Arial",10,"bold")
            )
        
        self.canvas.create_rectangle(100, margin_top, 240, margin_top + usable_height, outline="#64748b", width=2)
        cab_bottom = margin_top + usable_height - (current_floor - 1) * floor_height - 4
        cab_top = cab_bottom - floor_height + 8
        
        cab_color = "#f59e0b" if door_open else "#2563eb"
        door_text = "KAPI AÇIK" if door_open else "KAPI KAPALI"
        
        self.canvas.create_regtangular(
            110,cab_top,
            230,cab_bottom,
            fill=cab_color,
            outline="#1e293b",
            width=2
        )
        self.canvas.create_text(
            170,
            (cab_top+cab_bottom)/2,
            text=door_text,
            fill="white",
            font=("Arial",10,"bold")
        )
        
    #butona basılınca ekranın güncellendiği kısım
    def update_view(self):
        if not self.snapshots:
            return
        snap= self.snapshots[self.step_index]
        self.draw_building(snap)
        
        self.lbl_status.config(
            text=f"Adım {self.step_index + 1}/{len(self.snapshots)}  |  "
                 f"Kat: {snap['current_floor']}/{snap['total_floors']}  |  "
                 f"Kapı: {'AÇIK' if snap['door_open'] else 'KAPALI'}  |  "
                 f"Yük: {snap['load']}/{snap['max_weight']} kg ({snap['passengers']}/{snap['max_capacity']} kişi)"
                 
        )
        
        self.btn_prev.config(
            state=tk.NORMAL
            if self.step_index >0 
            else tk.DISABLED
        )
        self.btn_next.config(
            state=tk.NORMAL if self.step_index < len(self.snapshots) - 1 else tk.DISABLED
        )

    def next_step(self):
        if self.step_index < len(self.snapshots) - 1:
            self.step_index += 1
            self.update_view()

    def prev_step(self):
        if self.step_index > 0:
            self.step_index -= 1
            self.update_view()
        
        
        
        
    def load_file(self):
        file_path = filedialog.askopenfilename(filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
        if not file_path:
            return

        with open(file_path, "r", encoding="utf-8") as f:
            source_code = f.read()

        self._write_output("Dosya yüklendi. Derleme başlıyor...\n" + "-" * 40 + "\n")

        try:
            # 1. AHSEN'İN KISMI (Ahsen lexer.py dosyasını atınca buradaki fonksiyon adını eşitleyeceğiz)
            from scanner.lexer import tokenize
            tokens = tokenize(source_code)
            self._write_output("=== 1. TOKEN LİSTESİ (SCANNER) ===\n")
            for tok in tokens:
                self._write_output(f"{tok}\n")

            # 2. TUĞBA'NIN KISMI (Tuğba'nın gönderdiği ElevatorParser sınıfı)
            from parser.parser import ElevatorParser, format_parse_tree
            parser = ElevatorParser(tokens)
            tree = parser.parse()
            self._write_output("\n=== 2. PARSE TREE (PARSER) ===\n")
            self._write_output(format_parse_tree(tree) + "\n")

            # 3. SENİN KISMIN (Simülasyon Motoru)
            sim = ElevatorSimulator()
            sim.execute(tree)

            self._write_output("\n=== 3. EVENT LOG (EXECUTION) ===\n")
            for log in sim.logs:
                self._write_output(f"-> {log}\n")

            # Fotoğraf albümünü arayüze yükle ve ilk kareyi göster
            self.snapshots = sim.snapshots
            self.step_index = 0
            self.update_view()

        except SemanticError as e:
            messagebox.showerror("Semantic Error", str(e))
            self._write_output(f"\nHATA: {e}\n")
        except Exception as e:
            messagebox.showerror("Derleme Hatası", str(e))
            self._write_output(f"\nHATA: {e}\n")

    def _write_output(self, text):
        self.txt_output.config(state=tk.NORMAL)
        self.txt_output.insert(tk.END, text)
        self.txt_output.see(tk.END)
        self.txt_output.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    app = ElevatorApp(root)
    root.mainloop()  



