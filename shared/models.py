class Token:
    def __init__(self, token_type, value, line, column):
        self.type = token_type
        self.value = value
        self.line = line
        self.column = column

    def __repr__(self):
        return f"Token({self.type}, {self.value!r}, line={self.line}, col={self.column})"


class ParseTreeNode:
    def __init__(self, node_type, value=None, children=None, line=None):
        self.node_type = node_type
        self.value = value
        self.children = children if children is not None else []
        self.line = line

    def add_child(self, node):
        self.children.append(node)

    def __repr__(self):
        return f"Node({self.node_type}, value={self.value!r})"
