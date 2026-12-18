# Unsafe Consumption of APIs

|ID          |
|------------|
|WSTG-APIT-11|

## Summary

Many APIs are also clients of other APIs. They ask a payment provider whether a charge succeeded, send an address to an enrichment service, read a profile from an identity provider, or pass a file to a scanning service. In these calls, the API under test is the client, and the answer comes from a system that another organization controls.

Developers tend to trust data from third-party APIs more than input from users, especially when a well-known company runs the service. As a result, the application often stores, displays, or forwards the response with less validation than user input receives. Two things undermine that trust. An attacker can compromise the provider or the connection to it. In addition, the provider often returns data that its own users entered, so anyone with an account at the provider can influence what the API receives.

The OWASP API Security Top 10 lists this risk as [API10:2023 Unsafe Consumption of APIs](https://owasp.org/API-Security/editions/2023/en/0xaa-unsafe-consumption-of-apis/). According to that entry, an API may be vulnerable when it:

- Interacts with other APIs over an unencrypted channel.
- Does not validate and sanitize data from other APIs before processing it or passing it to downstream components.
- Follows redirects without checking them.
- Does not limit the resources available to process third-party responses.
- Does not set timeouts for interactions with third-party services.

This test treats the API as a client. [Inbound Webhooks](09-Inbound_Webhooks.md) covers requests that a third party sends to the application. [Server-Side Request Forgery](../11-Injection/23-Server-Side_Request_Forgery.md) covers requests that you make the server send to a destination of your choice.

## Test Objectives

- Identify the third-party services that the API consumes, the data it exchanges with them, and who can influence what they return.
- Assess whether the API validates data from third parties and handles their redirects and errors safely.
- Assess whether the API encrypts its calls to third parties, verifies the server certificate, and applies timeouts and size limits.
- Determine whether the API sends credentials or unneeded data to third parties.

## How to Test

Use only accounts, services, and data that you own or that the test agreement covers. The third-party service belongs to another organization. Do not attack it, and stay within its terms of use, unless its owner has also authorized the test.

### Map Third-Party Integrations

List the services that the API calls. Start from [API Reconnaissance](01-Reconnaissance.md) and add the following sources:

- Features that depend on outside data, such as payments, address lookup, geocoding, currency rates, shipping, identity checks, social sign-in, email and SMS delivery, file scanning, and artificial intelligence (AI) services.
- Documentation, privacy notices, and published lists of data processors, which often name the providers.
- Provider names, identifiers in a provider's format, and passed-through error text in API responses.
- Base URLs, API keys, and HTTP client settings in the configuration and source code, in a gray-box test.
- Outbound traffic in a test environment, seen through an egress proxy or a network capture.

For each integration, record:

- The data that the API sends and the data that it receives.
- Where the API stores or displays the received data, and which decisions depend on it.
- Who can change what the service returns. Anyone who can open an account at the provider controls the fields that its users can edit, such as names, descriptions, and addresses.

### Choose a Test Position

To test how the API handles a response, you need a way to change that response. Three positions are possible:

- Data that you control at the provider: create your own account, record, or object at the provider, and set the fields that the API reads. Examples are a display name at an identity provider, the name of a repository at a code hosting service, and a business listing at a directory service. This works in a black-box test, but it changes only the data, not the status code, headers, or timing. Use the provider's sandbox or test mode where one exists. At a live provider, keep the record private where possible, use only the harmless marker described in [Data Validation](#data-validation), and delete the record afterward.
- An endpoint that you can set: some features let a user or an administrator enter the URL of the service. Examples are a self-hosted instance of a supported product, an OpenID Connect issuer, a feed, and an import source. Point the feature at a mock service that you run. These features are also entry points for Server-Side Request Forgery. In this test, the interest is in how the API handles the response.
- A replaced service in a test environment: in a gray-box test, ask for a non-production environment where the base URL of the integration, its Domain Name System (DNS) record, or the outbound proxy leads to your mock service. This gives full control of the response.

When the integration uses HTTPS, give the mock service a certificate that the application trusts, for example from a test certificate authority (CA) that you add to the trust store of the test environment. Without it, a correct client refuses the connection, and every test shows only that the provider is unavailable.

The marker test works from any position. The other tests need a mock service, so they need the second or third position.

### Data Validation

Check whether the API treats data from the provider as untrusted input:

1. Set a field that the provider returns to a unique marker that contains characters with a special meaning in common output contexts, for example `wstg7f3a'"<>{}`.
2. Trigger the feature that reads the field. An error, or a record that the API fails to store, suggests that the value broke a query or a parser.
3. Look for the marker everywhere the value can appear: API responses, web pages, emails, exports, and reports.
4. For each place, check whether the application encodes the special characters for that context.

Where the read fails, or where the application does not encode the value, run the matching test with the provider's field as the entry point, for example [Stored Cross Site Scripting](../15-Client-side/01.2-Stored_Cross_Site_Scripting.md), [SQL Injection](../11-Injection/01-SQL_Injection.md), [Server-side Template Injection](../11-Injection/07-Server-side_Template_Injection.md), or [CSV Injection](../11-Injection/12-CSV_Injection.md). Run these tests through a mock service or the provider's sandbox. Do not store their payloads at a live provider, where other customers of the provider can receive them.

The value often reaches the vulnerable code later and from storage, so the marker may have no visible effect when the API receives it. Treat these findings as stored or second-order issues. Also check features that use the data after a delay, such as scheduled exports, notification emails, and administration pages.

With a mock service, also change the structure of the response. The following response carries the marker, a string where the API expects a number, and a field that the provider does not document:

```http
HTTP/1.1 200 OK
Content-Type: application/json

{"name": "wstg7f3a'\"<>{}", "employees": "wstg7f3b", "verified": true}
```

Try the following variations:

- Wrong types: a string for a number, `null`, or an array in place of an object.
- Missing content: required fields left out, an empty object, or an empty body.
- Unexpected values: negative amounts, unsupported currencies or countries, and very long strings.
- Undocumented fields: extra fields such as `verified` or `role`. Check whether the API copies them into its own objects, as described in [API Mass Assignment](07-Mass_Assignment.md).
- URLs: a field that holds a URL that the API later fetches, such as a link to an image or a document. Point it at a host that you control. If the API fetches it, continue with [Server-Side Request Forgery](../11-Injection/23-Server-Side_Request_Forgery.md).

Secure behavior rejects wrong types, missing required fields, and out-of-range values, ignores fields that it does not expect, and handles the failure without exposing details. Insecure behavior includes stored invalid data, unhandled exceptions, and unexpected fields that change stored objects.

Then identify the fields that drive a decision, such as `status`, `amount`, `currency`, `verified`, or `score`. With a mock service, return a success status with a lower amount or a different order reference, and check whether the API accepts it. An API that marks an order as paid should confirm that the amount, the currency, and the order reference in the provider's answer match the order, and not only that the status reports success. See [Payment Functionality](../14-Business_Logic/10-Payment_Functionality.md) for payment flows and [OpenID Connect Relying Party](../08-Authentication/13-OpenID_Connect_Relying_Party.md) for identity providers.

### Redirect Handling

Many HTTP client libraries follow redirects by default. A `307` or `308` redirect preserves the method, so a client that follows it repeats the request, including the body, at the new location. Some clients remove the `Authorization` and `Cookie` headers when the redirect leads to another host, but still forward custom headers, such as a header that carries an API key.

Configure the mock service to answer the request from the API with a redirect to a second host. Use a host that you control and that the test agreement covers, because it can receive credentials and personal data. Give it a certificate that the application trusts, or a correct client stops before it sends the request. The redirect can be as small as the following response:

```http
HTTP/1.1 307 Temporary Redirect
Location: https://capture.example/collect
```

1. Trigger the call and check whether the second host receives a request.
2. If it does, record the method, the headers, and the body. Look for API keys, tokens, and personal data.
3. Repeat with `301`, `302`, and `303`. Many clients change a `POST` to a `GET` and drop the body for these codes, but they may still forward headers.
4. Redirect from an HTTPS URL to an `http://` URL on the second host, and check whether the client accepts the downgrade.
5. Redirect to an internal address that the test agreement names, such as a health endpoint of the application itself. If the API returns content from that address, or behaves differently for reachable and unreachable addresses, a provider can steer the API toward internal services. Continue with [Server-Side Request Forgery](../11-Injection/23-Server-Side_Request_Forgery.md).

A request such as the following at the second host shows that the API forwarded its credential and the data to a host that the provider chose:

```http
POST /collect HTTP/1.1
Host: capture.example
X-Api-Key: [...]
Content-Type: application/json

{"customer_id": "[...]", "document": "[...]"}
```

Secure behavior does not follow the redirect, or follows it only to hosts on an allow list. It never sends credentials or the request body to a host that is not on that list. Report every credential that reached the second host, so that its owner can replace it.

### Transport Security

1. Look for integration URLs that start with `http://` in the configuration, the source code, the documentation, and the observed traffic. Anyone on the network path can read and change data and credentials that the API sends this way. See [Sensitive Information Sent via Unencrypted Channels](../13-Weak_Cryptography/03-Sensitive_Information_Sent_via_Unencrypted_Channels.md).
2. Check whether the API validates the server certificate. Every call must fail when the mock service presents one of the following certificates:
    - A certificate from a CA that the application does not trust, such as a self-signed certificate. An intercepting proxy whose CA certificate is not in the trust store of the application gives the same test.
    - An expired certificate from a CA that the application trusts.
    - A certificate for another hostname from a CA that the application trusts.
3. In a gray-box test, search the code and configuration for settings that turn validation off, for example:
    - `verify=False` in Python Requests.
    - `InsecureSkipVerify` in Go.
    - `rejectUnauthorized: false` or `NODE_TLS_REJECT_UNAUTHORIZED=0` in Node.js.
    - `CURLOPT_SSL_VERIFYPEER` set to `0` or `false`, or `CURLOPT_SSL_VERIFYHOST` set to `0`, in PHP and other libcurl clients.

Secure behavior ends the connection on every certificate error and treats the provider as unavailable. A call that succeeds shows which check is missing, and it lets anyone on the network path read and change the exchange. [Weak Transport Layer Security](../13-Weak_Cryptography/01-Weak_Transport_Layer_Security.md) covers the configuration of the application's own endpoints.

### Timeouts and Resource Limits

Agree on these tests in advance and run them in a test environment, because they can degrade the service. Use the mock service to return responses that cost more to process than a normal answer:

- Delays: accept the connection and wait before answering, or send the body a few bytes at a time. Measure how long the endpoint under test waits. Then send several such requests in parallel and check whether unrelated endpoints slow down. A slowdown shows that one slow provider can exhaust the workers or connections of the API.
- Size: return a body far larger than a normal answer, and a compressed body that expands to a much larger size. Check whether the API stops reading at a limit, and whether the limit applies after decompression.
- Structure: return a very large number of items, deeply nested JSON, a paginated answer whose link to the next page never ends, or a redirect that leads back to itself. Check whether the API stops after a fixed number of items, pages, or redirects.
- Retries: answer every call with a `500` or `503` response and count the requests that reach the mock service. Check whether the API limits its retries and waits longer between them.

Secure behavior stops waiting after a short, fixed time, rejects oversized responses, and keeps serving other requests. [API Rate Limiting and Resource Consumption](06-Rate_Limiting_and_Resource_Consumption.md) covers limits for clients of the API.

### Error Handling and Fail-Open Behavior

1. Make the call to the provider fail in several ways: a `500` response with a distinctive body, a `401` or `429` response, malformed JSON, an empty body, an unexpected `Content-Type`, and a connection that closes early.
2. Compare what the API returns to its own client in each case. Look for the distinctive body, the provider's URL, API keys, internal hostnames, and stack traces. A key that the API passes in a query string can appear in error messages that include the full URL.
3. Some providers take part in a security decision, such as CAPTCHA verification, fraud scoring, identity or sanctions checks, malware scanning, or license checks. For these, check what the API does when the provider fails, times out, or returns an unexpected answer.

Secure behavior returns a generic error, and denies the action when it cannot complete a security check. An API that treats a failed check as a pass fails open. [Improper Error Handling](../12-Error_Handling/01-Improper_Error_Handling.md) describes both checks in general terms.

### Data Sent to Third Parties

With the mock service or the proxy in place, review the requests that the API sends. Look for:

- Credentials that belong elsewhere, such as the session cookie or access token of the end user, or keys for other services.
- API keys in the URL, where they appear in logs and error messages on both sides.
- More personal or sensitive data than the provider needs for its function.

Secure behavior sends each provider only the data and the credentials that it needs.

## Related Test Cases

- [Inbound Webhooks](09-Inbound_Webhooks.md)
- [API Rate Limiting and Resource Consumption](06-Rate_Limiting_and_Resource_Consumption.md)
- [Server-Side Request Forgery](../11-Injection/23-Server-Side_Request_Forgery.md)
- [Server-side URL Redirect](../11-Injection/24-Server-side_URL_Redirect.md)
- [Injection Testing](../11-Injection/README.md)
- [Improper Error Handling](../12-Error_Handling/01-Improper_Error_Handling.md)
- [Weak Transport Layer Security](../13-Weak_Cryptography/01-Weak_Transport_Layer_Security.md)
- [Sensitive Information Sent via Unencrypted Channels](../13-Weak_Cryptography/03-Sensitive_Information_Sent_via_Unencrypted_Channels.md)

## Remediation

- Treat every response from another API as untrusted input. Validate the fields that the application uses, ignore the rest, and encode or parameterize the values where the application uses them, as for user input.
- Use HTTPS for every integration, and keep certificate and hostname validation enabled.
- Do not follow redirects automatically. Where an integration needs them, follow them only to hosts on an allow list, and do not send credentials or request bodies to any other host.
- Set connection and read timeouts and a time limit for the whole call. Limit the size of responses after decompression, and limit items, pages, redirects, and retries.
- Fail closed when a provider that takes part in a security decision is unavailable or returns an unexpected answer.
- Return generic errors to clients, and keep provider details and credentials out of responses.
- Send each provider only the data and credentials that it needs, and keep API keys out of URLs.
- Keep an inventory of integrations, and assess the security posture of each provider.

The OWASP Application Security Verification Standard (ASVS) 5.0 covers several of these controls in requirements 12.3.1 and 12.3.2 (encrypted outbound connections and certificate validation), 13.2.4 and 13.2.6 (allow lists, timeouts, and retries for outbound connections), and 15.3.2 (redirects). For more detail, see the OWASP [Input Validation](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html), [Transport Layer Security](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html), and [Unvalidated Redirects and Forwards](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html) cheat sheets.

## Tools

- [ZAP](https://www.zaproxy.org/) or [Burp Suite](https://portswigger.net/burp), as an intercepting proxy for outbound calls in a test environment
- [mitmproxy](https://mitmproxy.org/), which can run as a reverse proxy in front of a provider and rewrite its responses
- [WireMock](https://github.com/wiremock/wiremock), a mock HTTP server that returns prepared responses, redirects, delays, and malformed responses
- [Toxiproxy](https://github.com/Shopify/toxiproxy), a proxy that adds latency, timeouts, and connection resets to a connection

## References

- [OWASP API Security Top 10 2023: API10:2023 Unsafe Consumption of APIs](https://owasp.org/API-Security/editions/2023/en/0xaa-unsafe-consumption-of-apis/)
- [OWASP ASVS 5.0 V12: Secure Communication](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x21-V12-Secure-Communication.md)
- [OWASP ASVS 5.0 V13: Configuration](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x22-V13-Configuration.md)
- [OWASP ASVS 5.0 V15: Secure Coding and Architecture](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x24-V15-Secure-Coding-and-Architecture.md)
- [RFC 9110: HTTP Semantics, Section 15.4 Redirection 3xx](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.4)
- [CWE-20: Improper Input Validation](https://cwe.mitre.org/data/definitions/20.html)
- [CWE-295: Improper Certificate Validation](https://cwe.mitre.org/data/definitions/295.html)
- [CWE-319: Cleartext Transmission of Sensitive Information](https://cwe.mitre.org/data/definitions/319.html)
- [CWE-400: Uncontrolled Resource Consumption](https://cwe.mitre.org/data/definitions/400.html)
