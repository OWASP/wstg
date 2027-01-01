# Testing API Authentication Mechanisms

|ID          |
|------------|
|WSTG-APIT-05|

## Summary

APIs rely on stateless authentication mechanisms (JSON Web Tokens, OAuth 2.0 flows, API keys, bearer tokens, and signed requests) to verify callers before granting access. Each mechanism introduces API-specific weaknesses that differ from traditional session-based web application authentication. An API key transmitted in a URL query string leaks into server logs and proxy caches. A bearer token that is never revoked allows indefinite access after credential compromise. An API key issued for a staging environment that is also accepted in production extends the impact of any key leak.

This article covers testing procedures for authentication weaknesses specific to API contexts. For general authentication mechanism testing, see [section 8](../08-Authentication/README.md). For JWT structure, signature, claim validation, and header parameter injection (`kid`, `jku`, `x5u`) testing, see [JSON Web Tokens (WSTG-SESS-10)](../10-Session_Management/10-JSON_Web_Tokens.md). For OAuth 2.0 grant types and token leakage, see [OAuth Weaknesses (WSTG-ATHZ-05)](../09-Authorization/05-OAuth_Weaknesses.md), and for authorization server tests including redirect URI validation, PKCE downgrade, and token lifetime, see [OAuth Authorization Server Weaknesses](../09-Authorization/05.1-OAuth_Authorization_Server_Weaknesses.md). For MFA bypass testing, see [Multi-Factor Authentication (WSTG-ATHN-10)](../08-Authentication/10-Multi-Factor_Authentication.md).

## Test Objectives

- Assess whether API keys are scoped, rotated, and transmitted securely.
- Determine whether bearer tokens are revocable after logout or credential change.
- Verify that OAuth 2.0 token scope is enforced at the authorization server and the resource server.
- Evaluate whether APIs that accept session cookies enforce CSRF defenses.
- Test whether authentication is enforced for every HTTP method on an endpoint.
- Confirm that OAuth token endpoints enforce rate limiting.
- Determine whether signed requests are bound to the method, URL, and body that the server acts on.

## How to Test

### Test OAuth 2.0 in API Context

The following tests cover OAuth weaknesses specific to API consumers (native apps, SPAs, machine-to-machine clients).

#### 1. Scope Escalation

Request a token with minimal scope, then attempt a write operation that requires a higher privilege. Target an object that you own so that a successful bypass does not modify other users' data:

```bash
# Request token with read-only scope
curl -X POST https://auth.example.com/token \
  -d "grant_type=client_credentials" \
  -d "client_id=CLIENT_ID" \
  -d "client_secret=CLIENT_SECRET" \
  -d "scope=read"

# Attempt a harmless write on a tester-owned object with the read-only token
curl -X PATCH \
  -H "Authorization: Bearer <read-only-token>" \
  -H "Content-Type: application/json" \
  -d '{"display_name": "scope-test"}' \
  https://api.example.com/v1/resources/<tester-owned-resource-id>
```

Also test whether the authorization server issues a broader scope than originally granted. Scope is requested in the authorization request (RFC 6749 section 4.1.1), not in the authorization code exchange. Request more scope than the client is allowed in the authorization request, or request a wider scope when using a refresh token, which the server must reject (RFC 6749 section 6):

```bash
curl -X POST https://auth.example.com/token \
  -d "grant_type=refresh_token" \
  -d "refresh_token=REFRESH_TOKEN" \
  -d "client_id=CLIENT_ID" \
  -d "scope=read write admin"
```

Insecure behavior: the server grants a token with broader scope than authorized, or the API does not enforce scope restrictions on resource access.

#### 2. Detect Implicit Flow Usage and Token Exposure

Inspect the authorization request in the browser or proxy. If `response_type` contains `token`, the implicit flow is in use. Also send `response_type=token` to a client that is registered only for the authorization code flow, and check whether the authorization server honors it (a downgrade).

For implicit flow (`response_type=token`), the access token appears in the URL fragment after redirect:

```text
https://app.example.com/callback#access_token=eyJ...&token_type=bearer
```

The URL fragment is not included in the `Referer` header (RFC 9110 section 10.1.3), but the token is exposed through other vectors:

- JavaScript on the callback page can read `location.hash` and send it to a server, including injected scripts via XSS.
- The full URL including the fragment may persist in browser history.
- Client-side code may store the token in `localStorage`, making it readable by any script on the same origin.
- A redirect from the callback page whose `Location` header has no fragment inherits the fragment of the callback URL (RFC 9110 section 10.2.2), so redirect chains carry the token to the next site. Test any redirects that follow the callback.

RFC 9700 (OAuth 2.0 Security Best Current Practice) states that clients SHOULD NOT use the implicit grant (response type `token`) or other response types issuing access tokens in the authorization response, unless access token injection is prevented and the token leakage vectors are mitigated. Clients should use the authorization code flow (`response_type=code`) with PKCE instead, which delivers the token over a back-channel request to the token endpoint. Report use of `response_type=token` as a finding, and recommend the authorization code flow. For PKCE downgrade tests, see [OAuth Authorization Server Weaknesses](../09-Authorization/05.1-OAuth_Authorization_Server_Weaknesses.md). For testing of other deprecated grant types, see [OAuth Weaknesses (WSTG-ATHZ-05)](../09-Authorization/05-OAuth_Weaknesses.md).

### Test API Key Security

API keys are the primary credential type for machine-to-machine API access. Unlike session tokens, they are often long-lived and not bound to a user session.

#### 1. Key Transmission

Inspect whether the API key is sent in the URL query string or in a header:

```bash
# Insecure: key in URL (logged by proxies, servers, CDNs)
curl "https://api.example.com/v1/data?api_key=example-api-key"

# Preferred: key in header
curl -H "X-API-Key: example-api-key" https://api.example.com/v1/data
```

Query strings are recorded in server, proxy, API gateway, WAF, and CDN logs, in browser history, in analytics tools, and in the `Referer` header of outbound requests. They are also easily shared in screenshots and support tickets. Treat a key sent as a query parameter as exposed to anyone with access to those records. RFC 6750 section 2.3 says the URI query method for bearer tokens SHOULD NOT be used unless it is impossible to use the `Authorization` header or request body.

Also test:

- Send the same key in a header and in the query string, and check whether the server accepts the query string form at all. Accepting it is a finding even if the official clients use headers.
- Search captured proxy history, error pages, and any logs the tester is permitted to read for the key itself, and check whether the server redacts it in its own logs.

#### 2. Key Scoping

Test whether a key issued for one service or environment works on another:

```bash
# Use a staging key against production
curl -H "X-API-Key: sk_staging_abc123" https://api.example.com/v1/data

# Use a read-only key for write operations
curl -X POST \
  -H "X-API-Key: sk_readonly_abc123" \
  -H "Content-Type: application/json" \
  -d '{"name": "test"}' \
  https://api.example.com/v1/resources
```

Insecure behavior: the key is accepted outside its intended scope.

#### 3. Key Rotation and Revocation

Obtain a new API key through the key management interface. Test whether the old key still works:

```bash
curl -H "X-API-Key: <old-key>" https://api.example.com/v1/data
```

Insecure behavior: the old key remains valid indefinitely after rotation.

Also test revocation propagation delay: after revoking a key, send requests at intervals (immediately, 30 seconds, one minute, five minutes) to determine how long the revoked key remains active. Caching layers or distributed systems may introduce significant delays.

#### 4. Key Exposure in Client-Side Code

Search client-side code for embedded API keys using the techniques in [API Reconnaissance (WSTG-APIT-01)](01-Reconnaissance.md#the-client-side-application) and [Excessive Data Exposure (WSTG-APIT-03)](03-Excessive_Data_Exposure.md#examine-javascript-source-maps-and-client-side-bundles). Also check mobile application packages (APK/IPA). For each key found, determine its scope using the key scoping tests above.

Insecure behavior: a key with write or privileged scope is embedded in code delivered to clients.

### Test Bearer Token Lifecycle

Test access token and refresh token lifetimes as described in [OAuth Authorization Server Weaknesses](../09-Authorization/05.1-OAuth_Authorization_Server_Weaknesses.md#token-lifetime).

Stateless JWT access tokens typically remain valid until they expire unless the API checks a revocation list. For those tokens, a long lifetime is the finding rather than the absence of revocation. Apply the following tests to session-backed (opaque) access tokens by replaying them against the API, and to refresh tokens by replaying them at the token endpoint (`grant_type=refresh_token`).

#### 1. Token Revocation

Authenticate, obtain a token, then log out or revoke the token. Replay the revoked token. For a refresh token, send it to the token endpoint instead of the API and check whether a new access token is issued:

```bash
# Log out / revoke
curl -X POST https://api.example.com/v1/auth/logout \
  -H "Authorization: Bearer <token>"

# Replay the revoked token
curl -H "Authorization: Bearer <token>" \
  https://api.example.com/v1/profile
```

Insecure behavior: the revoked token still grants access.

#### 2. Token Reuse After Password Change

Change the user's password, then replay a token issued before the password change (for a refresh token, replay it at the token endpoint as above):

```bash
# Change password
curl -X POST https://api.example.com/v1/auth/change-password \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"old_password": "old", "new_password": "new"}'

# Replay the pre-change token
curl -H "Authorization: Bearer <token>" \
  https://api.example.com/v1/profile
```

Insecure behavior: the old token continues to work after a password change.

#### 3. Refresh Token Reuse

Test refresh token reuse as described in [OAuth Authorization Server Weaknesses](../09-Authorization/05.1-OAuth_Authorization_Server_Weaknesses.md#test-refresh-token-lifetime-validation). When judging the result for API clients, apply RFC 9700 section 4.14.2: reuse is a finding when the client is public (SPA, native app) and the refresh token is neither rotated nor sender-constrained. Confidential clients, such as machine-to-machine integrations that authenticate to the token endpoint, may legitimately reuse refresh tokens.

### Test HTTP Message Signatures

Some APIs identify the caller by a signature over the request, instead of or in addition to a bearer credential. [RFC 9421](https://datatracker.ietf.org/doc/html/rfc9421) defines the format. The `Signature-Input` header lists the parts of the request that the caller signed, and the `Signature` header carries the result:

```http
POST /v1/transfers HTTP/1.1
Host: api.example.com
Content-Type: application/json
Content-Digest: sha-256=:<digest of the body>:
Signature-Input: sig1=("@method" "@target-uri" "content-digest");created=1798500000;expires=1798500060;keyid="client-a"
Signature: sig1=:<signature>:

{"to": "tester-account", "amount": 1}
```

The signature protects only the listed parts, and the list arrives in the request itself. A server that checks the signature value, but not the list, lets the sender decide what is protected. Use your own test key and tester-owned objects for the tests below.

#### 1. Missing Signature

Check first how the endpoint is meant to authenticate callers. If it requires a signature in addition to another credential, such as a bearer token, keep that credential in the request. If it accepts either one, remove the other credential, because it identifies the caller on its own.

Remove `Signature` and `Signature-Input` together, then remove each one alone. Insecure behavior: the server still processes any of these requests as authenticated.

#### 2. Changed Method, URL, or Body

Capture a valid signed request. Keep both signature headers, change one part, and send the request before it expires:

- Change the method, the path, and the query string, one at a time.
- Change the body and leave `Content-Digest` as it was. A signature over `content-digest` protects the body only if the server also compares the digest with the body it received.
- Change the body and update `Content-Digest` to match. Anyone can calculate a matching digest, so it proves nothing about the sender unless the signature covers `content-digest`. If it does, the signature no longer verifies. If it does not, the server should reject the request for missing coverage.
- Change any header that the endpoint relies on, such as `Content-Type` when it selects the body parser.

Insecure behavior: the server acts on the changed request.

#### 3. Missing Coverage

Sign a request with your test key, but leave parts out of the list. Start with an empty list, `sig1=();created=<now>;keyid="client-a"`, then leave out `@method`, `@target-uri`, and `content-digest`, one at a time. All these signatures are cryptographically valid.

Some APIs cover the URL with separate components instead of `@target-uri`. In that case, run these checks as well:

- Leave out `@query` but keep `@path`, then change a query parameter.
- Leave out `@authority`, then send the same request to another host that trusts the same key, such as a staging and a production host.

Insecure behavior: the server accepts a request whose signature does not cover the method, the URL, or the body. Anyone who obtains such a request can change the parts that were left out, and the signature still verifies. A signature over an empty list protects no part of the request, so it can be attached to any other request until the server rejects it as expired or already used. See RFC 9421 sections [7.2.1](https://datatracker.ietf.org/doc/html/rfc9421#section-7.2.1) and [7.2.2](https://datatracker.ietf.org/doc/html/rfc9421#section-7.2.2).

#### 4. Replay and Expiry

Send the same signed request twice, send it again after the `expires` time, and send a newly signed request with a `created` time far in the past. If the API uses the `nonce` parameter, send two requests with the same nonce.

The signer chooses `created` and `expires`, so also check that the server applies its own limits. Sign a new request for each case:

- Set `created` far in the future, beyond any reasonable clock difference.
- Leave out `created`.
- Leave out `expires` and set `created` several hours in the past. A recent request without `expires` may be accepted, because the parameter is optional.

Insecure behavior: the server accepts an expired or old signature, a `created` time far in the future, or a signature whose age it cannot determine. It is also insecure if the server accepts the same nonce twice, or repeats a state-changing action for the same signed request.

#### 5. Key and Identity Mismatch

Sign a request with the key of tester account A, and name tester account B in the parts of the request that identify the caller, such as a client ID header or an account field. Also send a request signed with a revoked key, and one signed with a rotated key after its overlap period has ended.

Insecure behavior: the server takes the identity from the request instead of from the key that verified the signature, or accepts a key that it should no longer trust. Accepting the previous key during a defined overlap period is expected.

#### 6. Algorithm Mismatch

The optional `alg` parameter names the signature algorithm, and the sender chooses its value. Test this even if normal requests leave it out. The signature covers `alg`, so sign the request again for each case instead of editing a captured one:

- If the API expects RSA-PSS, sign with the same RSA key using RSA v1.5 and set `alg="rsa-v1_5-sha256"`.
- If the API expects an asymmetric algorithm, set `alg="hmac-sha256"` and use your own public key, as registered with the API, as the HMAC secret. The key must be in the exact format that the server stores, as described in [HMAC vs Public Key Confusion](../10-Session_Management/10-JSON_Web_Tokens.md#hmac-vs-public-key-confusion).

Insecure behavior: the server accepts a signature made with an algorithm that is not allowed for that key. In the HMAC case, anyone who knows a caller's public key can sign as that caller. See [RFC 9421 section 7.3.6](https://datatracker.ietf.org/doc/html/rfc9421#section-7.3.6).

### Test Session Cookie Acceptance

Some APIs accept both bearer tokens and session cookies. Accepting cookies is not a weakness by itself, but browsers send cookies automatically, so cookie-authenticated API requests need CSRF defenses.

Send a request without a bearer token but with a session cookie obtained from a browser login:

```bash
# Authenticate via browser and capture session cookie
# Then use only the cookie against the API
curl -H "Cookie: session=abc123" \
  https://api.example.com/v1/profile
```

If the API accepts the session cookie, verify that CSRF protections are present (`SameSite` attribute, CSRF token, `Origin` header check) as described in [Cross Site Request Forgery (WSTG-SESS-05)](../10-Session_Management/05-Cross_Site_Request_Forgery.md). Cookie-based authentication is a finding only when these defenses are absent.

### Test Authentication Across HTTP Methods

Authentication middleware is sometimes registered for only some HTTP methods on a route, so an endpoint that requires a token for `GET` may accept `POST`, `PUT`, `PATCH`, `DELETE`, or `HEAD` without one. Compare the response to an authenticated request with the response to the same request without credentials, repeated for each method. Use a harmless request against an object you own, since a successful bypass performs the action. The method-switching technique is described in [HTTP Methods (WSTG-CONF-05)](../06-Configuration_and_Deployment_Management/05-HTTP_Methods.md#access-control-bypass).

Insecure behavior: an unauthenticated request returns a 2xx response or a validation error instead of `401` or `403`. `OPTIONS` is often answered without authentication for CORS preflight, so a response to it is not a finding.

### Test Rate Limiting on Token Endpoints

Lockout, CAPTCHA, and rate limiting on login endpoints, including evasion by rotating IP addresses, are covered in [Weak Lock Out Mechanism (WSTG-ATHN-02)](../08-Authentication/02-Weak_Lock_Out_Mechanism.md). When the API trusts client IP headers such as `X-Forwarded-For` for rate limiting, also test whether spoofing the header evades the limit, as described for IP-based checks in [Multi-Factor Authentication (WSTG-ATHN-10)](../08-Authentication/10-Multi-Factor_Authentication.md).

OAuth token endpoints that accept client credentials are a separate brute-force target. Test whether the token endpoint rate-limits failed client authentication, using a client registered for testing so that any lockout does not affect production integrations:

```bash
for i in $(seq 1 50); do
  curl -s -o /dev/null -w "%{http_code}\n" \
    -X POST https://auth.example.com/token \
    -d "grant_type=client_credentials" \
    -d "client_id=TEST_CLIENT_ID" \
    -d "client_secret=wrong_secret_$i"
done
```

Insecure behavior: all 50 requests return the same error response (such as `401` with `invalid_client`) with no `429 Too Many Requests`, increasing delay, or client lockout.

## Related Test Cases

- [JSON Web Tokens (WSTG-SESS-10)](../10-Session_Management/10-JSON_Web_Tokens.md)
- [OAuth Weaknesses (WSTG-ATHZ-05)](../09-Authorization/05-OAuth_Weaknesses.md)
- [OAuth Authorization Server Weaknesses](../09-Authorization/05.1-OAuth_Authorization_Server_Weaknesses.md)
- [Multi-Factor Authentication (MFA) (WSTG-ATHN-10)](../08-Authentication/10-Multi-Factor_Authentication.md)
- [Weak Lock Out Mechanism (WSTG-ATHN-02)](../08-Authentication/02-Weak_Lock_Out_Mechanism.md)
- [Inbound Webhooks (WSTG-APIT-09)](09-Inbound_Webhooks.md)
- [Cross Site Request Forgery (WSTG-SESS-05)](../10-Session_Management/05-Cross_Site_Request_Forgery.md)
- [HTTP Methods (WSTG-CONF-05)](../06-Configuration_and_Deployment_Management/05-HTTP_Methods.md)
- [API Reconnaissance (WSTG-APIT-01)](01-Reconnaissance.md)

## Remediation

- Accept API keys only in headers (for example `Authorization` or a dedicated header) and over TLS, not in URL parameters. Rotate any key that has ever been sent in a URL, and strip query-string secrets at the edge (gateway, WAF, or proxy). Scope keys to specific services and environments. Support key rotation with a short, defined overlap period, and revoke old keys when it ends.
- Set appropriate token lifetimes. Invalidate refresh tokens and session-backed tokens on logout, password change, and privilege change. For public clients, rotate refresh tokens or sender-constrain them, and revoke the token family on reuse detection.
- Enforce token scope at the resource server. Reject token requests that exceed the authorized scope.
- Apply authentication to every route regardless of HTTP method, and deny by default.
- For signed requests, decide on the server which parts must be covered, and reject signatures that leave any of them out. Require at least the method, the full URL (`@target-uri`, or `@authority`, `@path`, and `@query` together), and `content-digest` when there is a body. Also require any header that the endpoint relies on, such as `Content-Type` when it selects the body parser, unless the endpoint accepts only one fixed value for it. Compare `Content-Digest` with the received body, and take the caller's identity from the verified key.
- Take the signature algorithm from the server configuration or the stored key, not from the request. Reject the request if its `alg` parameter names a different one.
- Require `created`, reject values in the future beyond a small clock difference, and enforce a maximum signature age on the server even when `expires` is missing or later. This does not stop a replay while the signature is still valid, so for state-changing requests also require a `nonce` and reject reuse with an atomic check, or make the operation idempotent.
- If session cookies are accepted by the API, ensure CSRF defenses (`SameSite`, CSRF token, `Origin` check) are in place.
- Rate limit authentication and token endpoints, and apply lockout controls as described in [Weak Lock Out Mechanism (WSTG-ATHN-02)](../08-Authentication/02-Weak_Lock_Out_Mechanism.md).
- For JWT header parameter hardening (`kid`, `jku`, `x5u` allowlisting, algorithm pinning), see [JSON Web Tokens (WSTG-SESS-10)](../10-Session_Management/10-JSON_Web_Tokens.md).
- Do not use the implicit grant (RFC 9700 section 2.1.2). Use the authorization code flow with PKCE, and reject `response_type=token` for clients that do not need it.
- For PKCE enforcement and authorization server hardening, see [OAuth Authorization Server Weaknesses](../09-Authorization/05.1-OAuth_Authorization_Server_Weaknesses.md).

## Tools

- [ZAP](https://www.zaproxy.org/) - Intercepting proxy for capturing, replaying, and modifying API requests and tokens.
- [Burp Suite](https://portswigger.net/burp) - Intercepting proxy with Repeater and Intruder for replaying tokens and testing rate limits.
- [Postman](https://www.postman.com/) - API client for sending requests with different credentials, scopes, and keys.
- [curl](https://curl.se/) - Command-line HTTP client used in the examples above.
- [jwt_tool](https://github.com/ticarpi/jwt_tool) - Tests JWTs for known weaknesses, such as `alg` confusion, unverified signatures, and weak secrets, and tampers with claims.
- [JWT Editor](https://github.com/PortSwigger/jwt-editor) - Burp Suite extension for decoding, editing, and re-signing JWTs in Repeater.
- [mitmproxy](https://mitmproxy.org/) - Scriptable intercepting proxy, useful for rewriting tokens and headers on every request from a mobile or desktop client.

## References

- [OWASP API Security Top 10: API2:2023 Broken Authentication](https://owasp.org/API-Security/editions/2023/en/0xa2-broken-authentication/)
- [OWASP JWT Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_Cheat_Sheet.html)
- [OWASP OAuth2 Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/OAuth2_Cheat_Sheet.html)
- [RFC 7519: JSON Web Token (JWT)](https://datatracker.ietf.org/doc/html/rfc7519)
- [RFC 7636: Proof Key for Code Exchange (PKCE)](https://datatracker.ietf.org/doc/html/rfc7636)
- [RFC 6749: The OAuth 2.0 Authorization Framework](https://datatracker.ietf.org/doc/html/rfc6749)
- [RFC 6750: The OAuth 2.0 Authorization Framework - Bearer Token Usage](https://datatracker.ietf.org/doc/html/rfc6750)
- [RFC 9110: HTTP Semantics](https://datatracker.ietf.org/doc/html/rfc9110)
- [RFC 9421: HTTP Message Signatures](https://datatracker.ietf.org/doc/html/rfc9421)
- [RFC 9530: Digest Fields](https://datatracker.ietf.org/doc/html/rfc9530)
- [RFC 9700: Best Current Practice for OAuth 2.0 Security](https://datatracker.ietf.org/doc/html/rfc9700)
- [RFC 6750 section 2.3: URI Query Parameter](https://datatracker.ietf.org/doc/html/rfc6750#section-2.3)
- [CWE-287: Improper Authentication](https://cwe.mitre.org/data/definitions/287.html)
- [CWE-294: Authentication Bypass by Capture-replay](https://cwe.mitre.org/data/definitions/294.html)
- [CWE-307: Improper Restriction of Excessive Authentication Attempts](https://cwe.mitre.org/data/definitions/307.html)
- [CWE-345: Insufficient Verification of Data Authenticity](https://cwe.mitre.org/data/definitions/345.html)
- [CWE-346: Origin Validation Error](https://cwe.mitre.org/data/definitions/346.html)
- [CWE-347: Improper Verification of Cryptographic Signature](https://cwe.mitre.org/data/definitions/347.html)
- [CWE-352: Cross-Site Request Forgery (CSRF)](https://cwe.mitre.org/data/definitions/352.html)
- [CWE-522: Insufficiently Protected Credentials](https://cwe.mitre.org/data/definitions/522.html)
- [CWE-798: Use of Hard-coded Credentials](https://cwe.mitre.org/data/definitions/798.html)
- [CWE-1463: Insufficient Session Timeout Value](https://cwe.mitre.org/data/definitions/1463.html)
- [CWE-1464: Improper Session Invalidation](https://cwe.mitre.org/data/definitions/1464.html)
