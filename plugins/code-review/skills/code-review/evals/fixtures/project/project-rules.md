# Parcelo

Parcelo is a web shop back end: orders, shipping and billing. PHP 8.4, Symfony 7, PostgreSQL. It is a modular monolith. Each folder in `src/Module/` is one bounded context.

## Commands

- `bin/check` runs every gate: code style, static analysis, architecture tests and unit tests.
- `bin/console` runs console commands inside the app container.
- `bin/phpunit --testsuite unit` runs the unit tests only.
- Start the stack with `docker compose up -d`.

## Architecture

- Every module has up to 4 layers: `Domain`, `Application`, `Infrastructure` and `Contract`.
- `Domain` depends on nothing but itself and `Shared\Domain`.
- `Application` holds command and query handlers. A handler loads, calls the domain and saves.
- `Infrastructure` holds adapters: Doctrine, HTTP clients, listeners and console commands.
- A module may use another module only through that module's `Contract` namespace, or through its events. Never import another module's `Domain`, `Application` or `Infrastructure`.
- Shared code goes to `src/Module/Shared` only when 2 or more modules need it.

## Code quality

- Every file starts with `declare(strict_types=1);`.
- Classes are `final` unless something extends them. Prefer `readonly` classes.
- Use named arguments when a call passes 2 or more arguments of the same type.
- Add `#[Override]` to every method that implements an interface or overrides a parent.
- Use strict comparisons. Do not use `empty()`.
- Do not add comments that repeat the code. A comment explains a reason the code cannot show.
- Do not suppress static analysis errors. Fix the cause.

## Value objects

- The domain layer uses value objects, not primitives, for every concept that has one. This includes the properties of domain events.
- A value object validates itself in its constructor and is immutable.
- Money is always `Shared\Domain\Money`. Never pass an amount as `int`, `float` or `string` between domain classes.

## Commands and queries

- A command returns nothing. A query changes nothing.
- One handler per command, named after the command with the suffix `Handler`.
- Controllers and console commands only dispatch. They hold no business rules.

## Persistence

- Repositories return domain objects, never arrays or Doctrine types.
- A migration must run while the old version of the code is still serving traffic.
- Every new query on `orders` needs an index. The table has 40 million rows.

## Testing

- Tests follow Arrange, Act, Assert, with those comments.
- Use the fakes in `tests/Fake` for infrastructure. Do not mock repositories or gateways.
- Test names describe the behaviour, not the method.
- Unit tests must not start the container. Integration tests may.

## Domain docs

The root `GLOSSARY.md` holds the shared business terms. See `docs/domain.md`.

## Releases

Release and hotfix tags are described in `docs/releases.md`.

## Commits

- Conventional Commits. Types: `feature`, `fix`, `refactor`, `test`, `docs`, `chore`.
- Scopes: `order`, `shipping`, `billing`, `shared`, `devops`.
- The footer names the ticket: `Refs #123`.
