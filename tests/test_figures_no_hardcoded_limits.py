import ast
import os
import re
import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT_PATH = os.path.join(ROOT_DIR, "scripts", "13_figures_da_pilot.py")


def is_numeric_node(node):
    """Vérifie si un nœud AST représente un littéral numérique (positif ou négatif)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return True
    if hasattr(ast, "Num") and isinstance(node, ast.Num):
        return True
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return is_numeric_node(node.operand)
    return False


def test_no_hardcoded_limits_in_figures_script():
    """
    Vérifie qu'aucun appel à set_ylim, vmin ou vmax dans scripts/13_figures_da_pilot.py
    ne contient de constante numérique en dur.
    Toutes les bornes doivent être calculées dynamiquement depuis les données.
    """
    assert os.path.exists(SCRIPT_PATH), f"Script introuvable : {SCRIPT_PATH}"

    with open(SCRIPT_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    tree = ast.parse(content, filename=SCRIPT_PATH)

    violations = []

    for node in ast.walk(tree):
        # 1. Vérification des appels à set_ylim
        if isinstance(node, ast.Call):
            func_name = None
            if isinstance(node.func, ast.Attribute):
                func_name = node.func.attr
            elif isinstance(node.func, ast.Name):
                func_name = node.func.id

            if func_name == "set_ylim":
                for arg in node.args:
                    if is_numeric_node(arg):
                        violations.append(
                            f"Ligne {node.lineno}: appel set_ylim avec argument numérique en dur"
                        )
                for kw in node.keywords:
                    if is_numeric_node(kw.value):
                        violations.append(
                            f"Ligne {node.lineno}: appel set_ylim avec mot-clé '{kw.arg}' numérique en dur"
                        )

            # 2. Vérification des arguments vmin et vmax dans n'importe quel appel
            for kw in node.keywords:
                if kw.arg in ("vmin", "vmax") and is_numeric_node(kw.value):
                    violations.append(
                        f"Ligne {node.lineno}: paramètre '{kw.arg}' avec valeur numérique en dur"
                    )

    # 3. Contrôle Regex de sécurité supplémentaire
    regex_set_ylim = re.findall(r"set_ylim\s*\([^)]*?[-+]?\b\d+(?:\.\d+)?\b", content)
    regex_vmin_vmax = re.findall(r"\b(?:vmin|vmax)\s*=\s*[-+]?\d+(?:\.\d+)?", content)

    if regex_set_ylim:
        violations.extend([f"Regex détecté set_ylim avec littéral : {m}" for m in regex_set_ylim])
    if regex_vmin_vmax:
        violations.extend([f"Regex détecté vmin/vmax avec littéral : {m}" for m in regex_vmin_vmax])

    assert len(violations) == 0, (
        f"Échec : {len(violations)} limite(s) en dur détectée(s) dans scripts/13_figures_da_pilot.py :\n"
        + "\n".join(violations)
    )
