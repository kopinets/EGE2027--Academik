from collections import deque
from fractions import Fraction

from .recurrence_system import topological_order


def compute_iterative_window(system, targets):
    requested = set(targets)
    if not requested:
        raise ValueError("No targets")
    if any(name not in system.by_name or n < 0 for name, n in requested):
        raise ValueError("Invalid target")
    funcs = topological_order(system.functions)
    hi = max(n for _, n in requested)
    lo = min([f.start_n for f in funcs] +
             [b.first for f in funcs for b in f.bases])
    back = {
        f.name: max((d for c in funcs for name, d in c.dependencies
                     if name == f.name), default=1)
        for f in funcs
    }
    win = {f.name: deque(maxlen=back[f.name] + 1) for f in funcs}
    out, active = {}, None

    def get(name, n):
        if active is None or n >= active:
            raise ValueError("forward dependency")
        for k, v in reversed(win[name]):
            if k == n:
                return v
        raise ValueError("missing window value")

    for n in range(lo, hi + 1):
        for f in funcs:
            if n < f.start_n:
                continue
            value = system._base_value(f, n)
            if value is None:
                active = n
                try:
                    value = f.recurrence(n, get)
                finally:
                    active = None
            if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
                raise TypeError("expected int or Fraction")
            win[f.name].append((n, value))
            if (f.name, n) in requested:
                out[(f.name, n)] = value
    missing = requested - out.keys()
    if missing:
        raise ValueError("requested value not computed")
    kept = {(f.name, n) for f in funcs for n, _ in win[f.name]} | set(out)
    return out, len(kept)
