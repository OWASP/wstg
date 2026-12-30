# Sensitive Information Sent via Unencrypted Channels

|ID          |
|------------|
|WSTG-CRYP-03|

## Summary

Sensitive data must be protected when it is transmitted through the network. If data is transmitted over HTTPS or encrypted in another way, the protection mechanism must not have limitations or vulnerabilities, as explained in the broader article [Weak Transport Layer Security](01-Weak_Transport_Layer_Security.md) and in other OWASP documentation:

- [A04:2025 Cryptographic Failures](https://owasp.org/Top10/2025/A04_2025-Cryptographic_Failures/).
- [OWASP ASVS - Verification V9](https://github.com/OWASP/ASVS/blob/master/4.0/en/0x17-V9-Communications.md).
- [Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html).

As a rule of thumb, if data must be protected when it is stored, this data must also be protected during transmission. Some examples for sensitive data are:

- Information used in authentication, such as credentials, PINs, session identifiers, tokens, and cookies
- Information protected by laws, regulations, or specific organizational policy, such as credit cards, medical records, and personal data

If the application transmits sensitive information via unencrypted channels such as HTTP, it is considered a security risk. Attackers can take over accounts by [sniffing network traffic](https://community.owasp.org/attacks/Manipulator-in-the-middle_attack). Some examples are Basic authentication which sends authentication credentials in plain-text over HTTP, form based authentication credentials sent via HTTP, or plain-text transmission of any other information considered sensitive due to regulations, laws, organizational policy or application business logic.

Examples for Personal Identifying Information (PII) are:

- Social security numbers
- Bank account numbers
- Passport information
- Healthcare related information
- Medical insurance information
- Student information
- Credit and debit card numbers
- Driver's license and state ID information

## Test Objectives

- Identify sensitive information transmitted through the various channels.
- Assess the privacy and security of the channels used.

## How to Test

Various types of information that must be protected could be transmitted by the application in clear text. To check if this information is transmitted over HTTP instead of HTTPS, capture traffic between a client and web application server that needs credentials. For any message containing sensitive data, verify the exchange occurred using HTTPS. See more information about insecure transmission of credentials [A04:2025 Cryptographic Failures](https://owasp.org/Top10/2025/A04_2025-Cryptographic_Failures/) or [Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html).

### Basic Authentication over HTTP

A typical example is the usage of Basic Authentication over HTTP. When using Basic Authentication, user credentials are encoded rather than encrypted, and are sent as HTTP headers. The example below uses [curl](https://curl.se/) to test for this issue. Note how the application asks for Basic authentication over HTTP rather than HTTPS, so the `Authorization` header the browser sends next carries the Base64-encoded username and password in clear text.

```bash
$ curl -is http://example.com/restricted/
HTTP/1.1 401 Unauthorized
Server: nginx
Date: Tue, 15 Dec 2026 10:00:00 GMT
Content-Type: text/html
Content-Length: 172
Connection: keep-alive
WWW-Authenticate: Basic realm="Restricted Area"

<html>
<head><title>401 Authorization Required</title></head>
<body>
<center><h1>401 Authorization Required</h1></center>
<hr><center>nginx</center>
</body>
</html>
```

### Form-Based Authentication Performed over HTTP

Another typical example is authentication forms which transmit user authentication credentials over HTTP. In the example below, the `action` attribute of the form uses HTTP. It is also possible to see this issue by examining the HTTP traffic with an intercepting proxy.

```html
<form action="http://example.com/login">
    <label for="username">User:</label> <input type="text" id="username" name="username" value=""/><br />
    <label for="password">Password:</label> <input type="password" id="password" name="password" value=""/>
    <input type="submit" value="Login"/>
</form>
```

If forced browsing to an HTTP endpoint is not possible in a browser (for example due to HSTS or cache behavior), request the same endpoint with [curl](https://curl.se/) and inspect the response directly. A properly protected endpoint should immediately return a 3XX response that redirects to an HTTPS URL.

```bash
$ curl -kis -o /dev/null -D - http://example.com/login
HTTP/1.1 301 Moved Permanently
Location: https://example.com/login
```

If the server responds with 200, serves content over HTTP, or redirects to another HTTP endpoint, then sensitive information may still be exposed over unencrypted transport.

### Cookie Containing Session ID Sent over HTTP

The Session ID Cookie must be transmitted over protected channels. If the cookie does not have the [Secure flag](../10-Session_Management/02-Cookies_Attributes.md) set, it is permitted for the application to transmit it unencrypted. Note below that the login is performed over HTTPS, but the cookie is set without the Secure flag, so the browser also sends it in a later request over HTTP.

```http
https://secure.example.com/login

POST /login HTTP/1.1
Host: secure.example.com
[...]
Referer: https://secure.example.com/
Content-Type: application/x-www-form-urlencoded
Content-Length: 188

HTTP/1.1 302 Found
Location: https://secure.example.com/home
Set-Cookie: JSESSIONID=BD99F321233AF69593EDF52B123B5BDA; Path=/; Domain=example.com; HttpOnly; SameSite=Lax
[...]
```

```http
http://example.com/private

GET /private HTTP/1.1
Host: example.com
[...]
Referer: https://secure.example.com/login
Cookie: JSESSIONID=BD99F321233AF69593EDF52B123B5BDA;

HTTP/1.1 200 OK
[...]
```

### Password Reset, Change Password, or Other Account Manipulation over HTTP

If the web application has features that allow a user to change an account or call a different service with credentials, verify all of those interactions use HTTPS. The interactions to test include forms that:

- Allow users to handle a forgotten password or other credentials.
- Allow users to edit credentials.
- Require the user to authenticate with another provider (for example, payment processing).

### Testing Password Sensitive Information in Source Code or Logs

Use one of the following techniques to search for sensitive information.

Check if a password or encryption key is hardcoded in the source code or configuration files.

```bash
grep -r -i -E "pass|pwd|user|guest|admin|crypt|key" ./PathToSearch/
```

Check if logs or source code contain phone number, email address, ID or any other PII. Change the regular expression based on the format of the PII. For example, to find email addresses and US phone numbers:

```bash
grep -r -E "[[:alnum:]._%+-]+@[[:alnum:].-]+\.[[:alpha:]]{2,}" ./PathToSearch/
grep -r -E "\(?[0-9]{3}\)?[-. ][0-9]{3}[-. ][0-9]{4}" ./PathToSearch/
```

## Remediation

Use HTTPS for the whole web site and redirect any HTTP requests to HTTPS.

## Tools

- [curl](https://curl.se/)
- [grep](https://man7.org/linux/man-pages/man1/egrep.1.html)
- [Wireshark](https://www.wireshark.org/)
- [tcpdump](https://www.tcpdump.org/)

## References

- [OWASP Insecure Transport](https://community.owasp.org/vulnerabilities/Insecure_Transport)
- [OWASP HTTP Strict Transport Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Strict_Transport_Security_Cheat_Sheet.html)
- [Let's Encrypt](https://letsencrypt.org)
