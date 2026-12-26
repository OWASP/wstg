# SOAP Web Services

|ID          |
|------------|
|WSTG-APIT-12|

## Summary

SOAP, originally an abbreviation of Simple Object Access Protocol, is a messaging protocol based on Extensible Markup Language (XML) for calling operations on a remote service. A SOAP message is an `Envelope` element that contains an optional `Header` and a `Body`. Each child element of the `Header` is a header block. Most services receive messages in HTTP POST requests to a single endpoint URL. A Web Services Description Language (WSDL) document describes the operations, message formats, and addresses of a service. SOAP services remain common in enterprise integration and in older platforms, and they often sit behind newer web and mobile applications.

Two versions are in use, and one service can support both:

- [SOAP 1.1](https://www.w3.org/TR/2000/NOTE-SOAP-20000508/) uses the envelope namespace `http://schemas.xmlsoap.org/soap/envelope/` and the `text/xml` content type. Each request carries a `SOAPAction` HTTP header that states the intent of the request.
- [SOAP 1.2](https://www.w3.org/TR/soap12-part1/) uses the namespace `http://www.w3.org/2003/05/soap-envelope` and the `application/soap+xml` content type. An optional [`action` parameter](https://www.w3.org/TR/soap12-part2/#ActionFeature) of the content type replaces the `SOAPAction` header.

The following SOAP 1.1 request calls a `GetOrder` operation:

```http
POST /services/OrderService HTTP/1.1
Host: api.example.com
Content-Type: text/xml; charset=utf-8
SOAPAction: "urn:example:orders:GetOrder"

<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:ord="urn:example:orders">
  <soapenv:Header/>
  <soapenv:Body>
    <ord:GetOrder>
      <ord:orderId>1001</ord:orderId>
    </ord:GetOrder>
  </soapenv:Body>
</soapenv:Envelope>
```

The URL selects the service. The `SOAPAction` header and the first element in the `Body` both name the operation. This page uses the usual namespace prefixes, such as `wsse:` for WS-Security. A service can use other prefixes for the same namespaces.

SOAP services share the flaws of other APIs, such as broken object level authorization, broken function level authorization, and injection. SOAP also brings weaknesses of its own. They come from XML parsing, from the several values that can name the operation, from security and routing data inside the message (WS-Security and WS-Addressing), and from the several ways to reach one service.

This page covers what is specific to SOAP. For the general API tests, see [API Testing Overview](00-API_Testing_Overview.md) and the other pages in this section.

## Test Objectives

- Identify SOAP endpoints, and recover the service description and the full list of operations.
- Assess whether filters and the service agree on the operation that a message calls.
- Assess whether the service enforces authentication and authorization for every operation and entry point.
- Assess whether the service requires and validates WS-Security tokens, timestamps, signatures, and encryption, and whether it rejects replayed messages.
- Assess how the service handles malicious XML, injection through message parameters, attachments, and WS-Addressing header blocks.
- Determine whether faults and published metadata reveal internal information.

## How to Test

Some tests on this page, such as oversized messages and replayed requests, can exhaust a service or repeat a transaction. Agree on them with the system owner, and use a test environment where possible.

### Identify SOAP Endpoints

Look for the following when mapping the application, as described in [API Reconnaissance](01-Reconnaissance.md):

- Requests with a `SOAPAction` header, an `Envelope` element in the request body, or a content type of `text/xml`, `application/soap+xml`, or `multipart/related`.
- Paths that end in `.asmx`, used by ASP.NET web services, or in `.svc`, used by Windows Communication Foundation (WCF). Paths that contain `/services/` are typical of Apache Axis2 and Apache CXF.
- Traffic from clients other than the browser. Desktop clients, mobile applications, partner systems, and scheduled jobs often call SOAP services, so capture their traffic through a proxy too.
- Server-side calls from the application to an internal SOAP service. Even when you cannot reach such a service directly, you can reach its parameters through the application, as described under [Injection Through Message Parameters](#injection-through-message-parameters).
- Help pages, service lists, and administration consoles that are reachable from outside. The [Axis2 administration console](https://axis.apache.org/axis2/java/core/docs/webadminguide.html), for example, lets an administrator upload new services. Test such consoles for [Default Credentials](../08-Authentication/01-Default_Credentials.md), and see [Enumerate Infrastructure and Application Admin Interfaces](../06-Configuration_and_Deployment_Management/04-Enumerate_Infrastructure_and_Application_Admin_Interfaces.md).

### Recover the Service Description

The service description is the WSDL together with the files that it imports. Many frameworks return the WSDL when you append `?wsdl` to the endpoint URL:

```bash
curl -s "https://api.example.com/services/OrderService?wsdl"
```

Check the framework-specific locations too:

- WCF: `?singleWSDL`, which returns the description as one document, and a WS-MetadataExchange endpoint. The examples in the [WCF documentation](https://learn.microsoft.com/en-us/dotnet/framework/wcf/feature-details/how-to-publish-metadata-for-a-service-using-a-configuration-file) publish this endpoint at the relative address `mex`.
- ASP.NET web services: the service help page, which the server shows when you open the endpoint URL without parameters in a browser.
- Apache Axis2: the list of services at `/axis2/services/listServices`, and the schema of a service at `?xsd`.
- Apache CXF: the `/services` page, which [lists the available endpoints](https://cxf.apache.org/docs/servlet-transport.html) by default.

A WSDL can import other WSDL files and XML Schema Definition (XSD) files. Follow each `import` and `include` location to collect the complete description. Then record:

- Every operation in each `portType` and `binding`, including operations that the client never calls. Note the names that suggest administrative, debug, or internal use.
- Every `address` location under `service`. These URLs can reveal internal hostnames, other TCP ports, and test or older deployments of the same service.
- The `soapAction` attribute of each operation, which gives the expected `SOAPAction` value.
- The message schemas. Optional elements that the client never sends are candidates for [API Mass Assignment](07-Mass_Assignment.md).
- Security policy assertions from [WS-SecurityPolicy](https://docs.oasis-open.org/ws-sx/ws-securitypolicy/v1.3/ws-securitypolicy.html), such as `sp:SignedParts`, `sp:EncryptedParts`, and `sp:IncludeTimestamp`. They state what the service claims to require. Under an `sp:TransportBinding` assertion, Transport Layer Security (TLS) provides this protection, and the message itself need not carry a signature or encrypted parts.

A published WSDL is not a vulnerability by itself, but it gives an attacker the complete interface. If the service does not publish one:

- Ask the system owner for it. [API Reconnaissance](01-Reconnaissance.md) recommends this, and describes how to search for API documentation in well-known paths and with search engines.
- Look for WSDL files, generated client classes, and sample requests in desktop and mobile clients, software development kits, and public repositories.
- Rebuild the requests from captured traffic.

Import the WSDL into a tool that builds a sample request for each operation, such as [SoapUI](https://www.soapui.org/) or the [ZAP SOAP Support add-on](https://www.zaproxy.org/docs/desktop/addons/soap-support/).

### Operation Routing

A service can select the operation from several values: the `SOAPAction` header, the `action` parameter of the SOAP 1.2 content type, the `wsa:Action` header block of WS-Addressing, or the name of the first element in the `Body`. SOAP 1.1 says that firewalls can filter requests on the `SOAPAction` header. The [Basic Profile](https://ws-i.org/Profiles/BasicProfile-1.1.html) of the Web Services Interoperability Organization (WS-I) calls the header a hint, and tells services not to rely on it.

A gateway, a web application firewall (WAF), or an authorization filter can check one of these values while the service routes on another. A caller can then reach an operation that the check should block. Testing tools call this weakness SOAPAction spoofing.

1. Choose one operation that your account may call and one that it may not call. A public operation and an operation that requires authentication also work as a pair.
2. Send the `Body` of the restricted operation with the `SOAPAction` value of the permitted operation. Then send the reverse combination.
3. Repeat with an empty `SOAPAction` value, and then without the header. For SOAP 1.2, change the `action` parameter.
4. Send a `wsa:Action` header block that names one operation and a `Body` that names another, even when the client does not use WS-Addressing. Give the `SOAPAction` header the same value as `wsa:Action`, or the empty value `""`, because WS-Addressing requires a fault for any other value. In SOAP 1.2, match or omit the `action` parameter for the same reason.
5. Read each response to see which operation ran.

In the following request, the header names the permitted `GetOrder` operation, and the `Body` calls `DeleteOrder`:

```http
POST /services/OrderService HTTP/1.1
Host: api.example.com
Content-Type: text/xml; charset=utf-8
SOAPAction: "urn:example:orders:GetOrder"

[...]
  <soapenv:Body>
    <ord:DeleteOrder>
      <ord:orderId>1001</ord:orderId>
    </ord:DeleteOrder>
  </soapenv:Body>
[...]
```

If the restricted operation runs, a caller can bypass the check. The ZAP SOAP Support add-on has a [SOAP Action Spoofing](https://www.zaproxy.org/docs/alerts/90026/) scan rule for this test.

### Authentication and Authorization

SOAP services authenticate callers at the transport level or at the message level. Transport-level methods include HTTP Basic authentication, client certificates, cookies, and tokens in HTTP headers. [Testing API Authentication Mechanisms](05-Authentication_Mechanisms.md) covers API keys, bearer tokens, and session cookies. Message-level methods use a WS-Security token in the `Header`. Frameworks attach these checks to an endpoint or an operation through handlers, interceptors, or policies, so a single endpoint or operation can lack them.

Test every operation in the WSDL, not only the operations that the client uses:

- Call each operation without credentials, with invalid credentials, and as a low-privileged user.
- Change object identifiers in the message, as described in [API Broken Object Level Authorization](02-Broken_Object_Level_Authorization.md). Call administrative operations as a normal user, as described in [API Broken Function Level Authorization](04-Broken_Function_Level_Authorization.md).
- Look for parameters that identify the caller. Some operations take a user ID, a customer number, or a role as a parameter or in a custom header block, because a trusted front-end application normally sets it. Change these values, and check whether the service ties them to the authenticated caller.
- Check whether you can reach the service directly. When a web application, an API gateway, or an integration platform calls the service with a shared account, the service may trust every request that arrives. Call the addresses from the WSDL directly, and repeat the tests above.
- Test password-based authentication for [Default Credentials](../08-Authentication/01-Default_Credentials.md) and a [Weak Lock Out Mechanism](../08-Authentication/02-Weak_Lock_Out_Mechanism.md).

### WS-Security

[WS-Security](https://docs.oasis-open.org/wss-m/wss/v1.1.1/os/wss-SOAPMessageSecurity-v1.1.1-os.html) adds a `wsse:Security` header block to the message. The block can carry security tokens, a `wsu:Timestamp` element, XML Signature elements, and XML Encryption elements. A token can be a username token, a binary token such as an X.509 certificate, or an XML token such as a Security Assertion Markup Language (SAML) assertion. Capture a valid message, and compare it with the policy assertions in the WSDL. Then test whether the service enforces each part. Several of these tests need valid test credentials or a test signing key. After you change or remove a signed part, sign the message again with the test key, unless the test is about the signature itself.

#### Required Elements

A service that verifies a signature when one is present, but does not require one, accepts unsigned messages. Where the security policy of the service requires WS-Security, the service should reject each of these requests:

- A request without the `wsse:Security` header block.
- Three requests that each lack one element that the policy requires: the signature, the timestamp, or the token.
- A request with an unencrypted `Body`, when the policy requires message-level encryption.

Some services authenticate callers only at the transport level, for example with a TLS client certificate, and do not use WS-Security. For such a service, a request without the header block is not a finding.

#### Username Tokens

The [Username Token Profile](https://docs.oasis-open.org/wss-m/wss/v1.1.1/os/wss-UsernameTokenProfile-v1.1.1-os.html) defines two password types:

- `PasswordText` carries the password itself or a password equivalent. Check that the endpoint accepts it only over TLS, as described in [Sensitive Information Sent via Unencrypted Channels](../13-Weak_Cryptography/03-Sensitive_Information_Sent_via_Unencrypted_Channels.md).
- `PasswordDigest` carries `Base64(SHA-1(nonce + created + password))`, where the nonce is a random value that the caller uses once.

The digest prevents replay only if the service caches nonces and rejects old creation times. The profile recommends that services do both, with five minutes as a guideline for the age limit, and that they reject tokens that lack a nonce or a creation time. The service should reject each of these requests:

- A captured request that you resend unchanged, because it repeats a nonce.
- The same request after the age limit has passed, even if the service no longer remembers the nonce.
- A request with a digest token that has no `wsse:Nonce` and no `wsu:Created` element. Calculate the digest from the test password alone. Without the two elements, the digest is a fixed value that works like a password.
- A request with a token whose `wsu:Created` time is far in the future. Use a new nonce, and calculate the digest from the decoded bytes of that nonce, the new time, and the password.

#### Timestamps and Replay

The `wsu:Timestamp` element states the creation time and the expiry time of the message. WS-Security strongly recommends that messages include signed elements, such as a timestamp, so that services can detect replays.

- Resend a captured signed message after its `wsu:Expires` time. The service should reject it.
- Check whether the signature covers the timestamp. If it does not, anyone who captures a message can change the `wsu:Expires` value and replay the message later.
- Send a message that expires far in the future, and check whether the service limits the lifetime that it accepts.
- Resend a valid message within its lifetime. If the service accepts the copy, a replay repeats any operation that changes state, such as a payment.

#### Signature Validation and Wrapping

Check first that the service verifies signatures at all. Change a signed value, leave the signature as it was, and resend the message. Then sign a message with a self-signed certificate, and send that certificate in the message. The service should reject both messages. It must check that it trusts the certificate and that the certificate belongs to an authorized caller, not only that the signature is valid. The check for a signature transform that uses XSL Transformations (XSLT), under [Test Signature Validation](../08-Authentication/11-SAML_Authentication.md#test-signature-validation) for SAML, applies here too.

Read the `ds:Reference` elements in the signature to learn which parts of the message it covers. Then change each part that the application uses but the signature does not cover, such as an unsigned WS-Addressing header block or a header block that carries identity.

A signature that refers to an element by its ID protects the content of that element, but not its position in the document. In a signature wrapping attack, the attacker moves the signed `Body` elsewhere, such as into a new element in the `Header`, and adds a new `Body` with a different ID. If the signature check finds the moved element and the application reads the new `Body`, the service processes unsigned content. Follow the method under [Test for XML Signature Wrapping](../08-Authentication/11-SAML_Authentication.md#test-for-xml-signature-wrapping), which applies the same attack to SAML assertions. [WS-Attacker](https://github.com/RUB-NDS/WS-Attacker) automates the placements.

When the token is a SAML assertion, the checks under [Test Assertion Conditions](../08-Authentication/11-SAML_Authentication.md#test-assertion-conditions) apply to it too, such as the validity period and the issuer.

#### Encryption

Where messages use XML Encryption, read the algorithms in the `xenc:EncryptionMethod` elements, and compare them with [Weak Cryptographic Primitives](../13-Weak_Cryptography/04-Weak_Cryptographic_Primitives.md). [XML Encryption 1.1](https://www.w3.org/TR/xmlenc-core1/) strongly recommends AES-GCM over algorithms that use cipher block chaining (CBC). It describes attacks that recover CBC-encrypted data, or a key encrypted with RSA PKCS #1 v1.5, from a service that reveals whether a modified ciphertext decrypted to valid data.

- Modify the ciphertext of a captured message, and compare the faults and the response times. [Padding Oracle](../13-Weak_Cryptography/02-Padding_Oracle.md) describes the method for CBC. Here the signal can be any difference in the fault or in the timing, and not only a padding error.
- Change the algorithm in an `xenc:EncryptionMethod` element to a CBC algorithm or to RSA PKCS #1 v1.5, and check whether the service rejects the algorithm or tries to decrypt the message. If it tries, these attacks may also work against messages that were encrypted with stronger algorithms and the same key.
- Check whether the service still authenticates the caller of an encrypted message. Anyone who has the public certificate of the service can encrypt a message for it.

### WS-Addressing

[WS-Addressing](https://www.w3.org/TR/ws-addr-core/) adds header blocks such as `wsa:To`, `wsa:Action`, `wsa:ReplyTo`, and `wsa:FaultTo`, which say where a message goes and where the replies go. By default, the reply returns in the HTTP response. A caller can name another address in `wsa:ReplyTo` or `wsa:FaultTo`. The [security considerations](https://www.w3.org/TR/ws-addr-soap/) of the specification warn that this lets a caller make the service send messages to other parties.

The following header asks the service to send its reply to another server:

```xml
<soapenv:Header xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:wsa="http://www.w3.org/2005/08/addressing">
  <wsa:Action>urn:example:orders:GetOrder</wsa:Action>
  <wsa:MessageID>urn:uuid:9f1c2d3e-4b5a-4c6d-8e7f-0a1b2c3d4e5f</wsa:MessageID>
  <wsa:ReplyTo>
    <wsa:Address>https://listener.example.org/reply</wsa:Address>
  </wsa:ReplyTo>
</soapenv:Header>
```

1. Set the address in `wsa:ReplyTo` to a server that you control. Include `wsa:Action` and a unique `wsa:MessageID`, because WS-Addressing requires both in a request that expects a reply. Send a valid request, and watch for an inbound connection.
2. Set `wsa:FaultTo` in the same way, and send a request that causes a fault.
3. If the service connects, continue with [Server-Side Request Forgery](../11-Injection/23-Server-Side_Request_Forgery.md), using only internal addresses that the test agreement names.

Send these header blocks even when the client does not use them, because a framework can process them without the involvement of the application.

### XML Parsing

Both SOAP versions forbid a document type declaration (`DOCTYPE`) in a message, so a SOAP service never needs to accept one. Add a declaration that defines one internal entity, and use the entity in a string parameter:

- If the service expands the entity, continue with the XML External Entity (XXE) tests in [XML Injection](../11-Injection/10-XML_Injection.md). A parser that expands entities may also be open to denial of service through entity expansion. Agree with the system owner before you test that.
- If the service accepts the declaration without expanding the entity, report the missing rejection as a hardening issue.
- Whatever the result, run the test under [XInclude Attacks](../11-Injection/10-XML_Injection.md#xinclude-attacks). XInclude needs no `DOCTYPE`, and parsers control it with a separate setting.

Repeat these tests on each endpoint, because each can use a parser with different settings.

XML structure can also exhaust the service. Send messages with:

- A very large size, or very long element and attribute values.
- Deeply nested elements.
- Very large numbers of child elements, attributes, or namespace declarations.
- An array that declares a very large size, in the `arrayType` attribute of SOAP 1.1 encoding or the `arraySize` attribute of SOAP 1.2 encoding.

Increase one dimension at a time, and watch the response times, as described in [API Rate Limiting and Resource Consumption](06-Rate_Limiting_and_Resource_Consumption.md). A robust service rejects such messages early and stays responsive.

Also check whether the service validates messages against its schema. Send values of the wrong type, values outside the declared range, repeated elements, and elements that the schema does not define, and leave out required elements. Without schema validation, all of these reach the application, where a filter and the business logic can read a repeated element differently.

### Injection Through Message Parameters

Element values, attribute values, and header blocks reach SQL queries, XPath queries, operating system commands, and other XML documents, like any other input. Run the tests in [Injection Testing](../11-Injection/README.md) through each parameter. Start with [SQL Injection](../11-Injection/01-SQL_Injection.md), [XPath Injection](../11-Injection/04-XPath_Injection.md), and [Command Injection](../11-Injection/06-Command_Injection.md).

Three points are specific to SOAP:

- Encoding: a value can contain characters such as `<` and `&` only in escaped form, for example as `&lt;` and `&amp;`, or inside a `CDATA` section. The parser decodes both forms before the application sees the value, so a filter that inspects the raw request may not see what the application receives. Send each test value in escaped form and in a `CDATA` section.
- Injection into back-end messages: when an application builds a SOAP request for an internal service by joining user input into XML text, markup in the input can add or replace elements in that request. Test the parameters of the application as described under [Tag Injection](../11-Injection/10-XML_Injection.md#tag-injection) and [XInclude Attacks](../11-Injection/10-XML_Injection.md#xinclude-attacks).
- Typed and serialized values: some services let a message state the type of a value, for example in an `xsi:type` attribute, or accept serialized objects as parameters. Test these parameters as described in [Insecure Deserialization](../11-Injection/13-Insecure_Deserialization.md), which covers type metadata that an attacker controls.

### Attachments

SOAP can carry binary data outside the envelope. The [SOAP Messages with Attachments](https://www.w3.org/TR/SOAP-attachments) format puts the envelope in the root part of a `multipart/related` message. The [Message Transmission Optimization Mechanism](https://www.w3.org/TR/soap12-mtom/) (MTOM) uses the same structure with [XML-binary Optimized Packaging](https://www.w3.org/TR/xop10/) (XOP). In XOP, an `xop:Include` element in the envelope refers to another part through a `cid:` URL in its `href` attribute.

- Treat each attachment as a file upload. Run the tests in [Upload of Unexpected File Types](../14-Business_Logic/08-Upload_of_Unexpected_File_Types.md) and [Upload of Malicious Files](../14-Business_Logic/09-Upload_of_Malicious_Files.md).
- Send very large attachments and a large number of attachments, as described under [Test File Upload Size and Count Limits](06-Rate_Limiting_and_Resource_Consumption.md#test-file-upload-size-and-count-limits). Apache CXF once set no limit on the number of attachments in a message ([CVE-2019-12406](https://nvd.nist.gov/vuln/detail/CVE-2019-12406)).
- Replace the `cid:` URL in an `xop:Include` element with the URL of a server that you control, and watch for a request. A service that fetches the URL is open to Server-Side Request Forgery. Apache CXF had this flaw ([CVE-2022-46364](https://nvd.nist.gov/vuln/detail/CVE-2022-46364)), and it affected services with a parameter of any type. For that reason, also add an `xop:Include` element to parameters that do not expect binary data. Send these requests as XOP packages, which are `multipart/related` messages whose root part has the `application/xop+xml` media type, because a framework can ignore the element in any other request.

### Alternate Bindings and Entry Points

A WSDL can define several ports for one service. A port is one address with one binding, and the binding sets the protocol and the message format. Frameworks add more ways to call the same operations:

- SOAP 1.1 and SOAP 1.2 bindings of the same service.
- The HTTP GET and POST bindings of [WSDL 1.1](https://www.w3.org/TR/2001/NOTE-wsdl-20010315), which take parameters from the query string or from a form body. ASP.NET web services accept such requests when the configuration [enables the `HttpGet` or `HttpPost` protocol](https://learn.microsoft.com/en-us/previous-versions/dotnet/netframework-4.0/b2c0ew36%28v=vs.100%29). Apache Axis2 can accept plain GET requests for operations, as its [quick start guide](https://axis.apache.org/axis2/java/core/docs/quickstartguide.html) shows.
- REST and JSON interfaces that a framework or a gateway generates from the same service.

Controls such as WS-Security handlers, schema validation, and WAF rules can apply to one binding only. Repeat the authentication, authorization, XML parsing, and injection tests on each binding and entry point that you can reach.

### Cross-Site Request Forgery

Some services authenticate the caller with a cookie, or with credentials that the browser sends by itself, such as HTTP Basic or integrated Windows authentication. For these services, run the [Cross Site Request Forgery](../10-Session_Management/05-Cross_Site_Request_Forgery.md) tests on the operations that change state:

- Start with the bindings that take GET requests or form submissions, because a browser can send such requests across sites.
- For the SOAP bindings, check whether the service accepts a request that has a `text/plain` content type and no `SOAPAction` header. A cross-site form cannot set that header or an XML content type.

### Faults

A SOAP service reports errors in a `Fault` element, which carries a code, a readable reason (`faultstring` in SOAP 1.1, `Reason` in SOAP 1.2), and an optional detail element. SOAP 1.1 returns faults with HTTP status code `500`. SOAP 1.2 uses `400` for faults with the `Sender` code and `500` for all other fault codes.

Run the API tests in [Improper Error Handling](../12-Error_Handling/01-Improper_Error_Handling.md#apis), and add the SOAP cases: unknown operations, missing or malformed header blocks, and a `SOAPAction` value that does not match the `Body`. Read the reason and the detail element of each fault for stack traces, queries, file paths, internal hostnames, and framework versions. Some frameworks have a debugging setting that adds exception details to faults, such as [`IncludeExceptionDetailInFaults`](https://learn.microsoft.com/en-us/dotnet/api/system.servicemodel.description.servicedebugbehavior.includeexceptiondetailinfaults) in WCF.

## Related Test Cases

- [XML Injection](../11-Injection/10-XML_Injection.md)
- [XPath Injection](../11-Injection/04-XPath_Injection.md)
- [Insecure Deserialization](../11-Injection/13-Insecure_Deserialization.md)
- [SAML Authentication](../08-Authentication/11-SAML_Authentication.md)
- [API Broken Object Level Authorization](02-Broken_Object_Level_Authorization.md)
- [API Broken Function Level Authorization](04-Broken_Function_Level_Authorization.md)
- [API Rate Limiting and Resource Consumption](06-Rate_Limiting_and_Resource_Consumption.md)
- [Server-Side Request Forgery](../11-Injection/23-Server-Side_Request_Forgery.md)
- [Cross Site Request Forgery](../10-Session_Management/05-Cross_Site_Request_Forgery.md)
- [Padding Oracle](../13-Weak_Cryptography/02-Padding_Oracle.md)
- [Improper Error Handling](../12-Error_Handling/01-Improper_Error_Handling.md)

## Remediation

- Publish WSDL files, metadata endpoints, help pages, and service lists only where clients need them, and keep administration consoles off external interfaces.
- Enforce authentication and authorization for every operation on every binding and entry point, and remove the bindings and ports that clients do not need.
- Take the identity of the caller from the authenticated context, not from message parameters.
- Reject messages in which the `SOAPAction` header or `action` parameter, the `wsa:Action` header block, and the `Body` name different operations.
- Reject messages that contain a document type declaration, disable external entities and XInclude, and validate messages against the schema.
- Limit the message size, the nesting depth, and the size and number of attachments, and accept only `cid:` references in `xop:Include` elements.
- Where the policy calls for message-level protection, require a signature that covers the `Body`, the timestamp, the token, and the WS-Addressing header blocks. Reject messages that lack a required WS-Security element, and process only the elements that the signature covers.
- Accept only short message lifetimes, and cache nonces and timestamps to detect replays.
- Accept only authenticated encryption such as AES-GCM for XML Encryption, and only RSA-OAEP for RSA key transport. Use TLS for all SOAP traffic.
- Honor `wsa:ReplyTo` and `wsa:FaultTo` addresses only when the service needs them, and only for hosts on an allow list.
- Return generic faults, and turn off exception details in production.

For more detail, see the OWASP [Web Service Security](https://cheatsheetseries.owasp.org/cheatsheets/Web_Service_Security_Cheat_Sheet.html), [XML Security](https://cheatsheetseries.owasp.org/cheatsheets/XML_Security_Cheat_Sheet.html), and [XML External Entity Prevention](https://cheatsheetseries.owasp.org/cheatsheets/XML_External_Entity_Prevention_Cheat_Sheet.html) cheat sheets.

## Tools

- [SoapUI](https://www.soapui.org/), which builds requests from a WSDL, applies WS-Security, and has [security scans](https://www.soapui.org/docs/security-testing/overview-of-security-scans/) for XML bombs, malformed XML, invalid types, and malicious attachments
- [ZAP](https://www.zaproxy.org/) with the [SOAP Support add-on](https://www.zaproxy.org/docs/desktop/addons/soap-support/), which imports WSDL files and adds scan rules for SOAP
- [Burp Suite Professional](https://portswigger.net/burp/documentation/desktop/running-scans/api-scans), which can scan a service from an uploaded WSDL
- [WS-Attacker](https://github.com/RUB-NDS/WS-Attacker), a framework for SOAPAction spoofing, WS-Addressing spoofing, XML Signature wrapping, and XML Encryption attacks
- [Zeep](https://docs.python-zeep.org/en/master/), a Python SOAP client for scripted calls, with support for WS-Addressing and WS-Security
- [DVWS-Node](https://github.com/snoopysecurity/dvws-node) and [OWASP Mutillidae II](https://github.com/webpwnized/mutillidae), intentionally vulnerable applications with SOAP services for practice

## References

- [W3C: XML Signature Best Practices](https://www.w3.org/TR/xmldsig-bestpractices/)
- [OASIS: Web Services Security SAML Token Profile Version 1.1.1](https://docs.oasis-open.org/wss-m/wss/v1.1.1/os/wss-SAMLTokenProfile-v1.1.1-os.html)
- [McIntosh and Austel: XML Signature Element Wrapping Attacks and Countermeasures](https://dl.acm.org/doi/10.1145/1103022.1103026)
- [Somorovsky and others: All Your Clouds Are Belong to Us: Security Analysis of Cloud Management Interfaces](https://dl.acm.org/doi/10.1145/2046660.2046664)
- [Jager and Somorovsky: How to Break XML Encryption](https://dl.acm.org/doi/10.1145/2046707.2046756)
- [NIST SP 800-95: Guide to Secure Web Services](https://csrc.nist.gov/pubs/sp/800/95/final)
