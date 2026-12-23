from shared.models import ParseTreeNode


class SemanticError(Exception):
    def __init__(self, message: str, line: int = None):
        prefix = f"[Semantic Error] Satır {line}:" if line is not None else "[Semantic Error]"
        super().__init__(f"{prefix} {message}")
        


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

        # Eşzamanlı çağrı kuyruğu: [(target_floor, line_number, attached_stmts), ...]
        self.pending_calls = []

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

    def _execute_call_package(self, target: int, line: int, attached_stmts: list):
        """CALL hedefine gider ve o kata ait kapı/yolcu komutlarını anında çalıştırır."""
        if self.door_open:
            raise SemanticError(f"Kapı açıkken {target}. kattan gelen çağrıya gidilemez!", line)
        if self.current_floor == target:
            self._save_step(f"CALL: Asansör zaten {target}. katta, çağrı karşılandı.")
        else:
            old_floor = self.current_floor
            self.current_floor = target
            self._save_step(f"CALL: {target}. kattan çağrı karşılandı (Kabin {old_floor} -> {target}. kat).")

        for sub_stmt in attached_stmts:
            if self.emergency_stopped:
                break
            self.execute(sub_stmt)

    def _flush_calls(self):
        """Sadece CALL paketlerinden oluşan kuyruğu konuma göre sıralayıp işler."""
        if not self.pending_calls:
            return

        calls = self.pending_calls[:]
        self.pending_calls.clear()

        if len(calls) == 1:
            ordered = calls
            algo_note = "Tekli çağrı"
        else:
            targets = [c[0] for c in calls]
            all_above = all(f >= self.current_floor for f in targets)
            all_below = all(f <= self.current_floor for f in targets)

            if all_above:
                ordered = sorted(calls, key=lambda item: item[0])
                algo_note = "Asansör aşağıda -> yukarıdaki en yakın çağrı önceliklendirildi"
            elif all_below:
                ordered = sorted(calls, key=lambda item: item[0], reverse=True)
                algo_note = "Asansör üstte -> aşağıdaki en yakın çağrı önceliklendirildi"
            else:
                first_call = calls[0]
                rest = calls[1:]
                if first_call[0] > self.current_floor:
                    rest_sorted = sorted(rest, key=lambda item: item[0], reverse=True)
                else:
                    rest_sorted = sorted(rest, key=lambda item: item[0])
                ordered = [first_call] + rest_sorted
                algo_note = "Asansör ortada -> ilk basılan çağrı önceliklendirildi (FCFS)"

        plan_str = " -> ".join(f"{f}. Kat" for f, _, _ in ordered)
        self._save_step(f"DISPATCH ({algo_note}): Rota = [{plan_str}]")

        for target, line, attached in ordered:
            self._execute_call_package(target, line, attached)

    def _dispatch_with_goto(self, goto_target: int, goto_line: int):
        """GO TO sırasında gelen CALL paketleri ile içeriden seçilen GO TO hedefini birlikte planlar."""
        calls = self.pending_calls[:]
        self.pending_calls.clear()

        start = self.current_floor
        en_route = []
        remaining = []

        if goto_target > start:
            en_route = sorted([c for c in calls if start <= c[0] <= goto_target], key=lambda x: x[0])
            remaining = sorted([c for c in calls if c not in en_route], key=lambda x: x[0], reverse=True)
        elif goto_target < start:
            en_route = sorted([c for c in calls if goto_target <= c[0] <= start], key=lambda x: x[0], reverse=True)
            remaining = sorted([c for c in calls if c not in en_route], key=lambda x: x[0])
        else:
            remaining = calls

        route_parts = (
            [f"{f}. Kat (CALL)" for f, _, _ in en_route]
            + [f"{goto_target}. Kat (GO TO)"]
            + [f"{f}. Kat (CALL)" for f, _, _ in remaining]
        )
        self._save_step(f"DISPATCH (GO TO + CALL Birleşik Rota): [{' -> '.join(route_parts)}]")

        for target, line, attached in en_route:
            self._execute_call_package(target, line, attached)

        if self.door_open:
            raise SemanticError(f"Kapı açıkken {goto_target}. kata hareket edilemez!", goto_line)
        if self.current_floor == goto_target:
            self._save_step(f"GO TO: Asansör zaten {goto_target}. katta, hareket edilmedi.")
        else:
            old_floor = self.current_floor
            self.current_floor = goto_target
            self._save_step(f"GO TO: Kabin {old_floor}. kattan {goto_target}. kata gitti.")

        for target, line, attached in remaining:
            self._execute_call_package(target, line, attached)

    def _collect_call_package(self, stmts: list, start_idx: int):
        """
        start_idx konumundaki CallStmt ile hemen arkasından gelen
        (OPEN DOOR -> BOARD/EXIT -> CLOSE DOOR) bloğunu tek paket olarak toplar.
        """
        call_node = stmts[start_idx].children[0]
        target = int(call_node.children[2].value)
        self._check_floor(target, call_node.line)
        if self.door_open:
            raise SemanticError(f"Kapı açıkken {target}. kattan çağrı alınamaz!", call_node.line)

        attached = []
        idx = start_idx + 1
        if idx < len(stmts) and stmts[idx].children[0].node_type == "DoorStmt":
            first_door = stmts[idx].children[0]
            if first_door.children[0].node_type == "KW_OPEN":
                while idx < len(stmts):
                    inner = stmts[idx].children[0]
                    if inner.node_type in ("DoorStmt", "BoardStmt", "ExitStmt", "WaitStmt"):
                        attached.append(inner)
                        idx += 1
                        if inner.node_type == "DoorStmt" and inner.children[0].node_type == "KW_CLOSE":
                            break
                    else:
                        break

        self.pending_calls.append((target, call_node.line, attached))
        self._save_step(
            f"CALL ALINDI: {target}. kat çağrı kuyruğuna eklendi (Bekleyen: {[f for f, _, _ in self.pending_calls]})."
        )
        return idx

    # Ağaç üzerinde gezen ana fonksiyon (Tree Traversal)
    def execute(self, node: ParseTreeNode):
        if node is None or self.emergency_stopped:
            return

        t = node.node_type

        if t == "Program":
            for child in node.children:
                self.execute(child)
            self._flush_calls()

        elif t == "BuildingDecl":
            floors = int(node.children[1].value)
            if floors < 1:
                raise SemanticError("Bina en az 1 katlı olmalıdır.", node.line)
            self.total_floors = floors
            self._save_step(f"Bina tanımlandı: {self.total_floors} katlı.")

        elif t == "ElevatorDecl":
            cap = int(node.children[2].value)
            weight = int(node.children[4].value)
            if cap < 1 or weight <= 0:
                raise SemanticError("Kapasite ve maksimum ağırlık 0'dan büyük olmalıdır.", node.line)
            self.max_capacity = cap
            self.max_weight = weight
            self._save_step(f"Asansör ayarlandı: Kapasite={cap} kişi, Max Ağırlık={weight} kg.")

        elif t == "StmtList":
            stmts = node.children
            i = 0
            while i < len(stmts):
                if self.emergency_stopped:
                    break
                inner = stmts[i].children[0]

                if inner.node_type == "CallStmt":
                    i = self._collect_call_package(stmts, i)
                    continue

                if inner.node_type == "MoveStmt":
                    # Önceki CALL paketlerini (yolcu alımı vb.) tamamla ki kabine yolcu binmiş olsun
                    self._flush_calls()
                    # Şimdi GO TO ile eşzamanlı gelen sonraki CALL paketlerini topla
                    j = i + 1
                    while j < len(stmts) and stmts[j].children[0].node_type == "CallStmt":
                        j = self._collect_call_package(stmts, j)
                    self.execute(inner)
                    i = j
                    continue

                self._flush_calls()
                self.execute(inner)
                i += 1

        elif t == "Stmt":
            inner = node.children[0]
            if inner.node_type not in ("CallStmt", "MoveStmt"):
                self._flush_calls()
            self.execute(inner)

        elif t == "CallStmt":
            target = int(node.children[2].value)
            self._check_floor(target, node.line)
            if self.door_open:
                raise SemanticError(f"Kapı açıkken {target}. kattan çağrı alınamaz!", node.line)
            self.pending_calls.append((target, node.line, []))
            self._save_step(
                f"CALL ALINDI: {target}. kat çağrı kuyruğuna eklendi (Bekleyen: {[f for f, _, _ in self.pending_calls]})."
            )

        elif t == "MoveStmt":
            target = int(node.children[3].value)
            self._check_floor(target, node.line)
            if self.door_open:
                raise SemanticError(f"Kapı açıkken {target}. kata hareket edilemez!", node.line)
            if self.passengers == 0:
                raise SemanticError(f"Kabin boşken içeriden {target}. kata gönderilemez (CALL kullanın)!", node.line)

            if self.pending_calls:
                self._dispatch_with_goto(target, node.line)
            else:
                if self.current_floor == target:
                    self._save_step(f"GO TO: Asansör zaten {target}. katta, hareket edilmedi.")
                else:
                    old_floor = self.current_floor
                    self.current_floor = target
                    self._save_step(f"GO TO: Kabin {old_floor}. kattan {target}. kata gitti.")

        elif t == "DoorStmt":
            action = node.children[0].node_type
            if action == "KW_OPEN":
                self.door_open = True
                self._save_step(f"OPEN DOOR: {self.current_floor}. katta kapı açıldı.")
            else:
                self.door_open = False
                self._save_step(f"CLOSE DOOR: {self.current_floor}. katta kapı kapandı.")

        elif t == "BoardStmt":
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
            if not self.door_open:
                raise SemanticError("Kapı kapalıyken yolcu inemez!", node.line)
            count = int(node.children[1].value)
            weight = int(node.children[3].value)

            if self.passengers == 0:
                raise SemanticError("İçeride kimse yokken yolcu inemez!", node.line)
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
            sec = int(node.children[1].value)
            self._save_step(f"WAIT: Asansör {sec} saniye bekledi.")

        elif t == "EmergencyStmt":
            self.emergency_stopped = True
            self._save_step("EMERGENCY STOP: Acil durum durdurması devreye girdi! Simülasyon durduruldu.")

        elif t == "IfStmt":
            cond_node = node.children[1]
            result = self._eval_condition(cond_node)
            self._save_step(f"IF koşulu değerlendirildi -> {'DOĞRU' if result else 'YANLIŞ'}")

            if result:
                self.execute(node.children[3])
            elif len(node.children) > 5:
                self.execute(node.children[7])

        elif t == "RepeatStmt":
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
        var_type = cond_node.children[0].node_type
        op_type = cond_node.children[1].node_type
        limit = int(cond_node.children[2].value)

        if var_type == "KW_LOAD":
            val = self.load
        elif var_type == "KW_PASSENGERS":
            val = self.passengers
        else:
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