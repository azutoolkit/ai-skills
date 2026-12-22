---
name: azu-auth-and-multitenancy
description: Implement multi-tenant authentication, hierarchical RBAC, Authly OAuth 2.0 and OIDC, MFA and hardware key step-up verification, session revocation, audit logging, and AI agents as principals (RFC 8693 delegated tokens, humans_only!, require_delegation, AgentGate tokens, DPoP) in Azu applications. Use when designing login flows, API scopes, agent access, tenant isolation, PostgreSQL advisory locks, or security compliance controls.
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.0.0"
---

# Azu Authentication, Authorization & Multi-Tenancy (`azu-auth-and-multitenancy`)

## Overview

Use this skill to architect and implement **defense-in-depth authentication, authorization, session management, and multi-tenant isolation** across the **Azu Toolkit** (`Azu::Auth`, `Authly`, `Session`, and `CQL`).

---

## 1. Three-Layer Authorization Defense (`scope ▷ endpoint ▷ call-site`)

Never rely on a single check. Combine Azu's three declarative and imperative layers:

1. **Layer 1: Router Scope Gate (`scope`)** — Coarse baseline requirement applied to a route prefix (e.g., `/api/v1/admin/*` requires `:viewer` role and authenticated session/token).
2. **Layer 2: Endpoint Macros (`require_role`, `require_scopes`, `require_mfa!`, `require_challenge_response!`, `audit!`)** — Declarative compile-time policy on each `Azu::Endpoint` struct.
3. **Layer 3: Call-Site Tenant & Resource Ownership (`authorize!`, `forbidden!`)** — Runtime verification inside `#call` that the authenticated `principal!` belongs to the target organization/environment and owns the resource.

---

## 2. Hierarchical RBAC & Enrolment Enforcement

Configure your role hierarchy once in `config/initializers/azu.cr`:

```crystal
Azu.configure do |config|
  config.auth.enabled = true

  config.auth.role_hierarchy = {
    :superadmin => [:admin, :operator, :viewer],
    :admin      => [:operator, :viewer],
    :operator   => [:viewer],
    :viewer     => [] of Symbol,
  }

  # Require all human operators to enroll MFA/2FA before accessing protected endpoints
  config.auth.require_enrolment = true
end
```

- Endpoints used to complete MFA setup or initial password change must declare `enrolment_exempt!` so un-enrolled users are not trapped in a redirect loop.
- Health checks and public OAuth discovery endpoints must declare `public!`.

---

## 3. Multi-Tenant Isolation & Concurrency Safety (`CQL` + PostgreSQL)

### 3.1 Scoped Repository Queries

Never call `Model.find(id)` directly on tenant-owned tables. Always scope queries by `(organization_id, environment_id, id)`:

```crystal
module TenantScopedRepo
  def self.find_queue!(org_id : Int64, env_id : Int64, queue_id : Int64) : QueueRecord
    QueueRecord.where(
      organization_id: org_id,
      environment_id: env_id,
      id: queue_id
    ).first? || raise Azu::Response::NotFoundError.new("/queues/#{queue_id}")
  end
end
```

### 3.2 Atomic Per-Tenant Quota & Topology Locks (`pg_advisory_xact_lock`)

When enforcing tenant resource quotas (e.g., max API keys, max queues, or primary failovers), `SELECT COUNT(*)` followed by `INSERT` is vulnerable to TOCTOU race conditions. Serialize concurrent mutations for the same tenant inside a CQL transaction using `pg_advisory_xact_lock`:

```crystal
AppDB.transaction do |tx|
  # Acquire transaction-scoped advisory lock for this tenant (released automatically on commit/rollback)
  tx.exec("SELECT pg_advisory_xact_lock($1, $2)", [org_id, env_id])

  current_count = ApiKey.where(organization_id: org_id, environment_id: env_id, revoked_at: nil).count
  if current_count >= tenant_plan.max_api_keys
    raise Azu::Response::ValidationError.new("quota", "Maximum API keys reached for this environment")
  end

  ApiKey.create!(organization_id: org_id, environment_id: env_id, name: name, key_hash: hash)
end
```

---

## 4. Session Security Reset & Token Family Revocation

When a user changes their password, revokes a compromised device, or has their role downgraded:

1. **Browser Sessions (`Session`)**:
   - Rotate the user's `session_version` column (your own column, compared with the value kept in the session on each request) so all existing cookies on other devices are immediately rejected.
   - Always call `session.regenerate_id` on login and privilege elevation to prevent session fixation.
2. **OAuth Tokens (`Authly`)**:
   - Enable `config.rotate_refresh_tokens = true`.
   - Implement `revoke_family(family_id)` in your `Authly::TokenStore` so any replayed refresh token revokes the entire token lineage.
   - Don't forget `def allowed_grant_type?(grant_type : String) : Bool` on your `Authly::AuthorizableClient` adapter so restricted service clients cannot use interactive grants.

---

## 5. Critical Security Audit Logging (`audit!`)

Annotate every state-changing administrative or financial endpoint with `audit!`:

```crystal
struct Api::V1::Tenants::RotateMasterKeyEndpoint
  include Azu::Endpoint(RotateKeyRequest, RotateKeyResponse)

  post "/api/v1/tenants/:tenant_id/rotate-key"

  require_role :admin
  require_mfa!
  require_challenge_response!
  audit! action: "tenant.rotate_master_key", critical: true

  def call : RotateKeyResponse
    user = principal!
    tenant = TenantRepo.find_for_member!(user.id, params["tenant_id"].to_i64)
    authorize!(tenant.owner_id == user.id || role?(:superadmin))

    KeyRotationService.rotate!(tenant, actor: user)
    RotateKeyResponse.new(status: "rotated")
  end
end
```

- When `critical: true` is set, Azu writes the **intent log** before executing `#call` and the **outcome log** upon completion or exception, ensuring an immutable trail even if the worker crashes mid-operation.

---

## 6. AI Agents as Principals: Delegation & DPoP (azu 1.15.0, Authly 2.3.0)

An AI agent is never a person and never signs in with a cookie. Read
`lib/azu/docs/reference/api/agents.md` ([Agents](https://azutoolkit.org/docs/azu/reference/api/agents)) and Authly's
`lib/authly/docs/how-to/delegate-to-agents.md`
([Delegate to Agents](https://azutoolkit.org/docs/authly/how-to/delegate-to-agents)).

1. **Delegated tokens (RFC 8693).** The agent is an OAuth client allowed the grant
   `urn:ietf:params:oauth:grant-type:token-exchange`. It exchanges the person's token for a short-lived one whose
   `sub` is the person and whose `act` claim names the agent. Authly refuses every exchange until you say who may act
   for whom: `config.may_act = ->(request : Authly::MayActRequest) { ... }`, or a `may_act` claim in the person's
   token. Narrow the scopes there.
2. **Azu reads it as an `Azu::Auth::Agent`** (`Identity.from_claims`) whose `delegator` is the person, with `chain`
   listing the actors. No extra code with `c.auth.jwt` or `c.auth.authly`.
3. **Rules per route**, checked after routing and before the role check:
   - `humans_only!`: approvals, payments, role changes, anything a person must decide (`403 humans_only`);
   - `require_delegation "scope"`: every write an agent may make for a person (`403 delegation_required`);
   - `agents_allowed!`: opens a route under `c.auth.agents = :opt_in`, the safer default for a new app.

   In a `Policy`, `human?` and `agent?` ask the principal: "a person approves, and never their own record".
4. **Tokens your app issues to agents.** `Azu::Handler::AgentGate`, before `Handler::Authentication`, on the agent
   paths only. Store `Azu::Auth::AgentToken.digest(token)` (SHA-256), show the token once, and keep its `hint`. The
   gate never reads a cookie, so a signed-in browser cannot act as an agent.
5. **DPoP (RFC 9449).** A token bound to the agent's key (`cnf.jkt`) is useless when it leaks.
   `config.auth.authly(verifier, dpop_url: "https://api.example.com")` takes `Authorization: DPoP` with its proof, and
   Authly 2.3.0 or later checks the proof. A key-bound token sent as `Bearer` is refused (`401 invalid_token`), and a
   bad proof answers `401 invalid_dpop_proof`.
6. **Audit.** `Instrumentation::AuditEvent#agent_id` and `#delegator_id` name the agent and the person it acted for.
   Keep both in the audit trail.

---

## References

- **[references/multitenant-authly-recipes.md](references/multitenant-authly-recipes.md)** — Complete implementation recipes for multi-tenant `Principal` structs, Redis-backed `Authly::TokenStore` with refresh family revocation, `Session` user-index invalidation, and step-up MFA + challenge-response endpoints.
