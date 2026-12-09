"""Deterministic O((V+E) log V) Kahn topological ordering."""
from heapq import heapify, heappop, heappush


def deterministic_kahn_order(nodes, outgoing, indegree):
    position = {node: index for index, node in enumerate(nodes)}
    for node in nodes:
        outgoing[node].sort(key=lambda target: (str(target), position[target]))
    ready = [(str(node), position[node], node)
             for node in nodes if indegree[node] == 0]
    heapify(ready)
    result = []
    while ready:
        _, _, node = heappop(ready)
        result.append(node)
        for target in outgoing[node]:
            indegree[target] -= 1
            if indegree[target] == 0:
                heappush(ready, (str(target), position[target], target))
    return tuple(result)
