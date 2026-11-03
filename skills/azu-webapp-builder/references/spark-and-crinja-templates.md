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
