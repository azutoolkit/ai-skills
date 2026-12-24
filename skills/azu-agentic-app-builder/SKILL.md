---
name: azu-agentic-app-builder
description: Build Azu applications that AI agents use safely - endpoints offered as MCP tools behind Handler::AgentGate, delegated agents (require_delegation, humans_only!), durable runs with a person's approval, compensations and a model step through Azu::LLM.call, then property checks, finite-model checks (azu/verify) and a simulation of the races. Use when an app's callers include AI agents, when a model call sits inside a multi-step process, or when work an agent starts needs a person's decision.
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.0.0"
---

# Azu Agentic App Builder (`azu-agentic-app-builder`)

## Overview

An agentic app is one whose callers include AI agents. Azu (1.15.0 or later; the generators need 1.25) treats an agent as a principal of its
own kind and keeps a person's decisions for people. This skill is the order to build one in. It follows the tutorial
**Build an agentic app** and its reference app, expense approvals (`playground/agentic_app/` in the azu repository).

Read the installed docs, not this summary, for every signature: in a project they are in `lib/azu/docs/` at the
version the project uses.

| Piece | Installed page | Portal |
| --- | --- | --- |
| The whole walk-through | `lib/azu/docs/tutorials/build-an-agentic-app.md` | [Build an agentic app](https://azutoolkit.org/docs/azu/tutorials/build-an-agentic-app) |
| Agents, the gate, delegation | `lib/azu/docs/reference/api/agents.md` | [Agents](https://azutoolkit.org/docs/azu/reference/api/agents) |
| MCP tools and tasks | `lib/azu/docs/reference/api/mcp.md` | [MCP tools](https://azutoolkit.org/docs/azu/reference/api/mcp) |
| Durable runs, approval, memo | `lib/azu/docs/reference/api/runs.md` | [Runs](https://azutoolkit.org/docs/azu/reference/api/runs) |
| Model calls | `lib/azu/docs/reference/api/llm.md` | [LLM calls](https://azutoolkit.org/docs/azu/reference/api/llm) |
| Contracts and property cases | `lib/azu/docs/reference/api/contracts.md` | [Contracts](https://azutoolkit.org/docs/azu/reference/api/contracts) |
| Finite-model checks | `lib/azu/docs/reference/api/verify.md` | [Verify](https://azutoolkit.org/docs/azu/reference/api/verify) |
| Simulation | `lib/azu/docs/reference/api/sim.md` | [Simulation](https://azutoolkit.org/docs/azu/reference/api/sim) |

---

## 1. Start From What the CLI Generates

With azu CLI 0.4.0 or later (azu 1.25), generate the pieces and write by hand only what they leave open.

- **A new app:** `azu new support --type agentic --yes`. It has sign-in, a page where people add and revoke their agents, the
  MCP server behind the gate, durable runs with their worker, and one working example (a refund an agent asks for and a
  person approves). `--no-example` leaves the example out. It needs Redis.
- **An app that exists,** in this order; each command says what is missing and writes nothing until it is there:

  | Command | Gives you | You write |
  | --- | --- | --- |
  | `azu g auth`, then `azu g agents` | Sign-in; each person's agents, with a token of their own | nothing |
  | `azu g mcp_tool RequestRefund order:string` | The endpoint, its contract and spec, `/mcp` and the gate | the body, the `description`, `require_delegation` |
  | `azu g policy Refund approve --owner user_id` | Who may do what with a record, no by default | the rules |
  | `azu g run Refund prepare confirm:approval issue` | The run, its worker and a spec | the steps, their compensations |
  | `azu g ai RefundAssessment concern:string` | A model question with a checked answer, a spec without a key | the prompt, the rules |

Use `--check --yes --json`, then `azu verify --json`. Never print or commit an agent's token.

---

## 2. The Order to Build In

1. **The domain, behind one lock.** Every change goes through one method that runs under a `Mutex` (`transition`).
   State the promises with `Azu::Contract` (`require "azu/contract"`): `invariant(:pay, :refund, :withdraw) { ... }`.
2. **Tools.** An endpoint becomes an MCP tool with `mcp_tool "name", title: ..., idempotent: ...` (`require "azu/mcp"`).
   Its request contract is the tool's input schema: `validate` rules become `minimum`/`maxLength`, and each
   `@[Azu::Doc("...")]` on a getter is a field's description. Write the `description` for the agent that reads it.
3. **Who may call.** On every write tool, `require_delegation "scope"`: the agent gets in only when it acts for a
   person who gave it that scope. A decision that belongs to a person is not a tool: `humans_only!` plus a role.
   With `c.auth.agents = :opt_in` a route is closed to agents unless it says `agents_allowed!` or `require_delegation`.
4. **The gate.** `Azu::Handler::AgentGate.new(paths: ["/mcp", "/mcp/", "/api/"], prefix: "app_") { |token, _ctx| ... }` before
   `Handler::Authentication`, then `Azu::MCP::Handler`. Look agents up by `Azu::Auth::AgentToken.digest(token)`: store
   the digest, never the token. Name `/mcp/` too: the MCP server answers there as well, and `"/mcp"` alone leaves its
   tool list open. The gate reads no cookie and rate-limits per agent and per unknown token.
5. **The run.** Work of several steps that must survive a restart, retry, wait for a person or be undone is a durable
   run (`require "azu/runs"`, joobq `~> 0.9`, Redis), never a chain of jobs:

   ```crystal
   Azu::Runs.define "expense-approval", timeout: 7.days do
     step :classify, Classify, retry: retry_policy(attempts: 3), compensate: compensation(Unclassify)
     approval :review, by: Azu::Access.role("approver"), timeout: 2.days
     step :reimburse, Reimburse, input: input, compensate: compensation(Refund)
     step :record, Record, input: input
   end
   ```

   Start it with an id of your own so a repeat does nothing:
   `Azu::Runs.start("expense-approval", {id: expense.id}, principal: agent, id: expense.run_id)`. The decision
   endpoint calls `Azu::Runs.approve(run_id, "review", principal: principal!, approve: ..., note: ...)`, which refuses
   every agent and anyone `by:` does not accept.
6. **The model step.** With azu 1.25 or later, `require "azu/ai"` and `Azu::AI.ask(Assessment, prompt)` answers an
   `Azu::Request`, checked by its `validate` rules. With a client of your own, ask through
   `Azu::LLM.call(model:, prompt:) { |call| ... }` and report `call.tokens(in, out)`. Either way the call is recorded by the
   prompt's SHA-256, never its text, and inside a step its answer is kept by `Runs.memo`: a retried step does not pay for
   it twice.
7. **The live page.** Broadcast each change from the domain's hook (`Azu::PubSub.broadcast`) to a Spark component;
   sign which record it shows into the component's session so a browser cannot subscribe to another.

---

## 3. The Three Checks Every Agentic App Gets

1. **The contract's edges.** `require "azu/contract/check"`, then
   `Azu::Contract.check(agent_client, SubmitRequest, "POST", "/api/expenses", seed: 11, count: 30)`. An accepted
   case must not answer 5xx, and a refused one must answer 400 or 422. Assert `report.ok?` with
   `failure_message: report.to_s`, which prints the seed and the shrunk case.
2. **The model checks.** `require "azu/verify"` and `Azu::Verify.findings`, or `azu verify --json`'s `models` step.
   Without running anything they find a wait with no timeout, a missing compensation, a run that never ends, a write
   tool open to agents without `require_delegation`, and a privileged route without MFA. Exempt a finding only with
   a reason: `@[Azu::Verify::Exempt("access.agent_writes", because: "...")]`.
3. **The race.** A simulation (`require "azu/sim"`, built with `-Dazu_sim`) runs the competing flows, such as paying
   and withdrawing, in many seeded universes, with an invariant after every step. Plant the bug once to see it found,
   then keep the fixed version green with `--seeds 200 --chaos` in CI.

Finish with `azu verify --json` (format, compile, contracts, models, verified, lint, specs).

---

## 4. Guardrails

- **Agents never decide for people.** Approvals go through `Runs.approve` from an endpoint that authenticated the
  person; the endpoint says `humans_only!`.
- **No write tool without delegation.** An agent that acts for nobody must get `403 delegation_required`.
- **No token at rest.** Store `AgentToken.digest`; a run keeps a `Runs::Snapshot` of the caller, never its token.
- **No prompt text in logs.** Report model calls through `Azu::LLM.call`; never log the prompt or the answer.
- **Steps are safe to run twice.** Delivery is at least once: use `Azu::Runs.current.dedupe_key` for an outside
  effect, and `Runs.memo` for an answer that costs money.
- **Every wait has a timeout**, the step's or the run's.
- **Show a run, not its data.** `Runs::Status` carries names, states and errors only; `Runs.status`/`list` answer
  only the actor, its delegator, or whom `config.visible` admits.

## Related Skills

- `azu`: endpoints, contracts, MCP tools and the gate in detail.
- `azu-auth-and-multitenancy`: delegated tokens (RFC 8693 `act`), DPoP and Authly token exchange.
- `azu-workflow-and-jobs-architect`: runs next to plain JoobQ jobs and workflows.
- `azu-testing-and-verification`: property checks, the simulator and the Flight Recorder.
- `azu-cli`: `azu verify`, `azu runs:*` and `azu contracts:accept`.
