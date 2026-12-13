# HTTP Parameter Pollution

|ID          |
|------------|
|WSTG-INJT-18|

## Summary

HTTP Parameter Pollution tests the application's response to receiving multiple HTTP parameters with the same name; for example, if the parameter `username` is included in the GET or POST parameters twice.

Supplying multiple HTTP parameters with the same name may cause an application to interpret values in unanticipated ways. By exploiting these effects, an attacker may be able to bypass input validation, trigger application errors or modify the values of internal variables. As HTTP Parameter Pollution (in short *HPP*) affects a building block of all web technologies, server and client-side attacks exist.

Current HTTP standards do not include guidance on how to interpret multiple input parameters with the same name. For instance, [RFC 3986](https://www.ietf.org/rfc/rfc3986.txt) simply defines the term *Query String* as a series of field-value pairs and [RFC 2396](https://www.ietf.org/rfc/rfc2396.txt) defines classes of reserved and unreserved query string characters. Without a standard in place, web application components handle this edge case in a variety of ways (see the table below for details).

By itself, this is not necessarily an indication of vulnerability. However, if the developer is not aware of the problem, the presence of duplicated parameters may produce an anomalous behavior in the application that can be potentially exploited by an attacker. As often in security, unexpected behaviors are a usual source of weaknesses that could lead to HTTP Parameter Pollution attacks in this case. To better introduce this class of vulnerabilities and the outcome of HPP attacks, it is interesting to analyze some real-life examples that have been discovered in the past.

### Input Validation and Filters Bypass

In 2009, immediately after the publication of the first research on HTTP Parameter Pollution, the technique received attention from the security community as a possible way to bypass web application firewalls.

One of these flaws, affecting *ModSecurity SQL Injection Core Rules*, represents a perfect example of the impedance mismatch between applications and filters. The ModSecurity filter would correctly apply a deny list for the following string: `select 1,2,3 from table`, thus blocking this example URL from being processed by the web server: `/index.aspx?page=select 1,2,3 from table`. However, by exploiting the concatenation of multiple HTTP parameters, an attacker could cause the application server to concatenate the string after the ModSecurity filter already accepted the input. As an example, the URL `/index.aspx?page=select 1&page=2,3 from table` would not trigger the ModSecurity filter, yet the application layer would concatenate the input back into the full malicious string.

Another HPP vulnerability turned out to affect *Apple Cups*, the well-known printing system used by many Unix systems. Exploiting HPP, an attacker could easily trigger a Cross-Site Scripting vulnerability using the following URL: `https://127.0.0.1:631/admin/?kerberos=onmouseover=alert(1)&kerberos`. The application validation checkpoint could be bypassed by adding an extra `kerberos` argument having a valid string (e.g. empty string). As the validation checkpoint would only consider the second occurrence, the first `kerberos` parameter was not properly sanitized before being used to generate dynamic HTML content. Successful exploitation would result in JavaScript code execution under the context of the hosting site.

### Authentication Bypass

An even more critical HPP vulnerability was discovered in *Blogger*, the popular blogging platform. The bug allowed malicious users to take ownership of the victim’s blog by using the following HTTP request (`https://www.blogger.com/add-authors.do`):

```http
POST /add-authors.do HTTP/1.1
[...]

security_token=attackertoken&blogID=attackerblogidvalue&blogID=victimblogidvalue&authorsList=goldshlager19test%40gmail.com(attacker email)&ok=Invite
```

The flaw resided in the authentication mechanism used by the web application, as the security check was performed on the first `blogID` parameter, whereas the actual operation used the second occurrence.

### Expected Behavior by Application Server

How duplicate parameters are handled depends on the framework, server, and how the application reads the value (for example, first value, last value, or the full collection). Treat any table of defaults as a starting point only: verify the actual behavior of the target stack, including reverse proxies, web application firewalls (WAFs), and API gateways that may normalize query strings differently.

Given the URL and query string: `https://example.com/?color=red&color=blue`

| Typical Stack | Common Default Parsing | Example |
|---------------|------------------------|---------|
| ASP.NET / IIS | All occurrences concatenated with a comma | `color=red,blue` |
| ASP.NET Core / Kestrel | All occurrences available (`StringValues`; comma-joined when stringified) | `color=red,blue` |
| PHP (Apache / php-fpm / Nginx) | Last occurrence only | `color=blue` |
| Java Servlet (Tomcat, Jetty, and similar) | First occurrence only | `color=red` |
| Node.js / Express (`req.query`) | All occurrences as an array | `color=['red','blue']` |
| Node.js `URL` API (`URLSearchParams.get()`, not Express `req.query`) | First occurrence only; all with `.getAll()` | `color=red` |
| Python / Django (`request.GET['color']`, `.get()`) | Last occurrence only; all with `.getlist()` | `color=blue` |
| Python / Flask (`request.args['color']`, `.get()`) | First occurrence only; all with `.getlist()` | `color=red` |
| Go (`FormValue()`, `URL.Query().Get()`) | First occurrence only; all in `URL.Query()["color"]` | `color=red` |

A parser that returns an array can also cause type confusion: code that expects a string may skip a check or fail when it receives `['red','blue']`. Some parsers also build arrays or objects from bracket syntax, such as `color[]=red` in PHP, or in Express with the `qs` (extended) query parser, which was the default before Express 5.

Behaviors for other servers and older platforms vary; always confirm on the system under test. Historical research on this topic includes AppSec EU 2009 (Carettoni & di Paola).

## Test Objectives

- Identify the back end and the parsing method used.
- Assess injection points and try bypassing input filters using HPP.

## How to Test

Whether a specific page or API endpoint is vulnerable to HPP will depend on the interaction between multiple components, including the application, the web server, the web application firewall and any middleware. Where these vary for different parts of an application (such as a microservice architecture), this can result in some parts of the application being vulnerable and not others.

As in-depth business logic knowledge is necessary, testing HPP requires manual testing. Automatic tools can only partially assist auditors as they tend to generate too many false positives. In addition, HPP can manifest itself in client-side and server-side components.

### Server-Side HPP

To test for HPP vulnerabilities, identify any form or action that allows user-supplied input. Query string parameters in HTTP GET requests are easy to tweak in the navigation bar of the browser. If the form action submits data via POST, the tester will need to use an intercepting proxy to tamper with the POST data as it is sent to the server. Having identified a particular input parameter to test, one can edit the GET or POST data by intercepting the request, or change the query string after the response page loads. To test for HPP vulnerabilities simply append the same parameter to the GET or POST data but with a different value assigned.

For example: if testing the `search_string` parameter in the query string, the request URL would include that parameter name and value:

```text
https://example.com/?search_string=kittens
```

The particular parameter might be hidden among several other parameters, but the approach is the same; leave the other parameters in place and append the duplicate:

```text
https://example.com/?mode=guest&search_string=kittens&num_results=100
```

Append the same parameter with a different value:

```text
https://example.com/?mode=guest&search_string=kittens&num_results=100&search_string=puppies
```

For JSON-based endpoints, the payload would look like this:

```http
POST /search HTTP/1.1
Host: example.com
Content-Type: application/json

{
  "search_string": "kittens",
  "search_string": "puppies"
}
```

and submit the new request. Duplicate keys in a JSON body are handled by the JSON parser rather than the query string parser; see [JSON Parser Differentials](11-JSON_Parser_Differentials.md).

Analyze the response page to determine which value(s) were parsed. In the above example, the search results may show `kittens`, `puppies`, some combination of both (`kittens,puppies` or `kittens~puppies` or `['kittens','puppies']`), may give an empty result, or error page.

Whether or not this default behavior reveals a potential vulnerability depends on the specific input validation and filtering specific to a particular application. As a general rule: if existing input validation and other security mechanisms are sufficient on single inputs, and if the server assigns only the first or last polluted parameters, then parameter pollution does not reveal a vulnerability. If the duplicate parameters are concatenated, different web application components use different occurrences or testing generates an error, there is an increased likelihood of being able to use parameter pollution to trigger security vulnerabilities.

A more in-depth analysis would require three HTTP requests for each HTTP parameter:

1. Submit an HTTP request containing the standard parameter name and value, and record the HTTP response. For example: `page?par1=val1`
2. Replace the parameter value with a tampered value, submit, and record the HTTP response. For example: `page?par1=HPP_TEST1`
3. Send a new request combining step (1) and (2). Again, save the HTTP response. For example: `page?par1=val1&par1=HPP_TEST1`
4. Compare the responses obtained during all previous steps. If the response from (3) is different from (1) and the response from (3) is also different from (2), there is an impedance mismatch that may be eventually abused to trigger HPP vulnerabilities.

#### Query String and Body Parameters

The same parameter can also be sent in more than one place, for example in the query string and in a `POST` body. Frameworks that merge the two give precedence differently. For a request to `POST /?role=user` with `role=admin` in the body:

- PHP's `$_REQUEST` returns `admin`, with `request_order=GP` as set in the `php.ini` files shipped with PHP. Without it, the order falls back to `variables_order`, which also puts `POST` after `GET`.
- Flask's `request.values` returns `user`.

If one component validates the value from one source and another uses the value from the other, the check can be bypassed. Send the parameter in both places with different values, and observe which one the application uses when it validates the input and when it performs the action.

When a cache and the origin server read duplicate parameters differently, the same technique can also affect cached responses. See [Web Cache Poisoning](../06-Configuration_and_Deployment_Management/14-Web_Cache_Poisoning.md).

Crafting a full exploit from a parameter pollution weakness is beyond the scope of this text. See the references for examples and details.

### Server-Side Parameter Pollution

An application may also copy user input into a request it sends to another service, such as an internal REST API. If the input is placed into that request without encoding, the user controls the structure of the internal request, not just one value in it. The internal request isn't visible to the tester, so its effects have to be inferred from the responses.

Look for inputs that the application is likely to pass on, such as search fields, user and account identifiers, and values the application looks up in another system. Then send URL-encoded control characters in the value. The application decodes them once, so they reach the internal request as syntax:

- `%23` (`#`): for example `name=peter%23x`. If the internal URL is built by string concatenation, everything after `#` becomes a fragment and isn't sent, which can drop parameters the application appends after the input, such as a filter. A result for `peter`, rather than no result or an error about `peter#x`, suggests the request was truncated. Send `#` encoded, because a literal `#` starts the fragment of the tester's own request and never reaches the server.
- `%26` (`&`): for example `name=peter%26x=1` adds a parameter to the internal request. Use parameter names the internal API is likely to accept, such as names seen in other requests, responses, or API documentation, and look for a change in behavior. An injected parameter can also override an existing one, because it is then sent twice and the way the internal API parses duplicate parameters decides which value is used (see the table above):
    - For a parameter the application appends after the input, such as `name=peter%26publicProfile=false`, the injected value comes first, so it wins on stacks that use the first occurrence, such as Flask or Go.
    - For the input's own parameter, such as `name=peter%26name=admin`, the injected value comes last, so it wins on stacks that use the last occurrence, such as PHP or Django. The application may check access for `peter` while the internal API returns `admin`.
- `%2f` with `..`: if the value is placed in a path, such as `/api/users/{name}`, then `name=peter%2f..%2fadmin` is decoded to `peter/../admin` and the internal URL becomes `/api/users/peter/../admin`. Some HTTP clients, such as Node.js `fetch` and Python `requests`, resolve these dot segments before sending the request, so it goes to `/api/users/admin`. Others send them as they are, and a proxy or the internal server may or may not resolve them. This depends on the HTTP client, any intermediaries, and the internal server, so confirm the effect from the responses rather than assuming it. More `..%2f` segments can reach other internal endpoints. This is the server-side counterpart of [Client-side Path Traversal](../15-Client-side/17-Client-side_Path_Traversal.md).
- `"` in JSON bodies: if the value is copied into a JSON body by string formatting, such as `{"name":"INPUT","role":"user"}`, then `peter","is_admin":true,"x":"y` adds an `is_admin` field. A field that the template already contains after the input, such as `role`, ends up in the body twice, and most JSON parsers keep the last occurrence, so the injected value is ignored. See [JSON Parser Differentials](11-JSON_Parser_Differentials.md). If the input is itself sent as JSON, escape the quotes (`\"`) so that they survive the first parser.

Compare each response with the response for a plain value. An error that mentions an unexpected parameter, a result that ignores a filter, or data for a different object all suggest that the input reaches an internal request unencoded.

### Client-Side HPP

Similarly to server-side HPP, manual testing is the only reliable technique to audit web applications in order to detect parameter pollution vulnerabilities affecting client-side components. While in the server-side variant the attacker leverages a vulnerable web application to access protected data or to perform actions that are either not permitted or not supposed to be executed, client-side attacks aim at subverting client-side components and technologies.

To test for HPP client-side vulnerabilities, identify any form or action that allows user input and shows a result of that input back to the user. A search page is ideal, but a login box might not work (as it might not show an invalid username back to the user).

Similarly to server-side HPP, pollute each HTTP parameter with `%26HPP_TEST` and look for URL-decoded occurrences of the user-supplied payload, such as:

- `&HPP_TEST`
- `&amp;HPP_TEST`

In particular, pay attention to responses having HPP vectors within `data`, `src`, `href` attributes or form actions. Again, whether or not this default behavior reveals a potential vulnerability depends on the specific input validation, filtering, and application business logic. This can also affect query string parameters used in `XMLHttpRequest` (XHR), `fetch`, and runtime attribute creation.

## Remediation

- Read each parameter from one explicit source, such as the query string or the body, rather than from a merged collection.
- Where a single value is expected, reject requests that contain the parameter more than once, or that contain an array or object instead of a string.
- Validate the same value that is later used, after any parsing and decoding.
- Make sure that proxies, web application firewalls, and the application parse duplicate parameters in the same way.
- Encode user input when building query strings and paths for requests to other services, using the URL and parameter builders of the HTTP client rather than string concatenation, and build JSON bodies with a serializer.

## Tools

- [ZAP Passive/Active Scanners](https://www.zaproxy.org)
- [Burp Suite](https://portswigger.net/burp), to repeat parameters and compare how each layer handles them
- [Param Miner](https://github.com/PortSwigger/param-miner), a Burp Suite extension that guesses hidden parameters, including in JSON bodies
- [Arjun](https://github.com/s0md3v/Arjun), a command-line tool that discovers hidden HTTP parameters

## References

### Whitepapers

- [HTTP Parameter Pollution - Luca Carettoni, Stefano di Paola](https://www.acunetix.com/websitesecurity/HTTP-Parameter-Pollution-WhitePaper.pdf)
- [Client-side HTTP Parameter Pollution Example (Yahoo! Classic Mail flaw) - Stefano di Paola](https://blog.mindedsecurity.com/2009/05/client-side-http-parameter-pollution.html)
- [How to Detect HTTP Parameter Pollution Attacks - Chrysostomos Daniel](https://www.acunetix.com/blog/whitepaper-http-parameter-pollution/)
- [CAPEC-460: HTTP Parameter Pollution (HPP) - Evgeny Lebanidze](https://capec.mitre.org/data/definitions/460.html)
- [Automated Discovery of Parameter Pollution Vulnerabilities in Web Applications - Marco Balduzzi, Carmen Torrano Gimenez, Davide Balzarotti, Engin Kirda](https://s3.eurecom.fr/docs/ndss11_hpp.pdf)
- [Server-side parameter pollution - PortSwigger Web Security Academy](https://portswigger.net/web-security/api-testing/server-side-parameter-pollution)
