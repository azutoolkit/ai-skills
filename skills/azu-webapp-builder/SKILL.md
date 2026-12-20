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
