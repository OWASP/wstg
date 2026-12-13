# Improper Error Handling

|ID          |
|------------|
|WSTG-ERRH-01|

## Summary

All types of applications, including web applications, web servers, databases, and Application Programming Interfaces (APIs), generate errors for various reasons. Developers often neglect error handling or assume users will not deliberately trigger errors (e.g. sending a string where an integer is expected). When the developer only considers the happy path, they forget all other possible user input the code can receive but cannot handle.

Examples of error output and related symptoms include the following:

- Stack traces
- Network timeouts
- Input mismatch
- Memory dumps
- Debug pages or consoles left enabled in production
- Verbose API, GraphQL, or cloud service error responses

Improper error handling can allow attackers to:

- Identify the APIs the application uses internally.
- Map service integrations by identifying internal systems and frameworks, which can help attackers chain attacks.
- Identify application types and versions.
- Identify filesystem paths, internal hostnames, and secrets (e.g. connection strings, API keys, or prompts) embedded in error output.
- Cause a denial of service by forcing the system into a deadlock or an unhandled exception that crashes the process running it.
- Bypass controls where a certain exception is not restricted by the logic set around the happy path, or where a failed check fails open (e.g. an authorization check that allows access when it throws an exception, see [CWE-636](https://cwe.mitre.org/data/definitions/636.html)).

## Test Objectives

- Identify existing error output.
- Analyze the different types of error output.
- Determine whether errors expose sensitive information or cause the application to fail open.

## How to Test

Errors often seem harmless because they provide diagnostic data and messages that help users understand problems and developers debug them.

Send unexpected data or test edge cases to reveal internal details. The application may instead return a custom error message if developers suppress detailed error output.

### Web Servers

Web applications run on web servers, whether integrated or standalone. Web servers are part of the stack because web applications must handle and parse Hypertext Transfer Protocol (HTTP) requests. Some of the most common web servers and proxies are Nginx, Apache, Internet Information Services (IIS), Caddy, and Envoy. A Content Delivery Network (CDN), Web Application Firewall (WAF), load balancer, or API gateway often sits in front of these components (e.g. Cloudflare, CloudFront, Azure Front Door) that has its own error pages.

Web servers have known error messages and formats. Find examples online, consult the server documentation, or set up a local server and examine its error pages.

To trigger error messages:

- Search for random files and folders that will not be found (404s).
- Try to request existing folders and observe the server behavior (403 responses, a blank page, or a directory listing).
- Try sending a request that breaks the HTTP specifications ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110) for semantics, [RFC 9112](https://www.rfc-editor.org/rfc/rfc9112) for HTTP/1.1 message syntax). Examples include a very large path (414), oversized headers or cookies (431), an oversized body (413), a broken header format, an invalid method, or a changed HTTP version.
    - Even if the application handles errors, malformed HTTP requests may reveal the integrated web server if it handles the request and developers have not overridden its error responses.
    - Compare the error pages returned by each layer (CDN, WAF, proxy, application server) to identify the components in the stack and, in some cases, the origin server behind them.
    - Malformed requests over HTTP/2 and HTTP/3 (e.g. invalid pseudo-headers) and request smuggling or desync probes can also cause a front-end or back-end component to return its own error page.

### Applications

Applications can expose a wide variety of errors, including stack traces, memory dumps, mishandled exceptions, and generic errors. Developers of custom-built applications must account for possible errors, including those from service integrations, or implement a global error-handling mechanism.

To trigger application errors:

1. Identify input points where the application expects data.
2. Analyze expected input types, such as strings, integers, JavaScript Object Notation (JSON), and Extensible Markup Language (XML).
3. Fuzz every input point based on the previous steps to have a more focused test scenario.
   - Fuzzing every input with all possible injections is not the best solution unless you have unlimited testing time and the application can handle that much input.
   - If fuzzing is not an option, select inputs most likely to cause parser errors (e.g. a closing bracket for a JSON body, a large text where only a couple of characters are expected, Carriage Return Line Feed (CRLF) injection with parameters that might be parsed by servers and input validation controls, characters that are invalid in filenames).
   - Fuzz each input type with malformed or junk data because interpreter errors may occur outside the developer's exception handling.
4. Identify the service returning the error, such as a database or standalone service, and refine the fuzzing input list to obtain more information about that service.

Error messages can help map systems, especially those using a microservice architecture. If services do not handle errors consistently, their error messages can reveal which service handles each request and enable more targeted testing of individual services.

> Examine the response type carefully. Applications may return a success status with an error body, hide an error in a 302 response, or use a custom error format.

### Debug Modes and Framework Error Pages

Frameworks and runtimes often ship with detailed error pages, interactive debuggers, or diagnostic endpoints that are meant for development only. Check whether any are reachable in production, for example:

- Django with `DEBUG = True`.
- Flask/Werkzeug interactive debugger.
- Laravel (Ignition) and Symfony debug pages and profilers.
- Spring Boot Actuator endpoints and default error pages that include `trace` or `message` fields.
- Ruby on Rails development error pages.
- ASP.NET developer exception pages.
- Node.js frameworks (e.g. Express, Next.js) running in development mode, which return stack traces by default.

See also [Enumerate Infrastructure and Application Admin Interfaces](../06-Configuration_and_Deployment_Management/04-Enumerate_Infrastructure_and_Application_Admin_Interfaces.md) and [Review Web Page Content for Information Leakage](../05-Information_Gathering/05-Review_Web_Page_Content_for_Information_Leakage.md).

### APIs

APIs often return structured errors that expose more than intended:

- Send malformed JSON, XML, or the wrong `Content-Type`, wrong types, missing required fields, and out-of-range values, and review the structured error body. Many APIs use [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) `application/problem+json`, where `detail` or extension members may leak internals.
- For GraphQL, review the `errors` array, in particular `extensions` (which may contain stack traces) and field suggestions ("Did you mean ...?") that reveal schema details even when introspection is disabled.
- Compare error responses for valid and invalid resources or users to find differences that allow enumeration (see [Account Enumeration and Guessable User Account](../07-Identity_Management/04-Account_Enumeration_and_Guessable_User_Account.md)).

### Cloud Services and Artificial Intelligence-Enabled Applications

- Requests that hit cloud storage, serverless functions, or API gateways directly can return provider-specific XML or JSON errors that reveal bucket names, regions, account identifiers, or function names.
- Applications that call Large Language Model (LLM) services or other Artificial Intelligence (AI) services may return raw provider errors, tool-call failures, or prompt template details when the upstream call fails or the input is malformed. Look for leaked system prompts, API keys, model or provider names, and internal endpoints.

### Fail-Open Behavior

Trigger an error and observe whether security controls still apply. Check whether an authentication, authorization, rate limiting, or validation step is skipped when an exception occurs (e.g. a malformed token, an unavailable backing service, or a timeout), and the request is then processed as if the check had passed.

### Tools

- [ZAP](https://www.zaproxy.org) passive and active scan rules such as [Application Error Disclosure](https://www.zaproxy.org/docs/alerts/90022/), plus its [Fuzzer](https://www.zaproxy.org/docs/desktop/addons/fuzzer/).
- Burp Suite Repeater and Intruder.
- [ffuf](https://github.com/ffuf/ffuf) for fuzzing paths, parameters, and headers.
- [Nuclei](https://github.com/projectdiscovery/nuclei-templates) templates for exposed debug pages and verbose errors.

## Remediation

For remediation, see the [OWASP Top 10 Proactive Controls C3: Validate Input and Handle Exceptions](https://top10proactive.owasp.org/archive/2024/the-top-10/c3-validate-input-and-handle-exceptions/) and the [Error Handling Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html).

## Playgrounds

- [Juice Shop - Error Handling](https://pwning.owasp-juice.shop/companion-guide/latest/part2/security-misconfiguration.html#provoke-an-error-that-is-neither-very-gracefully-nor-consistently-handled)

## References

- [WSTG: Appendix D - Fuzzing](../19-Appendix/D-Fuzzing.md)
- [OWASP Top 10:2025 A10 Mishandling of Exceptional Conditions](https://owasp.org/Top10/2025/A10_2025-Mishandling_of_Exceptional_Conditions/)
- [OWASP Top 10 Proactive Controls (2024) C3: Validate Input and Handle Exceptions](https://top10proactive.owasp.org/archive/2024/the-top-10/c3-validate-input-and-handle-exceptions/)
- [ASVS v5.0 V16: Security Logging and Error Handling](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x25-V16-Security-Logging-and-Error-Handling.md)
- [CWE 209 - Generation of Error Message Containing Sensitive Information](https://cwe.mitre.org/data/definitions/209.html)
- [CWE 636 - Not Failing Securely (Failing Open)](https://cwe.mitre.org/data/definitions/636.html)
- [CWE 728 - Improper Error Handling](https://cwe.mitre.org/data/definitions/728.html)
- [RFC 9457 - Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457)
- [Cheat Sheet Series: Error Handling](https://cheatsheetseries.owasp.org/cheatsheets/Error_Handling_Cheat_Sheet.html)
