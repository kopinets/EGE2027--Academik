# Auto Mode

## Quick Solve

Команда: python EGE2027.py auto --task 3 --file data/Faily_IN11/3.ods --question "общая выручка от продажи шоколадного зайца и овсяного печенья в магазинах Прибрежного района за период с 9 по 15 августа"

Output: Answer: 1115318, Status: SOLVED

## Interactive Mode

Команда: python EGE2027.py auto --task 10 --file data/Faily_IN11/10.odt

Prompts for the question, then outputs Answer: 40, Status: SOLVED.

## How It Works
1. Task number -> subtype from coverage_registry.
2. File -> structure (tables, text, numbers).
3. Question -> filters and aggregation.
4. Solver -> computes answer.
5. Verifier -> independent check.
6. Renderer -> output.

## Limitations
Incomplete condition -> NEEDS_INPUT. Unknown subtype -> UNSUPPORTED. Ambiguous input -> AMBIGUOUS.
