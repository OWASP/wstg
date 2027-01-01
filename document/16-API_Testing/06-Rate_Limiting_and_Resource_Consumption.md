# API Rate Limiting and Resource Consumption

|ID          |
|------------|
|WSTG-APIT-06|

## Summary

APIs without rate limits, request size limits, or query complexity controls are exposed to denial of service and resource exhaustion. Unlike traditional web applications that serve rendered pages, APIs return structured data and accept programmatic access, making automated abuse straightforward.

Common weaknesses include:

- Missing or bypassable rate limits on authentication and data endpoints.
- Unbounded pagination that allows a single request to dump entire datasets.
- Unchecked batch and bulk operations that multiply resource consumption.
- Unrestricted file upload sizes or counts.
- GraphQL queries with excessive depth, breadth, or alias counts that exhaust server-side resources.

This article corresponds to OWASP API Security Top 10 [API4:2023 Unrestricted Resource Consumption](https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/).

## Test Objectives

- Verify that per-client and per-endpoint rate limits are enforced.
- Identify bypass techniques for existing rate limits.
- Confirm that pagination, batch operations, and query complexity are bounded.
- Verify that request body size, decompression, upload size, response size, and timeout controls exist.

## How to Test

Run resource-exhaustion tests (large uploads, inflated batches, high concurrency, broad date ranges) only in agreed test windows or staging environments. These tests can degrade production service for real users.

### Detect Rate Limit Headers and Behavior

Send a burst of requests and observe the response headers and status codes:

```bash
for i in $(seq 1 50); do
  curl -s -o /dev/null -w "%{http_code}\n" \
    -H "Authorization: Bearer <TOKEN>" \
    https://api.example.com/v1/users/me
done
```

Check for rate limit headers:

```bash
curl -si -H "Authorization: Bearer <TOKEN>" \
  https://api.example.com/v1/users/me | grep -iE "rate|limit|retry"
```

Record these common rate limit headers when present:

| Header | Purpose |
|--------|---------|
| `X-RateLimit-Limit` | Maximum requests per window (de facto convention) |
| `X-RateLimit-Remaining` | Requests left in current window (de facto convention) |
| `X-RateLimit-Reset` | Timestamp when the window resets (de facto convention) |
| `RateLimit` | Remaining quota and reset time (structured field, [IETF draft](https://datatracker.ietf.org/doc/draft-ietf-httpapi-ratelimit-headers/)) |
| `RateLimit-Policy` | Rate limit policy definition (structured field, IETF draft) |
| `Retry-After` | Seconds to wait before retrying ([RFC 9110 section 10.2.3](https://www.rfc-editor.org/rfc/rfc9110#section-10.2.3)) |

Older drafts used `RateLimit-Limit`, `RateLimit-Remaining` and `RateLimit-Reset`, so also look for those. The `429 Too Many Requests` status code is defined in [RFC 6585](https://www.rfc-editor.org/rfc/rfc6585#section-4).

Insecure behavior: no rate limit headers returned and no `429 Too Many Requests` after high volume.

### Bypass Rate Limits via Header Spoofing

First, establish a baseline by triggering the rate limit:

```bash
for i in $(seq 1 200); do
  STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
    -H "Authorization: Bearer <TOKEN>" \
    https://api.example.com/v1/users/me)
  echo "Request $i: $STATUS"
  [ "$STATUS" = "429" ] && echo "Rate limit hit at request $i" && break
done
```

Once `429` is returned, test whether spoofing the client IP header resets the limit:

```bash
curl -s -o /dev/null -w "%{http_code}\n" \
  -H "Authorization: Bearer <TOKEN>" \
  -H "X-Forwarded-For: 203.0.113.1" \
  https://api.example.com/v1/users/me
```

For related IP-spoofing and lockout bypass techniques, see [Weak Lock Out Mechanism](../08-Authentication/02-Weak_Lock_Out_Mechanism.md) and [Testing Multi-Factor Authentication](../08-Authentication/10-Multi-Factor_Authentication.md). Test each of these headers with a different documentation address ([RFC 5737](https://www.rfc-editor.org/rfc/rfc5737)):

- `X-Forwarded-For`
- `X-Real-IP`
- `X-Originating-IP`
- `X-Client-IP`
- `True-Client-IP`
- `CF-Connecting-IP`
- `Forwarded: for=203.0.113.1` (RFC 7239)

Insecure behavior: a `200 OK` returns after spoofing the header, indicating the rate limit resets per header value.

### Bypass via Path and Method Variation

After triggering a rate limit on `/v1/users/me` (see [header spoofing](#bypass-rate-limits-via-header-spoofing)), test whether path variations of the same endpoint reset the counter, using the same `Authorization` header:

```bash
# Trailing slash
curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer <TOKEN>" https://api.example.com/v1/users/me/

# Case change
curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer <TOKEN>" https://api.example.com/V1/Users/Me

# Query parameter injection
curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer <TOKEN>" "https://api.example.com/v1/users/me?_=1234"

# Double slash
curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer <TOKEN>" https://api.example.com//v1//users/me

# URL-encoded slash
curl -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer <TOKEN>" https://api.example.com/v1%2fusers/me

# Dot segment (--path-as-is stops curl from removing it)
curl --path-as-is -s -o /dev/null -w "%{http_code}" -H "Authorization: Bearer <TOKEN>" https://api.example.com/v1/./users/me
```

Test HTTP method switching against the rate-limited resource:

```bash
# HEAD instead of GET
curl -s -o /dev/null -w "%{http_code}" -I \
  -H "Authorization: Bearer <TOKEN>" \
  https://api.example.com/v1/users/me

# POST search instead of GET list
curl -s -o /dev/null -w "%{http_code}" -X POST \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"query":"*"}' \
  https://api.example.com/v1/users/search
```

Insecure behavior: a `200 OK` on a path variant after the rate limit was triggered, with the same response as the original endpoint. This indicates that the rate limiter (often a proxy, gateway, or WAF) counts the literal path, while the back end normalizes it to the same endpoint. A `404 Not Found` or a different response means that the variant did not reach the endpoint and is not a bypass.

If each literal path has its own counter, new variants keep avoiding the limit. To confirm this, send a different variant in each request and compare the status and size of every response with the original:

```bash
# /v1/./users/me, /v1/././users/me, /v1/./././users/me, ...
SEGMENTS=""
for i in $(seq 1 30); do
  SEGMENTS="./$SEGMENTS"
  curl --path-as-is -s -o /dev/null -w "%{http_code} %{size_download}\n" \
    -H "Authorization: Bearer <TOKEN>" \
    "https://api.example.com/v1/${SEGMENTS}users/me"
done
```

The impact is highest on login, one-time password, and password recovery endpoints, where the bypass allows brute force. Also try the variants on paths that the proxy or gateway blocks, because an access rule that compares the literal path has the same weakness.

### Bypass via Parameter Pollution

Test whether the rate limiter and the application parse request bodies differently. If the rate limiter keys on the first occurrence of a field but the application uses the last, an attacker can bypass per-account rate limits. For background on parser-differential attacks, see [HTTP Parameter Pollution](../11-Injection/18-HTTP_Parameter_Pollution.md).

Trigger the rate limit by repeatedly sending failed logins for `real@example.com` until `429` is returned, then test:

```bash
# Add a no-op field to create a unique request signature (same account as the rate-limited one)
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"email":"real@example.com","password":"test","_nonce":"abc"}' \
  https://api.example.com/v1/login

# Duplicate keys: limiter may key on first "email", app authenticates on last
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"email":"decoy@example.com","password":"test","email":"real@example.com"}' \
  https://api.example.com/v1/login
```

Insecure behavior: the `_nonce` request returns a normal authentication failure (for example `401`) instead of `429`, indicating the limiter keys on the request body hash. Also insecure: the duplicate-key request returns a normal authentication result instead of `429`, because the rate limiter counts the request against `decoy@example.com` while the application authenticates as `real@example.com`, allowing unlimited attempts against the real target.

### Test Pagination Abuse

Test whether the API enforces server-side maximum page sizes:

```bash
# Normal request
curl -s -H "Authorization: Bearer <TOKEN>" \
  "https://api.example.com/v1/users?page=1&per_page=25"

# Excessive page size
curl -s -o /dev/null -w "Size: %{size_download} Time: %{time_total}\n" \
  -H "Authorization: Bearer <TOKEN>" \
  "https://api.example.com/v1/users?page=1&per_page=100000"

# Negative offset
curl -s -H "Authorization: Bearer <TOKEN>" \
  "https://api.example.com/v1/users?offset=-1&limit=100"

# Zero page size (may return all records)
curl -s -o /dev/null -w "Size: %{size_download}\n" \
  -H "Authorization: Bearer <TOKEN>" \
  "https://api.example.com/v1/users?per_page=0"

# Very high page number (enumerate total count)
curl -s -H "Authorization: Bearer <TOKEN>" \
  "https://api.example.com/v1/users?page=999999&per_page=25"

# Cursor-based pagination abuse
curl -s -H "Authorization: Bearer <TOKEN>" \
  "https://api.example.com/v1/users?cursor=AAAA&limit=100000"
```

Compare response sizes and times against the default. Insecure behavior: the API returns the requested page size regardless of value, or returns all records when `per_page=0`, or accepts an arbitrary `cursor` and `limit` combination without enforcing a maximum.

### Test Batch and Bulk Operation Abuse

Test whether array and bulk parameters are bounded:

```bash
# Normal batch lookup
curl -s -X POST -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"ids":["1","2","3"]}' \
  https://api.example.com/v1/users/lookup

# Inflated batch (string IDs matching baseline format)
curl -s -X POST -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d "{\"ids\":[$(seq -f '"%.0f"' 1 10000 | paste -sd, -)]}" \
  https://api.example.com/v1/users/lookup
```

Increase batch sizes (10, 100, 1000) and observe whether the server rejects oversized batches. Insecure behavior: a large batch is accepted and response time grows with its size, indicating no cap on batch size.

### Test GraphQL Query Complexity

For comprehensive GraphQL denial-of-service testing (query depth, batching attacks, and alias-based denylist bypass), see [GraphQL (WSTG-APIT-08)](08-GraphQL.md). When testing rate limits specifically, verify that:

- Query batching is capped (for example, no more than a fixed number of queries per batch request).
- Alias count per query is limited to prevent multiplying field resolution cost.
- Query cost or complexity analysis rejects expensive queries before execution.

Test batch size limits:

```bash
# Batch of queries in a single HTTP request
curl -s -X POST -H "Content-Type: application/json" \
  -H "Authorization: Bearer <TOKEN>" \
  -d '[
    {"query":"{ user(id:1) { name } }"},
    {"query":"{ user(id:2) { name } }"},
    {"query":"{ user(id:3) { name } }"}
  ]' \
  https://api.example.com/graphql
```

Scale to 100, 500, 1000 batched queries and observe whether the server rejects oversized batches or returns errors.

### Test Request Body Size and Decompression Limits

APIs that accept structured payloads (such as JSON or XML) should enforce maximum body sizes at the transport or gateway layer before deserializing, validating schemas, or tokenizing the input. Rejecting an oversized request only after parsing the full body still lets an attacker exhaust CPU and memory.

#### Pre-Parse Request Body Bounds

In an agreed test window or staging environment, send a payload larger than the documented maximum request size using both a standard `Content-Length` request and a chunked request (which omits `Content-Length` and tests whether streaming reads are also capped):

```bash
# Generate a 2 MB JSON payload (adjust to exceed the documented limit)
python3 -c 'print("{\"data\":\"" + "a" * 2_000_000 + "\"}")' > /tmp/large.json

# Standard request with Content-Length
curl -sS -w "\nHTTP %{http_code} Size:%{size_upload}\n" \
  -X POST -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  --data-binary @/tmp/large.json \
  https://api.example.com/v1/items

# Chunked request without Content-Length (HTTP/1.1)
curl --http1.1 -sS -w "\nHTTP %{http_code} Size:%{size_upload}\n" \
  -X POST -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -H "Transfer-Encoding: chunked" \
  --data-binary @/tmp/large.json \
  https://api.example.com/v1/items
```

Compare the status code, response body, and `Size` (`%{size_upload}`) reported by `curl` against the full payload size:

- Both requests rejected with `413 Content Too Large` ([RFC 9110 Section 15.5.14](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.14)) or a closed connection well before the full payload is sent (for example, `Size:0` or a small buffer on a `Content-Length` check, or stopping near the configured limit on a chunked request): secure behavior, showing that the server rejected the body early.
- Either request rejected with `413` after the full payload was uploaded: inconclusive. A `413` alone does not confirm pre-parse rejection, because an application can read and parse the entire body before returning `413`, while a reverse proxy or TCP buffer can also accept the full upload before rejecting it. Confirm with server logs, bytes-read or memory metrics, or direct origin testing.
- Either request accepted past the limit, or `400`/`422` with a response body citing an inner field name or schema constraint: insecure behavior, indicating the server buffered and parsed the payload past the limit.

#### Compressed Request Bodies

Some APIs accept compressed request bodies (`Content-Encoding: gzip`, `deflate`, `br`, or `zstd`). If the server validates only the compressed `Content-Length` header and decompresses the full payload in memory before checking the uncompressed size, a small compressed body can expand by orders of magnitude ([CWE-409](https://cwe.mitre.org/data/definitions/409.html)).

First, take a small request body that the endpoint accepts uncompressed and send the same body with gzip. This shows whether the endpoint supports compressed requests.

Then send a document whose compressed size is below the configured request size limit while its decompressed size exceeds that limit. Keep the document valid for the endpoint's schema and pad it with whitespace, which JSON ignores between tokens, so that field validation does not reject it for another reason. For example, against an API with a 1 MB request limit, test in staging with a 5 MB padded document that compresses to roughly 5 KB:

```bash
# Replace {"data":"a"} with a small body that the endpoint accepts
python3 -c 'import gzip; open("/tmp/small.json.gz","wb").write(gzip.compress(b"{\"data\":\"a\"}"))'
python3 -c 'import gzip; open("/tmp/padded.json.gz","wb").write(gzip.compress(b"{\"data\":\"a\"" + b" " * 5_000_000 + b"}"))'

for f in small padded; do
  echo "=== $f ==="
  curl -sS -w "\nHTTP %{http_code} Size:%{size_upload}\n" \
    -X POST -H "Authorization: Bearer <TOKEN>" \
    -H "Content-Type: application/json" \
    -H "Content-Encoding: gzip" \
    --data-binary @/tmp/$f.json.gz \
    https://api.example.com/v1/items
done
```

Compare both responses:

- Small body rejected with `415 Unsupported Media Type` or `400 Bad Request`: the endpoint does not appear to accept compressed request bodies, so this attack vector does not apply.
- Small body accepted, padded body rejected with `413 Content Too Large`: secure behavior. Confirm where possible that the byte cap is enforced during streaming decompression, without buffering the full expanded body.
- Both bodies accepted: insecure behavior. The server decompressed and parsed a payload past the configured limit.
- Small body accepted, padded body rejected with a generic `400`: inconclusive. The server may have stopped at the limit or expanded the full body before failing. Check the error message, server logs, or memory metrics.

Application-level validation errors (`422`) that reference inner fields, or `500`/`503` failures, also suggest that the full payload was expanded into memory. Response timing alone is a weak signal at megabyte scales.

### Test File Upload Size and Count Limits

For zip bombs and other malicious file tests, see [Upload of Malicious Files](../14-Business_Logic/09-Upload_of_Malicious_Files.md). For per-function abuse limits, see [Number of Times a Function Can Be Used Limits](../14-Business_Logic/05-Number_of_Times_a_Function_Can_Be_Used_Limits.md). The following tests cover API-specific size and count limits.

```bash
# Generate a large file
dd if=/dev/zero of=/tmp/large_file.bin bs=1M count=500 2>/dev/null

# Upload
curl -s -o /dev/null -w "%{http_code} Size:%{size_upload} Time:%{time_total}\n" \
  -X POST -H "Authorization: Bearer <TOKEN>" \
  -F "file=@/tmp/large_file.bin" \
  https://api.example.com/v1/upload
```

Also test:

- Rapid successive uploads of small files (100 requests in ten seconds).
- A `Content-Length` header larger than the data actually sent, which keeps the connection waiting for the remaining bytes. Observe how long the server holds the connection open before timing out.

### Test Response Size Limits

Request a large date range or unfiltered dataset:

```bash
curl -s -o /dev/null -w "Size: %{size_download} Time: %{time_total}\n" \
  -H "Authorization: Bearer <TOKEN>" \
  "https://api.example.com/v1/logs?from=2000-01-01&to=2099-12-31"
```

Insecure behavior: tens or hundreds of MB returned, indicating no server-side response size control.

### Test Timeouts and Slow Requests

Send a slow request using chunked transfer encoding:

```bash
(echo -ne "POST /v1/process HTTP/1.1\r\nHost: api.example.com\r\nTransfer-Encoding: chunked\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n"; \
 echo -ne "5\r\n{\"a\":\r\n"; sleep 5; \
 echo -ne "4\r\n\"b\"}\r\n"; sleep 5; \
 echo -ne "0\r\n\r\n") | openssl s_client -quiet -connect api.example.com:443
```

Also test slow search queries:

```bash
curl -s -o /dev/null -w "Time: %{time_total}\n" \
  -H "Authorization: Bearer <TOKEN>" \
  "https://api.example.com/v1/search?q=a&sort=random&include=all"
```

### Test Concurrent Connection Limits

```bash
seq 1 200 | xargs -P 200 -I{} curl -s -o /dev/null -w "%{http_code} %{time_total}\n" \
  -H "Authorization: Bearer <TOKEN>" \
  https://api.example.com/v1/users/me
```

Compare response codes and response times against the documented capacity of the API or a baseline measured at normal load. Insecure behavior: the API shows no connection throttling (no `429` or `503` responses) and response times remain stable at volumes far exceeding documented limits, indicating absent per-client connection caps.

Also test how the API handles early client disconnects on expensive endpoints. Send a small burst of slow or compute-heavy requests in staging with a short client timeout (for example, `curl --max-time 1`) and immediately issue a normal control request to a lightweight endpoint. If valid requests stall or time out after the clients have disconnected, the server may be continuing orphaned work without admission limits or cancellation propagation.

### Test Per-Account Usage Limits on AI Endpoints

APIs backed by Artificial Intelligence (AI) models or automated processing pipelines can consume significantly higher compute resources and third-party API quota per request than standard endpoints. Standard request-per-minute (RPM) rate limits alone may not prevent resource exhaustion or cost abuse if individual requests can multiply compute cost or bypass per-account usage controls.

In an agreed test window or staging environment, verify the following HTTP-layer controls (for model-level testing, see the [OWASP AI Testing Guide](https://owasp.org/projects/ai-testing-guide)):

- Cost-multiplier parameters: send requests with large input contexts or parameters that multiply output work (such as high `max_tokens`, multiple completions via `n`, or batched inputs). Verify that the server caps these parameters and enforces a token or cost-unit quota rather than counting each call only as one request.
- Streaming cancellation and billing: where an endpoint streams responses (for example with `"stream": true` over [Server-Sent Events](../15-Client-side/20-Server-Sent_Events.md)), disconnect mid-stream with `curl --max-time 1`. Check whether partial usage is still counted against the account's quota and whether the server stops generation rather than letting canceled streams consume unbounded compute.
- Identity binding: verify that usage and compute quotas are enforced per authenticated user or tenant account rather than relying on client-controlled headers (`X-Forwarded-For`), IP rotation, `User-Agent` changes, or disposable anonymous sessions.

```bash
# Test server-side bounds on cost-multiplying parameters and inspect the response
curl -sS -w "\nHTTP %{http_code}\n" \
  -X POST -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Summarize the policy.","max_tokens":100000,"n":20}' \
  https://api.example.com/v1/completions
```

Inspect the response body even when the server returns `200 OK`, because an API that silently clamps `max_tokens` or `n` to a safe ceiling still answers `200`. Check the actual number of returned completions and the reported token usage (for example, `choices` length and `usage.completion_tokens`) against the documented limits. Insecure behavior: oversized cost parameters are honored without server-side caps or clamping, disconnected streams are not accounted against quota, or rotating IPs or headers resets the usage limit.

## Related Test Cases

- [GraphQL (WSTG-APIT-08)](08-GraphQL.md)
- [HTTP Parameter Pollution](../11-Injection/18-HTTP_Parameter_Pollution.md)
- [Weak Lock Out Mechanism](../08-Authentication/02-Weak_Lock_Out_Mechanism.md)
- [Testing Multi-Factor Authentication](../08-Authentication/10-Multi-Factor_Authentication.md)
- [Number of Times a Function Can Be Used Limits](../14-Business_Logic/05-Number_of_Times_a_Function_Can_Be_Used_Limits.md)
- [Upload of Malicious Files](../14-Business_Logic/09-Upload_of_Malicious_Files.md)

## Remediation

- Implement per-client, per-endpoint rate limits. Return rate limit headers (the common `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset` or the IETF draft `RateLimit`, `RateLimit-Policy`).
- Key rate limits on authenticated user identity, not only source IP. Ignore client-supplied IP headers for rate limiting decisions.
- Normalize request paths before rate limit evaluation (case, trailing slashes, duplicate slashes, dot segments, encoding). Apply rate limits and access rules to the same normalized path that the back end uses.
- Enforce a server-side maximum page size. Ignore client-requested values that exceed it.
- Cap the number of items in array and bulk request parameters.
- Implement GraphQL query depth limits, cost analysis, and batch size caps. See the [OWASP GraphQL Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html).
- Enforce strict request body size limits before JSON parsing, schema validation, or tokenization, covering both `Content-Length` and chunked transfers, and return `413 Content Too Large` when exceeded.
- Disable compressed request bodies where unneeded; where supported, enforce maximum size limits during streaming decompression rather than after buffering the expanded payload.
- Set upload and response size limits at both the web server and application layers.
- Configure server-side request timeouts, bounded in-flight admission queues, client-disconnect cancellation, and per-client connection limits.
- Enforce per-account token or compute-unit quotas and server-side caps on cost-multiplying parameters for AI and other compute-heavy endpoints.
- See the [OWASP REST Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html).

## Tools

- [ZAP](https://www.zaproxy.org/) - Intercepting proxy with a fuzzer and scripting support for sending bursts of requests and replaying variations.
- [Burp Suite](https://portswigger.net/burp) - Intercepting proxy with Repeater and Intruder for triggering and bypassing rate limits.
- [curl](https://curl.se/) - Command-line HTTP client used in the examples above.
- [hey](https://github.com/rakyll/hey) - HTTP load generator for measuring behavior under concurrent load.
- [k6](https://k6.io/) - Scriptable load testing tool.
- [vegeta](https://github.com/tsenart/vegeta) - HTTP load generator that sends requests at a constant rate, useful for finding the exact point where a limit starts to apply.
- [Locust](https://github.com/locustio/locust) - Load testing tool that scripts multi-step user flows in Python, for limits that apply per account or per workflow.
- [Turbo Intruder](https://github.com/PortSwigger/turbo-intruder) - Burp extension for sending large numbers of requests quickly, including single-packet attacks that test whether a limit holds when requests arrive at the same time.

## References

- [RFC 9110: HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110)
- [RFC 9110: HTTP Semantics, Section 15.5.14 (413 Content Too Large)](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.14)
- [RFC 6585: Additional HTTP Status Codes](https://www.rfc-editor.org/rfc/rfc6585)
- [CWE-180: Incorrect Behavior Order: Validate Before Canonicalize](https://cwe.mitre.org/data/definitions/180.html)
- [CWE-770: Allocation of Resources Without Limits or Throttling](https://cwe.mitre.org/data/definitions/770.html)
- [CWE-400: Uncontrolled Resource Consumption](https://cwe.mitre.org/data/definitions/400.html)
- [CWE-409: Improper Handling of Highly Compressed Data (Data Amplification)](https://cwe.mitre.org/data/definitions/409.html)
- [CWE-799: Improper Control of Interaction Frequency](https://cwe.mitre.org/data/definitions/799.html)
- [OWASP API Security Top 10 - API4:2023 Unrestricted Resource Consumption](https://owasp.org/API-Security/editions/2023/en/0xa4-unrestricted-resource-consumption/)
- [OWASP REST Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)
- [OWASP GraphQL Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/GraphQL_Cheat_Sheet.html)
- [OWASP AI Testing Guide](https://owasp.org/projects/ai-testing-guide)
