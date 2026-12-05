"""Детерминированные алгоритмы для ориентированных и взвешенных графов."""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, InvalidOperation, localcontext
from typing import Hashable, Iterable


Node = Hashable
Edge = tuple[Node, Node, Decimal]


def _decimal_weight(value: Decimal | int | str) -> Decimal:
    try:
        weight = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Некорректный вес ребра: {value!r}") from exc
    if not weight.is_finite():
        raise ValueError("Вес ребра должен быть конечным Decimal")
    return weight


def _normalize(nodes: Iterable[Node], edges: Iterable[tuple[Node, Node, Decimal | int | str]]):
    raw_nodes = tuple(nodes)
    if len(raw_nodes) != len(set(raw_nodes)):
        raise ValueError("Повторяющиеся вершины")
    ordered_nodes = raw_nodes
    known = set(ordered_nodes)
    normalized_edges: list[Edge] = []
    seen: set[tuple[Node, Node]] = set()
    for source, target, raw_weight in edges:
        if source not in known or target not in known:
            raise ValueError("Ребро ссылается на отсутствующую вершину")
        if (source, target) in seen:
            raise ValueError("Повторяющееся ориентированное ребро")
        seen.add((source, target))
        normalized_edges.append((source, target, _decimal_weight(raw_weight)))
    return ordered_nodes, tuple(normalized_edges)


def topological_order(
    nodes: Iterable[Node], edges: Iterable[tuple[Node, Node, Decimal | int | str]]
) -> tuple[Node, ...]:
    """Топологическая сортировка; при цикле возбуждает ValueError."""
    ordered, normalized = _normalize(nodes, edges)
    outgoing: dict[Node, list[Node]] = defaultdict(list)
    indegree = {node: 0 for node in ordered}
    for source, target, _ in normalized:
        outgoing[source].append(target)
        indegree[target] += 1
    ready = sorted((node for node in ordered if indegree[node] == 0), key=str)
    result: list[Node] = []
    while ready:
        node = ready.pop(0)
        result.append(node)
        for target in sorted(outgoing[node], key=str):
            indegree[target] -= 1
            if indegree[target] == 0:
                ready.append(target)
                ready.sort(key=str)
    if len(result) != len(ordered):
        raise ValueError("Граф содержит цикл; DAG-алгоритм неприменим")
    return tuple(result)


def dag_shortest_path(
    nodes: Iterable[Node],
    edges: Iterable[tuple[Node, Node, Decimal | int | str]],
    source: Node,
    target: Node,
) -> tuple[Decimal, tuple[Node, ...]] | None:
    """Кратчайший путь в DAG через DP; отрицательные конечные веса допустимы."""
    ordered, normalized = _normalize(nodes, edges)
    if source not in ordered or target not in ordered:
        raise ValueError("Начальная или конечная вершина отсутствует")
    topo = topological_order(ordered, normalized)
    outgoing: dict[Node, list[tuple[Node, Decimal]]] = defaultdict(list)
    for left, right, weight in normalized:
        outgoing[left].append((right, weight))
    max_digits = max((len(weight.as_tuple().digits) for _, _, weight in normalized), default=1)
    with localcontext() as context:
        context.prec = min(10_000, max(50, max_digits + len(str(len(normalized))) + 8))
        distance: dict[Node, Decimal] = {source: Decimal(0)}
        predecessor: dict[Node, Node] = {}
        for node in topo:
            if node not in distance:
                continue
            for neighbor, weight in outgoing[node]:
                candidate = distance[node] + weight
                if neighbor not in distance or candidate < distance[neighbor]:
                    distance[neighbor] = candidate
                    predecessor[neighbor] = node
        if target not in distance:
            return None
        path = [target]
        while path[-1] != source:
            path.append(predecessor[path[-1]])
        path.reverse()
        return +distance[target], tuple(path)


def count_dag_paths(
    nodes: Iterable[Node],
    edges: Iterable[tuple[Node, Node, Decimal | int | str]],
    source: Node,
    target: Node,
) -> int:
    """Подсчёт числа путей в DAG без рекурсии и без перечисления самих путей."""
    ordered, normalized = _normalize(nodes, edges)
    if source not in ordered or target not in ordered:
        raise ValueError("Начальная или конечная вершина отсутствует")
    topo = topological_order(ordered, normalized)
    outgoing: dict[Node, list[Node]] = defaultdict(list)
    for left, right, _ in normalized:
        outgoing[left].append(right)
    ways = {node: 0 for node in ordered}
    ways[source] = 1
    for node in topo:
        for neighbor in outgoing[node]:
            ways[neighbor] += ways[node]
    return ways[target]
