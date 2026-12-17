# Fingerprint Web Server

|ID          |
|------------|
|WSTG-INFO-02|

## Summary

Web server fingerprinting is the task of identifying the type and version of web server that a target is running on. While web server fingerprinting is often encapsulated in automated testing tools, it is important for researchers to understand the fundamentals of how these tools attempt to identify software, and why this is useful.

Accurately discovering the type of web server that an application runs on can enable security testers to determine if the application is vulnerable to attack. In particular, servers running older versions of software without up-to-date security patches can be susceptible to known version-specific exploits.

## Test Objectives

- Determine the version and type of a running web server to enable further discovery of any known vulnerabilities.

## How to Test

Techniques used for web server fingerprinting include [banner grabbing](https://en.wikipedia.org/wiki/Banner_grabbing), eliciting responses to malformed requests, and using automated tools to perform more robust scans that use a combination of tactics. The fundamental premise on which all these techniques operate is the same. They all strive to elicit some response from the web server which can then be compared to a database of known responses and behaviors, and thus matched to a known server type.

### Banner Grabbing

A banner grab is performed by sending an HTTP request to the web server and examining its [response header](https://developer.mozilla.org/en-US/docs/Glossary/Response_header). This can be done with  `curl -I` (which sends a `HEAD` request and displays only the response headers), [httpx](https://github.com/projectdiscovery/httpx) for probing large host lists at scale, or `openssl s_client` for requests over TLS/SSL.

As an example, the following command retrieves only the response headers from a server:

```bash
curl -I https://example.org
```

For example, here is the response to a request sent to an Apache server.

```http
HTTP/1.1 200 OK
Date: Tue, 15 Dec 2026 15:33:14 GMT
Server: Apache/2.4.58 (Ubuntu)
Last-Modified: Tue, 15 Dec 2026 15:33:13 GMT
ETag: "7d-662ade0604e48"
Accept-Ranges: bytes
Content-Length: 125
Vary: Accept-Encoding
Content-Type: text/html
```

Here is another response, this time sent by Nginx.

```http
HTTP/1.1 200 OK
Server: nginx/1.24.0 (Ubuntu)
Date: Tue, 15 Dec 2026 15:33:14 GMT
Content-Type: text/html
Content-Length: 125
Last-Modified: Tue, 15 Dec 2026 15:33:13 GMT
Connection: keep-alive
ETag: "6b215db9-7d"
Accept-Ranges: bytes
```

Here's what a response sent by lighttpd looks like.

```http
HTTP/1.1 200 OK
Content-Type: text/html
ETag: "2894584996"
Last-Modified: Tue, 15 Dec 2026 15:33:13 GMT
Content-Length: 125
Accept-Ranges: bytes
Date: Tue, 15 Dec 2026 15:33:14 GMT
Server: lighttpd/1.4.74
```

In these examples, the `Server` header reports a server type and version. However, applications and intermediaries can modify or remove this header. The following illustrative response from a local Python HTTP server uses a custom `Server` value:

```http
HTTP/1.1 200 OK
Server: ExampleServer
Date: Sat, 05 Sep 2026 18:00:00 GMT
Content-Type: text/html
Content-Length: 0
```

In cases where the server information is obscured, testers may guess the type of server based on the ordering of the header fields. Notice that in the Apache example above, the fields follow this order:

- Date
- Server
- Last-Modified
- ETag
- Accept-Ranges
- Content-Length
- Vary
- Content-Type

However, in both the Nginx and obscured server examples, the fields in common follow this order:

- Server
- Date
- Content-Type

Despite the matching order, the illustrative response came from Python, not Nginx. [RFC 9110, Section 5.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-5.3) explains that the relative order of fields with different names does not affect HTTP semantics. Treat header order as a weak fingerprinting signal and corroborate it with other evidence, since server configuration and intermediaries can change the order.

### Sending Malformed Requests

Web servers may be identified by examining their error responses, and in the cases where they have not been customized, their default error pages. One way to compel a server to present these is by sending intentionally incorrect or malformed requests.

For example, here is the response to a request for the non-existent HTTP version `SANTA CLAUS` from an Apache server.

```sh
GET / SANTA CLAUS/1.1


HTTP/1.1 400 Bad Request
Date: Tue, 15 Dec 2026 15:33:20 GMT
Server: Apache/2.4.58 (Ubuntu)
Content-Length: 303
Connection: close
Content-Type: text/html; charset=iso-8859-1

<!DOCTYPE HTML PUBLIC "-//IETF//DTD HTML 2.0//EN">
<html><head>
<title>400 Bad Request</title>
</head><body>
<h1>Bad Request</h1>
<p>Your browser sent a request that this server could not understand.<br />
</p>
<hr>
<address>Apache/2.4.58 (Ubuntu) Server at 127.0.0.1 Port 8081</address>
</body></html>
```

Here is the response to the same request from Nginx.

```sh
GET / SANTA CLAUS/1.1


HTTP/1.1 400 Bad Request
Server: nginx/1.24.0 (Ubuntu)
Date: Tue, 15 Dec 2026 15:33:20 GMT
Content-Type: text/html
Content-Length: 166
Connection: close

<html>
<head><title>400 Bad Request</title></head>
<body>
<center><h1>400 Bad Request</h1></center>
<hr><center>nginx/1.24.0 (Ubuntu)</center>
</body>
</html>
```

Here is the response to the same request from lighttpd.

```sh
GET / SANTA CLAUS/1.1


HTTP/1.0 400 Bad Request
Content-Type: text/html
Content-Length: 162
Connection: close
Date: Tue, 15 Dec 2026 15:33:19 GMT
Server: lighttpd/1.4.74

<!DOCTYPE html>
<html lang="en">
 <head>
  <meta charset="UTF-8" />
  <title>400 Bad Request</title>
 </head>
 <body>
  <h1>400 Bad Request</h1>
 </body>
</html>
```

As default error pages offer many differentiating factors between types of web servers, their examination can be an effective method for fingerprinting even when server header fields are obscured.  
Furthermore, this [resource](https://0xdf.gitlab.io/cheatsheets/404) can be handy, especially when you come across default error pages that do not disclose the web server type.

### Using Automated Scanning Tools

As stated earlier, web server fingerprinting is often included as a functionality of automated scanning tools. These tools are able to make requests similar to those demonstrated above, as well as send other more server-specific probes. Automated tools can compare responses from web servers much faster than manual testing, and utilize large databases of known responses to attempt server identification. For these reasons, automated tools are more likely to produce accurate results.

Here are some commonly-used scan tools that include web server fingerprinting functionality.

- [Netcraft Site Report](https://sitereport.netcraft.com/), an online tool that scans sites for information, including web server details.
- [Nikto](https://github.com/sullo/nikto), an Open Source command-line scanning tool.
- [Nmap](https://nmap.org/), an Open Source command-line tool that also has a GUI, [Zenmap](https://nmap.org/zenmap/).
- [WhatWeb](https://github.com/urbanadventurer/WhatWeb) and [httpx](https://github.com/projectdiscovery/httpx) (`-tech-detect`), which identify web server software alongside other technologies (see [Fingerprint Web Application Framework](08-Fingerprint_Web_Application_Framework.md) for their broader tech-stack detection use).

## Remediation

While exposed server information is not necessarily in itself a vulnerability, it is information that can assist attackers in exploiting other vulnerabilities that may exist. Exposed server information can also lead attackers to find version-specific server vulnerabilities that can be used to exploit unpatched servers. For this reason it is recommended that some precautions be taken. These actions include:

- Obscuring web server information in headers, such as with Apache's [mod_headers module](https://httpd.apache.org/docs/current/mod/mod_headers.html).
- Using a hardened [reverse proxy server](https://en.wikipedia.org/wiki/Proxy_server#Reverse_proxies) to create an additional layer of security between the web server and the internet.
- Ensuring that web servers are kept up-to-date with the latest software and security patches.
