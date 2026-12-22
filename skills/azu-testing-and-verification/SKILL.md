---
name: azu-testing-and-verification
description: Write fast socket-free Azu HTTP and WebSocket specs, golden OpenAPI contract snapshot tests, property cases from request contracts (Contract.check), finite-model checks (azu/verify), deterministic simulations (azu/sim) and Flight Recorder replays, CQL database and Redis JoobQ integration specs, and zero-allocation memory benchmarks. Use when testing Azu endpoints, hunting race conditions, mocking time with Azu::Clock::Fake, testing CSRF flows, verifying JoobQ workflows, or running pre-commit verification.
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.1.0"
---

# Azu Testing, Golden Contracts & Verification (`azu-testing-and-verification`)

## Overview

Use this skill to write deterministic, high-speed specs and run automated verification suites across **Azu**, **CQL**, **Session**, **JoobQ**, and **Authly** applications.

---

## 1. Socket-Free HTTP & CSRF Testing (`Azu::Testing::Client`)

Never bind real TCP ports for unit or endpoint contract specs. Use `Azu::Testing::Client` to dispatch `HTTP::Request` directly through your middleware pipeline and router in memory:

```crystal
require "../spec_helper"

describe Api::V1::CreateProjectEndpoint do
  it "creates a project with valid CSRF and bearer/session auth" do
    client = Azu::Testing::Client.new
    client.with_csrf # Automatically primes CSRF cookie + X-CSRF-Token / X-Requested-With headers

    response = client.post(
      "/api/v1/projects",
      headers: {"Authorization" => "Bearer #{test_jwt(scopes: ["projects:write"])}"},
      json: {"name" => "Payments Core", "environment" => "production"}
    )

    response.status_code.should eq(201)
    body = JSON.parse(response.body)
    body["name"].as_s.should eq("Payments Core")
  end
end
```

---

## 2. Deterministic Time Travel (`Azu::Clock::Fake`)

Never use `sleep` in specs to test token expiry, rate limit windows, or session TTLs. Inject `Azu::Clock::Fake`:

```crystal
it "expires short-lived challenge tokens after 120 seconds" do
  clock = Azu::Clock::Fake.new(Time.utc(2026, 11, 3, 12, 0, 0))
  Azu.config.clock = clock

  challenge = Authly.issue_challenge(client_id: "cli", user_id: "42", ttl: 120.seconds)

  clock.advance(121.seconds)

  expect_raises(Authly::Error, /expired/i) do
    Authly.verify_challenge(challenge.id, signature)
  end
end
```

---

## 3. Golden OpenAPI & Route Table Snapshot Specs

Prevent accidental breaking changes to your API or route table by asserting against a version-controlled golden snapshot (`spec/fixtures/openapi.v1.golden.json`):

- When `UPDATE_GOLDEN=1` is set in the environment, regenerate the golden file.
- In normal CI runs (`crystal spec`), fail with a clear diff if any endpoint path, method, request schema, or response schema drifted without updating the golden contract.

---

## 4. Isolated CQL & Redis (`JOOBQ_ENV=test`) Spec Harnesses

1. **CQL Database Isolation**:
   - Set `auto_sync: false` in test and run explicit `migrator.up` before the spec suite starts.
   - Wrap each spec in a rollback transaction or truncate mutable tables in `Spec.before_each`.
2. **Redis & JoobQ Isolation**:
   - Point `REDIS_URL` to a dedicated test database index (e.g., `redis://localhost:6379/15`) and set `JOOBQ_ENV=test`.
   - Flush only the test Redis DB (`redis.flushdb`) in `Spec.before_each` and stop worker fibers cleanly in `Spec.after_each`.

---

## 5. Automated Pre-Commit & CI Verification Script

In an Azu project, `azu verify --json` is the check an agent finishes with (azu CLI v0.1.81 or later for every step).
It runs these steps in order and stops at the first failure:

- `format`: `crystal tool format --check src spec`;
- `compile`: a type check of the first `shard.yml` target;
- `contracts`: the app's promises compared with `azu.contracts.lock`, when that file exists;
- `models`: `azu/verify` on the durable runs and the route access rules (section 6);
- `verified`: the rules for `@[Azu::Verified]` types;
- `lint`: Ameba, when it is installed;
- `specs`: the specs under `CRYSTAL_ENV=test`.

Its one JSON document has `ok`, `exit_code` and `failed_step`. The failing step carries what to fix: the files to
format, the compiler's diagnostics (`error` is the root cause), the contract `changes`, the model `findings`, the
verified or lint `issues`, or the failing examples. `azu test --json` is the specs alone. A changed promise is pinned
with `azu contracts:accept` only after a person has read the change.

```bash
azu verify --json
azu verify --skip lint --json
```

For a repository with more than the Crystal app (migrations against a database, a Nuxt/SPA), run the bundled `scripts/verify_azu_project.sh` script to verify formatting, Ameba static analysis, database migrations, Crystal specs, and UI tests in one command:

```bash
bash skills/azu-testing-and-verification/scripts/verify_azu_project.sh
```

---

## 6. Property Cases, Model Checks, Simulation & Replay (azu 1.15.0)

Read the installed pages in `lib/azu/docs/reference/api/`: `contracts.md`, `verify.md`, `sim.md` and
`flight-recorder.md`, plus the how-to guides `lib/azu/docs/how-to/testing/guard-behavior-with-contracts.md` and
`simulate-your-app.md`. Portal: [Contracts](https://azutoolkit.org/docs/azu/reference/api/contracts),
[Verify](https://azutoolkit.org/docs/azu/reference/api/verify), [Simulation](https://azutoolkit.org/docs/azu/reference/api/sim),
[Flight Recorder](https://azutoolkit.org/docs/azu/reference/api/flight-recorder).

1. **Property cases from a request contract.** `require "azu/contract/check"`, then:

   ```crystal
   report = Azu::Contract.check(Azu::Testing::Client.new(app), SignUpRequest, "POST", "/sign_up", seed: 42)
   report.ok?.should be_true, failure_message: report.to_s
   ```

   It builds cases at the edges of the `validate` rules (size bounds and one past, number bounds, every `in:` member
   and a stranger, each field left out) and labels each case with `Structured.parse`. An accepted case must not answer
   5xx, and a refused one must answer 400 or 422. A failure prints the seed and the shrunk case.
   `Azu::Contract.properties(T, seed:, count:)` gives the cases without sending them.
2. **Runtime contracts.** `expects`/`ensures`/`invariant` (`require "azu/contract"`) are checked on every call in
   development and test. A broken one raises `Azu::Contract::Violation` with a counterexample.
3. **Finite-model checks.** `Azu::Verify.findings` (`require "azu/verify"`) reads the runs and routes without running
   them. Pin it in a spec so a removed timeout or `require_delegation` fails the suite:
   `Azu::Verify.findings.reject(&.exempt).map(&.line).should be_empty`.
   `Verify::Workflows.findings(definitions)` checks a list of definitions.
4. **Deterministic simulation** (`require "azu/sim"`, a separate binary built with `-Dazu_sim`). One seed decides the
   virtual clock, randomness and which fiber runs next, so a race replays exactly.
   - Define it with `Azu::Sim.setup`, `Azu::Sim.scenario(name) { |sim| sim.concurrently(...) }`,
     `Azu::Sim.invariant(name) { ... }` and `Azu::Sim.eventually(name, within:)`. Mark an interleaving spot in your
     code with `Azu::Sim.point(name)`.
   - Run `bin/my_sim --seeds 200 --chaos` (faults: `network`, `duplicate`, `db-deadlock`, `db-disconnect`, ...) and
     `--replay SEED` for one failing seed.
   - `azu/sim/sqlite`, `azu/sim/postgres` and `azu/sim/joobq` bring the database and the job worker into the universe.
     Durable runs are not simulated.
   - Plant the bug once to see the simulation find it, then keep the fixed code green in CI.
5. **Flight Recorder** (`require "azu/flight_recorder"`). `Azu::FlightRecorder::Handler`, between
   `Handler::RequestId` and `Handler::Rescuer`, keeps the last scrubbed requests in a ring. When a request raises, it
   writes a Replay Bundle. Credentials are `[FILTERED]` and the `Cookie` header is replaced whole. The simulator
   replays the bundle with `--replay-bundle FILE`.

---

## References

- **[references/testing-harness-recipes.md](references/testing-harness-recipes.md)** — Complete code recipes for `spec/spec_helper.cr`, `Azu::Testing::Client`, WebSocket & Spark component specs, Golden OpenAPI contract tests, and `Benchmark.memory` zero-allocation assertions.
- **[scripts/verify_azu_project.sh](scripts/verify_azu_project.sh)** — All-in-one verification script for Crystal + Azu + Nuxt/SPA repositories.
