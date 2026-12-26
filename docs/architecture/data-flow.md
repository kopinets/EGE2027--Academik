# Data Flow

## Task Processing Sequence

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Engine
    participant Registry
    participant Solver
    participant Verifier
    participant Renderer
    User->>CLI: solve --task 3 --file data.ods
    CLI->>Engine: route(task=3, file=data.ods)
    Engine->>Registry: lookup(task=3, exam=approved2027)
    Registry-->>Engine: subtype=relational_database
    Engine->>Solver: solve(parameters)
    Solver->>Solver: parse file
    Solver->>Solver: extract tables
    Solver->>Solver: JOIN + filter
    Solver->>Verifier: verify(answer)
    Verifier-->>Solver: confirmed
    Solver-->>Engine: Solution(SOLVED, 1115318)
    Engine->>Renderer: render(solution)
    Renderer-->>User: Answer: 1115318
```

## Example: Task №3 (Database)
1. User provides 3.ods with 3 sheets.
2. Input Layer reads: Движение товаров, Товар, Магазин.
3. TaskIR extracts subtype=relational_database, filters=[product, district, date].
4. Solver Router selects task3_confectionery.py.
5. Solver auto-JOINs on Артикул and ID магазина.
6. Verifier runs independent triple scan.
7. Renderer outputs 1115318.
