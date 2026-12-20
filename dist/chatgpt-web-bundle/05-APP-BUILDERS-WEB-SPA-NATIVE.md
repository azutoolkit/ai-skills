# Azu Full-Stack Web Apps (Spark/Crinja), JSON APIs + SPAs & Native/Desktop/CLI Apps

## Skill: `azu-webapp-builder`

---
name: azu-webapp-builder
description: Build full-stack server-rendered and real-time interactive web applications with Azu, Crinja (Jinja2 templates), daisyUI, and Azu::Spark LiveView components. Use when scaffolding web apps, building server-rendered HTML pages, creating reactive Spark components over WebSockets, configuring CSRF and sessions, or adding progressive enhancement.
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.1.0"
---

# Azu Full-Stack Web App Builder (`azu-webapp-builder`)

## Overview

Use this skill to design, scaffold, and build full-stack web applications with the **Azu Toolkit** using server-rendered **Crinja (Jinja2)** templates, **daisyUI / Tailwind CSS**, **Session** cookies + flash messages, **CSRF protection**, and **Azu::Spark** stateful real-time components (Phoenix LiveView / Laravel Livewire style in Crystal).

---

## 1. Scaffolding a Full-Stack Web App

Always use non-interactive CLI flags (`--yes --json`) when running from an AI agent; `--json` prints one JSON document and the exit code says what happened (`0` done, `1` failed, `2` wrong call, nothing changed):

```bash
# 1. Create a full-stack web project with PostgreSQL
azu new my_webapp --type web --db postgresql --yes --json
cd my_webapp

# 2. Validate environment & dependencies
azu doctor --json

# 3. Create database and run migrations
azu db:create --json
azu db:migrate --json
```

### Generating Live CRUD Scaffolds with Spark

```bash
# Preview the files first (--dry-run writes nothing)
azu generate scaffold Task title:string status:string priority:int32 --spark --dry-run --json

# Write them (--check type-checks the project with the generated files before writing) and migrate
azu generate scaffold Task title:string status:string priority:int32 --spark --check --yes --json
azu db:migrate --json

# Done when this passes: format, type check, lint, specs
azu verify --json
```

---

## 2. Choosing the Right Rendering Layer

| UI Requirement | Recommended Pattern | Why |
|----------------|---------------------|-----|
| Marketing pages, SEO pages, standard forms | `Azu::Endpoint` + `Azu::Templates::Renderable` (Crinja `.jinja`) | Zero WebSocket overhead, fast SSR, standard HTTP caching |
| Reusable static UI partials (cards, badges, modals) | `Azu::Component` (stateless) | Type-safe Crystal struct rendered inline in templates |
| Interactive filters, live tables, wizards, real-time dashboards | `Azu::Spark::Component` (stateful LiveView) | Server-driven DOM diffs over WebSocket with zero custom frontend JS |
| High-frequency custom binary/JSON streams (chat, canvas, logs) | `Azu::Channel` | Direct low-latency WebSocket pub/sub framing |

---

## 3. Server-Rendered Endpoints with Crinja & daisyUI

### 3.1 HTML Response with `Azu::Templates::Renderable`

```crystal
struct Tasks::IndexPage
  include Azu::Response
  include Azu::Templates::Renderable

  def initialize(
    @tasks : Array(Task),
    @current_user : User,
    @flash_notice : String? = nil
  )
  end

  def render
    view "tasks/index.jinja", {
      "tasks"        => @tasks,
      "current_user" => @current_user,
      "flash_notice" => @flash_notice,
    }
  end
end
```

### 3.2 Endpoint with Session, Flash & CSRF

```crystal
struct Tasks::CreateEndpoint
  include Azu::Endpoint(Tasks::CreateRequest, Tasks::IndexPage)

  post "/tasks"

  def call : Tasks::IndexPage
    user = principal! # Enforced by Azu::Auth
    task = Task.create!(
      title: create_request.title,
      status: "open",
      user_id: user.id
    )
    # Redirect or re-render with updated list
    Tasks::IndexPage.new(Task.where(user_id: user.id).all, user, "Task created!")
  end
end
```

---

## 4. Stateful Real-Time Views with `Azu::Spark::Component`

`Azu::Spark::Component` maintains signed server state, mounts inside any Crinja template, and processes browser events (`spark-click`, `spark-change`, `spark-submit`) over `/spark` WebSocket.

```crystal
class TaskBoardComponent < Azu::Spark::Component
  property filter : String = "all"
  property tasks : Array(Task) = [] of Task

  # Called when the component first mounts on the page or reconnects
  def mount(socket)
    refresh_tasks
  end

  # Handles spark-click="set_filter" spark-value-filter="completed"
  def on_event(event : String, params : Hash(String, JSON::Any))
    case event
    when "set_filter"
      @filter = params["filter"]?.try(&.as_s) || "all"
      refresh_tasks
    when "toggle_task"
      if id = params["id"]?.try(&.as_s).try(&.to_i64?)
        if task = Task.find(id)
          task.status = (task.status == "done" ? "open" : "done")
          task.save!
          refresh_tasks
        end
      end
    end
  end

  private def refresh_tasks
    query = Task.query
    query = query.where(status: @filter) unless @filter == "all"
    @tasks = query.order(created_at: :desc).all
  end

  def content : String
    render_template("components/task_board.jinja", {
      "filter" => @filter,
      "tasks"  => @tasks,
    })
  end
end
```

### Mounting Spark in Crinja Layouts & Templates

1. **In `views/layouts/application.jinja`**:
   - Include `{{ csrf_metatag() }}` in `<head>`.
   - Include `{{ spark_script_tag() }}` before `</body>`.
2. **In `views/tasks/index.jinja`**:
   - Render the component via `{{ spark_component("TaskBoardComponent", filter="all") }}`.

---

## 5. Production Web App Guardrails

1. **`SPARK_SECRET` is mandatory in production**:
   - Spark signs initial component state payloads with `SPARK_SECRET` (>= 32 bytes) so clients cannot tamper with state before WebSocket upgrade.
   - Multi-node deployments must configure Spark's Redis PubSub adapter so server-side broadcasts reach components connected to any node.
2. **CSRF Protection (`Azu::Handler::CSRF`)**:
   - Place `Azu::Handler::CSRF.new` in the middleware pipeline after `Session::SessionHandler`.
   - Every HTML `<form method="post">` must include `{{ csrf_field() }}`.
   - Every HTMX/fetch/Spark request must send the `X-CSRF-Token` header read from `{{ csrf_metatag() }}`.
3. **Cookie Session Hardening**:
   - Configure `Session.config.secure = true`, `http_only = true`, and `same_site = HTTP::Cookie::SameSite::Lax` in production.
   - Call `session.regenerate_id` immediately upon user login or privilege change.
4. **Hot Reload in Development**:
   - Run `azu serve --watch` with `Azu::Handler::DevDashboard` (development only) to inspect live requests, session state, and Spark socket connections.

---

## References

- **[references/spark-and-crinja-templates.md](references/spark-and-crinja-templates.md)** — Complete Crinja + daisyUI layout templates, `Azu::Spark::Component` event bindings (`spark-click`, `spark-submit`, `spark-model`), server push broadcasts, and Redis PubSub multi-instance configuration.


### Reference (azu-webapp-builder/spark-and-crinja-templates.md)

# Crinja Templates, daisyUI Layouts & `Azu::Spark` LiveView Reference

## 1. Base Layout with daisyUI, CSRF & Spark (`public/templates/layouts/base.jinja`)

```html
<!DOCTYPE html>
<html lang="en" data-theme="corporate">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{% block title %}Azu App{% endblock %}</title>
  {{ csrf_metatag() }}
  <link href="https://cdn.jsdelivr.net/npm/daisyui@4.12.14/dist/full.min.css" rel="stylesheet" type="text/css" />
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="min-h-screen bg-base-200 text-base-content">
  <nav class="navbar bg-base-100 shadow-sm px-6">
    <div class="flex-1">
      <a href="/" class="btn btn-ghost text-xl font-bold">AzuApp</a>
    </div>
    <div class="flex-none gap-2">
      {% if current_user %}
        <span class="badge badge-outline">{{ current_user.email }}</span>
        <form method="post" action="/logout">
          {{ csrf_field() }}
          <button type="submit" class="btn btn-sm btn-ghost">Sign out</button>
        </form>
      {% endif %}
    </div>
  </nav>

  <main class="container mx-auto max-w-6xl p-6">
    {% if flash_notice %}
      <div role="alert" class="alert alert-success mb-6">
        <span>{{ flash_notice }}</span>
      </div>
    {% endif %}
    {% if flash_error %}
      <div role="alert" class="alert alert-error mb-6">
        <span>{{ flash_error }}</span>
      </div>
    {% endif %}

    {% block content %}{% endblock %}
  </main>

  {{ spark_script_tag() }}
</body>
</html>
```

---

## 2. `Azu::Spark::Component` Directives & Lifecycle

### 2.1 Supported HTML Event Attributes

| Attribute | Trigger | Payload in `on_event(event, params)` |
|-----------|---------|--------------------------------------|
| `spark-click="action"` | Element click | Any `spark-value-<key>="..."` attributes on the element |
| `spark-change="action"` | Input/Select change | Form/input `name` and current `value` |
| `spark-submit="action"` | Form submission | All serialized form fields (`params["field_name"]`) |
| `spark-keydown="action"` | Key press (`spark-key="Enter"`) | `key`, `code`, and `spark-value-*` attributes |
| `spark-debounce="300"` | Modifier for `spark-change` / `spark-keydown` | Throttles WebSocket traffic by `N` milliseconds |

### 2.2 Interactive Spark Template (`public/templates/components/task_board.jinja`)

```html
<div class="card bg-base-100 shadow-md">
  <div class="card-body">
    <div class="flex items-center justify-between mb-4">
      <h2 class="card-title">Tasks</h2>
      <div class="join">
        <button
          class="btn btn-sm join-item {{ 'btn-active btn-primary' if filter == 'all' else '' }}"
          spark-click="set_filter"
          spark-value-filter="all">
          All
        </button>
        <button
          class="btn btn-sm join-item {{ 'btn-active btn-primary' if filter == 'open' else '' }}"
          spark-click="set_filter"
          spark-value-filter="open">
          Open
        </button>
        <button
          class="btn btn-sm join-item {{ 'btn-active btn-primary' if filter == 'done' else '' }}"
          spark-click="set_filter"
          spark-value-filter="done">
          Completed
        </button>
      </div>
    </div>

    <form spark-submit="create_task" class="flex gap-2 mb-4">
      <input
        type="text"
        name="title"
        placeholder="Add a new task..."
        class="input input-bordered flex-1"
        required />
      <button type="submit" class="btn btn-primary">Add</button>
    </form>

    <ul class="divide-y divide-base-200">
      {% for task in tasks %}
        <li class="py-3 flex items-center justify-between">
          <label class="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              class="checkbox checkbox-primary"
              {{ 'checked' if task.status == 'done' else '' }}
              spark-click="toggle_task"
              spark-value-id="{{ task.id }}" />
            <span class="{{ 'line-through opacity-50' if task.status == 'done' else '' }}">
              {{ task.title }}
            </span>
          </label>
          <button
            class="btn btn-xs btn-error btn-outline"
            spark-click="delete_task"
            spark-value-id="{{ task.id }}">
            Delete
          </button>
        </li>
      {% else %}
        <li class="py-6 text-center opacity-60">No tasks match the current filter.</li>
      {% endfor %}
    </ul>
  </div>
</div>
```

---

## 3. Server-Side Broadcasts & Multi-Node Redis PubSub

When a background job (`JoobQ::Job`) or another HTTP endpoint updates a model, push live updates to all connected `Azu::Spark` components:

```crystal
# Configure Spark with Redis PubSub in config/initializers/azu.cr
Azu::Spark.configure do |spark|
  spark.secret     = ENV.fetch("SPARK_SECRET")
  spark.redis_url  = ENV.fetch("REDIS_URL", "redis://localhost:6379/0")
  spark.heartbeat  = 25.seconds
end

# Subscribe a component to a topic in #mount:
class LiveMetricsComponent < Azu::Spark::Component
  def mount(socket)
    subscribe("metrics:global")
  end

  def on_broadcast(topic : String, payload : JSON::Any)
    @throughput = payload["throughput"].as_i64
    refresh
  end
end

# Broadcast from any JoobQ job or service:
Azu::Spark.broadcast("metrics:global", {"throughput" => current_rps})
```


## Skill: `azu-api-and-spa-builder`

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


### Reference (azu-api-and-spa-builder/spa-contract-drivers.md)

# SPA Contract Drivers, StaticUi Hosting & Real-Time Channels Reference

## 1. Hosting a Built SPA from Azu (`StaticUi` Pattern)

Serve a compiled Nuxt (`ui/.output/public`), Vite/Vue (`ui/dist`), or React build under `/ui/` with SPA history fallback and path-traversal protection:

```crystal
struct StaticUiEndpoint
  include Azu::Endpoint(Azu::EmptyRequest, Azu::RawResponse)

  get "/ui/*filepath"

  UI_ROOT = File.expand_path(ENV.fetch("UI_DIST_PATH", "ui/.output/public"))

  def call : Azu::RawResponse
    requested = params["filepath"]? || "index.html"
    requested = "index.html" if requested.empty?

    candidate = File.expand_path(requested, UI_ROOT)

    # Path traversal guard
    unless candidate.starts_with?(UI_ROOT + "/") || candidate == UI_ROOT
      raise Azu::Response::AuthorizationError.new("Invalid asset path")
    end

    # If file exists on disk, serve it; otherwise fallback to index.html for SPA client routes
    target = if File.file?(candidate)
               candidate
             elsif File.extname(requested).empty?
               File.join(UI_ROOT, "index.html")
             else
               raise Azu::Response::NotFoundError.new("/ui/#{requested}")
             end

    content_type = MIME.from_filename(target, "application/octet-stream")
    header "Content-Type", content_type

    if requested.starts_with?("_nuxt/") || requested.starts_with?("assets/")
      header "Cache-Control", "public, max-age=31536000, immutable"
    else
      header "Cache-Control", "no-cache"
    end

    Azu::RawResponse.new(File.read(target))
  end
end
```

---

## 2. Frontend Dual-Driver Pattern (`contract.ts`, `liveDriver.ts`, `mockDriver.ts`)

### 2.1 `ui/utils/api/contract.ts`

```typescript
export interface ProjectDto {
  id: number
  name: string
  environment: 'development' | 'staging' | 'production'
  created_at: string
}

export interface CreateProjectInput {
  name: string
  environment: 'development' | 'staging' | 'production'
}

export interface ProblemDetails {
  type: string
  title: string
  status: number
  detail: string
  errors?: Record<string, string[]>
}

export interface ApiDriver {
  listProjects(): Promise<ProjectDto[]>
  createProject(input: CreateProjectInput): Promise<ProjectDto>
}
```

### 2.2 `ui/utils/api/liveDriver.ts`

```typescript
import type { ApiDriver, CreateProjectInput, ProblemDetails, ProjectDto } from './contract'

export class AzuApiError extends Error {
  constructor(public readonly problem: ProblemDetails) {
    super(problem.detail || problem.title)
    this.name = 'AzuApiError'
  }
}

async function requestJson<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  headers.set('X-Requested-With', 'XMLHttpRequest') // Required by Azu CsrfGuard for cookie sessions

  if (init.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(path, {
    ...init,
    credentials: 'include',
    headers,
  })

  if (!response.ok) {
    const problem: ProblemDetails = await response.json().catch(() => ({
      type: 'about:blank',
      title: response.statusText,
      status: response.status,
      detail: `HTTP ${response.status}`,
    }))
    throw new AzuApiError(problem)
  }

  return response.json() as Promise<T>
}

export const liveDriver: ApiDriver = {
  listProjects() {
    return requestJson<ProjectDto[]>('/api/v1/projects')
  },
  createProject(input: CreateProjectInput) {
    return requestJson<ProjectDto>('/api/v1/projects', {
      method: 'POST',
      body: JSON.stringify(input),
    })
  },
}
```

### 2.3 `ui/utils/api/mockDriver.ts`

```typescript
import type { ApiDriver, CreateProjectInput, ProjectDto } from './contract'

const seedProjects: ProjectDto[] = [
  {
    id: 1,
    name: 'Core Payments',
    environment: 'production',
    created_at: '2026-01-01T00:00:00Z',
  },
]

export function createMockDriver(initial: ProjectDto[] = seedProjects): ApiDriver {
  const store = [...initial]
  let nextId = store.length + 1

  return {
    async listProjects() {
      return [...store]
    },
    async createProject(input: CreateProjectInput) {
      const created: ProjectDto = {
        id: nextId++,
        name: input.name,
        environment: input.environment,
        created_at: new Date().toISOString(),
      }
      store.push(created)
      return created
    },
  }
}
```

---

## 3. Real-Time Streaming with `Azu::Channel`

```crystal
class EventsChannel < Azu::Channel
  ws "/ws/events"

  def on_connect
    # Authenticate socket during upgrade using session or bearer token
    guard user = authenticate_socket(context) else
      close(HTTP::WebSocket::CloseCode::PolicyViolation, "Unauthorized")
      return
    end
    subscribe("org:#{user.org_id}")
  end

  def on_message(message : String)
    payload = JSON.parse(message)
    case payload["type"]?.try(&.as_s)
    when "ping"
      send({"type" => "pong", "ts" => Time.utc.to_unix_ms}.to_json)
    end
  end

  def on_close(code, reason)
    unsubscribe_all
  end
end
```


## Skill: `azu-native-and-cli-builder`

---
name: azu-native-and-cli-builder
description: Build native mobile and desktop backends, embedded single-binary desktop apps (Tauri/WebView + local Azu + CQL SQLite), and native Crystal CLIs or background daemons with the Azu Toolkit. Use when building iOS/Android/macOS/Windows/Linux backends, device-code or challenge-response native auth, local desktop sidecars, or CLI tools.
license: MIT
metadata:
  author: Azu Toolkit
  version: "1.1.0"
---

# Azu Native Mobile, Desktop & CLI Builder (`azu-native-and-cli-builder`)

## Overview

Use this skill to build three classes of **native applications** with the **Azu Toolkit**:

1. **Native Mobile & Desktop Backends (iOS, Android, macOS, Windows, Linux)**: Typed REST + WebSocket backends with OpenAPI 3.1 SDK generation and `Authly` native authentication (PKCE `S256` with custom URI schemes/Universal Links, RFC 8628 Device Code, Ed25519/ECDSA hardware key Challenge-Response, and Refresh Token rotation).
2. **Local Single-Binary Desktop Apps (Tauri / Native WebView + Embedded Azu + CQL SQLite)**: Embedding an Azu server bound to an ephemeral loopback port (`127.0.0.1:0`) with a local SQLite database inside OS application support directories.
3. **Native Crystal CLIs & Daemon Agents (`azu new --type cli`)**: Single-binary command-line tools and background worker daemons supporting both interactive TTY output and `--ui json` NDJSON agent envelopes.

---

## 1. Architecture A: Native Mobile & Desktop Backends

### 1.1 Native OAuth 2.0 & Cryptographic Auth Flows (`Authly`)

Native clients are **public clients** (cannot store static client secrets safely) or **hardware-key bound clients**:

| Native Platform | Recommended `Authly` Grant | Key Security Controls |
|-----------------|----------------------------|-----------------------|
| iOS / Android / Desktop GUI | Authorization Code + PKCE (`S256`) | `public_client = true`, `enforce_pkce = true`, `enforce_s256 = true`, Universal Links or custom URI scheme (`myapp://oauth/callback`) |
| Secure Enclave / Passkey / Biometric | Cryptographic Challenge-Response (`urn:authly:params:oauth:grant-type:challenge_response`) | Per-device Ed25519 or ECDSA-P256 public key registered on enrollment; signs short-lived challenge nonce |
| CLI / Headless / Apple TV / IoT | Device Authorization Grant (RFC 8628) | `POST /oauth/device_authorization` -> user enters `user_code` in browser -> CLI polls `POST /oauth/token` |
| Long-Lived Native Sessions | Refresh Token (`refresh_token`) | `rotate_refresh_tokens = true` with automatic replay family revocation (`revoke_family`) |

### 1.2 Generating Native Client SDKs from `Azu::OpenAPI`

Export the OpenAPI 3.1 contract so Swift, Kotlin, Dart/Flutter, or Rust clients are generated directly from Azu `Endpoint` and `Request`/`Response` structs:

```bash
# Export OpenAPI 3.1 JSON spec
azu openapi:export --output openapi/openapi.v1.json --json

# Example: Generate Swift or Kotlin client SDKs from openapi/openapi.v1.json
# openapi-generator-cli generate -i openapi/openapi.v1.json -g swift5 -o sdks/ios
# openapi-generator-cli generate -i openapi/openapi.v1.json -g kotlin -o sdks/android
```

---

## 2. Architecture B: Embedded Desktop Sidecar (Tauri / WebView + Azu + SQLite)

When building a local-first desktop app with Tauri or native `webview`, compile Azu as a self-contained native sidecar binary (`crystal build src/desktop_main.cr --release`):

1. **Store CQL SQLite data in the OS Application Support directory**:
   - macOS: `~/Library/Application Support/<AppName>/app.db`
   - Linux: `~/.local/share/<AppName>/app.db`
   - Windows: `%APPDATA%\<AppName>\app.db`
2. **Enable SQLite WAL mode and busy timeout** on boot (`PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA busy_timeout=5000;`).
3. **Bind Azu to `127.0.0.1:0` (ephemeral port)** and generate a per-launch random bearer token (`DESKTOP_IPC_TOKEN`) written to `stdout` as a single JSON handshake line so only the parent Tauri/WebView process can call the local server.
4. **Shut down cleanly** when `STDIN` closes (parent desktop window exited) or on `SIGINT`/`SIGTERM`.

---

## 3. Architecture C: Native Crystal CLIs & Daemon Agents (`--type cli`)

### 3.1 Scaffolding a Native CLI Project

```bash
azu new my_cli --type cli --yes --json
cd my_cli
```

### 3.2 Dual-Mode CLI Dispatch (`serve` vs `task:name` + `--ui json`)

Production Azu binaries often support both running the HTTP/worker server and executing operational CLI tasks in the same compiled binary (`bin/app`):

- Support `--ui json` (or `AZU_UI=json`) to emit structured NDJSON (`{"type":"result","status":"ok",...}`) for AI agents and CI pipelines.
- Support RFC 8628 Device Code login (`my_cli auth login`) storing credentials in OS keychain or `0600` `~/.config/<app>/credentials.json`.
- Use distinct exit codes (`0` = success, `1` = runtime error, `2` = usage/validation error, `3` = auth/permission failure).

---

## References

- **[references/native-auth-and-desktop-patterns.md](references/native-auth-and-desktop-patterns.md)** — Complete code templates for Tauri/WebView embedded Azu + SQLite sidecars, Ed25519 challenge-response enrollment & verification, RFC 8628 CLI device login, and dual-mode CLI/daemon entrypoints.


### Reference (azu-native-and-cli-builder/native-auth-and-desktop-patterns.md)

# Native Mobile Auth, Embedded Desktop Sidecars & CLI Patterns Reference

## 1. Embedded Desktop Sidecar (`Tauri` / `WebView` + Azu + CQL SQLite)

```crystal
# src/desktop_main.cr
require "azu"
require "cql"
require "json"
require "random/secure"

module DesktopApp
  def self.app_data_dir : Path
    {% if flag?(:darwin) %}
      Path.home.join("Library", "Application Support", "MyAzuDesktop")
    {% elsif flag?(:win32) %}
      Path[ENV.fetch("APPDATA", Path.home.to_s)].join("MyAzuDesktop")
    {% else %}
      Path[ENV.fetch("XDG_DATA_HOME", Path.home.join(".local", "share").to_s)].join("MyAzuDesktop")
    {% end %}
  end

  def self.boot!
    Dir.mkdir_p(app_data_dir, mode: 0o700)
    db_path = app_data_dir.join("app.sqlite3")

    # Configure CQL SQLite with WAL mode
    db = CQL::Schema.define(:desktop_db, adapter: CQL::Adapter::SQLite, uri: "sqlite3://#{db_path}") do
    end
    db.exec("PRAGMA journal_mode=WAL;")
    db.exec("PRAGMA synchronous=NORMAL;")
    db.exec("PRAGMA busy_timeout=5000;")
    db.exec("PRAGMA foreign_keys=ON;")

    # Ephemeral per-launch IPC token shared only with the parent Tauri/WebView shell
    ipc_token = Random::Secure.hex(32)

    server = HTTP::Server.new([
      Azu::Handler::Rescuer.new,
      DesktopIpcAuthHandler.new(ipc_token),
      Azu.router,
    ])

    address = server.bind_tcp("127.0.0.1", 0) # OS assigns free ephemeral port

    # Emit machine-readable ready handshake to parent Tauri process over STDOUT
    STDOUT.puts({
      "type"      => "desktop_sidecar_ready",
      "host"      => address.address,
      "port"      => address.port,
      "ipc_token" => ipc_token,
      "db_path"   => db_path.to_s,
    }.to_json)
    STDOUT.flush

    # Monitor parent process via STDIN EOF so sidecar never orphans
    spawn do
      STDIN.gets_to_end
      server.close
      exit(0)
    end

    server.listen
  end
end

class DesktopIpcAuthHandler
  include HTTP::Handler

  def initialize(@expected_token : String)
  end

  def call(context : HTTP::Server::Context)
    header = context.request.headers["X-Desktop-IPC-Token"]?
    unless header && Crypto::Subtle.constant_time_compare(header.to_slice, @expected_token.to_slice)
      context.response.status = HTTP::Status::UNAUTHORIZED
      context.response.content_type = "application/json"
      context.response.print({"title" => "Unauthorized", "status" => 401}.to_json)
      return
    end
    call_next(context)
  end
end
```

---

## 2. Native Cryptographic Challenge-Response Enrollment & Sign-In (`Authly`)

For iOS Secure Enclave / Android Keystore / Desktop hardware keys:

```crystal
# 1. Device Enrolment Endpoint (authenticated via initial PKCE login)
struct Api::V1::Devices::EnrollEndpoint
  include Azu::Endpoint(EnrollDeviceRequest, EnrollDeviceResponse)

  post "/api/v1/devices/enroll"
  require_scopes "devices:enroll"

  def call : EnrollDeviceResponse
    user = principal!
    device = DeviceKey.create!(
      user_id: user.id,
      device_name: enroll_device_request.device_name,
      algorithm: enroll_device_request.algorithm, # "Ed25519" or "ECDSA-P256"
      public_key_pem: enroll_device_request.public_key_pem
    )
    status 201
    EnrollDeviceResponse.new(device_id: device.id.not_nil!, status: "enrolled")
  end
end

# 2. High-Assurance Endpoint Protected by Challenge-Response Step-Up
struct Api::V1::Vault::ExportSecretsEndpoint
  include Azu::Endpoint(ExportSecretsRequest, ExportSecretsResponse)

  post "/api/v1/vault/export"
  require_role :admin
  require_challenge_response! # Requires fresh signed challenge token
  audit! action: "vault.export", critical: true

  def call : ExportSecretsResponse
    ExportSecretsResponse.new(bundle: VaultExporter.export(principal!))
  end
end
```

---

## 3. Native CLI with RFC 8628 Device Login & `--ui json` Output

```crystal
# src/cli/device_login_command.cr
require "http/client"
require "json"

class DeviceLoginCommand
  def initialize(@api_base : String, @client_id : String, @json_mode : Bool = false)
  end

  def run : Int32
    resp = HTTP::Client.post(
      "#{@api_base}/oauth/device_authorization",
      headers: HTTP::Headers{"Content-Type" => "application/x-www-form-urlencoded"},
      body: URI::Params.encode({"client_id" => @client_id, "scope" => "openid api:read api:write"})
    )
    return emit_error("Failed to start device authorization", resp.status_code) unless resp.success?

    payload = JSON.parse(resp.body)
    device_code = payload["device_code"].as_s
    user_code   = payload["user_code"].as_s
    verify_uri  = payload["verification_uri_complete"]?.try(&.as_s) || payload["verification_uri"].as_s
    interval    = (payload["interval"]?.try(&.as_i) || 5).seconds

    if @json_mode
      STDOUT.puts({"type" => "device_prompt", "user_code" => user_code, "verification_uri" => verify_uri}.to_json)
    else
      STDOUT.puts "Open #{verify_uri} and enter code: #{user_code}"
    end

    loop do
      sleep interval
      token_resp = HTTP::Client.post(
        "#{@api_base}/oauth/token",
        headers: HTTP::Headers{"Content-Type" => "application/x-www-form-urlencoded"},
        body: URI::Params.encode({
          "grant_type"  => "urn:ietf:params:oauth:grant-type:device_code",
          "client_id"   => @client_id,
          "device_code" => device_code,
        })
      )

      if token_resp.success?
        save_credentials(token_resp.body)
        if @json_mode
          STDOUT.puts({"type" => "result", "status" => "authenticated"}.to_json)
        else
          STDOUT.puts "Successfully authenticated!"
        end
        return 0
      end

      err = JSON.parse(token_resp.body)["error"]?.try(&.as_s)
      case err
      when "authorization_pending"
        next
      when "slow_down"
        interval += 5.seconds
      else
        return emit_error("Device login failed: #{err}", 3)
      end
    end
  end

  private def save_credentials(raw_json : String)
    config_dir = Path.home.join(".config", "my_azu_cli")
    Dir.mkdir_p(config_dir, mode: 0o700)
    cred_file = config_dir.join("credentials.json")
    File.write(cred_file, raw_json, perm: 0o600)
  end

  private def emit_error(msg : String, code : Int32) : Int32
    if @json_mode
      STDERR.puts({"type" => "error", "message" => msg, "code" => code}.to_json)
    else
      STDERR.puts "Error: #{msg}"
    end
    code
  end
end
```

