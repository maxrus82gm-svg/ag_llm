"""Compare changed and retained functions using the same normalized Python AST."""
import ast
import hashlib
import json
from pathlib import Path
import sys

def ast_hash(node):
    return hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()

def methods(path):
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    members = {}
    def visit(body, prefix):
        for node in body:
            name = getattr(node, 'name', None)
            if isinstance(node, ast.ClassDef):
                visit(node.body, prefix + name + '.')
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                members[prefix + name] = ast_hash(node)
    visit(tree.body, '')
    return members

if __name__ == '__main__':
    before, after = map(Path, sys.argv[1:3])
    result = {}
    for filename in ('context_storage.py', 'web_alarm/turn_service.py', 'web_alarm/agent_loop.py'):
        a, b = methods(before / filename), methods(after / filename)
        result[filename] = dict(added=sorted(b.keys() - a.keys()), removed=sorted(a.keys() - b.keys()),
                                changed=sorted(k for k in a.keys() & b.keys() if a[k] != b[k]),
                                same={k:b[k] for k in sorted(a.keys() & b.keys()) if a[k] == b[k]})
    print(json.dumps(result, indent=2))
