import ast
import os
import re
import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FIGURE_SCRIPTS = [
    os.path.join(ROOT_DIR, "scripts", "13_figures_da_pilot.py"),
    os.path.join(ROOT_DIR, "scripts", "28_phase5_publication_figures.py"),
]


def is_numeric_node(node):
    """Return True if an AST node is a numeric literal (signed or unsigned)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return True
    if hasattr(ast, "Num") and isinstance(node, ast.Num):
        return True
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return is_numeric_node(node.operand)
    return False


@pytest.mark.parametrize("script_path", FIGURE_SCRIPTS)
def test_no_hardcoded_axis_or_color_limits(script_path):
    """
    Verify that no call to set_ylim, set_xlim, vmin, or vmax in publication
    figure scripts contains a hardcoded numeric literal.
    """
    assert os.path.exists(script_path), f"Script not found: {script_path}"

    with open(script_path, "r", encoding="utf-8") as f:
        content = f.read()

    tree = ast.parse(content, filename=script_path)
    violations = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func_name = None
            if isinstance(node.func, ast.Attribute):
                func_name = node.func.attr
            elif isinstance(node.func, ast.Name):
                func_name = node.func.id

            if func_name in ("set_ylim", "set_xlim"):
                for arg in node.args:
                    if is_numeric_node(arg):
                        violations.append(
                            f"Line {node.lineno}: {func_name} called with hardcoded numeric positional arg"
                        )
                for kw in node.keywords:
                    if is_numeric_node(kw.value):
                        violations.append(
                            f"Line {node.lineno}: {func_name} called with hardcoded numeric kwarg '{kw.arg}'"
                        )

            for kw in node.keywords:
                if kw.arg in ("vmin", "vmax") and is_numeric_node(kw.value):
                    violations.append(
                        f"Line {node.lineno}: keyword '{kw.arg}' has hardcoded numeric literal"
                    )

    # Extra regex guardrails (standalone numeric args/kwargs, excluding array indices like arr[0])
    regex_ylim = re.findall(r"set_ylim\s*\([^)]*(?:[(,=]\s*)[-+]?\d+(?:\.\d+)?(?:\s*[,)])", content)
    regex_xlim = re.findall(r"set_xlim\s*\([^)]*(?:[(,=]\s*)[-+]?\d+(?:\.\d+)?(?:\s*[,)])", content)
    regex_vmin_vmax = re.findall(r"\b(?:vmin|vmax)\s*=\s*[-+]?\d+(?:\.\d+)?", content)

    if regex_ylim:
        violations.extend([f"Regex set_ylim literal: {m}" for m in regex_ylim])
    if regex_xlim:
        violations.extend([f"Regex set_xlim literal: {m}" for m in regex_xlim])
    if regex_vmin_vmax:
        violations.extend([f"Regex vmin/vmax literal: {m}" for m in regex_vmin_vmax])

    assert len(violations) == 0, (
        f"Hardcoded limit(s) detected in {os.path.relpath(script_path, ROOT_DIR)}:\n"
        + "\n".join(violations)
    )
