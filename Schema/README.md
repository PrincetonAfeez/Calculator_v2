# Calculator_v2 Schema Files

This folder contains simple JSON Schema files for the `Calculator_v2` Python CLI calculator project.

## Files

- `config.schema.json` — validates the calculator JSON config, such as `~/.calcrc`.
- `token.schema.json` — validates serialized lexer tokens.
- `ast-node.schema.json` — validates serialized AST node objects.
- `environment.schema.json` — validates a saved environment/session state snapshot.
- `history-entry.schema.json` — validates a single history record.
- `calculator-session.schema.json` — validates a complete export object containing config, environment, and history.

## Notes

- Decimal values are safest as strings in JSON, but these schemas also accept JSON numbers for simple values.
- AST objects include a `node_type` field for JSON serialization, even though the Python code uses class names directly.
- These schemas are intentionally lightweight and do not require changes to the calculator source code.
