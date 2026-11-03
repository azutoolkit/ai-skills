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
