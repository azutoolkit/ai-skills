# Multi-Tenant Principal, Redis TokenStore & Step-Up Auth Recipes

## 1. Multi-Tenant `Principal` Implementation

```crystal
struct AppPrincipal
  include Azu::Auth::Principal

  getter id : String
  getter email : String
  getter org_id : Int64
  getter env_id : Int64
  getter roles : Array(Symbol)
  getter scopes : Array(String)
  getter mfa_verified : Bool
  getter challenge_verified : Bool
  getter enrolled : Bool
  getter social_provider : String?

  def initialize(
    @id : String,
    @email : String,
    @org_id : Int64,
    @env_id : Int64,
    @roles : Array(Symbol),
    @scopes : Array(String) = [] of String,
    @mfa_verified : Bool = false,
    @challenge_verified : Bool = false,
    @enrolled : Bool = true,
    @social_provider : String? = nil
  )
  end

  def mfa_verified? : Bool
    @mfa_verified
  end

  def challenge_verified? : Bool
    @challenge_verified
  end

  def enrolled? : Bool
    @enrolled
  end
end
```

---

## 2. Redis-Backed `Authly::TokenStore` with Refresh Token Family Revocation

```crystal
class RedisAuthlyTokenStore
  include Authly::TokenStore

  def initialize(@redis : Redis::PooledClient, @namespace : String = "authly:tokens")
  end

  def store(jti : String, metadata : Authly::TokenMetadata, ttl : Time::Span) : Nil
    key = "#{@namespace}:jti:#{jti}"
    family_key = "#{@namespace}:family:#{metadata.family_id}"
    ttl_seconds = Math.max(ttl.total_seconds.to_i64, 1_i64)

    @redis.multi do |multi|
      multi.set(key, metadata.to_json, ex: ttl_seconds)
      multi.sadd(family_key, jti)
      multi.expire(family_key, ttl_seconds)
    end
  end

  def fetch(jti : String) : Authly::TokenMetadata?
    raw = @redis.get("#{@namespace}:jti:#{jti}")
    return nil unless raw
    Authly::TokenMetadata.from_json(raw)
  end

  def revoke(jti : String) : Bool
    guard meta = fetch(jti) else
      return false
    end
    meta.revoked = true
    @redis.set("#{@namespace}:jti:#{jti}", meta.to_json, keepttl: true)
    true
  end

  def revoked?(jti : String) : Bool
    guard meta = fetch(jti) else
      return true
    end
    meta.revoked?
  end

  # Invoked automatically by Authly when a consumed refresh token is replayed!
  def revoke_family(family_id : String) : Int32
    family_key = "#{@namespace}:family:#{family_id}"
    jtis = @redis.smembers(family_key).map(&.to_s)
    count = 0
    jtis.each do |jti|
      count += 1 if revoke(jti)
    end
    count
  end
end
```

---

## 3. User-Indexed Session Revocation (`Session` + Redis)

Track active session IDs per user so password resets, MFA resets, or admin lockouts revoke every active device session immediately:

```crystal
module UserSessionRegistry
  def self.register_login(redis : Redis::PooledClient, user_id : Int64, session : Session::Base, ttl : Time::Span = 24.hours)
    # 1. Regenerate session ID on login to prevent session fixation
    session.regenerate_id
    # 2. Index session ID under the user's active set
    set_key = "user_sessions:#{user_id}"
    redis.sadd(set_key, session.id)
    redis.expire(set_key, ttl.total_seconds.to_i)
  end

  def self.revoke_all_for_user(redis : Redis::PooledClient, store : Session::Store, user_id : Int64) : Int32
    set_key = "user_sessions:#{user_id}"
    session_ids = redis.smembers(set_key).map(&.to_s)
    session_ids.each do |sid|
      store.delete(sid)
    end
    redis.del(set_key)
    session_ids.size
  end
end
```
