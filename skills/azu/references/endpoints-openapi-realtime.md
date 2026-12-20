# Azu Endpoints, OpenAPI 3.1, WebSockets (`Azu::Channel`), LiveView (`Azu::Spark`) & Testing

## 1. `Azu::App`, Server Limits & `config.api_defaults!`

- **Multiple Isolated Apps**: `Azu::App.new(config)` owns its own `Azu::Configuration` and `Azu::Router`. Sub-apps can be mounted via `router.mount "/prefix", sub_app`.
- **Connection Gate & Slowloris Defense (`server_limits.cr`)**:
  Lock-free `ConnectionGate` (`max_connections`), `header_timeout` (10s), `read_timeout` (30s), `write_timeout` (60s), and token-bucket `min_body_rate` (1024 B/s, answering `408 Request Timeout` on slow-body attacks).
- **`config.api_defaults!`**:
  - Sets `ErrorFormat::JsonEnvelope` (`{"error": {"code", "message", "details", "request_id"}}`).
  - Sets `require_json_content_type = true` (`415 unsupported_media_type` when body is sent without `Content-Type: application/json`).
  - Enables `router.method_not_allowed = true` (`405` with `Allow` header).
  - Disables method override and automatic HEAD wrapping.

---

## 2. `Azu::Request`, `Azu::Params` & Multipart Uploads

- `Azu::Request` includes `JSON::Serializable`, `URI::Params::Serializable`, and `Schema::Validation`.
- Use `Azu::Request::Empty` for endpoints that take no request body.
- `Azu::Params(Request)` merges path/query overrides into JSON payloads (`json_with_url_overrides`), enforces `upload.max_params` (1000), and streams multipart uploads into `0600` tempfiles (yielding every 80KB and cleaning up tempfiles in `ensure`).

---

## 3. `Azu::OpenAPI` 3.1 Document Generation

- Generate the OpenAPI 3.1 document from any `Azu::App`:
  ```crystal
  doc = Azu::OpenAPI.document(app, title: "My API", version: "1.0.0")
  ```
- Extracts request schemas from `Azu::Request` structs, response schemas from `Azu::Response::Json(T)` (where `T` includes `JSON::Serializable`), roles (`x-required-role`), security schemes, `summary`, `description`, `tags`, and `success_status`.

---

## 4. Real-Time WebSockets (`Azu::Channel`, `Azu::PubSub`, `Azu::Presence`)

```crystal
class ChatChannel < Azu::Channel
  ws "/ws/chat"

  def on_connect : Nil
    subscribe("room:lobby")
  end

  def on_message(message : String) : Nil
    Azu::PubSub.broadcast("room:lobby", message)
  end

  def on_close(code : HTTP::WebSocket::CloseCode?, message : String?) : Nil
    unsubscribe_all
  end
end
```

- Enforces CSWSH origin validation, `BoundedProtocol` frame size caps (`1009 MessageTooBig`), heartbeat pings (`30s`), and idle teardown (`90s`).
- `Azu::PubSub` supports in-memory (single process) and Redis backends (multi-instance horizontal scaling).

---

## 5. `Azu::Spark` LiveView Components

- Server-rendered stateful components synchronized over `/spark` WebSocket using SHA-256 DOM diff patching:
  - Declare `prop` and `state` (with `persist: true` for HMAC-signed state snapshots across reconnects using `SPARK_SECRET`).
  - Declare compile-time verified `event def` handlers bound with `**spark_click` / `**spark_change`.
  - Executes events sequentially in a single-fiber inbox per connection.
  - Embed in templates with `Azu::Spark.render(MyApp::CounterSpark)` and include `Azu::Spark.script_tag` (`/_spark/azu_spark.js`).

---

## 6. In-Process Testing (`Azu::Testing::Client`)

```crystal
require "spec"
require "azu"
require "azu/testing"

describe "Endpoints" do
  it "tests CSRF and rate limits with a fake clock" do
    clock = Azu::Clock::Fake.new
    client = Azu::Testing::Client.new(Azu::App.default, handlers, clock: clock).with_csrf

    response = client.post("/api/v1/queues", json: {"name" => "default", "concurrency" => 5})
    response.status_code.should eq 201

    clock.advance(15.minutes)
  end
end
```

---

## 7. Agents: MCP Tools (`azu/mcp`), Field Docs (`Azu::Doc`) & Structured Output (`Azu::Structured`)

Needs azu 1.7.0 or later. The reference pages for the installed version are `lib/azu/docs/reference/api/mcp.md`
and `lib/azu/docs/reference/api/structured.md`: read them there when they disagree with this summary.

**An endpoint as an MCP tool.** `require "azu/mcp"` is opt-in. Only endpoints that declare `mcp_tool` become tools.
The tool's input schema is the endpoint's request contract with its `validate` rules. A call goes through the router
like an HTTP request: the route's `requires:`, roles, `authorize` and contract validation all run, as the principal
that the handlers in front of the MCP handler authenticated.

```crystal
require "azu"
require "azu/mcp"

# CreatePostRequest: an Azu::Request with `getter title : String` and `validate title, presence: true, size: 3..80`.
# PostResponse: an Azu::Response that includes JSON::Serializable and renders `to_json`.
struct CreatePostEndpoint
  include Azu::Endpoint(CreatePostRequest, PostResponse)

  post "/posts"
  description "Publish a blog post"
  mcp_tool "create_post", idempotent: false

  def call : PostResponse
    content_type "application/json"
    PostResponse.new(create_post_request.title)
  end
end

app = Azu::App.default
handlers = [Azu::MCP::Handler.new(app, info: Azu::MCP::Info.new("blog", "1.0.0"))] of HTTP::Handler
app.server(app.default_handlers(handlers))
```

- `mcp_tool` takes `name`, `title`, `description` (default: the endpoint's `description`), and the hints
  `read_only` (default `true` for GET), `destructive` (default `true` for DELETE), `idempotent` and `open_world`.
- `arguments: {review: "number"}` lets the agent write `review` for the route's `:number`.
- `confirm: true` runs a call only when the handler's `approval` proc returns `true`.
- `Azu::MCP::Handler.new(app, info:, path: "/mcp", allowed_origins: [] of String, instructions: nil, approval: nil)`.
  It serves Streamable HTTP (POST JSON, no stream, no session) and refuses a foreign `Origin` with 403.
- An unknown argument is a tool error that names the accepted ones (`additionalProperties: false`).
- A refusal (status 400 or higher) comes back as `isError: true` with the response body, so the agent can correct
  the call.
- Tools only: no resources, prompts or SSE stream. Channels and WebSocket routes cannot be tools.

**Field descriptions.** `@[Azu::Doc("...")]` on a request field (or a `JSON::Serializable` field) is its
`description`, the same in the OpenAPI document, the MCP input schema and `Azu::Structured.schema`. Put one on every
field an agent fills in.

```crystal
struct WorkRequest
  include Azu::Request

  @[Azu::Doc("How long to wait for work, in seconds")]
  getter wait : Int32 = 20
end
```

**A model's JSON output, checked by a contract.** `Azu::Structured` (core, no extra require) reads JSON that did not
come from a request into an `Azu::Request` contract. It checks the same `validate` rules, so a value that passes is
one an endpoint would accept. It does not call a model. `Azu::Structured.schema(Triage)` is the JSON Schema to give
the model.

```crystal
struct Triage
  include Azu::Request

  getter severity : Int32
  getter summary : String

  validate severity, gte: 1, lte: 4
  validate summary, presence: true

  def initialize(@severity = 1, @summary = "")
  end
end

result = Azu::Structured.parse(Triage, %({"severity": 9, "summary": "Disk full"}))
result.ok?                    # => false
result.problems.map(&.field)  # => ["severity"]
```

`result.value` is `nil` unless every rule passed, and `value!` raises `Structured::Invalid`. `problems` is
JSON-serializable: send it back to the model as the reason to try again.

`Azu::MCP` is the server inside the app. The `azu-mcp` development server (`azu mcp setup`), which lets coding agents
read and build the project, is a different program.
