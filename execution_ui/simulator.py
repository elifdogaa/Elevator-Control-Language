from shared.models import ParseTreeNode
class SemanticError(Exception):
    def __init__(self,message:str,line: None):
        prefix = f"[Semantic Error] Satır {line}:" if line is not None else "[Semantic Error]"
        super().__init__(f"{prefix}{message}")
class ElevatorSimulator:
    def __init__(self):
        # Bina & Asansör ayarları
        self.total_floors = None
        self.max_capacity = None
        self.max_weight = None

        # Anlık durum (State)
        self.current_floor = 1
        self.door_open = False
        self.passengers = 0
        self.load = 0
        self.emergency_stopped = False

        # Loglar ve arayüz için adım adım kareler (snapshots)
        self.logs = []
        self.snapshots = []

    def _save_step(self, message: str):
        self.logs.append(message)
        self.snapshots.append({
            "message": message,
            "total_floors": self.total_floors,
            "current_floor": self.current_floor,
            "door_open": self.door_open,
            "passengers": self.passengers,
            "max_capacity": self.max_capacity,
            "load": self.load,
            "max_weight": self.max_weight,
            "emergency": self.emergency_stopped,
        })

    # Ağaç üzerinde gezen ana fonksiyon (Tree Traversal)
    def execute(self, node: ParseTreeNode):
        if node is None or self.emergency_stopped:
            return

        t = node.node_type

        if t == "Program":
            for child in node.children:
                self.execute(child)

        elif t == "BuildingDecl":
            # [BUILDING, INT_LIT, FLOORS, ;]
            floors = int(node.children[1].value)
            if floors < 1:
                raise SemanticError("Bina en az 1 katlı olmalıdır.", node.line)
            self.total_floors = floors
            self._save_step(f"Bina tanımlandı: {self.total_floors} katlı.")

        elif t == "ElevatorDecl":
            # [ELEVATOR, CAPACITY, INT_LIT, MAX_WEIGHT, INT_LIT, ;]
            cap = int(node.children[2].value)
            weight = int(node.children[4].value)
            if cap < 1 or weight <= 0:
                raise SemanticError("Kapasite ve maksimum ağırlık 0'dan büyük olmalıdır.", node.line)
            self.max_capacity = cap
            self.max_weight = weight
            self._save_step(f"Asansör ayarlandı: Kapasite={cap} kişi, Max Ağırlık={weight} kg.")

        elif t == "StmtList":
            for stmt in node.children:
                self.execute(stmt)

        elif t == "Stmt":
            # Stmt düğümünün altında tek bir komut düğümü var (CallStmt, MoveStmt vb.)
            self.execute(node.children[0])

        elif t == "CallStmt":
            # [CALL, FLOOR, INT_LIT, ;]
            target = int(node.children[2].value)
            self._check_floor(target, node.line)
            self._save_step(f"CALL: {target}. kattan çağrı alındı.")

        elif t == "MoveStmt":
            # [GO, TO, FLOOR, INT_LIT, ;]
            target = int(node.children[3].value)
            self._check_floor(target, node.line)
            if self.door_open:
                raise SemanticError(f"Kapı açıkken {target}. kata hareket edilemez!", node.line)
            if self.current_floor == target:
                self._save_step(f"GO TO: Asansör zaten {target}. katta, hareket edilmedi.")
            else:
                old_floor = self.current_floor
                self.current_floor = target
                self._save_step(f"GO TO: Kabin {old_floor}. kattan {target}. kata gitti.")
            

        elif t == "DoorStmt":
            # [(OPEN | CLOSE), DOOR, ;]
            action = node.children[0].node_type
            if action == "KW_OPEN":
                self.door_open = True
                self._save_step(f"OPEN DOOR: {self.current_floor}. katta kapı açıldı.")
            else:
                self.door_open = False
                self._save_step(f"CLOSE DOOR: {self.current_floor}. katta kapı kapandı.")

        elif t == "BoardStmt":
            # [BOARD, INT_LIT, WEIGHT, INT_LIT, ;]
            if not self.door_open:
                raise SemanticError("Kapı kapalıyken yolcu binemez!", node.line)
            count = int(node.children[1].value)
            weight = int(node.children[3].value)

            if self.passengers + count > self.max_capacity:
                raise SemanticError(
                    f"Kapasite aşımı! Mevcut: {self.passengers}, Binen: {count}, Max: {self.max_capacity}",
                    node.line
                )
            if self.load + weight > self.max_weight:
                raise SemanticError(
                    f"Ağırlık aşımı! Mevcut: {self.load} kg, Eklenen: {weight} kg, Max: {self.max_weight} kg",
                    node.line
                )
            self.passengers += count
            self.load += weight
            self._save_step(
                f"BOARD: {count} yolcu ({weight} kg) bindi. Yük: {self.passengers}/{self.max_capacity} kişi, {self.load}/{self.max_weight} kg."
            )

        elif t == "ExitStmt":
            # [EXIT, INT_LIT, WEIGHT, INT_LIT, ;]
            if not self.door_open:
                raise SemanticError("Kapı kapalıyken yolcu inemez!", node.line)
            count = int(node.children[1].value)
            weight = int(node.children[3].value)

            if count > self.passengers or weight > self.load:
                raise SemanticError(
                    f"Tutarsız iniş! İçeride {self.passengers} kişi ({self.load} kg) varken {count} kişi ({weight} kg) inemez.",
                    node.line
                )
            rem_p = self.passengers - count
            rem_w = self.load - weight
            if rem_p == 0 and rem_w != 0:
                raise SemanticError("Tüm yolcular indiği halde kabinde ağırlık kaldı!", node.line)
            if rem_p > 0 and rem_w <= 0:
                raise SemanticError("Kabinde yolcu kalmasına rağmen ağırlık 0 olamaz!", node.line)

            self.passengers = rem_p
            self.load = rem_w
            self._save_step(
                f"EXIT: {count} yolcu ({weight} kg) indi. Yük: {self.passengers}/{self.max_capacity} kişi, {self.load}/{self.max_weight} kg."
            )

        elif t == "WaitStmt":
            # [WAIT, INT_LIT, ;]
            sec = int(node.children[1].value)
            self._save_step(f"WAIT: Asansör {sec} saniye bekledi.")

        elif t == "EmergencyStmt":
            # [EMERGENCY, STOP, ;]
            self.emergency_stopped = True
            self._save_step("EMERGENCY STOP: Acil durum durdurması devreye girdi! Simülasyon durduruldu.")

        elif t == "IfStmt":
            # [IF, Condition, {, StmtList, }] veya [IF, Condition, {, StmtList, }, ELSE, {, StmtList, }]
            cond_node = node.children[1]
            result = self._eval_condition(cond_node)
            self._save_step(f"IF koşulu değerlendirildi -> {'DOĞRU' if result else 'YANLIŞ'}")

            if result:
                self.execute(node.children[3])
            elif len(node.children) > 5:  # ELSE bloğu varsa
                self.execute(node.children[7])

        elif t == "RepeatStmt":
            # [REPEAT, INT_LIT, {, StmtList, }]
            times = int(node.children[1].value)
            self._save_step(f"REPEAT: Blok {times} kez tekrarlanacak.")
            for _ in range(times):
                if self.emergency_stopped:
                    break
                self.execute(node.children[3])

    def _check_floor(self, floor: int, line: int):
        if floor < 1 or floor > self.total_floors:
            raise SemanticError(
                f"Geçersiz kat: {floor}. Bina 1 ile {self.total_floors} kat arasındadır.",
                line
            )

    def _eval_condition(self, cond_node: ParseTreeNode) -> bool:
        # [VAR_TOK, OP_TOK, INT_LIT]
        var_type = cond_node.children[0].node_type
        op_type = cond_node.children[1].node_type
        limit = int(cond_node.children[2].value)

        if var_type == "KW_LOAD":
            val = self.load
        elif var_type == "KW_PASSENGERS":
            val = self.passengers
        else:  # KW_FLOOR
            val = self.current_floor

        ops = {
            "OP_LTE": val <= limit,
            "OP_GTE": val >= limit,
            "OP_EQ": val == limit,
            "OP_NEQ": val != limit,
            "OP_LT": val < limit,
            "OP_GT": val > limit,
        }
        return ops[op_type]