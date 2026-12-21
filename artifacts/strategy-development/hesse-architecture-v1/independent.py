"""Independent, scalar, standard-library replay of one frozen signal in one CSV."""

import ast
import csv
from datetime import datetime, timezone
from functools import lru_cache
import math
import operator
from pathlib import Path


def _utc(value):
    value = value.strip()
    if value.isdigit() and len(value) != 8:
        scale = {10: 1, 13: 1000, 16: 10**6, 19: 10**9}[len(value)]
        return datetime.fromtimestamp(int(value) / scale, timezone.utc)
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return stamp.astimezone(timezone.utc) if stamp.tzinfo else stamp.replace(tzinfo=timezone.utc)


def _number(value):
    if value is None or not value.strip():
        return None
    result = float(value)
    return result if math.isfinite(result) else None


def _bars(path, crypto):
    previous = None
    with open(path, encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            stamp = _utc(row["utc"])
            if previous is not None and stamp <= previous:
                raise ValueError("Bar timestamps must be strictly increasing")
            previous = stamp
            bar = {key: _number(row[field]) for key, field in
                   zip("ohlcv", ("open", "high", "low", "close", "volume"))}
            bar.update(ref=float(row['ref']),rop=float(row['rop']))
            bar.update(dow=stamp.weekday(), hour=stamp.hour, dom=stamp.day)
            if crypto:
                bar.update(b=_number(row["taker_base"]), n=_number(row["trades"]))
            bar["dividend"] = _number(row["dividend"] or "0")
            yield bar


_NUMERIC = {ast.Add: operator.add, ast.Sub: operator.sub,
            ast.Mult: operator.mul, ast.Div: operator.truediv}
_BOOLEAN = {ast.BitAnd: operator.and_, ast.BitOr: operator.or_}
_COMPARISONS = {ast.Eq: operator.eq, ast.NotEq: operator.ne,
                ast.Lt: operator.lt, ast.LtE: operator.le,
                ast.Gt: operator.gt, ast.GtE: operator.ge}


def _population_sd(values):
    center = math.fsum(values) / len(values)
    return math.sqrt(math.fsum((x - center) ** 2 for x in values) / len(values))


_WINDOW = {"summ": math.fsum, "mean": lambda xs: math.fsum(xs) / len(xs),
           "high": max, "low": min, "std": _population_sd}


def _signal(source, rows, crypto):
    """Compile only allowed nodes to (scalar callback, history required, is_boolean)."""
    fields = {"ref","rop","o", "h", "l", "c", "v", "dow", "dom", "hour"}
    if crypto:
        fields.update(("b", "n"))

    def compile_node(node):
        callback, history, boolean = visit(node)
        if history > 64:
            raise ValueError("Signal needs more than 64 preceding bars")

        @lru_cache(maxsize=65)
        def at(index):
            if index < history:
                return None
            try:
                x = callback(index)
            except ArithmeticError:
                return None
            return x if x is not None and math.isfinite(x) else None

        return at, history, boolean

    def pointwise(operation, operands, logical=False, boolean=False):
        parts = [compile_node(item) for item in operands]
        if logical and not all(part[2] for part in parts):
            raise ValueError("Logical operators require boolean inputs")

        def calculate(i):
            args = [part[0](i) for part in parts]
            # Propagate missing values even through negation and inequality.
            return None if None in args else operation(*args)

        return calculate, max(part[1] for part in parts), boolean

    def visit(node):
        if isinstance(node, ast.Name) and node.id in fields:
            return lambda i: rows[i][node.id], 0, False
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            value = float(node.value)
            return lambda i: value, 0, False
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.Invert):
                return pointwise(operator.not_, [node.operand], logical=True, boolean=True)
            if isinstance(node.op, (ast.UAdd, ast.USub)):
                op = operator.pos if isinstance(node.op, ast.UAdd) else operator.neg
                return pointwise(op, [node.operand])
        if isinstance(node, ast.BinOp):
            kind = type(node.op)
            if kind in _NUMERIC:
                return pointwise(_NUMERIC[kind], [node.left, node.right])
            if kind in _BOOLEAN:
                return pointwise(_BOOLEAN[kind], [node.left, node.right], logical=True, boolean=True)
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            op = _COMPARISONS.get(type(node.ops[0]))
            if op:
                return pointwise(op, [node.left, node.comparators[0]], boolean=True)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
            name = node.func.id
            if name == "abs" and len(node.args) == 1:
                return pointwise(abs, node.args)
            if (name == "lag" or name in _WINDOW) and len(node.args) == 2:
                arg, width = node.args
                if not (isinstance(width, ast.Constant) and type(width.value) is int and width.value > 0):
                    raise ValueError("Window length must be a positive integer literal")
                n = width.value
                at, history, boolean = compile_node(arg)
                if name == "lag":
                    return lambda i: at(i - n), history + n, boolean

                def rolling(i):
                    values = [at(j) for j in range(i - n + 1, i + 1)]
                    return None if None in values else _WINDOW[name](values)

                return rolling, history + n - 1, False
        raise ValueError("Unsupported expression in signal")

    test, _, boolean = compile_node(ast.parse(source.strip(), mode="eval").body)
    if not boolean:
        raise ValueError("Signal must be boolean")
    return test


def replay(path, signal, hold, stress=False):
    """Return tuples of decision, entry, exit, qty, gross, fees, impact, dividends, net.

    Row indices start at zero. Input order and observed bars define the clock.
    No bar outside this one partition is used for feature history or execution.
    """
    crypto = Path(path).name.split("_", 1)[0].upper().endswith("USDT")
    if type(hold) is not int or not 2 <= hold <= (24 if crypto else 12):
        raise ValueError("Invalid holding period")
    if crypto:
        delay, step, slip = 2, 0.001, (0.0009 if stress else 0.0003)
    else:
        delay, step, slip = 1, 1, (0.0006 if stress else 0.0002)
    rows = list(_bars(path, crypto))
    test = _signal(signal, rows, crypto)
    trades = []
    i = 64
    while i < len(rows) - 32:
        close = rows[i]["c"]
        if close is None or close <= 0 or test(i) is not True:
            i += 1
            continue
        qty = math.floor(10000 / close / step) * step
        if not qty:
            i += 1
            continue
        entry = i + delay
        exit_ = entry + hold
        buy, sell = rows[entry]["o"], rows[exit_]["o"]
        cash = [rows[j]["dividend"] for j in range(entry + 1, exit_ + 1)]
        if buy is None or sell is None or min(buy, sell) <= 0 or None in cash:
            raise ValueError(f"Invalid fill or distribution for decision at row {i}")
        gross = qty * (sell - buy)
        impact = qty * (buy + sell) * slip
        if crypto:
            fees = 0.001 * qty * (buy * (1 + slip) + sell * (1 - slip))
        else:
            fees = 2 * max(1, 0.005 * qty)
        dividends = qty * math.fsum(cash)
        net = gross - fees - impact + dividends
        trades.append((i, entry, exit_, qty, gross, fees, impact, dividends, net))
        i = exit_  # The exit open precedes this bar's next eligible close.
    return trades
