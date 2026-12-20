---
name: azu-testing-and-verification
description: Write fast socket-free Azu HTTP and WebSocket specs, golden OpenAPI contract snapshot tests, CQL database and Redis JoobQ integration specs, and zero-allocation memory benchmarks. Use when testing Azu endpoints, mocking time with Azu::Clock::Fake, testing CSRF flows, verifying JoobQ workflows, or running pre-commit verification.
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

In an Azu project, `azu verify --json` is the check an agent finishes with (azu CLI with `azu verify`): it runs
`crystal tool format --check src spec`, a type check of the first `shard.yml` target, Ameba when `lib/ameba` is
installed, and the specs under `CRYSTAL_ENV=test`, and stops at the first failure. Its one JSON document has
`ok`, `exit_code` and `failed_step`; the failing step carries the files to format, the compiler's diagnostics
(`error` is the root cause), the lint issues or the failing examples. `azu test --json` is the specs alone.

```bash
azu verify --json
azu verify --skip lint --json
```

For a repository with more than the Crystal app (migrations against a database, a Nuxt/SPA), run the bundled `scripts/verify_azu_project.sh` script to verify formatting, Ameba static analysis, database migrations, Crystal specs, and UI tests in one command:

```bash
bash skills/azu-testing-and-verification/scripts/verify_azu_project.sh
```

---

## References

- **[references/testing-harness-recipes.md](references/testing-harness-recipes.md)** — Complete code recipes for `spec/spec_helper.cr`, `Azu::Testing::Client`, WebSocket & Spark component specs, Golden OpenAPI contract tests, and `Benchmark.memory` zero-allocation assertions.
- **[scripts/verify_azu_project.sh](scripts/verify_azu_project.sh)** — All-in-one verification script for Crystal + Azu + Nuxt/SPA repositories.
