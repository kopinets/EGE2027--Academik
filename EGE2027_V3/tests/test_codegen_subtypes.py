"""Проверка codegen-шаблонов задач со статусом helper_only через verify_code."""
from __future__ import annotations

import unittest

from ege2027.core import verify_code


cases = {
 '01_graph_matrix': ("""from itertools import permutations
source=((0,1),(1,0)); target=((0,1),(1,0)); answer=None
for candidate in permutations(range(len(source))):
    if all(source[i][j]==target[candidate[i]][candidate[j]] for i in range(len(source)) for j in range(len(source))): answer=candidate; break
print(answer)""", '(0, 1)', None),
 '03_join_aggregate': ("""left_rows=[{'id':1},{'id':2}]
right_rows=[{'id':1,'value':10},{'id':1,'value':5},{'id':2,'value':20}]
left_key=right_key='id'; value_column='value'; aggregate='sum'; group_column=filter_column=filter_value=None
index={}
for row in right_rows: index.setdefault(row[right_key],[]).append(row)
groups={}
for lrow in left_rows:
    for rrow in index.get(lrow[left_key],[]):
        if filter_column is not None and rrow[filter_column]!=filter_value: continue
        key=rrow[group_column] if group_column is not None else None
        groups.setdefault(key,[]).append(rrow[value_column])
def aggregate_values(values):
    if aggregate=='count': return len(values)
    if aggregate=='sum': return sum(values)
    if aggregate=='min': return min(values)
    return max(values)
answer={key:aggregate_values(values) for key,values in groups.items()}
if group_column is None: answer=answer[None]
print(answer)""", '35', None),
 '05_binary_transform': ("""source=10; rules=[(2,0,'11'),(3,0,'0')]; rounds=2; current=source
for _ in range(rounds):
    selected=None
    for divisor,remainder,suffix in rules:
        if current%divisor==remainder: selected=suffix; break
    if selected is None: break
    current=int(format(current,'b')+selected,2)
print(current)""", '43', None),
 '06_turtle_geometry': ("""commands=[('F',3),('R',90),('F',3),('R',90),('F',3),('R',90),('F',3)]
x=y=0; heading=0; directions=((1,0),(0,-1),(-1,0),(0,1)); vertices=[(x,y)]
for command,amount in commands:
    if command=='R': heading=(heading+amount//90)%4
    elif command=='L': heading=(heading-amount//90)%4
    elif command in ('F','B'):
        distance=amount if command=='F' else -amount; dx,dy=directions[heading]; x+=dx*distance; y+=dy*distance; vertices.append((x,y))
polygon=vertices[:-1] if vertices[-1]==vertices[0] else []
def inside(px,py,poly):
    flag=False
    for i,(x1,y1) in enumerate(poly):
        x2,y2=poly[(i+1)%len(poly)]; cross=(px-x1)*(y2-y1)-(py-y1)*(x2-x1)
        if cross==0 and min(x1,x2)<=px<=max(x1,x2) and min(y1,y2)<=py<=max(y1,y2): return False
        if (y1>py)!=(y2>py) and px<x1+(py-y1)*(x2-x1)/(y2-y1): flag=not flag
    return flag
answer=sum(inside(px,py,polygon) for px in range(min(x for x,y in polygon)+1,max(x for x,y in polygon)) for py in range(min(y for x,y in polygon)+1,max(y for x,y in polygon))) if polygon else 0
print(answer)""", '4', None),
 '12_turing_machine': ("""initial_tape='1'; transitions={('q0','1'):('0',1,'halt')}; blank='_'; halt_states=('halt',); state='q0'; head=0
tape={i:ch for i,ch in enumerate(initial_tape) if ch!=blank}; max_steps=10
for _ in range(max_steps):
    if state in halt_states: break
    read=tape.get(head,blank); rule=transitions.get((state,read))
    if rule is None: break
    write,move,next_state=rule
    if write==blank: tape.pop(head,None)
    else: tape[head]=write
    head+=move; state=next_state
else: raise RuntimeError('Машина не остановилась за max_steps')
if tape:
    left,right=min(tape),max(tape); answer=''.join(tape.get(i,blank) for i in range(left,right+1))
else: answer=''
print(answer)""", '0', None),
 '12_string_editor': ("""line='aaaa'; rules=[('aa','b')]; replacements=0
for needle,replacement in rules:
    while needle in line:
        position=line.find(needle); line=line[:position]+replacement+line[position+len(needle):]; replacements+=1
print(line)""", 'bb', None),
 '16_recurrence': ("""F={1:1}; keep=set([5])
for n in range(2,6):
    F[n]=F[n-1]+1; cutoff=n-1
    for old_n in tuple(F):
        if old_n<cutoff and old_n not in keep: del F[old_n]
answer=F[5]; print(answer)""", '5', None),
 '17_sequence_file': ("""path='seq.txt'; size=2; divisor=2; remainder=0
from collections import deque
window=deque(maxlen=size); count=0; maximum=minimum=None
with open(path,encoding='utf-8-sig') as source:
    for line in source:
        for token in line.split():
            window.append(int(token))
            if len(window)==size:
                total=sum(window)
                if total%divisor==remainder:
                    count+=1; maximum=total if maximum is None else max(maximum,total); minimum=total if minimum is None else min(minimum,total)
print(count,maximum,minimum)""", '2 6 2', {'seq.txt':'1 1 2 4\n'}),
 '18_robot_grid': ("""weights=((1,2),(3,4)); blocked_cells=set(); blocked_edges=set(); rows,cols=len(weights),len(weights[0])
dp_min=[[None]*cols for _ in range(rows)]; dp_max=[[None]*cols for _ in range(rows)]
if (0,0) not in blocked_cells and (rows-1,cols-1) not in blocked_cells: dp_min[0][0]=dp_max[0][0]=weights[0][0]
for r in range(rows):
    for c in range(cols):
        if (r,c)==(0,0) or (r,c) in blocked_cells: continue
        candidates=[]
        for pr,pc in ((r-1,c),(r,c-1)):
            if pr<0 or pc<0 or dp_min[pr][pc] is None: continue
            if tuple(sorted(((pr,pc),(r,c)))) in {tuple(sorted(e)) for e in blocked_edges}: continue
            candidates.append((dp_min[pr][pc],dp_max[pr][pc]))
        if candidates: dp_min[r][c]=min(x[0] for x in candidates)+weights[r][c]; dp_max[r][c]=max(x[1] for x in candidates)+weights[r][c]
print(dp_min[-1][-1],dp_max[-1][-1])""", '7 8', None),
}


class HelperOnlyCodegenVerificationTests(unittest.TestCase):
    def test_each_helper_only_codegen_template_verifies(self) -> None:
        self.assertEqual(len(cases), 9)
        for subtype, (code, expected, input_files) in cases.items():
            with self.subTest(subtype=subtype):
                ok, message = verify_code(code, expected, input_files=input_files)
                self.assertTrue(ok, message)


if __name__ == "__main__":
    unittest.main()
