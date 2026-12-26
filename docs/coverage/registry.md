# Coverage Registry

coverage_registry.py contains all 27 tasks with fields:
subtypes, parser, solver, verifier, input_formats, status, description.

## Example Entry

Пример записи в Python:

    {
        3: {
            "subtypes": ["relational_database"],
            "parser": "parse_task3_database",
            "solver": "solve_task3_database",
            "verifier": "verify_task3_triple_scan",
            "input_formats": ["ods", "xlsx"],
            "status": "supported",
            "description": "Three-table JOIN with auto-key detection"
        }
    }

## Auto-Generation
COVERAGE_1_27.md is auto-generated from the registry via
python tools/generate_coverage_docs.py. Manual edits are forbidden.
