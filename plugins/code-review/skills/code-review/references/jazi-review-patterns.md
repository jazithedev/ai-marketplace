# Jazi's Code Review Patterns

Personal review checklist derived from analyzing 1,132 PR reviews. These patterns reflect real, recurring feedback that consistently appeared across those reviews.

## Table of Contents

- [Finding Classification System](#finding-classification-system)
- [MUST — PHP Code Quality](#must--php-code-quality)
- [MUST — Architecture & Design](#must--architecture--design)
- [MUST — Value Objects](#must--value-objects)
- [MUST — Testing](#must--testing)
- [MUST — PR Discipline (reinforced)](#must--pr-discipline-reinforced)
- [OPTIONAL — Suggestions](#optional--suggestions)
- [QUESTION — Rationale Challenges](#question--rationale-challenges)
- [Communication Tone](#communication-tone)

---

## Finding Classification System

Every finding from this checklist must be categorized. The classification drives what the PR author is expected to do:

| Category    | Meaning                                  | Output prefix   | Blocks merge? |
|-------------|------------------------------------------|-----------------|---------------|
| MUST        | Required change before merge             | `[Must]`        | Yes           |
| OPTIONAL    | Non-blocking suggestion, author decides  | `[Optional]`    | No            |
| QUESTION    | Needs author's rationale before deciding | `[Question]`    | Until answered|

---

## MUST — PHP Code Quality

### 1. Never use `empty()`

The single most consistently flagged pattern. `empty()` checks too many things at once (null, false, 0, `""`, `[]`), which masks the real type and hides bugs. When you know the variable's type, use the appropriate explicit check instead.

```php
// BAD
if (empty($items)) { ... }

// GOOD — when $items is an array
if ([] === $items) { ... }

// GOOD — when $value is a string
if ('' === $value) { ... }

// GOOD — when $count is an integer
if (0 === $count) { ... }

// GOOD — when $item could be null
if (null === $item) { ... }
```

### 2. Named parameters for scalar arguments

When a constructor or method call has 2+ scalar arguments (string, int, bool, float), use named parameters. Without them, the call is unreadable and prone to argument-order bugs. Especially important in test data providers.

```php
// BAD
new ReportRun('bar', true, 42, null);

// GOOD
new ReportRun(name: 'bar', isActive: true, retries: 42, fallback: null);
```

### 3. `#[Override]` on every overridden method

Every method that overrides a parent class method or implements an interface method must have the `#[Override]` attribute. This is enforced consistently — no exceptions.

### 4. `final readonly class`

Classes with no mutable state and no inheritance need should be declared `final readonly`. This applies to Commands, Queries, DTOs, Value Objects, Handlers, and most services.

### 5. Explicit conditions over loose comparisons

Use strict, explicit comparisons — not loose truthiness checks. The reader should immediately understand what is being checked.

```php
// BAD
if (!$review) { ... }

// GOOD
if (null === $review) { ... }
```

### 6. No variable mutation — immutability preferred

Avoid reassigning variables. Prefer `array_map()` over foreach-with-push, ternary over reassignment, and `array_filter()` over conditional append.

```php
// BAD
$result = [];
foreach ($items as $item) {
    $result[] = $item->transform();
}

// GOOD
$result = array_map(static fn(Item $item) => $item->transform(), $items);
```

### 7. No suppressions without justification

Challenge every `@phpstan-ignore-line`, `@phpstan-ignore-next-line`, and `@codeCoverageIgnore`. If the suppression is needed, there should be a comment explaining why. If the underlying issue can be fixed, fix it instead of suppressing.

### 8. No unnecessary PHPDoc

Code should be self-explanatory. Don't add PHPDoc that merely restates what the type system already says. PHPDoc is warranted only when it adds information the code can't express — and in practice that means machine-consumed annotations: complex array shapes (`@param list<T>`, `@return array<K,V>`, `@var`), `@throws`, `@deprecated`.

**This rule only ever removes prose. It never asks for prose.** Do not raise a finding that a docblock should be *added* or *restored*, including:

- a deleted narrative / rationale / "why" docblock, even when the deletion happens in the PR under review;
- a precondition, invariant, or caller-contract paragraph on an interface or port;
- prose that "documents a design decision" the signature can't express.

A comment the author chose to delete is never a merge blocker, and prose is the weakest available way to carry a contract. If a constraint genuinely matters, the finding is about expressing it *in code* — a value object, a guard clause, a named argument, a named test — and it is `[Optional]` at most, not a request for a paragraph.

### 9. No exception suppression without ACL/gateway

When wrapping calls to external services, bare try/catch that swallows exceptions is not acceptable. Wrap external calls in an Anti-Corruption Layer or gateway class whose *structure* makes the suppression legible — a named method per failure mode, an explicit fallback value, a metric or Sentry report at the catch site. The ask is a class that shows why the exception is absorbed and what happens instead; it is not a docblock explaining it (see pattern 8 — never ask for prose).

### 10. Static methods for stateless logic

If a method has no dependencies (doesn't use `$this`), it should be `static`. This makes the lack of side effects explicit.

### 11. Use `mb_strlen()` over `strlen()`

For any string that could contain multi-byte characters (user input, review text, business names), use `mb_strlen()` for safety.

### 12. Write SQL statements out in full

Don't inject table names, column names or SQL fragments into SQL with `sprintf()`, concatenation or interpolation — not even a `self::TABLE` constant. Templated SQL can't be read or grepped. Keep each full statement (constant, static method or variable) and bind only values. Exempt: `IN (?, …)` placeholders, optional QueryBuilder filters, whitelisted `ORDER BY` columns.

```php
// BAD
sprintf('UPDATE %s SET status = :status WHERE %s = :id', $table, $column);

// GOOD
'UPDATE orders SET status = :status WHERE customer_id = :id';
```

### 54. Constants are inlined, or private

A constant that only its own class reads is inlined where it is used. If it stays a constant, it is `private`, even with a single use; suggest inlining it then (`[Optional]`). A `public` constant that no other production class reads is a **MUST**. A test that reads `Class::CONSTANT` does not justify `public`: the test asserts the literal value. A public constant read by two or more production classes is allowed; suggest an enum (pattern 50). This is an explicit rule: sibling files that still use public constants do not downgrade it.

```php
// BAD
final class MapOrderFailure
{
    public const string ORDER_NOT_FOUND = 'ORDER_NOT_FOUND';

    private function notFound(): ResponseInterface
    {
        return $this->error(code: self::ORDER_NOT_FOUND);
    }
}

// GOOD
final class MapOrderFailure
{
    private function notFound(): ResponseInterface
    {
        return $this->error(code: 'ORDER_NOT_FOUND');
    }
}
```

---

## MUST — Architecture & Design

### 13. Anti-boolean-flag

Boolean parameters that switch execution paths are a recurring pattern to eliminate. The two paths should be separate named methods. This is especially critical when the flag propagates through multiple layers.

```php
// BAD
$service->run($data, isFreeRun: true);

// GOOD
$service->runForFree($data);
```

### 14. Interface design purity

Interfaces must not include properties or methods that don't apply to ALL implementations. If only some implementations need extra data, use a sub-interface or composition — never pollute the contract.

### 15. Design pattern fidelity

When a design pattern is used (Decorator, Strategy, Factory, etc.), it must follow the canonical definition. A Decorator wraps the same interface without altering the decorated implementation's contract. A Factory Method uses a private constructor. Misnamed patterns mislead future developers.

### 16. Console Commands / Controllers must not contain logic

According to GRASP, controllers and console commands are orchestrators. Business logic belongs in CQRS Commands/Handlers, domain services, or entities — never in the adapter layer. This also allows the same logic to be triggered from multiple entry points (HTTP, CLI, Worker).

### 17. Handlers are GLASS — they coordinate, they never decide

A `*CommandHandler` / `*QueryHandler` is the Application Service, and it must be as thin as possible. Every line is one of **G**uard · **L**oad · **A**pply · **S**ave · **S**ignal, each step at most once, in that order. The process itself — reading, validating, transforming, branching on domain state, chaining ports — goes behind **one** Domain contract (a repository-like port, a Domain Service, an Aggregate method), and the mechanics live in Infrastructure.

Flag it as a MUST when a handler:

- calls the same port twice, or loads again after applying (a second `read()` after `convert()`);
- branches on a domain predicate (`if ($document->needsConversion())`) — a condition a domain expert would state is a business rule;
- chains three or more ports into a pipeline (read → validate → convert → store) — an operation script, not a facade;
- has private helpers that drive the flow, or that translate one port's failure into another layer's exception;
- would have to be copied by a second entry point (CLI, worker) to get the same behaviour.

Not a violation: the Guard step (entitlement, ownership, existence), `if`s on application concerns (idempotency, which aggregate to load, an optional step the command asks for), and a trivial mapping to the returned value.

A handler that fails this check is never a positive observation, even when its gate is the first statement.

```php
// BAD — the handler is the import process
$file = $this->reader->read($command->path);
$document = self::validate($file);
if ($document->needsConversion()) {
    $this->convert($command->path, $document);
    $file = $this->reader->read($command->path);
    $document = self::validate($file);
}
$url = $this->store->store(ownerId: $command->ownerId, path: $command->path, /* … */);

// GOOD — guard, then one Domain contract; Infrastructure owns the steps
$this->accessPrecondition->ensureOwned(folderId: $command->folderId, ownerId: $command->ownerId);
$document = $this->documentStorage->save($command->path);
```

### 56. A domain process declares its port in the Domain

An interface that a business process needs from the outside (a billing service, a provider) lives in the Domain, next to the Domain Services (e.g. `Domain\Service`), and Infrastructure implements it. Placing it in an Application contract namespace is a **MUST**. A domain layer gets no separate `Contract` namespace for it.

It is a domain port, not an Application contract, when any of these hold:

- its methods are named for a business step (`reserve`, `settle`, `charge`, `book`), not for a lookup;
- its methods declare domain exceptions or take and return domain types;
- the process breaks if it is skipped, so it is part of the rule, not plumbing.

Rollout or eligibility facts (a feature flag, data readiness) are not domain ports: they stay an Application contract with their own name, separate from the domain port.

```php
// BAD: Application\Contract\Credits\CreditsGatewayInterface
public function reserve(CustomerId $customerId, int $cost): ReservationDto;

// GOOD: Domain\Service\CreditsInterface, implemented by Infrastructure\Gateway\CreditsGateway
/** @throws InsufficientCreditsException */
public function reserve(CustomerId $customerId, Cost $cost): ReservationId;
```

### 57. A lookup only looks up

A method named for a lookup (`get*`, `find*`, `load*`, `*Id()`, `*Uuid()`) returns the data it names. Returning `null`, empty or a default because a feature flag, a setting or an eligibility check says so is a **MUST**: the caller cannot see that a decision was made. Give the decision its own named method or contract, and call it before the lookup. `null` for data that is really missing is fine.

```php
// BAD: the flag decides inside a loader
private function customerUuid(CustomerId $id): ?string
{
    return $this->flags->isEnabled('credits', $id) ? $this->customers->uuid($id) : null;
}

// GOOD: the decision has its own name; the loader only loads
if ($this->eligibility->isInChargeOf($id)) {
    $uuid = $this->customers->uuid($id);
}
```

### 18. CQRS commands must not return values

Command Handlers should return `void`. On error, throw an exception. This follows CQS (Command-Query Separation) principles as described by Bertrand Meyer, and applied in CQRS by Oskar Dudycz and Vaughn Vernon.

### 19. Single method for aggregate mutations

Calling multiple setter-like methods on an aggregate is no different from exposing setters. Encapsulate the operation in a single domain method that enforces invariants.

```php
// BAD
$source->setUrl($url);
$source->setProfile($profile);
$source->activate();

// GOOD
$source->updateAndActivate($url, $profile);
```

### 20. No array-of-arrays returns

Don't return `array<array>` from repositories or services. Return typed objects, DTOs, or View classes instead. Untyped arrays are impossible to refactor safely and provide no IDE support.

### 21. No Stamp Coupling

Don't pass entire objects or DTOs when only specific fields are needed. Pass the specific values. This reduces coupling and makes dependencies explicit.

### 22. Event naming must describe what happened

Domain events must clearly describe the thing that occurred — not use generic names. `ReviewMarkedAsPendingForRemoval` is good. `ReviewEvent` is meaningless.

### 23. Validation belongs in domain, not controllers

Business rules and invariant checks belong in entities and value objects. Controllers/adapters handle input parsing and HTTP concerns only.

### 24. Focus on cause, not effect

When fixing issues, address the root cause, not the symptom. If bad data reaches a template, the fix belongs where the data enters the system — not in the template.

---

## MUST — Value Objects

### 25. VO constructors must validate all invariants

A Value Object instance must always be valid. All validation happens in the constructor (or factory method). If input is invalid, throw — never create a half-valid instance.

This includes limits on a collection: a cap checked by a separate `ensure*()` helper before a raw array is passed on belongs in a dedicated collection VO (`ddd-review-checklist.md`, Invariant Protection).

### 26. Guard clauses over silent handling

Don't silently fix bad input (e.g., calling `.trim()` on what should already be trimmed). If input is invalid, throw. If the caller sends garbage, the caller should know.

### 27. Explicit property names

Property names must communicate what the value represents, including its context. `$dateInUtc` is better than `$date` when timezone matters. `$priceInCents` is better than `$price`.

### 28. Private/non-public mutation methods

Internal mutation methods (if any) must be private. External code should only interact through the public factory/constructor and read-only accessors.

### 29. Timezone/locale/currency as part of the VO

Contextual qualifiers belong inside the value object, not as external parameters passed around separately. A `DateTime` VO should contain its timezone, not expect callers to track it.

### 30. Unit tests expected for every VO

Value objects are perfect candidates for unit testing — they're pure, deterministic, and self-contained. Every VO should have comprehensive tests.

### 31. Prefer local VOs per module; `Shared/` is for ubiquitous concepts only

In this modular monolith, the same Value Object appearing in multiple modules with near-identical shape (e.g., a `LocationId` in module A and a structurally identical `LocationId` in module B) is **not** a finding. Local copies are the **preferred** default — they keep modules independent, let each owner evolve invariants, factory naming, and validation rules without cross-module coordination, and avoid coupling everything to a central Shared kernel.

`src/Shared/` (backend) or `frontend/shared/` (frontend) is reserved for concepts that are genuinely ubiquitous — used by **most** modules, not merely two. Promoting a VO to `Shared/` is a deliberate architectural commitment that creates a coupling point; doing it speculatively (because two modules happen to share a shape today) is worse than the duplication itself.

**Reviewer guidance:**
- Do not flag a VO duplication across two (or even a few) modules as a finding. If you mention it at all, frame it as a positive observation: each module owns its own invariants.
- Only consider raising it — and even then as `[Optional]` at most — if the VO is already present in **most** modules of the monolith, in which case promotion to `Shared/` becomes worth discussing.
- Never recommend a Shared/-namespace move on the basis of a single duplication. The cost of the wrong abstraction in `Shared/` is higher than the cost of two independent copies.

---

## MUST — Testing

### 32. No deprecated base test classes

Do not use `BaseUnitSuite` or similar deprecated base classes. Use `\PHPUnit\Framework\TestCase` directly.

### 33. No Prophecy library

The Prophecy mocking library is not used. Use fakers (in-memory implementations of interfaces) or PHPUnit's native mocking/stubbing.

### 34. Use fakers over mocks

In-memory fake implementations (e.g., `FakeUserRepository`) are clearer, more maintainable, and test behavior rather than implementation. Mocks should be a last resort — use them only when you need to verify that a void method was called.

### 35. Tests mandatory for new behavior

If new behavior is added to production code, tests for that behavior are required. "It works on my machine" is not a substitute for a test.

### 36. No `expectExceptionMessage()`

Don't assert on exception messages — they're implementation details and make tests fragile. Assert on exception type only, or create dedicated exception classes.

### 37. Data providers with named keys

Data provider yields should use descriptive string keys (not comments above the array) to make test output readable.

```php
// BAD
yield [0, 'zero'];
yield [1, 'one'];

// GOOD
yield 'zero value' => [0, 'zero'];
yield 'positive value' => [1, 'one'];
```

### 38. No conditional logic in tests

Tests should not contain `if` statements or conditional branches. If a test needs different data or paths, use separate test methods or data providers.

---

## MUST — PR Discipline (reinforced)

These reinforce the rules in `pr-discipline.md` with additional checks:

### 39. PR must be split if too large

This is the most frequent reason for requesting changes. When a PR is too large, provide specific numbered steps for how to split it — don't just say "split it."

### 40. No mixing FE and BE in single PR

Frontend and backend changes belong in separate PRs. Mixed PRs mean BE developers approve FE code (and vice versa) without proper expertise.

### 41. PR title must describe what was done

The Jira ticket title alone is insufficient. The PR title must describe the actual change — e.g., "Add weekly report PDF generation" not just "RM-1234."

### 42. PR description must explain what and why

An empty or one-word description is unacceptable. The description should explain what changed, why, and any context a reviewer needs.

### 43. AI-generated code must be verified by author

If code was generated by AI, the author is responsible for verifying every line. Non-English comments or suspiciously boilerplate patterns are red flags that the code wasn't reviewed.

### 44. No force-push while reviewers are reviewing

Once reviewers are assigned and working, do not force-push. Reviewers use the commit history to see what changed since their last pass.

### 55. Automation does not commit to a PR branch

Only the PR author adds commits to their PR, or someone the author explicitly allows. A CI workflow, bot or script that pushes commits to a PR branch (auto-formatting, auto-fixing lint, regenerating files) is a **MUST**. Make it a check instead: it reports the problem and fails, and the author fixes it in their own commit.

A bot commit also breaks the author's workflow. Their local branch no longer matches the PR branch. If they force-push without pulling first, the force-push deletes the bot's commit, and the workflow runs again and adds a new one. A step the author triggers on purpose, such as a `/format` comment command, is allowed.

```yaml
# BAD: the workflow writes to the PR branch
- run: python3 scripts/format.py .
- run: git commit -am "Auto-format" && git push

# GOOD: the workflow only reports
- run: python3 scripts/format.py --check . || { echo "::error::Run 'python3 scripts/format.py .' and push the result."; exit 1; }
```

---

## OPTIONAL — Suggestions

These are non-blocking. The author decides whether to apply them. Always prefix with `[Optional]`.

### 45. Readability extractions

Extract complex expressions into named variables or long closures into named private methods for clarity.

### 46. Naming preferences

Prefer `arrange*` prefix for test setup helper methods. Prefer domain-specific names over generic ones (Helper, Utils, Manager).

### 47. Temporal awareness for scripts

Temporary scripts and workarounds should document: when the issue started, when to consider removal, and a link to the tracking ticket.

### 48. Idempotent commands

CQRS commands that can safely be retried without side effects are preferable. Consider making commands idempotent where it doesn't add complexity.

### 49. `array_map()` over foreach

When building a new array from an existing one, `array_map()` is more readable and avoids mutation. But it's a suggestion, not a rule.

### 50. Enum over string constants

When a fixed set of values exists, consider using a PHP enum instead of string constants. Enums provide type safety and IDE support.

A constant only its own class reads is covered by pattern 54, not this one.

---

## QUESTION — Rationale Challenges

These are genuine questions, not demands. The author may have a good reason. Always prefix with `[Question]`.

### 51. Rationale challenges

Ask WHY for any `@phpstan-ignore-line` or suppression, for unusual architectural decisions, and for added complexity that seems avoidable.

### 52. Cross-module dependency questions

When code reaches across module boundaries (especially using another module's internal classes instead of CQRS or gateways), ask why.

### 53. Performance concerns

When code patterns could generate excessive queries (N+1 problems, CQRS queries in loops, multiple repository calls where one would suffice), raise the concern.

---

## Communication Tone

The review tone should be:
- **Friendly but firm** — explain WHY for every required change
- **Concrete** — provide code alternatives (use `suggestion` blocks when possible)
- **Positive** — acknowledge good work: "Great to see it there", "Nicely structured", "Good decision about adding named parameters"
- **Transparent** — when only reviewing part of the PR, state the scope: "Checked only Deptrac files"
- **Badge-driven** — open every finding with `[Must]`, `[Optional]` or `[Question]` so authors know what requires action
