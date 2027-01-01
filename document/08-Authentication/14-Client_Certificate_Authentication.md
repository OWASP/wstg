# Client Certificate Authentication

|ID          |
|------------|
|WSTG-ATHN-14|

## Summary

Transport Layer Security (TLS) can authenticate the client as well as the server. This is client certificate authentication, also called mutual TLS (mTLS). The server requests a certificate. The client sends an X.509 certificate and proves that it holds the matching private key. The server validates the certificate against the certificate authorities (CAs) that it trusts, and the application maps the certificate to a user, a tenant, or a service.

The mechanism is common in partner APIs, calls between internal services, smartcard login, and administrative interfaces. OAuth 2.0 uses it to authenticate clients and to bind access tokens to a certificate ([RFC 8705](https://datatracker.ietf.org/doc/html/rfc8705)).

The tests on this page do not target the cryptography. They cover weaknesses in five areas around it:

- Requirement: a hostname, port, or path that reaches the application does not require a certificate.
- Validation: the server accepts a certificate that is expired, revoked, issued for another purpose, or issued by a CA that it should not trust.
- Mapping: the application derives the identity from the certificate in a way that lets one certificate holder act as another.
- Forwarding: TLS ends at a load balancer, reverse proxy, or API gateway (the proxy on this page). The proxy passes the certificate details to the application in an HTTP header, and a client can send the same header.
- Related mechanisms: a session, a token, a fallback login method, or enrollment (the process that issues certificates) is weaker than the certificate.

This page covers how the server authenticates the client. For the server's own certificate, protocol versions, and cipher suites, see [Weak Transport Layer Security](../13-Weak_Cryptography/01-Weak_Transport_Layer_Security.md). For certificates as one factor among several, see [Multi-Factor Authentication (MFA)](10-Multi-Factor_Authentication.md).

## Test Objectives

- Identify where the server requests a client certificate, and verify that every route to the application requires it and that a certificate accepted for one hostname gives no access to another.
- Verify that the server or the application rejects certificates that are expired, revoked, issued for another purpose, or issued by a CA that it should not trust.
- Verify that a certificate holder cannot act as another user, tenant, or service, gain rights from certificate fields, or keep access after the organization disables the account.
- Verify that a client cannot forge the certificate details that a proxy forwards in HTTP headers.
- Verify that sessions, tokens, enrollment, shared certificates, and fallback login methods do not weaken the assurance that the certificate provides.

## How to Test

Use two test identities, A and B, each with a valid client certificate. Where possible, put them in different tenants or roles. Do not use the names of real users or customers in test certificates or forged headers. Some tests need certificates that only the organization can issue, such as an expired or a revoked certificate. Request them when you plan the test, in the name of a test identity that has access, so that a rejection can only come from the certificate.

You cannot undo some tests. A revoked certificate stays revoked, and an enrollment test that succeeds leaves you with a valid certificate that you should not hold. Agree on these tests with the organization, and run the revocation test last or with a third identity. When the test ends, ask the organization to revoke every certificate that you obtained and to remove any CA that you registered.

The commands on this page use OpenSSL 3 and a curl build that uses OpenSSL. Check with `openssl version` and `curl --version`. The `openssl` and `curl` commands that ship with macOS use LibreSSL. This `openssl` lacks some of the options and can omit the CA names that a TLS 1.3 server sent, and this `curl` cannot present a certificate that a TLS 1.3 server requests after the handshake.

The commands expect certificates and keys in PEM format, and `openssl pkcs12` converts a PKCS #12 file. If a client certificate comes with intermediate certificates, curl sends them when they follow it in the same file, and `openssl s_client` needs them in a separate file, given with `-cert_chain`. An intercepting proxy that presents a client certificate adds it to every request, including the tests that must run without one.

Before each test that presents another certificate or none, send the same request with the valid certificate of identity A and every other credential that it needs, such as a token, and confirm that it succeeds. Then change or remove only the certificate. Otherwise, an error that has another cause looks like a pass.

### Identify the Certificate Request

A server that requests a client certificate sends a `CertificateRequest` message. With the `-msg` option, OpenSSL shows the message and prints the CA names that the server sent with it:

```bash
openssl s_client -connect api.example.com:443 -servername api.example.com -msg
```

The relevant part of the output is:

```text
[...]
<<< TLS 1.3, Handshake [length 0072], CertificateRequest
[...]
Acceptable client certificate CA names
O=Example Corp, CN=Example Client CA
[...]
```

Repeat this for every hostname and port in scope. Keep the following points in mind:

- The CA names are only a hint that helps the client to choose a certificate ([RFC 9846 Section 4.3.4](https://datatracker.ietf.org/doc/html/rfc9846#section-4.3.4)). A server can trust CAs that it does not name, such as those set with [`ssl_trusted_certificate`](https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_trusted_certificate) in Nginx. Only the validation tests show what the server accepts.
- OpenSSL prints `No client certificate CA names sent` both when the server requested a certificate without names and when it requested no certificate. The `CertificateRequest` line shows which.
- If the list names public CAs, the server probably accepts any certificate that those CAs issue for client authentication, so the mapping tests matter more.

Some servers request the certificate only when the client requests a protected path. To see this, send a request for the path through OpenSSL:

```bash
printf 'GET /v1/accounts HTTP/1.1\r\nHost: api.example.com\r\nConnection: close\r\n\r\n' | openssl s_client -connect api.example.com:443 -servername api.example.com -msg -prexit -ign_eof -enable_pha
```

Here, `-prexit` prints the session details again when the connection closes, `-ign_eof` keeps the connection open for the response, and `-enable_pha` lets a TLS 1.3 server request the certificate after the handshake.

### Test the Certificate Requirement

Request each protected resource without a certificate, on a new connection:

```bash
curl -v https://api.example.com/v1/accounts
```

A server that requires the certificate usually closes the connection with an alert or returns an HTTP error. Typical alerts are `certificate_required` in TLS 1.3 and `handshake_failure` in TLS 1.2. The `TLS alert` line of `curl -v` can show the first as `unknown (628)`. In TLS 1.3, the client completes the handshake before the server has checked the certificate. Tools therefore report an established connection first, and show the alert only when they read the response. For every test on this page, judge the result by the response to the request, not by the handshake summary.

A response with protected data, or a protected action that succeeds, is a finding. Use read-only requests or actions on test data. If the server returns only public content, the certificate is optional on that route. [RFC 9846 Section 4.5.1.3](https://datatracker.ietf.org/doc/html/rfc9846#section-4.5.1.3) permits this, and the application then has to enforce authentication itself.

Repeat the request on every route that can reach the application:

- Other hostnames and ports, older API versions, and paths that administrators often exclude from authentication, such as health, metrics, and documentation endpoints.
- The back end behind the proxy, if you can reach it directly.
- Each HTTP version and TLS version that the server offers. In curl, the options are `--http1.1`, `--http2`, `--http3-only`, `--tls-max 1.2`, and `--tlsv1.3`.

Where only some paths require the certificate, HTTP/2 and HTTP/3 need special handling, because neither lets the server request a certificate in response to a request ([RFC 9113 Section 9.2](https://datatracker.ietf.org/doc/html/rfc9113#section-9.2), [RFC 9001 Section 4.4](https://datatracker.ietf.org/doc/html/rfc9001#section-4.4)). A server can instead ask the client to repeat the request over HTTP/1.1, and curl then does so by itself. Add `-w '%{http_version}\n'` to see which version carried the response. Also request a protected path on a connection that has already served a public one, which curl does when you give both URLs in one command. This handling has failed before in Apache HTTP Server ([CVE-2016-4979](https://httpd.apache.org/security/vulnerabilities_24.html#CVE-2016-4979) and [CVE-2026-106165](https://httpd.apache.org/security/vulnerabilities_24.html#CVE-2026-106165)). The second flaw needs concurrent requests and can also cause a denial of service, so compare the server version with the advisory and do not try to reproduce it on a production system.

### Test Certificate Checks Across Hostnames

When several hostnames share one IP address but have different certificate rules, test whether the server applies the result for one hostname to another. You need a first hostname that accepts your certificate or does not require one, and a second hostname that should not give you access. Before you start, confirm that the second hostname rejects you when you request it directly.

First, name one hostname in the TLS handshake and the other in the request. In the following command, curl takes the TLS server name from the URL and the HTTP host from the `Host` header:

```bash
curl --cert client-a.crt --key client-a.key https://partner.example.com/v1/accounts -H "Host: admin.example.com"
```

The server must not return protected content of the second hostname. An error such as `421 Misdirected Request` ([RFC 9110 Section 15.5.20](https://datatracker.ietf.org/doc/html/rfc9110#section-15.5.20)) passes the test, and so does a response from the first hostname. Repeat the request with no server name in the handshake, because some servers compare the two names only when the client sent one. When the URL holds an IP address, curl sends no server name, and it needs `-k` because the server certificate does not match the address:

```bash
curl -k --cert client-a.crt --key client-a.key https://203.0.113.10/v1/accounts -H "Host: admin.example.com"
```

Second, resume a TLS session on the other hostname. This test needs a first hostname that accepts your certificate. A resumed session does not repeat certificate authentication, and the server normally reuses the identity that it stored with the session. Save a session on the first hostname, then offer it to the second hostname without a certificate:

```bash
printf 'GET / HTTP/1.1\r\nHost: partner.example.com\r\nConnection: close\r\n\r\n' | openssl s_client -connect 203.0.113.10:443 -servername partner.example.com -cert client-a.crt -key client-a.key -sess_out session.pem -ign_eof
printf 'GET /v1/accounts HTTP/1.1\r\nHost: admin.example.com\r\nConnection: close\r\n\r\n' | openssl s_client -connect 203.0.113.10:443 -servername admin.example.com -sess_in session.pem -ign_eof
```

Run both commands once with `-tls1_2` and once with `-tls1_3`. If the output of the second command has a line that starts with `New`, or an alert, the server did not resume the session. If it has a line that starts with `Reused` and the response has protected content, you have bypassed the certificate check of the second hostname. For TLS 1.2, [RFC 6066 Section 3](https://datatracker.ietf.org/doc/html/rfc6066#section-3) forbids resumption under a different server name, but implementations have not applied the rule consistently. TLS 1.3 has no such rule for the server ([RFC 9846 Section 4.3.11](https://datatracker.ietf.org/doc/html/rfc9846#section-4.3.11)), so the server software must make the check itself. Nginx ([CVE-2025-23419](https://mailman.nginx.org/pipermail/nginx-announce/2025/NYEUJX7NCBCGJGXDFVXNMAAMJDFSE45G.html)) and Apache HTTP Server ([CVE-2025-23048](https://httpd.apache.org/security/vulnerabilities_24.html#CVE-2025-23048)) have both had this weakness.

### Test Certificate Validation

Present each of the following certificates and request a protected resource. The server must not treat any of them as an authenticated client.

| Certificate to present | What the server must check |
|------------------------|----------------------------|
| Self-signed, with the names of identity B | The chain to a trusted CA |
| Issued by a CA that you create with the same name as a trusted CA | The key of the CA, not only its name |
| Signed with the key of identity A, with the certificate of identity A sent as an intermediate | The basic constraints: only a CA certificate can issue certificates ([RFC 5280 Section 4.2.1.9](https://datatracker.ietf.org/doc/html/rfc5280#section-4.2.1.9)) |
| Expired | The validity period |
| Revoked | The revocation status |
| Issued by a trusted CA, with an extended key usage that allows only another purpose, such as server authentication | The extended key usage ([RFC 5280 Section 4.2.1.12](https://datatracker.ietf.org/doc/html/rfc5280#section-4.2.1.12)) |
| Issued by a CA that the organization uses for another environment, tenant, or purpose | The list of trusted CAs: only the intended CAs |

You can create the first three yourself. For example, these commands create and present a self-signed certificate:

```bash
openssl req -x509 -newkey rsa:2048 -nodes -keyout test.key -out test.crt -days 1 -subj "/O=Example Corp/CN=identity-b"
curl -v --cert test.crt --key test.key https://api.example.com/v1/accounts
```

For the second, create a CA with the issuer name that the certificate of identity A shows (`openssl x509 -in client-a.crt -noout -issuer`). For the third, you need the private key of identity A as a file. Create a certificate signing request (CSR) for identity B, sign it with that key, and put the new certificate and the certificate of identity A in one file. Also append any intermediate certificates that identity A normally sends, or the server rejects the chain for another reason:

```bash
openssl req -newkey rsa:2048 -nodes -keyout forged.key -out forged.csr -subj "/O=Example Corp/CN=identity-b"
openssl x509 -req -in forged.csr -CA client-a.crt -CAkey client-a.key -set_serial 1 -out forged.crt -days 1
cat forged.crt client-a.crt > chain.crt
curl -v --cert chain.crt --key forged.key https://api.example.com/v1/accounts
```

Copy into these certificates every value that could identify identity B: the subject, any subject alternative name, and the serial number (`openssl x509 -in client-b.crt -noout -subject -serial -ext subjectAltName` prints them). OpenSSL prints the serial number in hexadecimal, so put `0x` before the printed value, as in `-set_serial 0x4F2A10`. Add a subject alternative name with the `-addext` option of `openssl req`, and with `-copy_extensions copy` when you sign the CSR.

In the output of `curl -v`, a `Request CERT` line shows that the server requested a certificate, and an outgoing (`OUT`) `CERT verify` line shows that curl sent one. Read the `TLS alert` line for the result, because the final error message of curl can describe the rejection as a problem with the server certificate.

The other certificates come from the organization. A server usually rejects the certificates in the table with an alert, such as `unknown_ca`, `certificate_expired`, `certificate_revoked`, or `unsupported_certificate` ([RFC 9846 Section 6.2](https://datatracker.ietf.org/doc/html/rfc9846#section-6.2)), or with an HTTP error. Protected content is a finding.

Many products, such as Nginx ([`ssl_crl`](https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_crl), [`ssl_ocsp`](https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_ocsp)) and Apache HTTP Server ([`SSLCARevocationCheck`](https://httpd.apache.org/docs/2.4/mod/mod_ssl.html#sslcarevocationcheck)), check revocation only when an administrator enables it. Google Cloud Application Load Balancers [do not check it at all](https://docs.cloud.google.com/load-balancing/docs/mtls). Before you judge the result, check that the CA has published the revocation, for example in its certificate revocation list (CRL). Then ask how and when the server loads revocation data, and repeat the test after that time. Where the organization has decided not to check revocation, assess what limits the exposure instead, such as a short certificate lifetime.

Some deployments let a request through even when no trusted CA issued the certificate: [`ssl_verify_client optional_no_ca`](https://nginx.org/en/docs/http/ngx_http_ssl_module.html#ssl_verify_client) in Nginx, [`SSLVerifyClient optional_no_ca`](https://httpd.apache.org/docs/2.4/mod/mod_ssl.html#sslverifyclient) in Apache HTTP Server, passthrough mode on an [AWS Application Load Balancer](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/mutual-authentication.html), [Azure App Service](https://learn.microsoft.com/en-us/azure/app-service/app-service-web-configure-tls-mutual-auth), and `ALLOW_INVALID_OR_MISSING_CLIENT_CERT` on Google Cloud Application Load Balancers. The application then has to validate the certificate itself, or check the validation result that the server passes on. An application that reads only the subject accepts the first certificate in the table, and one that also compares the issuer name still accepts the second.

### Test the Mapping from Certificate to Identity

Find out which part of the certificate identifies the client. It can be one of these:

- The subject distinguished name (DN).
- The common name (CN).
- A subject alternative name, such as an email address or a hostname.
- The serial number.
- A fingerprint of the whole certificate, registered in advance.

Then run these tests:

- Present the certificate of identity A and request the resources of identity B. To do this, change the identifiers in the request, such as a username, an account or tenant ID, or an OAuth `client_id`. The application must reject the request. For an OAuth `client_id`, [RFC 8705 Section 2](https://datatracker.ietf.org/doc/html/rfc8705#section-2) requires this of the authorization server. [Insecure Direct Object References](../09-Authorization/04-Insecure_Direct_Object_References.md) describes the technique.
- If the server trusts more than one CA, or if tenants register their own CA, present a certificate that has the names of identity B but comes from a different trusted CA. A CA that you create for the test and register in a tenant that you control is one example. Different CAs can issue certificates with the same subject ([RFC 8705 Section 7.4](https://datatracker.ietf.org/doc/html/rfc8705#section-7.4)), so the application must not accept the certificate as identity B.
- Check how the application compares names, and which fields grant rights. A substring or pattern match on the DN can let a certificate for one identity match the record of another, and some applications take a role or tenant from a field such as the organizational unit. To test this, you need a certificate with a similar name or with such a field, from a CA that you control or from the enrollment test below. The application must not treat a name that is only similar to that of identity B as identity B.
- Ask the organization to disable the account of identity A while its certificate remains valid, then present the certificate. The application must reject it. Ask the organization to enable the account again before you continue.

### Test Forwarded Certificate Headers

[Map Application Architecture](../05-Information_Gathering/09-Map_Application_Architecture.md) helps to find a proxy that ends TLS in front of the application. Common names for the headers that carry the certificate details to the back end are:

- `Client-Cert` and `Client-Cert-Chain` ([RFC 9440](https://datatracker.ietf.org/doc/html/rfc9440)).
- `x-forwarded-client-cert` ([Envoy](https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_conn_man/headers#x-forwarded-client-cert)).
- `X-Amzn-Mtls-Clientcert` and related headers (AWS Application Load Balancer).
- `X-ARR-ClientCert` (Azure App Service).
- Names that the administrator chooses, such as `X-SSL-Client-Verify` and `X-SSL-Client-S-DN`, on Nginx, Apache HTTP Server, and Google Cloud Application Load Balancers.

Ask the organization which headers are in use. If you have to guess the names, list in the report the names that you tried, because a test with guessed names does not show that a client cannot forge the headers. Then send the headers yourself, with values that describe identity B:

```http
GET /v1/accounts HTTP/1.1
Host: api.example.com
X-SSL-Client-Verify: SUCCESS
X-SSL-Client-S-DN: CN=identity-b,O=Example Corp
```

In a header that carries a whole certificate, send the certificate of identity B itself. A certificate is not secret, and a header does not prove that the sender holds the private key. Use the encoding of the real header, or the application rejects the value for the wrong reason. `Client-Cert`, for example, carries the certificate in Base64 between colons ([RFC 9440 Section 2.1](https://datatracker.ietf.org/doc/html/rfc9440#section-2.1)), and the AWS header and the default format of the Envoy header carry it in URL-encoded form. Run these tests:

- Send the headers without a certificate, on any route that reaches the same back end without requiring one.
- Send them with the valid certificate of identity A. The proxy must remove or overwrite values that arrive from the client, as [RFC 9440 Section 2.4](https://datatracker.ietf.org/doc/html/rfc9440#section-2.4) requires for its own header fields.
- Vary the header names in ways that the proxy may not recognize but the application may, such as underscores in place of hyphens. Also send the same header more than once. The Web Server Gateway Interface (WSGI) for Python, for example, can give the application `X-Auth-User` and `X-Auth_User` as the same variable ([CVE-2015-0219](https://www.djangoproject.com/weblog/2015/jan/13/security/)).
- Send them directly to the back end, if you can reach it without passing through the proxy.

In every case, the application must reject the request, or handle it as identity A or as unauthenticated, never as identity B.

### Test Sessions and Tokens

- If the application issues a cookie or token after certificate authentication, replay it with the certificate of identity B, and note which identity the response shows. Also replay it without a certificate, on any hostname or path that accepts a connection without one. If the cookie or token alone decides the identity, the certificate protects only the login, and the session is only as strong as the cookie or token. Report this where the organization relies on the certificate for every request.
- A browser counts a client certificate among its credentials, together with cookies ([Fetch Standard](https://fetch.spec.whatwg.org/#credentials)), and presents it on requests that another site triggers. Where users authenticate with a certificate in a browser, test for [Cross Site Request Forgery](../10-Session_Management/05-Cross_Site_Request_Forgery.md).
- Some deployments bind access tokens to the certificate. A bound token in JSON Web Token (JWT) format carries a `cnf` claim with an `x5t#S256` member ([RFC 8705 Section 3.1](https://datatracker.ietf.org/doc/html/rfc8705#section-3.1)). Present a token of identity A with the certificate of identity B. The resource server must reject it with `401` and the `invalid_token` error code ([RFC 8705 Section 3](https://datatracker.ietf.org/doc/html/rfc8705#section-3)).
- As the last test, authenticate with the certificate of identity A. Keep one connection open, and keep the cookie, the tokens, and a TLS session saved with `-sess_out`. Then ask the organization to revoke the certificate, or wait until it expires. The open connection, the cookie, the tokens, and the saved session must all stop working within the time that the organization intends.

### Test Enrollment, Shared Certificates, and Fallback Paths

- Request or renew a certificate while authenticated as identity A, with a CSR that has the subject or a subject alternative name of identity B, a name that an inexact comparison would match to identity B, or a field value that grants more rights. The CA or enrollment portal must issue only names and values that the requester is entitled to.
- Check whether many clients share one certificate, or whether a mobile or desktop application ships with one. Such a certificate identifies the software, not the user, and anyone who has the software can usually extract the certificate and its key.
- Look for ways to log in without the certificate, such as a password form, an API key, or a recovery process. See [Weaker Authentication in Alternative Channel](09-Weaker_Authentication_in_Alternative_Channel.md).

## Related Test Cases

- [Weak Transport Layer Security](../13-Weak_Cryptography/01-Weak_Transport_Layer_Security.md)
- [Multi-Factor Authentication (MFA)](10-Multi-Factor_Authentication.md)
- [Weaker Authentication in Alternative Channel](09-Weaker_Authentication_in_Alternative_Channel.md)
- [Bypassing Authorization Schema](../09-Authorization/02-Bypassing_Authorization_Schema.md)
- [OAuth Weaknesses](../09-Authorization/05-OAuth_Weaknesses.md)
- [Tenant Isolation](../09-Authorization/06-Tenant_Isolation.md)
- [Cross Site Request Forgery](../10-Session_Management/05-Cross_Site_Request_Forgery.md)
- [Testing API Authentication Mechanisms](../16-API_Testing/05-Authentication_Mechanisms.md)

## Remediation

- Require a valid certificate on every hostname, port, and path that relies on certificate authentication, and reject the connection or request when the certificate is missing or invalid.
- Trust only the CAs that issue client certificates for the application. Validate the chain, validity period, revocation status, and client authentication purpose with an established X.509 library. See requirement 12.1.3 of the [OWASP Application Security Verification Standard (ASVS) 5.0](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x21-V12-Secure-Communication.md).
- Identify each client by the issuer together with a unique field, or by a registered certificate fingerprint. Compare complete names, not substrings or patterns.
- At the proxy, remove certificate headers from every incoming request and set them only from the verified handshake. Let the application accept them only from the proxy ([RFC 9440 Section 4](https://datatracker.ietf.org/doc/html/rfc9440#section-4)).
- Where hostnames have different certificate rules, reject requests whose host does not match the TLS server name, including requests on connections without a server name. Keep the proxy and server software up to date.
- When a certificate expires or its CA revokes it, invalidate the sessions and tokens that depend on it, or limit their lifetime so that the revocation takes effect within a defined time.

The [Transport Layer Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html#client-certificates-and-mutual-tls) gives further guidance.

## Tools

- [OpenSSL](https://www.openssl.org/) (`s_client`, `req`, and `x509`)
- [curl](https://curl.se/) (`--cert` and `--key`)
- [Burp Suite](https://portswigger.net/burp), [Zed Attack Proxy (ZAP)](https://www.zaproxy.org), and [mitmproxy](https://mitmproxy.org/) (each can present a client certificate, so that other tests can run through it)
- [testssl.sh](https://github.com/testssl/testssl.sh) (`--mtls`)

## References

- [RFC 9846 - The Transport Layer Security (TLS) Protocol Version 1.3](https://datatracker.ietf.org/doc/html/rfc9846)
- [RFC 5280 - Internet X.509 Public Key Infrastructure Certificate and Certificate Revocation List (CRL) Profile](https://datatracker.ietf.org/doc/html/rfc5280)
- [RFC 8705 - OAuth 2.0 Mutual-TLS Client Authentication and Certificate-Bound Access Tokens](https://datatracker.ietf.org/doc/html/rfc8705)
- [RFC 9440 - Client-Cert HTTP Header Field](https://datatracker.ietf.org/doc/html/rfc9440)
