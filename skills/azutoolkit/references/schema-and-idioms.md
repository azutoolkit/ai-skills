# `Schema` (`azutoolkit/schema`) & Deep Crystal Idioms Reference

## 1. `Schema::Definition` — Query, Form & JSON Coercion

`Schema::Definition` includes `JSON::Serializable` and generates `.from_query`, `.from_urlencoded`, `.from_http_param`, `#to_query`, and `#to_urlencoded`.

```crystal
require "schema"

struct SearchUsersParams
  include Schema::Definition
  include Schema::Validation

  @[Schema::Param(key: "createdAfter", converter: Time::ISO8601Converter)]
  getter created_after : Time?

  getter role : String = "viewer"
  getter page : Int32 = 1
  getter tags : Array(String) = [] of String

  validate :role, in: ["viewer", "operator", "admin"], message: "Invalid role"
  validate :page, gte: 1, lte: 1000
end
```

### Annotations & Coercion Rules
- **`@[Schema::Param(key: "customKey", converter: Time::EpochConverter)]`**:
  Customizes parameter key or converter module (`Time::EpochConverter`, `Time::ISO8601Converter`, `Time::LocalConverter`, `Time::TimeConverter`).
- **`@[Schema::Definition::Scalar]`**:
  Marks types (`Bool`, `Char`, `Int8..64`, `UInt8..64`, `Float32/64`, `String`, `URI`, `Time`) that parse from a single string value.
- **Automatic 6-Case Key Matching**:
  Unless `@[Schema::Param(key: ...)]` is specified, scalar fields automatically match raw (`foo_bar`), `underscore`, `camelcase` (`FooBar`), `foo-bar`, `Foo-Bar`, and `fooBar`.
- **Nested Schemas, Arrays & Unions**:
  - Scalar arrays accept both `tags[]=a&tags[]=b` and `tags[0]=a&tags[1]=b`.
  - Nested non-scalar schema arrays require explicit indices: `items[0][name]=Alice&items[1][name]=Bob` (empty `items[][name]` raises `EmptyIndexForNonScalarArrayParamError`).

---

## 2. `Schema::Validation` — Declarative Predicates & Custom Validators

### Macro DSL
- `validate :field, <predicate>: <expected>, message: "..."`
- `use CustomValidatorClass` (subclasses of `Schema::Validator`)
- `predicates do ... end` (custom inline predicate definitions)

### 11 Built-In Predicates
| Predicate | Expected Argument Type | Meaning |
| :--- | :--- | :--- |
| `eq` | `T` | Equal to value |
| `exclude` | `Array(T) \| Range(B, E)` | Value must not be in collection/range |
| `gt` | `Comparable` | Strictly greater than (`>`) |
| `gte` | `Comparable` | Greater than or equal to (`>=`) |
| `in` | `Array(T) \| Range(B, E)` | Value must be included in collection/range |
| `lt` | `Comparable` | Strictly less than (`<`) |
| `lte` | `Comparable` | Less than or equal to (`<=`) |
| `presence` | `Bool` | Not `nil` and not `.empty?` (for strings/collections) |
| `match` | `Regex` | String matches regular expression |
| `required` | `Bool` | Not `nil` |
| `size` | `Int32 \| Range(Int32, Int32)` | `.size` matches exact length or range |

> [!WARNING]
> **Single `validate` Call Per Field Rule**:
> `validate :field, ...` stores options in `SCHEMA_VALIDATIONS[attribute] = options`. Calling `validate :age, gte: 18` followed by `validate :age, lte: 65` overwrites the `gte: 18` check! Always combine multiple predicates for the same field into a single call:
> ```crystal
> validate :age, gte: 18, lte: 65
> ```

### Custom `Schema::Validator`
```crystal
class PasswordConfirmationValidator < Schema::Validator
  getter :record, :field, :message

  def initialize(@record : SignupRequest)
    @field = :password_confirmation
    @message = "Password confirmation must match password"
  end

  def valid? : Array(Schema::Error)
    errors = [] of Schema::Error
    if @record.password != @record.password_confirmation
      errors << Schema::Error.new(@field, @message)
    end
    errors
  end
end
```
