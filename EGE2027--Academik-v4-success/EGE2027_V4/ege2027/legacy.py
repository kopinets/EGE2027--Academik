from __future__ import annotations
import heapq
from collections import defaultdict
from .model import Solution, SolutionStatus
from .core import explain_code, verify_code


def _verify_solution(solution: Solution, expected: str | int) -> Solution:
    """Сохраняет результат запуска учебного кода в объекте решения."""
    ok, message = verify_code(solution.code, expected)
    solution.checks.append(message)
    solution.code_verified = ok
    if not solution.why_algorithm:
        solution.why_algorithm = " ".join(solution.formulas)
    if not ok:
        solution.status = SolutionStatus.ERROR
    return solution



def solve_task17_pairs(values: list[int], divisor: int, condition_min_remainder: bool=True) -> Solution:
    if len(values)<2: raise ValueError("Для пар нужны минимум два числа")
    minimum=min(values)
    count=0; max_sum=None
    for a,b in zip(values,values[1:]):
        good=(a%divisor==minimum or b%divisor==minimum) if condition_min_remainder else (a%divisor==0 or b%divisor==0)
        if good:
            count+=1; s=a+b; max_sum=s if max_sum is None else max(max_sum,s)
    answer=f"{count} {max_sum if max_sum is not None else 0}"
    code=f"""a = {values!r}
d = {divisor}
m = min(a)
pairs = [(x, y) for x, y in zip(a, a[1:]) if x % d == m or y % d == m]
print(len(pairs), max((x + y for x, y in pairs), default=0))"""
    s=Solution(17,"sequence","adjacent_pairs","solved",answer,{"min_value":minimum,"pairs":count,"max_sum":max_sum},
      [f"Минимальный элемент последовательности: {minimum}.",f"Проверено соседних пар: {len(values)-1}.",f"Подходящих пар: {count}.",f"Максимальная сумма подходящей пары: {max_sum if max_sum is not None else 0}."],
      ["Пара — два соседних элемента.",f"Условие: a % {divisor} == min(a) или b % {divisor} == min(a)."],code,explain_code(code),
      ["Пары формировались только из соседних элементов.","Количество и максимум рассчитаны за один проход."],confidence=98)
    return _verify_solution(s, answer)


def solve_task18_robot(values: list[list[int]], right_walls: set[tuple[int,int]], down_walls: set[tuple[int,int]]) -> Solution:
    n=len(values)
    if n==0 or any(len(row)!=n for row in values): raise ValueError("Поле должно быть непустой квадратной матрицей")
    if any(not 1<=x<=100 for row in values for x in row): raise ValueError("Монеты должны иметь достоинство 1..100")
    inf=10**30
    mx=[[None]*n for _ in range(n)];mn=[[None]*n for _ in range(n)]
    mx[0][0]=mn[0][0]=values[0][0]
    for i in range(n):
        for j in range(n):
            if i==j==0:continue
            cands=[]
            if j>0 and (i,j-1) not in right_walls and mx[i][j-1] is not None:
                cands.append((mx[i][j-1]+values[i][j],mn[i][j-1]+values[i][j]))
            if i>0 and (i-1,j) not in down_walls and mx[i-1][j] is not None:
                cands.append((mx[i-1][j]+values[i][j],mn[i-1][j]+values[i][j]))
            if cands:
                mx[i][j]=max(x[0] for x in cands);mn[i][j]=min(x[1] for x in cands)
    terminals=[]
    for i in range(n):
        for j in range(n):
            if mx[i][j] is None:continue
            right=(j==n-1) or ((i,j) in right_walls)
            down=(i==n-1) or ((i,j) in down_walls)
            if right and down:terminals.append((i,j,mn[i][j],mx[i][j]))
    if not terminals:raise ValueError("Нет достижимых конечных клеток")
    answer=f"{max(x[3] for x in terminals)} {min(x[2] for x in terminals)}"
    code=f"""coins = {values!r}
n = len(coins)
maximum = [[None] * n for _ in range(n)]
minimum = [[None] * n for _ in range(n)]
maximum[0][0] = minimum[0][0] = coins[0][0]
for i in range(n):
    for j in range(n):
        if i == j == 0:
            continue
        prev_max, prev_min = [], []
        if j and (i, j - 1) not in {right_walls!r} and maximum[i][j-1] is not None:
            prev_max.append(maximum[i][j-1] + coins[i][j])
            prev_min.append(minimum[i][j-1] + coins[i][j])
        if i and (i - 1, j) not in {down_walls!r} and maximum[i-1][j] is not None:
            prev_max.append(maximum[i-1][j] + coins[i][j])
            prev_min.append(minimum[i-1][j] + coins[i][j])
        if prev_max:
            maximum[i][j] = max(prev_max)
            minimum[i][j] = min(prev_min)
ends = []
for i in range(n):
    for j in range(n):
        if maximum[i][j] is not None and (j == n-1 or (i,j) in {right_walls!r}) and (i == n-1 or (i,j) in {down_walls!r}):
            ends.append((minimum[i][j], maximum[i][j]))
print(max(x[1] for x in ends), min(x[0] for x in ends))"""
    s=Solution(18,"robot_grid","max_min_terminal_sums","solved",answer,{"size":n,"terminals":terminals},
      [f"Размер поля: {n}×{n}.",f"Достижимых конечных клеток: {len(terminals)}.","Для каждой клетки рассчитаны минимальная и максимальная суммы пути.",f"Конечные клетки (строка, столбец, минимум, максимум): {terminals}.",f"Ответ: {answer}."],
      ["max[i][j] = value[i][j] + max(достижимые предыдущие max)","min[i][j] = value[i][j] + min(достижимые предыдущие min)","Финал — только клетки, заблокированные справа и снизу."],code,explain_code(code),
      ["Стартовая монета учтена ровно один раз.","Переходы через внутренние стены запрещены.","Динамика идёт слева направо и сверху вниз."],confidence=99)
    # code verification uses set of tuples; current verifier safe builtins not include None? constants accepted.
    return _verify_solution(s, answer)


def solve_dijkstra_helper(edges: list[tuple[str,str,int]], start: str, finish: str, directed: bool=True) -> Solution:
    graph=defaultdict(list)
    for a,b,w in edges:
        if w<0:raise ValueError("Дейкстра не допускает отрицательные веса")
        graph[a].append((b,w))
        if not directed:graph[b].append((a,w))
    dist={start:0};prev={};q=[(0,start)]
    while q:
        d,u=heapq.heappop(q)
        if d!=dist[u]:continue
        for v,w in graph[u]:
            nd=d+w
            if nd<dist.get(v,10**100):dist[v]=nd;prev[v]=u;heapq.heappush(q,(nd,v))
    if finish not in dist:raise ValueError("Маршрут не найден")
    path=[];u=finish
    while u!=start:path.append(u);u=prev[u]
    path.append(start);path.reverse()
    s=Solution(None,"graph_helper","shortest_path","solved",dist[finish],{"path":path,"edges":edges},
      ["Запущен алгоритм Дейкстры.","Маршрут: "+" → ".join(path),f"Суммарный вес: {dist[finish]}."],
      ["dist[v] = min(dist[v], dist[u] + w(u,v))"],"",[],["Все веса неотрицательны.","Путь восстановлен по массиву предшественников."],confidence=98)
    return s


def solve_task13_program_count(start: int, target: int, commands: list[tuple[str,int]], max_states: int=200000) -> Solution:
    """Считает программы в ациклическом монотонном пространстве значений."""
    if start>target:raise ValueError("Поддерживается монотонный диапазон start <= target")
    dp=[0]*(target-start+1);dp[0]=1
    for i in range(len(dp)):
        x=start+i
        for op,arg in commands:
            y=x+arg if op=="+" else x*arg if op=="*" else None
            if y is None:continue
            if start<=y<=target and y>x:dp[y-start]+=dp[i]
    return Solution(13,"executor","program_count","solved",dp[target-start],{"start":start,"target":target},
       [f"Начальное значение: {start}.",f"Конечное значение: {target}.","Количество программ рассчитано динамическим программированием."],
       ["dp[y] += dp[x] для каждой разрешённой команды."],"",[],["Учтены только переходы, строго увеличивающие значение."],confidence=90)
