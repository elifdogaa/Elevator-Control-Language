# Elevator-Control-Language
//Formal Grammar (BNF)

<Program>      ::= <BuildingDecl> <ElevatorDecl> <StmtList> EOF
<BuildingDecl> ::= KW_BUILDING INT_LIT KW_FLOORS SEMI
<ElevatorDecl> ::= KW_ELEVATOR KW_CAPACITY INT_LIT KW_MAX_WEIGHT INT_LIT SEMI
<StmtList>     ::= <Stmt> <StmtList> | ε
<Stmt>         ::= <CallStmt>
                  | <MoveStmt>
                  | <DoorStmt>
                  | <BoardStmt>
                  | <ExitStmt>
                  | <IfStmt>
                  | <RepeatStmt>
                  | <WaitStmt>
                  | <EmergencyStmt>
<CallStmt>     ::= KW_CALL KW_FLOOR INT_LIT SEMI
<MoveStmt>     ::= KW_GO KW_TO KW_FLOOR INT_LIT SEMI
<DoorStmt>     ::= KW_OPEN KW_DOOR SEMI | KW_CLOSE KW_DOOR SEMI
<BoardStmt>    ::= KW_BOARD INT_LIT KW_WEIGHT INT_LIT SEMI
<ExitStmt>     ::= KW_EXIT INT_LIT KW_WEIGHT INT_LIT SEMI
<IfStmt>       ::= KW_IF <Condition> LBRACE <StmtList> RBRACE <ElsePart>
<ElsePart>     ::= KW_ELSE LBRACE <StmtList> RBRACE | ε
<RepeatStmt>   ::= KW_REPEAT INT_LIT LBRACE <StmtList> RBRACE
<WaitStmt>     ::= KW_WAIT INT_LIT SEMI
<EmergencyStmt> ::= KW_EMERGENCY KW_STOP SEMI
<Condition>    ::= <Metric> <RelOp> INT_LIT
<Metric>       ::= KW_LOAD | KW_PASSENGERS | KW_FLOOR
<RelOp>        ::= OP_LTE | OP_GTE | OP_LT | OP_GT | OP_EQ | OP_NEQ
