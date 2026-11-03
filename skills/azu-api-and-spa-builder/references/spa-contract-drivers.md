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
