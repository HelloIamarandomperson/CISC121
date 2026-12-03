"""Reads the scoring system and applies it to students.

The math is read safely: it is never passed to eval(), so text typed into the app
cannot run code on the computer.
"""
import ast
import math
import operator
from pathlib import Path

SCORING_FILE = Path(__file__).parent / "scoringSystem.txt"

#used when scoringSystem.txt is missing or broken
DEFAULT_TEXT = """\
min_hours = 20
points_per_hour = 0.1
reduced_points_per_hour = 0.05
halving_fraction = 0.5
default_n = 5
qualifies = volunteer_hours >= min_hours
base = essay_score * GPA
extra_hours = max(0, volunteer_hours - min_hours)
threshold = halving_fraction * base
full_rate_hours = min(extra_hours, threshold / points_per_hour)
reduced_rate_hours = extra_hours - full_rate_hours
bonus = full_rate_hours * points_per_hour + reduced_rate_hours * reduced_points_per_hour
score = base + bonus
"""

BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
COMPARE = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
           ast.Eq: operator.eq, ast.NotEq: operator.ne}
FUNCTIONS = {"min": min, "max": max}


def calculate(node, names):
    """Work out the value of one piece of math. Anything not listed here is refused."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Name):
        value = names.get(node.id)
        if value is None:
            raise ValueError(f"'{node.id}' is used before it is defined")
        return value
    if isinstance(node, ast.BinOp) and BINARY.get(type(node.op)):
        return BINARY[type(node.op)](calculate(node.left, names), calculate(node.right, names))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -calculate(node.operand, names)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not calculate(node.operand, names)
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and COMPARE.get(type(node.ops[0])):
        return COMPARE[type(node.ops[0])](calculate(node.left, names), calculate(node.comparators[0], names))
    if isinstance(node, ast.BoolOp):
        results = [calculate(part, names) for part in node.values]
        return all(results) if isinstance(node.op, ast.And) else any(results)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        function = FUNCTIONS.get(node.func.id)
        if function and len(node.args) >= 2:
            return function([calculate(part, names) for part in node.args])
    raise ValueError("only + - * /, comparisons, and/or/not, min() and max() are allowed")


def parse(text):
    """Turn the scoring text into a list of (line number, name, math) steps."""
    steps = []
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.split("#")[0].strip()
        if not line:
            continue
        name, equals, expression = line.partition("=")
        name = name.strip()
        if not equals or not name.isidentifier():
            raise ValueError(f"line {number} is not in the form  name = math")
        try:
            tree = ast.parse(expression.strip(), mode="eval").body
        except (SyntaxError, RecursionError, MemoryError):
            raise ValueError(f"line {number} has math that can't be read")
        steps.append((number, name, tree))
    return steps


def run(steps, student):
    """Run every line for one student and return all the named values."""
    names = {"GPA": student["GPA"], "volunteer_hours": student["volunteer_hours"],
             "essay_score": student["essay_score"]}
    for number, name, tree in steps:
        try:
            value = calculate(tree, names)
        except ZeroDivisionError:
            raise ValueError(f"line {number} divides by zero")
        except (ValueError, TypeError, OverflowError, RecursionError) as error:
            raise ValueError(f"line {number}: {error}")
        if not math.isfinite(value):
            raise ValueError(f"line {number} produces a number that is too large")
        names[name] = value
    return names


def build(text):
    """Check the scoring text and return (steps, default_n). Raises ValueError if it is broken."""
    steps = parse(text)
    #try it on a sample student so mistakes are found before sorting starts
    result = run(steps, {"GPA": 3.0, "volunteer_hours": 50.0, "essay_score": 5.0})
    for required in ["default_n", "qualifies", "score"]:
        if result.get(required) is None:
            raise ValueError(f"the line for '{required}' is missing")
    default_n = result["default_n"]
    if default_n < 1 or default_n != int(default_n):
        raise ValueError("default_n must be a whole number of 1 or more")
    return steps, int(default_n)


def read_file():
    """Return (text, warning). Falls back to the defaults if the file can't be used."""
    try:
        text = SCORING_FILE.read_text(encoding="utf-8-sig")
        build(text)
        return text, None
    except (OSError, UnicodeError, ValueError) as error:
        return DEFAULT_TEXT, f"scoringSystem.txt could not be used ({error}). The default scoring is shown instead."


def score_students(students, text):
    """Return (scored copies of the students, warning). The original list is not changed."""
    try:
        steps, _ = build(text)
        return apply(steps, students), None
    except ValueError as error:
        steps, _ = build(DEFAULT_TEXT)
        return apply(steps, students), f"The scoring system has a problem ({error}). The default scoring was used."


def apply(steps, students):
    scored = []
    for student in students:
        result = run(steps, student)
        copy = dict(student)
        copy["qualifies"] = bool(result["qualifies"])
        #disqualified students get zero
        copy["score"] = round(float(result["score"]), 4) if copy["qualifies"] else 0.0
        scored.append(copy)
    return scored
