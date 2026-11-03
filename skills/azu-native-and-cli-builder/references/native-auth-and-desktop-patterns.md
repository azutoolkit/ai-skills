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
