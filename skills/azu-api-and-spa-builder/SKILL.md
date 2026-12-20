---
name: azu-api-and-spa-builder
description: Build contract-first JSON REST APIs, WebSocket streams, and Single-Page Applications (Nuxt, Vue, React) with the Azu Toolkit. Use when scaffolding API projects, generating OpenAPI 3.1 specs, writing typed Azu::Endpoint and Azu::Request contracts, embedding static SPAs under /ui/, or implementing dual-driver frontend architectures (liveDriver + mockDriver).
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.1.0"
---

# Azu API & Single-Page Application Builder (`azu-api-and-spa-builder`)

## Overview

Use this skill to architect and build **contract-first JSON APIs**, real-time **WebSocket channels**, and **Single-Page Applications (Nuxt 3, Vue 3, React)** backed by the **Azu Toolkit**.

---

## 1. Scaffolding an API or Hybrid API+SPA Project

```bash
# Scaffold an API-first project with PostgreSQL
azu new my_api --api --db postgresql --yes --json
cd my_api

# Generate a JSON API resource: preview, then write (--check type-checks the project with the new files first)
azu generate api_resource Project name:string status:string org_id:int64 --dry-run --json
azu generate api_resource Project name:string status:string org_id:int64 --check --yes --json
azu db:migrate --json

# Export OpenAPI 3.1 specification for frontend SDK generation
azu openapi:export --output openapi/openapi.v1.json --json

# Done when this passes: format, type check, lint, specs
azu verify --json
```

---

## 2. Production API Configuration (`config.api_defaults!`)

```crystal
# config/initializers/azu.cr
Azu.configure do |config|
  config.api_defaults! # Enables RequestId, Rescuer (RFC 7807 JSON), Logger, CORS, Throttle

  # Header-based CSRF guard for cookie-authenticated SPA mutations
  config.csrf_guard.enabled          = true
  config.csrf_guard.required_header  = "X-Requested-With"
  config.csrf_guard.allowed_origins  = ENV.fetch("CORS_ORIGINS", "http://localhost:3000").split(",")
end
```

---

## 3. Typed Endpoint, Request & Response Contracts

Every API route in Azu is a strongly typed `struct` implementing `Azu::Endpoint(Request, Response)`.

### 3.1 Request Contract (`Azu::Request` + `Schema::Validation`)

```crystal
struct Api::V1::CreateProjectRequest
  include Azu::Request

  getter name : String
  getter environment : String = "production"

  # IMPORTANT: Combine all rules for a field into a single validate call!
  validate :name, presence: true, size: 3..80
  validate :environment, presence: true, inclusion: ["development", "staging", "production"]
end
```

### 3.2 Response Contract (`Azu::Response` + `JSON::Serializable`)

```crystal
struct Api::V1::ProjectResponse
  include Azu::Response
  include JSON::Serializable

  getter id : Int64
  getter name : String
  getter environment : String
  getter created_at : String

  def initialize(project : Project)
    @id          = project.id.not_nil!
    @name        = project.name
    @environment = project.environment
    @created_at  = project.created_at.to_rfc3339
  end

  def render
    to_json
  end
end
```

### 3.3 Endpoint with OpenAPI Metadata & Auth Scopes

```crystal
struct Api::V1::CreateProjectEndpoint
  include Azu::Endpoint(Api::V1::CreateProjectRequest, Api::V1::ProjectResponse)

  post "/api/v1/projects"

  summary "Create a new project"
  tags ["Projects"]
  require_scopes "projects:write"
  audit! action: "project.create"

  def call : Api::V1::ProjectResponse
    user = principal!
    project = Project.create!(
      name: create_project_request.name,
      environment: create_project_request.environment,
      owner_id: user.id
    )
    status 201
    Api::V1::ProjectResponse.new(project)
  end
end
```

---

## 4. Dual-Driver SPA Architecture (`contract.ts` + `liveDriver` + `mockDriver`)

When building a Nuxt, Vue, or React SPA alongside an Azu API (such as `ui/`), decouple UI components from raw `fetch` calls using a typed **API Driver Contract**:

1. **`contract.ts`**: Defines TypeScript interfaces matching Azu's `Azu::Request` / `Azu::Response` structs and the `ApiDriver` interface.
2. **`liveDriver.ts`**: Implements `ApiDriver` against `/api/v1/*` with automatic `X-Requested-With: XMLHttpRequest` (or `Authorization: Bearer <token>`), RFC 7807 error parsing, and WebSocket `/ws` streaming.
3. **`mockDriver.ts`**: Implements deterministic in-memory state for instant Storybook/Vitest tests and offline UI development.

See [references/spa-contract-drivers.md](references/spa-contract-drivers.md) for complete TypeScript + Crystal StaticUi templates.

---

## 5. Embedding the Built SPA into the Azu Binary (`StaticUi`)

For single-container or air-gapped deployments, serve the compiled SPA (`ui/.output/public` or `ui/dist`) directly from Azu under `/ui/`:

- Serve static assets with immutable cache headers (`Cache-Control: public, max-age=31536000, immutable` for hashed `_nuxt/` or `assets/` files).
- Fall back unknown `/ui/*` paths without file extensions to `/ui/index.html` so client-side routing works on refresh.
- Keep `/api/v1/*`, `/oauth/*`, `/healthz`, and `/metrics` isolated from the SPA fallback route.

---

## References

- **[references/spa-contract-drivers.md](references/spa-contract-drivers.md)** — Complete patterns for `StaticUi` SPA hosting in Azu, RFC 7807 Problem Details error handling, WebSocket `Azu::Channel` streaming, and TypeScript `contract.ts` + `liveDriver.ts` + `mockDriver.ts`.
