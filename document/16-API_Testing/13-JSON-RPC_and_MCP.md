# JSON-RPC and HTTP-Based MCP Endpoints

|ID          |
|------------|
|WSTG-APIT-13|

## Summary

[JSON-RPC 2.0](https://www.jsonrpc.org/specification) is a lightweight remote procedure call protocol. A client sends a JSON object that names a `method` and its `params`, and the server replies with a JSON object that holds either a `result` or an `error`. The protocol is transport-agnostic, but web applications and developer tools commonly expose it over HTTP, with a single endpoint such as `/rpc` or `/api` that handles every method through `POST` requests.

The Model Context Protocol (MCP) builds on JSON-RPC 2.0. It lets applications give a large language model access to tools, resources, and prompts. MCP servers are increasingly reachable over HTTP, through the Streamable HTTP transport, and often run on a developer's own machine bound to `localhost`. This page covers the protocol and transport layer of these APIs. It does not cover model-level issues such as prompt injection, which belong to the [OWASP AI Testing Guide](https://owasp.org/projects/ai-testing-guide).

A JSON-RPC or MCP endpoint is exposed to the same flaws as any other API, such as broken authorization and injection. What changes is how a tester finds the methods, builds requests, and reads responses. A few weaknesses come from the protocol itself:

- A single endpoint and a uniform `200 OK` envelope hide the real outcome of a call, so error-based scanning and authorization checks need to read the JSON body, not the HTTP status.
- Implementations disagree on how they handle a malformed request, an unexpected protocol version, or a batch, and some leak internal details in the `error` object.
- Local MCP servers are reachable from the browser, so a missing `Origin` check exposes them to DNS rebinding.

## Test Objectives

- Identify JSON-RPC and MCP endpoints and recover the available methods.
- Assess whether authentication and authorization are enforced for every method.
- Determine how the endpoint handles malformed requests, unexpected versions, and batches.
- Assess the transport controls of HTTP-based MCP servers, such as version handling, header validation, and origin checks.

## How to Test

### Identify the Endpoint and Methods

Look for the following when mapping the application, as described in [API Reconnaissance](01-Reconnaissance.md):

- `POST` requests whose body is a JSON object with a `jsonrpc` member set to `"2.0"` and a `method` member, often to a single path such as `/rpc`, `/api`, or `/jsonrpc`.
- Responses with a `result` or `error` member and a matching `id`.
- For MCP, a Streamable HTTP endpoint (commonly `/mcp`), a legacy Server-Sent Events endpoint (`/sse`), or an `MCP-Protocol-Version` header. The metadata document `/.well-known/oauth-protected-resource` points to the authorization server when the endpoint uses OAuth.

JSON-RPC has no built-in discovery, so recover the method names from the client code, API documentation, or an interface description such as an [OpenRPC](https://open-rpc.org/) document. MCP separates protocol discovery from listing exposed capabilities. Discover the server's protocol versions, capabilities, and protocol methods first: from protocol version 2026-07-28, a server must implement `server/discover`, which returns its supported versions, capabilities, and identity in a single call, while older revisions return capabilities during the `initialize` handshake. Separately enumerate the server's exposed tools, resources, and prompts with `tools/list`, `resources/list`, and `prompts/list`; these methods do not list arbitrary JSON-RPC methods. Record every method, tool, resource, and prompt, including those the client never calls.

### Read the Response Envelope, Not the Status Code

A JSON-RPC server returns the outcome of a call inside the JSON body and commonly answers every request, including a failed one, with `200 OK`. A method that is not found, parameters that are rejected, and a successful call can all share the same status code. Base your conclusions on the `result` and `error` members:

```bash
curl -sS -X POST -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"getProfile","params":{"id":1},"id":1}' \
  https://api.example.com/rpc
```

A successful response carries a `result`. An `error` object carries a numeric `code`: the protocol reserves `-32700` for a parse error, `-32600` for an invalid request, `-32601` for a method that is not found, `-32602` for invalid parameters, and `-32603` for an internal error. In generic JSON-RPC 2.0, the range `-32000` to `-32099` is reserved for implementation-defined server errors. This range does not apply unchanged to MCP: the 2026-07-28 MCP specification treats `-32000` to `-32019` as legacy and reserves `-32020` to `-32099` exclusively for protocol-defined errors such as `-32020` (`HeaderMismatch`) and `-32022` (`UnsupportedProtocolVersion`). Use these codes to tell outcomes apart when the status code does not.

### Authentication and Authorization

Because one endpoint serves every method, access control has to be applied per method, and often per object. Test every method found earlier, not only the ones the client uses:

- Call each method without credentials, with an expired token, and with a token of a low-privileged user.
- Change object identifiers in `params` to test object level authorization, as described in [Broken Object Level Authorization](02-Broken_Object_Level_Authorization.md). Call administrative or internal methods as a normal user, as described in [Broken Function Level Authorization](04-Broken_Function_Level_Authorization.md).
- Supply parameters the client never sets, such as `role` or `owner_id`, to test mass assignment, as described in [Mass Assignment](07-Mass_Assignment.md).
- Some servers map the `method` string directly to a class and a function. Every public function of the service layer is then callable, including functions that only the web pages should use, and the checks in the web controller do not run. When a known method has a structured name, such as `app.users.getUser`, try the other functions of the same service. Check whether a function takes from `params` a value that the web page takes from the session. In [CVE-2026-76647](https://vokecyber.com/research/leantime-jsonrpc-editown-account-takeover), for example, the web page for editing a profile took the user identifier from the session, but the same function accepted any identifier over JSON-RPC. Any signed-in user could then reset the password of another user.
- Where a method fetches a URL that the caller supplies, test for [Server-Side Request Forgery](../11-Injection/23-Server-Side_Request_Forgery.md).

### Malformed Requests and Version Handling

The protocol is specific about several points, and implementations do not always follow it. A mismatch can reveal the library in use, help with bypasses, or leak internal details:

- Version: the `jsonrpc` member must be exactly `"2.0"`. Send `"1.0"`, a missing member, or another value, and check whether the server rejects it with `-32600` or processes the call anyway.
- Parameters: send a by-position array where the method expects a by-name object, and the reverse, then an unknown member and a missing required member. A strict server answers with `-32602`; a lenient one may map the values anyway, or run the method with default or empty values, and return a misleading result.
- Notifications: in generic JSON-RPC 2.0, a request without an `id` is a notification, and the server must not return a JSON-RPC response for it. Over HTTP the server still answers, typically with an empty body or `202 Accepted`. Test whether a state-changing method can be called as a notification with no response object to correlate. This generic notification test does not apply to MCP's core Streamable HTTP methods: revision 2026-07-28 defines no core client-to-server notifications over Streamable HTTP (closing the response stream cancels a request instead of sending `notifications/cancelled`, which is used only over `stdio`, and `notifications/initialized` was removed with the handshake). At the transport layer, Streamable HTTP still defines `202 Accepted` with no body if a server accepts a notification `POST` and requires an HTTP error such as `400 Bad Request` when it cannot accept one.
- Error contents: read the `message` and `data` members of an error. Some libraries place an exception type, a stack trace, or a database message in `data`. See [Improper Error Handling](../12-Error_Handling/01-Improper_Error_Handling.md).

### Batch Requests

JSON-RPC lets a client send an array of request objects in one HTTP request, and the server processes them together. Batches raise two concerns:

- Resource consumption: a large batch multiplies the work of a single HTTP request and can bypass a rate limit that counts requests rather than operations. Measure the baseline limit with individual requests first, then send an equivalent number of calls in a single batch under the same time window and compare how many operations succeed and how much work the server performs. Account for burst allowances and limits enforced at multiple layers before concluding that the limiter counts only HTTP requests. See [Rate Limiting and Resource Consumption](06-Rate_Limiting_and_Resource_Consumption.md). Check also whether a batch can repeat an expensive or sensitive method many times.
- Handling: send an empty array and an array with one invalid value. The server should answer an empty array with a single `-32600` error, and should return one response object per non-notification request in the batch.

Note that MCP removed batch support in its 2025-06-18 revision, while plain JSON-RPC 2.0 keeps it. An MCP server that still accepts a batch is running, or tolerating, an older protocol version.

### MCP Transport Controls

For an HTTP-based MCP server, test the transport layer in addition to the method-level checks above.

Identify the protocol version first, because the checks that apply depend on it. The 2026-07-28 revision removed the `initialize` handshake and the `Mcp-Session-Id` header, added the `server/discover` method, and introduced standard request headers. A server may support several versions at once, so test each one it accepts rather than assuming a single version.

- Header and body consistency: the 2026-07-28 Streamable HTTP transport requires `MCP-Protocol-Version` on every `POST` request, matching `io.modelcontextprotocol/protocolVersion` in the request body's `_meta`, along with an `Mcp-Method` header and an `Mcp-Name` header on calls such as `tools/call` that match the request body. A gateway or filter may route or authorize on these headers while the server acts on the body, similar to SOAPAction spoofing, where a gateway filters on the `SOAPAction` HTTP header while the service acts on the message body. Test `MCP-Protocol-Version` with a missing header, an unsupported version, and a value that differs from the body's `_meta`. Also send an `Mcp-Method` or `Mcp-Name` header that names an allowed method or tool with a body that names a restricted one, and the reverse. Confirm that the server rejects missing or mismatched headers with `400 Bad Request` and a JSON-RPC `-32020` `HeaderMismatch` error, and rejects unsupported protocol versions with `400 Bad Request` and `-32022` `UnsupportedProtocolVersion` rather than falling back silently.
- Origin validation: the transport requires a server to validate the `Origin` header and reject an invalid one with `403 Forbidden`. A local MCP server that skips this check can be reached by a web page in the victim's browser. Combined with a hostname that re-resolves to `127.0.0.1`, this enables [DNS Rebinding](../15-Client-side/19-DNS_Rebinding.md) against the server. Send an unexpected `Origin` and confirm the server refuses it.
- Session binding, where sessions exist: on a version that uses `Mcp-Session-Id`, check that the identifier is unpredictable and bound to the authenticated client, so that another client cannot reuse it.

## Remediation

- Enforce authentication and authorization for every method and every object a request refers to, not only for the endpoint as a whole.
- Expose methods through an explicit allowlist. Do not map the `method` string to any public class or function.
- Take the identity of the caller from the authenticated session or token, not from `params`. Enforce authorization in the dispatcher or the service layer, because checks in a web controller do not run for RPC calls.
- Validate each request against the protocol: require `jsonrpc` to be `"2.0"`, check parameter names and types, and return the standard error codes. Keep error messages generic and do not place internal details in the `error` object.
- Cap the number of requests in a batch and the total work it can trigger, and apply rate limits per operation rather than per HTTP request.
- For HTTP-based MCP servers, validate the `Origin` header, bind the server to `localhost` when it is only for local use, require and check the standard request headers on versions that define them, and follow the [MCP security best practices](https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices).

## Tools

- [curl](https://curl.se/) and [Postman](https://www.postman.com/), to craft JSON-RPC requests by hand.
- [Burp Suite](https://portswigger.net/burp) and [ZAP](https://www.zaproxy.org/), to intercept, edit, and replay requests.
- [MCP Inspector](https://github.com/modelcontextprotocol/inspector), to connect to an MCP server and list its tools, resources, and prompts.

## References

- [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification)
- [OpenRPC Specification](https://spec.open-rpc.org/)
- [Model Context Protocol: Specification](https://modelcontextprotocol.io/specification/2026-07-28)
- [Model Context Protocol: Streamable HTTP Transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)
- [Model Context Protocol: Security Best Practices](https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices)
- [OWASP API Security Top 10 2023](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)
