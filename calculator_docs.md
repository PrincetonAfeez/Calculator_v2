# Architecture Decision Record
## App — Calculator
**Expression Engine Group | Document 1 of 5**
**Status: Accepted**

---

## Context

The Expression Engine group requires a command-line calculator that demonstrates more than basic arithmetic. The goal is to build a real expression-processing pipeline from raw text to evaluated result without using Python's `eval()`. The app must accept one-off expressions, script files, piped input, and interactive REPL commands while preserving a coherent session environment for variables, constants, user-defined functions, precision settings, formatting, and history.

The calculator is intentionally a learning-focused interpreter-style project. It has its own lexer, parser, AST node model, evaluator, environment, formatter, CLI layer, REPL, config loader, history manager, and custom error hierarchy. This makes the project a stronger demonstration of parsing, state management, error handling, and modular system design than a thin wrapper around Python arithmetic.

The decision was to build the calculator as a multi-module CLI package with an explicit `Lexer → Parser → AST → Evaluator → Formatter` pipeline.

---

## Decisions

### Decision 1 — Hand-built lexer/parser over `eval()`

**Chosen:** Implement a custom lexer, recursive-descent parser, AST node model, and tree-walking evaluator.

**Rejected:** Passing expressions to Python's `eval()`, `ast.literal_eval()`, or a third-party expression parser.

**Reason:** The purpose of the project is to demonstrate how expression languages work internally. Using `eval()` would outsource the central learning objective and create unnecessary security risk. A hand-built lexer and parser make tokenization, precedence, syntax errors, AST structure, and evaluation order visible and testable. This also allows calculator-specific syntax such as `^`, `//`, variable assignment, function definition, and custom error messages.

---

### Decision 2 — Recursive-descent parser over parser generator

**Chosen:** A direct recursive-descent parser with explicit methods for each precedence level: assignment/function definition detection, addition, multiplication, unary, power, and primary expressions.

**Rejected:** Parser generators, Pratt parser, shunting-yard-only evaluation, or regex-based parsing.

**Reason:** Recursive descent matches the educational scope. Each grammar rule maps to a readable method, which makes the parser easier to debug and explain. It also supports structured AST output instead of immediate evaluation. A parser generator would be overpowered for this grammar and would hide part of the learning value.

---

### Decision 3 — AST dataclasses with visitor-style evaluation

**Chosen:** Define immutable dataclass nodes such as `NumberNode`, `BinaryOpNode`, `UnaryOpNode`, `VariableNode`, `FunctionCallNode`, `AssignmentNode`, and `FunctionDefinitionNode`. Each node exposes `accept(visitor)`.

**Rejected:** Evaluating directly during parsing or representing expressions as loose dictionaries/tuples.

**Reason:** The AST creates a clear boundary between syntax recognition and runtime behavior. The parser only builds structure; the evaluator decides meaning. Dataclasses provide explicit fields, readable reprs, and type clarity. The visitor-style `accept()` pattern keeps evaluation logic out of the node classes while making it easy to add other tree walkers later, such as a pretty-printer or optimizer.

---

### Decision 4 — Decimal arithmetic over float arithmetic

**Chosen:** Use `decimal.Decimal` as the primary numeric representation, with configurable precision from 1 to 200.

**Rejected:** Python `float` as the primary numeric type.

**Reason:** A calculator should avoid common binary floating-point surprises for simple decimal inputs such as `0.1 + 0.2`. Decimal arithmetic gives the app a stronger numeric model and supports user-controlled precision. The trade-off is more complexity in transcendental functions, formatting, and interoperability with standard-library math helpers.

---

### Decision 5 — Stateful `CalculatorSession` as the orchestration boundary

**Chosen:** `CalculatorSession` owns the runtime configuration, environment, evaluator, formatter, and history manager. All CLI, file, pipe, and REPL modes call into the same session-level `execute()` method.

**Rejected:** Letting each interface mode manually call lexer, parser, evaluator, formatter, and history code.

**Reason:** The calculator has several invocation modes, but the evaluation pipeline should behave consistently in all of them. A session object prevents duplication and makes state ownership explicit. It also gives REPL commands a safe way to update precision, angle mode, output format, variables, functions, and history without bypassing the core engine.

---

### Decision 6 — Mutable environment for variables, constants, functions, and `ans`

**Chosen:** Store variables and user-defined functions in an `Environment` object. Built-in constants are exposed through a constants table. The automatic `ans` variable is updated after numeric results.

**Rejected:** Stateless expression evaluation or global module-level mutable variables.

**Reason:** A useful calculator needs memory across inputs, especially in the REPL. The environment gives that memory an explicit owner. Keeping state inside `CalculatorSession.environment` prevents hidden global state and allows tests to create isolated sessions. Constants are protected from reassignment, while user variables and functions remain mutable.

---

### Decision 7 — User-defined functions stored as AST bodies

**Chosen:** Function definitions such as `f(x) = x^2 + 1` store parameter names and an AST body. Function calls bind arguments into a local scope, evaluate the stored AST, and then pop the scope.

**Rejected:** Storing user-defined function bodies as strings and reparsing them on every call.

**Reason:** Parsing once and storing the AST avoids repeated parser work and keeps function bodies in the same representation as ordinary expressions. Local scopes make parameter binding explicit and prevent parameter values from permanently polluting the global environment. The trade-off is that user functions are session-only and are not persisted across launches.

---

### Decision 8 — Custom error hierarchy with caret rendering

**Chosen:** Define `CalcError` as the base class with subclasses for lexer, parser, evaluation, division-by-zero, and undefined-variable failures. Errors carry an optional source position and render with a caret under the offending location.

**Rejected:** Raising raw `ValueError`, `SyntaxError`, `decimal` exceptions, or unformatted tracebacks.

**Reason:** A CLI tool needs user-facing errors, not internal stack traces. Custom errors let the CLI and REPL recover gracefully, format messages consistently, and show position-aware diagnostics. This is especially important for syntax and lexer failures where a caret is more useful than a generic exception.

---

### Decision 9 — `argparse` CLI with expression, file, stdin, and REPL modes

**Chosen:** Use `argparse` and support four execution modes:
- direct expression arguments
- script file input with `-f/--file`
- piped stdin when stdin is not a TTY
- interactive REPL when no expression/file/stdin is provided

**Rejected:** REPL-only interface or separate command scripts for each mode.

**Reason:** A calculator is more useful when it can be run interactively and also composed in scripts. Centralizing mode selection in one CLI entry point keeps the user interface predictable. `argparse` is stdlib, adequate for this flag set, and avoids unnecessary dependency cost.

---

### Decision 10 — Config and history as simple home-directory files

**Chosen:** Load JSON config from `~/.calcrc` and optionally persist history to `~/.calc_history`.

**Rejected:** Database storage, platform-specific app directories, or no persistence at all.

**Reason:** The app is a command-line utility, not a full desktop application. Home-directory dotfiles match CLI expectations and keep persistence easy to inspect. Config loading is intentionally forgiving: bad or missing config files fall back to defaults instead of preventing the calculator from launching. History is plain text and capped to recent entries.

---

## Consequences

**Positive:**
- The app demonstrates a complete interpreter-style pipeline without `eval()`.
- Lexer, parser, AST, evaluator, formatter, CLI, REPL, config, and history are separated into focused modules.
- Decimal arithmetic improves correctness for common decimal calculations.
- The same `CalculatorSession.execute()` path powers one-off, file, pipe, and REPL evaluation.
- Custom errors make invalid input recoverable and readable in CLI contexts.
- User-defined variables, functions, constants, and `ans` provide meaningful calculator state.
- Tests cover lexer failures, parser structure, evaluator behavior, custom errors, CLI expression mode, and script mode.

**Negative / Trade-offs:**
- Hand-built parsing is more code than delegating to Python or a third-party parser.
- Decimal transcendental math is harder than float-based math, especially for trig/log/power edge cases.
- The grammar does not include every feature a full calculator language might have, such as comparisons, conditionals, complex numbers, matrices, or implicit multiplication.
- User-defined variables and functions are not persisted across sessions.
- Home-directory config/history paths are simple but not as platform-polished as OS-specific config directories.
- Script mode continues after errors and returns a failure exit code at the end, which is useful but requires users to inspect stderr for individual line failures.

---

## Alternatives Not Explored

- **Pratt parser:** A strong alternative for expression parsing, but recursive descent was more directly readable for the current grammar.
- **Shunting-yard algorithm:** Good for expression evaluation, but less natural for assignments, user-defined functions, and AST generation.
- **Third-party parser libraries:** Rejected because the main learning goal was to implement the pipeline manually.
- **Float-based trig/log implementation:** Simpler, but inconsistent with the Decimal-based calculator identity.
- **Persistent variable/function store:** Deferred because persistence would raise serialization and compatibility questions that are not needed for the current scope.

---

*Constitution reference: Article 1 (Python fundamentals and architectural thinking), Article 3.4 (larger project classification), Article 4 (engineering quality), Article 6 (behavior verification), and Article 7 (progressive complexity).*

---


# Technical Design Document
## App — Calculator
**Expression Engine Group | Document 2 of 5**

---

## Overview

Calculator is a Python command-line expression evaluator implemented as a package named `calc`. It accepts mathematical expressions from CLI arguments, script files, piped stdin, or an interactive REPL. Internally, it tokenizes source text with a hand-written lexer, parses tokens into an AST using a recursive-descent parser, evaluates the AST with a tree-walking evaluator, formats Decimal results, and records session history when appropriate.

**Package:** `calc`
**Primary entry point:** `python -m calc`
**Module entry:** `calc/__main__.py`
**CLI entry:** `calc.cli.main()`
**Core engine:** `calc.engine.CalculatorSession`
**Runtime numeric type:** `decimal.Decimal`
**Runtime third-party dependencies:** none
**Test dependency:** `pytest`

---

## Data Flow

```
CLI / file / stdin / REPL input
     │
     ▼
calc.cli.main() or REPL._handle_line()
     │
     ▼
CalculatorSession.execute(source)
     │
     ▼
source.strip()
     │
     ▼
Lexer(clean_source).tokenize()
     │
     ▼
list[Token]
     │
     ▼
Parser(tokens).parse()
     │
     ▼
ASTNode
     │
     ▼
Evaluator(environment).evaluate(ast)
     │
     ├── Decimal result
     ├── FunctionDefinitionResult
     └── Evaluation error
     │
     ▼
Formatter.format(Decimal)
     │
     ▼
CalculationResult(source, value/message)
     │
     ▼
stdout / REPL print / history entry
```

The lexer, parser, and evaluator are intentionally separate. Each stage receives a specific data structure and returns the next representation in the pipeline.

---

## Module-Level Structure

```text
calc/
  __init__.py          Package version and public export
  __main__.py          python -m calc entry point
  cli.py               argparse interface and mode selection
  engine.py            CalculatorSession orchestration
  lexer.py             Character scanner producing tokens
  tokens.py            TokenType enum and Token dataclass
  parser.py            Recursive-descent parser producing AST nodes
  ast_nodes.py         AST dataclasses and visitor protocol
  evaluator.py         Tree-walking evaluator and built-in functions
  environment.py       Variables, constants, user functions, ans
  formatter.py         Decimal display formatting
  config.py            ~/.calcrc JSON config loading/validation
  history.py           In-memory and optional persisted history
  repl.py              Interactive loop and REPL commands
  errors.py            Custom calculator error hierarchy

tests/
  conftest.py
  test_lexer.py
  test_parser.py
  test_evaluator.py
  test_cli.py
```

---

## Module Dependency Graph

```
calc.__main__
  └── calc.cli.main

calc.cli
  ├── argparse / sys / pathlib
  ├── calc.__version__
  ├── calc.config.CalcConfig / load_config
  ├── calc.engine.CalculatorSession
  ├── calc.errors.CalcError
  └── calc.repl.REPL

calc.engine
  ├── calc.config.CalcConfig / validation constants
  ├── calc.environment.Environment
  ├── calc.evaluator.Evaluator / FunctionDefinitionResult
  ├── calc.formatter.Formatter
  ├── calc.history.HistoryManager
  ├── calc.lexer.Lexer
  └── calc.parser.Parser

calc.lexer
  ├── calc.errors.LexerError
  └── calc.tokens.Token / TokenType

calc.parser
  ├── decimal.Decimal
  ├── calc.ast_nodes
  ├── calc.errors.ParseError
  └── calc.tokens.Token / TokenType

calc.ast_nodes
  ├── dataclasses
  ├── decimal.Decimal
  ├── typing.Protocol
  └── calc.tokens.Token

calc.evaluator
  ├── math
  ├── decimal.Decimal / localcontext
  ├── calc.ast_nodes
  ├── calc.environment.Environment / UserFunction
  ├── calc.errors
  └── calc.tokens.TokenType

calc.environment
  ├── decimal.Decimal
  ├── calc.ast_nodes.ASTNode
  └── calc.errors

calc.formatter
  ├── decimal.Decimal / localcontext
  └── calc.config.VALID_OUTPUT_FORMATS

calc.config
  ├── json
  ├── dataclasses
  └── pathlib.Path

calc.history
  ├── dataclasses
  └── pathlib.Path

calc.repl
  ├── calc.__version__
  ├── calc.engine.CalculatorSession
  └── calc.errors.CalcError

tests
  ├── pytest
  ├── calc.lexer / parser / engine / cli
  └── calc.errors
```

---

## Core Data Structures

### `TokenType`
Enum of token categories recognized by the grammar:

```python
NUMBER
IDENTIFIER
PLUS
MINUS
STAR
SLASH
DOUBLE_SLASH
PERCENT
POWER
LEFT_PAREN
RIGHT_PAREN
COMMA
EQUAL
EOF
```

---

### `Token`
Frozen dataclass representing one lexical token:

```python
@dataclass(frozen=True, slots=True)
class Token:
    type: TokenType
    lexeme: str
    position: int
```

`position` is the zero-based character offset where the token begins in the original source line. It supports position-aware parser and error messages.

---

### AST Nodes

All AST nodes inherit from:

```python
@dataclass(frozen=True, slots=True)
class ASTNode:
    position: int
```

Node types:
- `NumberNode(value: Decimal)`
- `BinaryOpNode(left, operator, right)`
- `UnaryOpNode(operator, operand)`
- `VariableNode(name)`
- `FunctionCallNode(name, arguments)`
- `AssignmentNode(name, expression)`
- `FunctionDefinitionNode(name, parameters, body)`

Each node implements:

```python
accept(visitor)
```

The evaluator acts as the primary visitor.

---

### `CalcConfig`
Runtime configuration for a session:

```python
@dataclass(slots=True)
class CalcConfig:
    precision: int = 28
    angle_mode: str = "rad"
    output_format: str = "auto"
    save_history: bool = True
```

Validation:
- `precision` is clamped to 1 through 200
- invalid `angle_mode` falls back to `rad`
- invalid `output_format` falls back to `auto`

---

### `Environment`
Mutable runtime state:

```python
variables: dict[str, Decimal]
functions: dict[str, UserFunction]
precision: int
angle_mode: str
```

Initial variables:
```python
{"ans": Decimal("0")}
```

Constants:
```python
pi
e
tau
inf
```

The environment protects constants from assignment and from function redefinition.

---

### `UserFunction`
Session-local user-defined function:

```python
@dataclass(slots=True)
class UserFunction:
    parameters: list[str]
    body: ASTNode
```

The body is stored as parsed AST, not as source text.

---

### `FunctionDefinitionResult`
Returned by the evaluator after a function definition is stored:

```python
@dataclass(frozen=True, slots=True)
class FunctionDefinitionResult:
    name: str
    parameters: list[str]
```

The engine converts this into a user-facing message such as:

```text
Defined function f(n).
```

---

### `CalculationResult`
User-facing result wrapper:

```python
@dataclass(frozen=True, slots=True)
class CalculationResult:
    source: str
    value: Decimal | None = None
    message: str | None = None
```

The `display` property returns:
- `message` when present
- `str(value)` when value exists and no message exists
- empty string when there is no output

---

### `HistoryEntry`
One saved calculation:

```python
@dataclass(frozen=True, slots=True)
class HistoryEntry:
    source: str
    outcome: str
```

History is stored as lines in the form:

```text
source => outcome
```

---

## Function and Class Reference

### `calc.__main__`
Allows the app to run with:

```bash
python -m calc
```

It imports `calc.cli.main` and exits with that function's return code.

---

### `calc.cli.build_parser()`
Builds the `argparse.ArgumentParser`.

Supported flags:
- positional `expression`
- `-f/--file`
- `--precision`
- `--angle`
- `--format`
- `--version`

---

### `calc.cli.main(argv=None) -> int`
Selects execution mode:

1. Load config and apply CLI overrides
2. Create `CalculatorSession`
3. If `--file` is provided, run file mode
4. Else if expression arguments exist, run one-expression mode
5. Else if stdin is not a TTY, run piped-line mode
6. Else start the REPL

---

### `calc.cli._config_from_args(args) -> CalcConfig`
Loads `~/.calcrc`, applies CLI overrides, validates the resulting config, and returns it.

CLI overrides take precedence over config file values.

---

### `calc.cli._run_one(session, expression) -> int`
Evaluates one expression. On success, prints the display result to stdout and returns 0. On `CalcError`, prints a rendered error to stderr and returns 1.

---

### `calc.cli._run_file(session, path) -> int`
Reads a UTF-8 script file and passes the lines into `_run_lines()`. If the file cannot be read, prints an error to stderr and returns 1.

---

### `calc.cli._run_lines(session, lines) -> int`
Evaluates non-empty, non-comment lines. Lines starting with `#` are skipped. A failed line prints a line-numbered rendered error to stderr, sets the final exit code to 1, and continues processing later lines.

---

### `CalculatorSession.__init__(config=None, history=None)`
Creates:
- `CalcConfig`
- `Environment`
- `Evaluator`
- `Formatter`
- `HistoryManager`

The optional `history` argument allows tests to inject a temporary history file.

---

### `CalculatorSession.execute(source, record_history=True)`
Runs the full evaluation pipeline:
1. strip source
2. tokenize
3. parse
4. evaluate
5. update `ans` for numeric results
6. format the output
7. add a history entry if requested

Returns `CalculationResult` or `None` for empty input.

---

### `CalculatorSession.set_precision(precision)`
Updates:
- config precision
- environment precision
- formatter precision

Raises `ValueError` if precision is outside 1 through 200.

---

### `CalculatorSession.set_angle_mode(mode)`
Valid modes:
```text
rad
deg
```

Updates config and environment.

---

### `CalculatorSession.set_output_format(output_format)`
Valid modes:
```text
auto
fixed
scientific
```

Updates config and formatter.

---

### `CalculatorSession.clear_environment()`
Clears user variables and user functions, restoring only:

```python
ans = Decimal("0")
```

Built-in constants remain available.

---

### `CalculatorSession.variable_listing()`
Returns a formatted list of visible variables or:

```text
No variables defined.
```

---

### `Lexer.tokenize()`
Scans the source character by character and returns a list of tokens ending with `EOF`.

Recognizes:
- integer and decimal numbers
- scientific notation
- base-prefixed numbers: hex, binary, octal
- identifiers
- arithmetic operators
- parentheses
- comma
- equals sign

Ignores:
- whitespace
- Byte Order Mark `\ufeff`

Raises `LexerError` for unexpected characters or malformed number literals.

---

### `Parser.parse()`
Parses one complete statement or expression.

Top-level forms:
- function definition: `f(x, y) = x + y`
- assignment: `x = 5`
- expression: `2 + 2 * 3`

Consumes the required final `EOF` token and raises `ParseError` if extra tokens remain.

---

### Parser Precedence

From lowest to highest:

1. assignment/function-definition detection
2. addition/subtraction
3. multiplication/division/integer division/modulo
4. unary plus/minus
5. exponentiation
6. primary expressions

Important behavior:
- `-2^2` parses as `-(2^2)` and evaluates to `-4`
- power supports right-side unary parsing, allowing expressions such as `2^-2`

---

### `Evaluator.evaluate(node)`
Delegates to the AST node's `accept()` method and returns either:
- `Decimal`
- `FunctionDefinitionResult`

---

### `Evaluator.visit_binary(node)`
Handles:
- `+`
- `-`
- `*`
- `/`
- `//`
- `%`
- power

Uses `localcontext()` with the session precision. Division-like operations guard against zero and raise `DivisionByZeroError`.

---

### `Evaluator.visit_variable(node)`
Looks for variables in this order:
1. most recent local function-call scope
2. older local scopes
3. environment variables
4. constants

Raises `UndefinedVariableError` if the name is unavailable.

---

### `Evaluator.visit_function_call(node)`
Evaluates arguments, then dispatches to:
1. built-in function table
2. user-defined function environment

Raises `EvaluationError` if the function is undefined.

---

### `Evaluator.visit_assignment(node)`
Evaluates the expression and stores the value in the environment. Constants cannot be overwritten.

---

### `Evaluator.visit_function_definition(node)`
Stores a `UserFunction` in the environment and returns `FunctionDefinitionResult`. Built-in functions and constants cannot be redefined.

---

### Built-In Functions

| Function | Arguments | Notes |
|---|---:|---|
| `abs` | 1 | Absolute value |
| `round` | 1 or 2 | Optional decimal places |
| `floor` | 1 | Decimal floor |
| `ceil` | 1 | Decimal ceiling |
| `sqrt` | 1 | Requires non-negative input |
| `pow` | 2 | Uses evaluator power logic |
| `min` | 1+ | Minimum |
| `max` | 1+ | Maximum |
| `factorial` | 1 | Requires non-negative integer |
| `gcd` | 2+ | Requires integer arguments |
| `log` | 1 or 2 | Positive input; base cannot be 1 |
| `log10` | 1 | Positive input |
| `log2` | 1 | Positive input |
| `sin` | 1 | Uses current angle mode |
| `cos` | 1 | Uses current angle mode |
| `tan` | 1 | Uses current angle mode and guards zero cosine |

---

### `Formatter.format(value)`
Formats Decimal output according to the current output mode.

Modes:
- `auto`
- `fixed`
- `scientific`

Special behavior:
- non-finite values return `str(value)`
- auto mode strips trailing zeroes
- very large or very small adjusted exponents switch to scientific notation

---

### `load_config(path=None)`
Loads JSON config from `~/.calcrc` or a provided path. If the file is missing, unreadable, invalid JSON, or not a dictionary, defaults are used.

---

### `HistoryManager`
Responsibilities:
- load up to the last 500 saved entries
- add current-session entries
- format history for the REPL
- clear memory and saved file
- save history as plain text

Persistence is disabled when `save_enabled` is false.

---

### `REPL.run()`
Starts interactive mode. Prints a startup banner, loops on `input("calc> ")`, handles Ctrl+C and Ctrl+D, saves history on exit, and returns 0.

---

### REPL Commands

| Command | Behavior |
|---|---|
| `help` | Prints help text and examples |
| `history` | Prints calculation history |
| `clear history` / `history clear` | Clears history |
| `vars` | Lists variables |
| `clear` | Clears variables and user-defined functions |
| `set precision N` | Sets precision |
| `set angle deg|rad` | Sets angle mode |
| `set format auto|fixed|scientific` | Sets output format |
| `quit` / `exit` | Leaves the REPL |

---

### `CalcError.render(source=None)`
Returns:

```text
ErrorClassName: message
source text
     ^
```

The caret appears only when both source and position are available.

---

## State Management

### In-memory state

Owned by `CalculatorSession`:
- config
- environment
- evaluator
- formatter
- history manager

Owned by `Environment`:
- variables
- constants
- user-defined functions
- precision
- angle mode

Owned by `Evaluator`:
- temporary local scopes during user-defined function calls
- built-in function dispatch table

---

### File-based state

| File | Purpose |
|---|---|
| `~/.calcrc` | Optional JSON config |
| `~/.calc_history` | Optional persisted REPL history |

Variables and user-defined functions are not persisted.

---

## Error Handling Strategy

- Lexer errors include unexpected characters and malformed number literals.
- Parser errors include invalid syntax, missing parentheses, duplicate function parameters, and trailing tokens.
- Evaluation errors include undefined variables/functions, invalid domains, wrong arity, assignment to constants, redefining built-ins, exponent limits, and division by zero.
- CLI one-expression mode prints errors to stderr and exits 1.
- Script/pipe mode prints line-numbered errors to stderr, continues processing, and exits 1 if any line fails.
- REPL mode prints errors and continues.
- Config and history file failures are intentionally non-fatal.

---

## External Dependencies

### Runtime

No third-party runtime package is required for calculator evaluation.

The app uses only standard-library modules for runtime behavior:
- `argparse`
- `sys`
- `pathlib`
- `json`
- `dataclasses`
- `decimal`
- `math`
- `typing`
- `enum`

### Development / Testing

| Dependency | Purpose |
|---|---|
| `pytest` | Unit and integration test runner |

---

## Concurrency Model

The calculator is synchronous and single-process. There are:
- no threads
- no async tasks
- no background workers
- no subprocess-based evaluation
- no network calls

All state mutation occurs in the active `CalculatorSession`.

---

## Known Limitations

- No complex numbers.
- No matrices, vectors, or units.
- No comparison operators or boolean expressions.
- No conditionals or loops in user-defined functions.
- No implicit multiplication such as `2x` or `2(3+4)`.
- No persisted variables or user-defined functions.
- No formal plugin system for new built-in functions.
- No shell completion support.
- History persistence is plain text and not encrypted.
- Config uses home-directory dotfiles rather than platform-specific config directories.
- Trigonometric functions use custom Decimal series logic and may have edge cases around convergence or extremely high precision.
- Production-style packaging metadata is minimal; the app is primarily run as a local package with `python -m calc`.

---

## Design Patterns Used

- **Interpreter pipeline:** Lexer, parser, AST, evaluator, formatter.
- **Recursive descent:** One parser method per precedence level.
- **Visitor pattern:** AST nodes dispatch to evaluator visitor methods.
- **Facade/session object:** `CalculatorSession` hides pipeline details from CLI and REPL.
- **Strategy-like formatting:** Formatter switches display behavior based on output mode.
- **Environment object:** Runtime variables, constants, functions, and settings are centralized.
- **Command loop:** REPL handles internal commands before evaluating expressions.
- **Forgiving config loader:** Bad config falls back to defaults instead of failing startup.

---

## Verification Summary

The test suite verifies:
- lexer tokenization for numbers, identifiers, operators, and base literals
- lexer failures for invalid characters, incomplete scientific notation, and invalid base digits
- parser output for assignments and function definitions
- parser failures for invalid syntax, missing parentheses, and duplicate parameters
- arithmetic precedence and Decimal behavior
- base number evaluation
- variables, `ans`, and user-defined functions
- built-in functions
- degree-mode trigonometry
- division-by-zero, undefined-variable, and evaluation errors
- recovery after an evaluation error
- CLI direct-expression mode
- CLI script-file mode

---

*Constitution reference: Article 4 (engineering quality), Article 6 (behavior verification), and Article 7 (progressive complexity).*

---


# Interface Design Specification
## App — Calculator
**Expression Engine Group | Document 3 of 5**

---

## Public Interface

The calculator exposes one primary command-line interface:

```bash
python -m calc
```

It supports:
- one-expression mode
- script-file mode
- piped stdin mode
- interactive REPL mode
- runtime configuration flags

---

## Invocation Syntax

### One-expression mode

```bash
python -m calc "2 + 2 * 3"
```

---

### Script-file mode

```bash
python -m calc -f script.calc
python -m calc --file script.calc
```

---

### Piped stdin mode

```bash
"sqrt(81) + max(2, 7)" | python -m calc
```

---

### Interactive REPL mode

```bash
python -m calc
```

---

### Full command form

```bash
python -m calc [--precision N] [--angle {rad,deg}] [--format {auto,fixed,scientific}] [-f PATH] [expression ...]
```

---

## Argument Reference Table

| Name | Short | Long | Type | Required | Default | Accepted Values | Description |
|---|---|---|---|---|---|---|---|
| `expression` | — | — | `list[str]` | No | `[]` | Any expression tokens accepted by grammar | Expression to evaluate. Multiple shell arguments are joined with spaces. |
| `file` | `-f` | `--file` | `path` | No | `None` | Path to UTF-8 text file | Evaluate expressions from a script file, one expression per line. |
| `precision` | — | `--precision` | `int` | No | config/default 28 | 1 to 200 after validation | Decimal precision for evaluation and display. |
| `angle` | — | `--angle` | `choice` | No | config/default `rad` | `rad`, `deg` | Trigonometry angle mode. |
| `output_format` | — | `--format` | `choice` | No | config/default `auto` | `auto`, `fixed`, `scientific` | Output formatting mode. |
| `version` | — | `--version` | flag | No | — | present / absent | Print calculator version and exit. |
| `help` | `-h` | `--help` | flag | No | — | present / absent | Print CLI help and exit. |

---

## Mode Selection Rules

Mode priority inside `main()`:

1. If `--file` is provided, run script-file mode.
2. Else if expression arguments are provided, run one-expression mode.
3. Else if stdin is not a TTY, run piped stdin mode.
4. Else run interactive REPL mode.

This means `--file` takes priority over positional expression arguments if both are supplied.

---

## Expression Input Contract

Accepted expression features:
- addition: `+`
- subtraction: `-`
- multiplication: `*`
- division: `/`
- integer division: `//`
- modulo: `%`
- exponentiation: `^` and `**`
- unary plus/minus
- parentheses
- variable assignment: `x = 5`
- variable reference: `x * 3`
- function definition: `f(x) = x^2 + 1`
- function calls: `f(10)`
- comma-separated function arguments
- built-in constants: `pi`, `e`, `tau`, `inf`
- automatic answer variable: `ans`

---

## Number Literal Contract

| Literal Type | Example | Behavior |
|---|---|---|
| Integer | `42` | Parsed as Decimal |
| Decimal | `3.1415` | Parsed as Decimal |
| Leading decimal | `.5` | Parsed as Decimal |
| Scientific notation | `2.5e-3` | Parsed as Decimal |
| Hex | `0xFF` | Parsed as base-16 integer then Decimal |
| Binary | `0b1010` | Parsed as base-2 integer then Decimal |
| Octal | `0o77` | Parsed as base-8 integer then Decimal |

Invalid number literals raise `LexerError` or `ParseError`.

---

## Grammar Contract

Informal grammar:

```text
program              → function_definition | assignment | expression EOF
function_definition  → IDENTIFIER "(" parameters? ")" "=" expression
parameters           → IDENTIFIER ("," IDENTIFIER)*
assignment           → IDENTIFIER "=" expression
expression           → addition
addition             → multiplication (("+" | "-") multiplication)*
multiplication       → unary (("*" | "/" | "//" | "%") unary)*
unary                → ("+" | "-") unary | power
power                → primary (("^" | "**") unary)?
primary              → NUMBER | IDENTIFIER | function_call | "(" expression ")"
function_call        → IDENTIFIER "(" arguments? ")"
arguments            → expression ("," expression)*
```

Important:
- Duplicate function parameters are rejected.
- Function calls require closing parentheses.
- Unexpected trailing tokens are rejected.
- Power is parsed through the `power` rule and uses unary parsing on the right side.

---

## Built-In Constants

| Name | Value |
|---|---|
| `pi` | Decimal string approximation of π |
| `e` | Decimal string approximation of Euler's number |
| `tau` | Decimal string approximation of 2π |
| `inf` | Decimal Infinity |

Constants cannot be reassigned and cannot be used as function names.

---

## Built-In Functions

| Function | Accepted Arguments | Description |
|---|---|---|
| `abs(x)` | 1 | Absolute value |
| `round(x)` | 1 | Rounded value |
| `round(x, places)` | 2 | Rounded to decimal places |
| `floor(x)` | 1 | Floor |
| `ceil(x)` | 1 | Ceiling |
| `sqrt(x)` | 1 | Square root; `x >= 0` |
| `pow(x, y)` | 2 | Power operation |
| `min(...)` | 1 or more | Minimum argument |
| `max(...)` | 1 or more | Maximum argument |
| `factorial(n)` | 1 | Non-negative integer factorial |
| `gcd(a, b, ...)` | 2 or more | Greatest common divisor |
| `log(x)` | 1 | Natural logarithm; `x > 0` |
| `log(x, base)` | 2 | Log with positive base not equal to 1 |
| `log10(x)` | 1 | Base-10 log; `x > 0` |
| `log2(x)` | 1 | Base-2 log; `x > 0` |
| `sin(x)` | 1 | Sine using current angle mode |
| `cos(x)` | 1 | Cosine using current angle mode |
| `tan(x)` | 1 | Tangent using current angle mode |

---

## REPL Command Contract

| Command | Output / Effect |
|---|---|
| `help` | Prints command help and examples |
| `history` | Prints numbered history or `No history yet.` |
| `clear history` | Clears memory and saved history |
| `history clear` | Same as `clear history` |
| `vars` | Prints variables or `No variables defined.` |
| `clear` | Clears variables and user-defined functions |
| `set precision N` | Sets precision from 1 to 200 |
| `set angle deg` | Sets trigonometry mode to degrees |
| `set angle rad` | Sets trigonometry mode to radians |
| `set format auto` | Sets auto formatting |
| `set format fixed` | Sets fixed formatting |
| `set format scientific` | Sets scientific formatting |
| `quit` | Prints `Goodbye.` and exits |
| `exit` | Prints `Goodbye.` and exits |

Invalid `set` commands return usage or validation messages without crashing the REPL.

---

## Script and Pipe Input Contract

Script and pipe modes read UTF-8 text lines.

Rules:
- Empty lines are skipped.
- Lines whose stripped text starts with `#` are skipped.
- Every other line is evaluated independently.
- Session state persists across lines.
- Errors are reported with line numbers.
- Processing continues after a line error.
- Final exit code is 1 if any processed line failed.

Example script:

```text
# script.calc
x = 10
x * 3
f(n) = n^2 + 1
f(4)
```

Output:

```text
10
30
Defined function f(n).
17
```

---

## Output Contract

### Successful numeric expression

stdout:

```text
<formatted Decimal result>
```

Example:

```bash
python -m calc "2 + 2 * 3"
```

stdout:

```text
8
```

---

### Successful assignment

stdout:

```text
<assigned value>
```

Example:

```bash
python -m calc "x = 5"
```

stdout:

```text
5
```

Note: In one-expression mode, state does not persist after the process exits.

---

### Successful function definition

stdout:

```text
Defined function <name>(<parameters>).
```

Example:

```text
Defined function f(n).
```

---

### REPL startup

stdout:

```text
Calculator 1.0.0. Type help for commands.
calc>
```

---

### Error output in one-expression mode

stderr:

```text
ErrorClassName: message
source
     ^
```

Exit code:
```text
1
```

---

### Error output in script/pipe mode

stderr:

```text
Line <line_number>:
ErrorClassName: message
source
     ^
```

Final exit code:
```text
1
```

---

## Exit Code Reference

| Exit Code | Condition |
|---:|---|
| 0 | Successful expression, script, pipe run, REPL session, `--help`, or `--version` |
| 1 | Calculator error in one-expression mode, unreadable script file, or at least one script/pipe line failed |
| 2 | `argparse` command-line usage error such as invalid choice or malformed flags |

---

## Error Types

| Error Class | Trigger |
|---|---|
| `CalcError` | Base class for user-facing calculator errors |
| `LexerError` | Invalid character or malformed lexical token |
| `ParseError` | Token stream does not match grammar |
| `EvaluationError` | Valid syntax cannot be evaluated |
| `DivisionByZeroError` | Division, integer division, modulo, or tangent denominator hits zero |
| `UndefinedVariableError` | Variable name is not in local scope, variables, or constants |

---

## Environment Variables

The calculator does not read custom environment variables.

Standard OS environment behavior still applies:
- shell PATH affects which Python executable runs
- home directory resolution affects `~/.calcrc` and `~/.calc_history`

---

## Configuration File

### Path

```text
~/.calcrc
```

### Format

JSON object.

### Supported Keys

| Key | Type | Default | Accepted Values | Description |
|---|---|---|---|---|
| `precision` | int | 28 | 1 to 200 after validation | Decimal precision |
| `angle_mode` | str | `rad` | `rad`, `deg` | Trigonometry mode |
| `output_format` | str | `auto` | `auto`, `fixed`, `scientific` | Display mode |
| `save_history` | bool | `true` | `true`, `false` | Whether REPL history persists |

Example:

```json
{
  "precision": 50,
  "angle_mode": "deg",
  "output_format": "auto",
  "save_history": true
}
```

Invalid or unreadable config falls back to defaults.

CLI flags override config values for the current run.

---

## History File

### Path

```text
~/.calc_history
```

### Format

Plain text:

```text
source => outcome
```

Only the most recent 500 entries are saved.

History is mainly used by the REPL. One-expression, file, and pipe modes call execution with history recording disabled.

---

## Side Effects

| Operation | Side Effect |
|---|---|
| REPL expression evaluation | Adds history entry in memory |
| REPL exit | Saves history if enabled |
| `history clear` / `clear history` | Deletes saved history file if it exists |
| Loading config | Reads `~/.calcrc` if present |
| Loading history | Reads `~/.calc_history` if present |
| File mode | Reads the provided script file |
| One-expression mode | Prints result or error |
| Pipe mode | Reads stdin line by line from captured input |

The app does not make network calls and does not modify files other than the history file.

---

## Usage Examples

### Basic use

```bash
python -m calc "2 + 2 * 3"
```

Output:

```text
8
```

---

### Advanced precision

```bash
python -m calc --precision 50 "1 / 7"
```

Output shape:

```text
0.14285714285714285714285714285714285714285714285714
```

Exact display depends on formatter mode and precision.

---

### Degree-mode trigonometry

```bash
python -m calc --angle deg "sin(90)"
```

Output:

```text
1
```

---

### Scientific output

```bash
python -m calc --format scientific "123456789"
```

Output shape:

```text
1.234567890000000000000000000E+8
```

Exact decimal places depend on precision.

---

### Script mode

```bash
python -m calc -f script.calc
```

Given:

```text
x = 10
x * 3
```

Output:

```text
10
30
```

---

### Pipe mode

```bash
echo "sqrt(81) + max(2, 7)" | python -m calc
```

Output:

```text
16
```

---

### Intentional failure

```bash
python -m calc "10 / 0"
```

stderr:

```text
DivisionByZeroError: Division by zero.
10 / 0
   ^
```

Exit code:
```text
1
```

---

### REPL session

```text
Calculator 1.0.0. Type help for commands.
calc> x = 5
5
calc> f(n) = n^2 + 1
Defined function f(n).
calc> f(x)
26
calc> vars
ans = 26
x = 5
calc> quit
Goodbye.
```

---

## Public Python Interface

The package exports:

```python
from calc import CalculatorSession
```

Example:

```python
from calc import CalculatorSession

session = CalculatorSession()
result = session.execute("2 + 2")
print(result.display)  # "4"
```

This is a usable internal API, but the primary supported interface is the CLI.

---

*Constitution reference: Article 4 (sensible input/output boundaries), Article 6 (verification), and Article 8 (understandable and verifiable work).*

---


# Runbook
## App — Calculator
**Expression Engine Group | Document 4 of 5**

---

## Requirements

- Python 3.11 or newer recommended
- `pytest` for running tests
- No third-party runtime dependency for calculator execution
- Terminal or shell capable of running `python -m calc`
- Optional write access to the user's home directory for `~/.calc_history`

Why Python 3.11+ is recommended:
- The code uses modern Python syntax and features such as structural pattern matching, `dataclass(slots=True)`, `zip(strict=True)`, and Decimal transcendental methods.

---

## Installation

### Local setup

```powershell
git clone https://github.com/PrincetonAfeez/Calculator_v2.git
cd Calculator_v2

python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt
```

The requirements file is test-focused. Calculator runtime behavior uses the Python standard library.

---

## Running the Calculator

### One expression

```powershell
python -m calc "2 + 2 * 3"
```

Expected output:

```text
8
```

---

### Interactive REPL

```powershell
python -m calc
```

Expected startup:

```text
Calculator 1.0.0. Type help for commands.
calc>
```

---

### Script file

```powershell
python -m calc -f script.calc
```

Script file format:

```text
# blank lines and comments are skipped
x = 10
x * 3
sqrt(81)
```

Expected output:

```text
10
30
9
```

---

### Pipe mode

```powershell
"sqrt(81) + max(2, 7)" | python -m calc
```

Expected output:

```text
16
```

---

## Configuration Steps

### Optional config file

Create:

```text
~/.calcrc
```

Example:

```json
{
  "precision": 50,
  "angle_mode": "deg",
  "output_format": "auto",
  "save_history": true
}
```

No config file is required. Missing, invalid, or unreadable config falls back to defaults.

---

### CLI override examples

```powershell
python -m calc --precision 50 "1 / 7"
python -m calc --angle deg "sin(90)"
python -m calc --format scientific "123456789"
```

CLI flags apply only to the current process.

---

## Running Tests

```powershell
pytest
```

Expected outcome:
- all tests pass
- lexer, parser, evaluator, CLI, and fixtures are exercised

Run specific test files:

```powershell
pytest tests/test_lexer.py
pytest tests/test_parser.py
pytest tests/test_evaluator.py
pytest tests/test_cli.py
```

Run verbose:

```powershell
pytest -v
```

---

## Standard Operating Procedures

### Evaluate a quick expression

```powershell
python -m calc "0.1 + 0.2"
```

Expected output:

```text
0.3
```

---

### Define and use a variable in the REPL

```text
calc> x = 5
5
calc> x * 3
15
```

---

### Define and call a function in the REPL

```text
calc> f(n) = n^2 + 1
Defined function f(n).
calc> f(10)
101
```

---

### Use the previous answer

```text
calc> 10 + 5
15
calc> ans * 2
30
```

---

### Change precision at runtime

```text
calc> set precision 50
Precision set to 50.
calc> 1 / 7
0.14285714285714285714285714285714285714285714285714
```

---

### Change angle mode at runtime

```text
calc> set angle deg
Angle mode set to deg.
calc> sin(90)
1
```

---

### Change output format at runtime

```text
calc> set format scientific
Output format set to scientific.
calc> 123456789
1.234567890000000000000000000E+8
```

Exact decimal places depend on precision.

---

### View variables

```text
calc> vars
ans = 1.234567890000000000000000000E+8
```

---

### Clear environment

```text
calc> clear
Environment cleared.
```

This clears user variables and functions and resets `ans` to 0.

---

### View and clear history

```text
calc> history
1. 2 + 2 => 4

calc> clear history
History cleared.
```

---

## Health Checks

### CLI health

```powershell
python -m calc "2 + 2"
```

Healthy output:

```text
4
```

Healthy exit code:

```text
0
```

---

### Parser/evaluator health

```powershell
python -m calc "x = 5"
```

Healthy output:

```text
5
```

---

### Function health

Use REPL:

```text
calc> f(x) = x^2 + 1
Defined function f(x).
calc> f(4)
17
```

---

### Trig health

```powershell
python -m calc --angle deg "sin(90)"
```

Healthy output:

```text
1
```

---

### Script health

Create `health.calc`:

```text
x = 10
x * 3
```

Run:

```powershell
python -m calc -f health.calc
```

Healthy output:

```text
10
30
```

---

## Expected Output Samples

### Successful expression

```text
8
```

---

### Function definition

```text
Defined function f(n).
```

---

### Undefined variable

```text
UndefinedVariableError: Undefined variable 'missing'.
missing + 1
^
```

Caret spacing may vary depending on error position.

---

### Parse error

```text
ParseError: Expected an expression, found '*'.
3 + * 5
    ^
```

---

### Lexer error

```text
LexerError: Unexpected character '@'.
@
^
```

---

### Script error

```text
Line 3:
DivisionByZeroError: Division by zero.
10 / 0
   ^
```

---

## Known Failure Modes

### `ModuleNotFoundError: No module named 'calc'`

**Trigger:** Running the command from the wrong directory or without installing the package.

**Diagnostic:**
```powershell
pwd
```

Check that the current directory contains the `calc/` package.

**Resolution:**
```powershell
cd Calculator_v2
python -m calc "2 + 2"
```

---

### `ModuleNotFoundError: No module named 'pytest'`

**Trigger:** Tests run before installing requirements.

**Resolution:**
```powershell
pip install -r requirements.txt
pytest
```

---

### Invalid CLI choice

**Trigger:**
```powershell
python -m calc --angle degrees "sin(90)"
```

**Probable output:**
```text
argument --angle: invalid choice: 'degrees'
```

**Resolution:**
```powershell
python -m calc --angle deg "sin(90)"
```

---

### Script file cannot be read

**Trigger:**
```powershell
python -m calc -f missing.calc
```

**Output shape:**
```text
Could not read missing.calc: ...
```

**Exit code:**
```text
1
```

**Resolution:**
- Confirm file path
- Confirm read permissions
- Confirm UTF-8 text encoding

---

### Bad config file silently falls back to defaults

**Trigger:** `~/.calcrc` contains invalid JSON.

**Diagnostic:**
- Temporarily rename the file
- Start REPL and check precision/format behavior
- Validate JSON with a JSON linter

**Resolution:**
Fix JSON syntax or delete the file.

---

### History does not persist

**Trigger:**
- `save_history` is false
- home directory is not writable
- history file cannot be written
- one-expression/script/pipe mode was used instead of REPL

**Resolution:**
- Set `"save_history": true`
- Use the REPL
- Check write permissions for `~/.calc_history`

---

### Unexpected expression syntax failure

**Common causes:**
- implicit multiplication not supported
- missing operator
- missing closing parenthesis
- duplicate function parameter
- unsupported operator

Examples:
```text
2x
2(3+4)
f(x, x) = x
```

**Resolution:**
Write explicit operators and valid parameter lists:

```text
2 * x
2 * (3 + 4)
f(x, y) = x + y
```

---

### Domain error

**Trigger examples:**
```text
sqrt(-1)
log(0)
log(10, 1)
factorial(2.5)
```

**Resolution:**
Use values inside the documented function domains.

---

## Troubleshooting Decision Tree

```text
Command fails immediately
  ├── Python cannot find calc?
  │     └── Run from repo root or install package properly
  ├── Invalid CLI flag?
  │     └── Run python -m calc --help
  └── Missing pytest only during tests?
        └── pip install -r requirements.txt

Expression fails
  ├── LexerError?
  │     └── Check invalid characters or malformed number literals
  ├── ParseError?
  │     └── Check operators, parentheses, commas, and assignment/function syntax
  └── EvaluationError?
        └── Check undefined variables, invalid domains, arity, or division by zero

REPL state seems wrong
  ├── Variable missing?
  │     └── Confirm it was defined in the same session
  ├── Function missing?
  │     └── Confirm it was defined in the same session
  ├── ans unexpected?
  │     └── Remember ans updates only after numeric results
  └── Environment cleared?
        └── Recreate variables/functions after clear

Output format unexpected
  ├── Config value invalid?
  │     └── Check ~/.calcrc
  ├── CLI override used?
  │     └── Remove --format or --precision
  └── REPL setting changed?
        └── Use set format auto/fixed/scientific
```

---

## Dependency Failure Handling

### Runtime

No runtime third-party package should be required. If runtime import failures occur, verify:
- Python version
- current directory
- package path
- virtual environment activation

---

### Testing

Install pytest:

```powershell
pip install -r requirements.txt
```

Then run:

```powershell
pytest
```

---

## Recovery Procedures

### Recover from broken config

```powershell
Rename-Item $HOME\.calcrc .calcrc.bak
python -m calc
```

If the calculator starts correctly, fix the JSON in the backup file before restoring it.

---

### Recover from broken history

```powershell
Remove-Item $HOME\.calc_history
python -m calc
```

History will restart cleanly.

---

### Recover from unexpected REPL state

```text
calc> clear
Environment cleared.
```

Then redefine variables and functions.

---

### Recover from script line errors

1. Read stderr for `Line <number>:`
2. Open the script at that line
3. Re-run only that expression interactively
4. Fix syntax/domain/undefined variable issue
5. Re-run the whole script

---

## Logging Reference

The calculator does not implement an application logging system.

Operational output is:
- stdout for successful results and REPL messages
- stderr for CLI/script/pipe errors
- plain text history file for REPL history, if enabled

There are no log levels or log files beyond `~/.calc_history`.

---

## Maintenance Notes

- Add tests before extending grammar rules.
- Keep lexer token additions synchronized with parser expectations.
- Keep parser changes synchronized with AST node and evaluator support.
- Add built-in functions through the evaluator's `builtins` table and include arity/domain tests.
- Preserve `CalcError` subclasses for user-facing failures.
- Avoid introducing `eval()` or hidden expression execution shortcuts.
- Consider packaging metadata if this becomes installable outside the repo.
- Consider platform-specific config directories if the tool becomes production-distributed.
- Consider persisting user-defined functions only after a clear serialization format exists.

---

*Constitution reference: Article 6 (behavior verification), Article 5 (constraints and trade-offs), and Article 8 (verifiable learner work).*

---


# Lessons Learned
## App — Calculator
**Expression Engine Group | Document 5 of 5**

---

## Why This Design Was Chosen

This project was designed as a serious step beyond ordinary command-line arithmetic. The goal was to understand how a calculator can be treated as a small programming language: raw text becomes tokens, tokens become syntax structure, syntax becomes an AST, and the AST is evaluated against runtime state.

The most important design choice was refusing to use `eval()`. That forced every part of the expression pipeline to become explicit. Instead of relying on Python to understand the user's input, the project defines what the calculator language means: which tokens exist, how precedence works, what assignment looks like, how user-defined functions are stored, how function arguments are scoped, and how errors should be reported.

The session object was also a key decision. Without `CalculatorSession`, CLI mode, pipe mode, script mode, and REPL mode would each need to know too much about the internals. With it, every interface can call the same `execute()` pipeline and rely on the same environment, evaluator, formatter, and history behavior.

---

## What Was Intentionally Omitted

**Python `eval()`:** The calculator intentionally avoids `eval()` because the point of the project is to implement the expression engine directly and safely.

**Complex numbers:** The numeric model is Decimal-based real arithmetic. Complex support would require new literal rules, evaluator behavior, formatting rules, and domain decisions.

**Implicit multiplication:** Inputs like `2x` and `2(3+4)` are not supported. Requiring explicit `*` keeps the lexer and parser simpler and avoids ambiguous syntax.

**Comparisons and booleans:** Operators such as `<`, `>`, `==`, and boolean expressions are not included. They would move the language toward a broader scripting language rather than a calculator.

**Conditionals and loops:** User-defined functions are expression-only. Adding control flow would require grammar, AST, evaluator, and safety decisions.

**Persistent variables and functions:** History persists, but runtime variables and user-defined functions do not. Persisting them would require a serialization format and versioning strategy.

**Plugin system:** Built-ins are registered directly in the evaluator. A plugin system would add extensibility, but it would also complicate discovery, trust, testing, and error boundaries.

---

## Biggest Weakness

The biggest weakness is that the evaluator carries a lot of responsibility. It handles arithmetic, Decimal contexts, built-in dispatch, domain validation, function calls, local scopes, trigonometry, logarithms, power behavior, and error conversion. The module is understandable, but it is the most likely place to grow too large as new functions are added.

A future refactor should split built-in functions into a dedicated module or registry. The evaluator should remain responsible for walking AST nodes and dispatching calls, but individual function implementations could live behind a cleaner function table. That would make it easier to add tests per built-in group and reduce the evaluator's surface area.

The second weakness is that home-directory config and history paths are simple but not polished. They are acceptable for an academic CLI, but a distributable command-line tool should eventually use platform-specific config directories.

---

## Scaling Considerations

**If the grammar grows:**
- Add a formal grammar document.
- Add parser tests for every new precedence level.
- Consider a Pratt parser if expression precedence becomes more complex.
- Keep AST nodes small and explicit.

**If built-ins grow:**
- Move built-in functions out of `Evaluator` into a registry module.
- Group domain validation helpers with the functions that use them.
- Add per-function tests for arity, valid domains, and invalid domains.

**If users need persistence:**
- Add a versioned session file format.
- Persist variables and user-defined functions only after deciding how ASTs or source definitions should be serialized.
- Avoid silently loading unsafe or incompatible function definitions.

**If the tool becomes installable:**
- Add packaging metadata.
- Add console script entry point.
- Define supported Python versions.
- Add CI for pytest across versions.
- Add documentation for shell completion and platform-specific config paths.

**If numeric accuracy requirements increase:**
- Expand tests around Decimal precision, logarithms, trig convergence, and extreme values.
- Consider documenting expected tolerance for transcendental functions.
- Consider using specialized numeric libraries only if the project moves beyond stdlib constraints.

---

## What the Next Refactor Would Be

1. **Extract built-ins into a registry module** — keep `Evaluator` focused on AST traversal and delegate built-in function implementations to a separate module.

2. **Add a formal grammar reference** — document the grammar in one place and keep parser tests aligned with it.

3. **Add test coverage for config, history, formatter, and REPL commands** — current tests cover major behavior, but these support modules deserve their own direct tests.

4. **Add packaging metadata** — make the tool installable with a console command such as `calc`.

5. **Improve platform paths** — move from `~/.calcrc` and `~/.calc_history` to platform-aware config/history locations if the project becomes a real distributed CLI.

---

## What This Project Taught

- **Parsing is architecture.** The calculator only works because each phase has a clear boundary. Lexer bugs, parser bugs, and evaluator bugs become easier to isolate when each phase has its own representation.

- **ASTs make behavior easier to reason about.** Once expressions are represented as nodes, the evaluator does not have to guess from strings. It can visit structured objects.

- **Error messages are part of the interface.** A calculator that says only "invalid input" is hard to use. Position-aware custom errors with caret rendering make failures explainable.

- **State must have an owner.** Variables, functions, constants, precision, angle mode, output format, and history could easily become scattered. `CalculatorSession` and `Environment` keep that state understandable.

- **Decimal improves common arithmetic but creates new responsibilities.** Avoiding float surprises is valuable, but functions like trig, logs, powers, and formatting require more careful implementation.

- **Tests define the language.** The tests for `-2^2`, `0.1 + 0.2`, base literals, functions, errors, and CLI modes are not just correctness checks. They are executable documentation of what this calculator language means.

- **A CLI can still have real architecture.** Even without a GUI, database, or web server, this project demonstrates parsing, modularity, state management, persistence, error handling, and multiple interfaces.

---

*Constitution v2.0 checklist: This document satisfies Article 5 (trade-off documentation), Article 6 (verification), and Article 7 (progressive complexity) for Calculator.*
