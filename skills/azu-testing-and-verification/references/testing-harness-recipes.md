# Azu Testing Harnesses, Golden Contract Specs & Memory Benchmarks Reference

## 1. Complete `spec/spec_helper.cr` Template

```crystal
ENV["CRYSTAL_ENV"] = "test"
ENV["AZU_ENV"]     = "test"
ENV["JOOBQ_ENV"]   = "test"
ENV["SESSION_SECRET"] ||= "test-session-secret-at-least-32-bytes-long!!"
ENV["AUTHLY_SECRET_KEY"] ||= "test-authly-secret-at-least-32-bytes-long!!"

require "spec"
require "../src/app"

# Ensure migrations are up to date once before running specs
Spec.before_suite do
  migrator = CQL::Migrator.new(AppDB, CQL::MigratorConfig.new(auto_sync: false))
  migrator.up
end

Spec.before_each do
  # Reset fake clock and flush isolated test Redis DB (db 15)
  Azu.config.clock = Azu::Clock::System.new
  TestRedis.flushdb
end
```

---

## 2. Golden OpenAPI 3.1 Contract Spec (`spec/contracts/openapi_golden_spec.cr`)

```crystal
require "../spec_helper"

GOLDEN_OPENAPI_PATH = "spec/fixtures/openapi.v1.golden.json"

describe "OpenAPI 3.1 Contract Snapshot" do
  it "matches the committed golden OpenAPI specification" do
    current_json = JSON.parse(Azu::OpenAPI.generate.to_json).to_pretty_json

    if ENV["UPDATE_GOLDEN"]? == "1"
      Dir.mkdir_p(File.dirname(GOLDEN_OPENAPI_PATH))
      File.write(GOLDEN_OPENAPI_PATH, current_json + "\n")
    end

    File.exists?(GOLDEN_OPENAPI_PATH).should be_true,
      "Missing #{GOLDEN_OPENAPI_PATH}. Run `UPDATE_GOLDEN=1 crystal spec` to generate it."

    expected_json = File.read(GOLDEN_OPENAPI_PATH).strip
    current_json.strip.should eq(expected_json)
  end
end
```

---

## 3. Testing `Azu::Spark::Component` Stateful Events Without a Browser

```crystal
require "../spec_helper"

describe TaskBoardComponent do
  it "filters tasks when set_filter event is dispatched" do
    Task.create!(title: "Open Task", status: "open")
    Task.create!(title: "Done Task", status: "done")

    component = TaskBoardComponent.new
    component.mount(nil)
    component.tasks.size.should eq(2)

    component.on_event("set_filter", {"filter" => JSON::Any.new("done")})
    component.filter.should eq("done")
    component.tasks.size.should eq(1)
    component.tasks.first.title.should eq("Done Task")
    component.content.should contain("Done Task")
    component.content.should_not contain("Open Task")
  end
end
```

---

## 4. Zero-Allocation Hot-Path Verification (`Benchmark.memory`)

Use `Benchmark.memory` in performance specs to ensure router dispatch and middleware hot paths do not regress on heap allocations:

```crystal
require "benchmark"
require "../spec_helper"

describe "Router hot-path allocations" do
  it "allocates under 4 KB per healthcheck dispatch" do
    client = Azu::Testing::Client.new
    # Warm up
    client.get("/healthz")

    bytes_allocated = Benchmark.memory do
      client.get("/healthz")
    end

    bytes_allocated.should be < 4096
  end
end
```
