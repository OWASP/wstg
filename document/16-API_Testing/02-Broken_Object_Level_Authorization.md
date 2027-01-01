# API Broken Object Level Authorization

|ID          |
|------------|
|WSTG-APIT-02|

## Summary

Broken Object Level Authorization (BOLA) occurs when an API does not properly enforce authorization checks for each object accessed by the client. Attackers can manipulate object identifiers in API requests (such as IDs, GUIDs, or tokens) to access or modify resources they are not authorized to. This vulnerability is critical in APIs due to their direct access to underlying objects and the prevalence of APIs in modern applications.

Exploiting BOLA can lead to unauthorized access to sensitive data, user impersonation, horizontal privilege escalation (accessing other users' resources), and vertical privilege escalation (gaining unauthorized admin-level access).

Do not treat ownership or an HTTP status code alone as proof of a BOLA finding. Determine whether the caller's permissions allow the requested object access or effect. Objects can be intentionally shared or publicly accessible, and an API can return `404 Not Found` to conceal an existing object for which the caller lacks permission.

## Test Objectives

- The objective of this test is to identify whether the API enforces proper object-level authorization checks, ensuring that users can only access and manipulate objects they are authorized to interact with.

## How to Test

### Understand API Endpoints and Object References

Review API documentation (e.g. OpenAPI specification), traffic, or use an interception proxy (e.g., Burp Suite, ZAP) to identify endpoints that accept object identifiers of interest. These could be in the form of IDs, UUIDs, or other references.

Examples:

- `GET /api/users/{user_id}`
- `GET /api/orders/{order_id}`
- `POST /graphql`\
        `query: {user(id: "123") }`

With the knowledge gained in the previous step, review and collect third-party object identifiers (such as user IDs or order IDs) that can be used subsequently in the object identifiers manipulation.

Additionally, generate a list of potential object identifiers for brute-force. For example, if an API is retrieving a purchase order from an authenticated user, generate various purchase order IDs for testing.

### Manipulate Object Identifiers in API Requests

With the goal to determine if users can access or modify objects they do not own by altering object identifiers in API request, change the object identifier (e.g., user ID, order ID) in the URL or request body.
  
Example: Modify a request like `GET /api/users/123/profile` (where 123 is the current user ID) to `GET /api/users/124/profile` (where 124 is another user's ID).

Depending on the application context, utilize two different accounts to perform the tests. With an account A, create resources that exclusively belongs to that account (e.g. purchase order) and with an account B, try to access the resource from account A (e.g. purchase order).

Use the intended authorization policy to decide whether access is expected. Do not confuse a missing or invalid authentication credential with an object-level access denial. Missing or invalid credentials concern authentication, while BOLA concerns whether an authenticated caller may access or affect a particular object.

### Test Object-Level Access with Different HTTP Methods

Test various HTTP methods for BOLA vulnerabilities:

- GET: try accessing unauthorized objects by manipulating the object ID in the request.
- POST/PUT/PATCH: attempt to create or modify objects that belong to other users.
- DELETE: try to delete an object owned by another user.
- QUERY: if the API supports the [`QUERY` method](../06-Configuration_and_Deployment_Management/05-HTTP_Methods.md#query), send a request whose content asks for objects that belong to other users. `QUERY` carries its criteria in the request body, so checks written for `GET` query parameters may not cover it.

### Test BOLA in GraphQL APIs

For GraphQL APIs, send a query with a modified object ID in the query parameters (see [GraphQL](08-GraphQL.md)):

Example: `query { user(id: "124") { name, email } }`.

### Test for Bulk Object Access

Test if the API allows unauthorized bulk access to objects. This could happen in endpoints that return lists of objects.

Example: `GET /api/users` returns data for all users instead of only the authenticated user’s data.

## Indicators of BOLA

- Successful exploitation: if modifying an object ID in the request returns data or allows actions on objects for which the caller lacks permission, the API is vulnerable to BOLA.
- Error responses: an authentication failure may return `401 Unauthorized`, while an authorization failure may return `403 Forbidden`. An API may also return `404 Not Found` to conceal an object that the caller is not permitted to access. HTTP status codes alone do not establish whether access was authorized, so verify the caller's permissions and the resource effect.
- Inconsistent responses: if some endpoints enforce authorization and others do not, it points to incomplete or inconsistent security controls.

## Remediation

- Object Ownership Checks: ensure that object-level authorization checks are performed for every API request. Always verify that the user making the request is authorized to access the requested object.
- Role-Based Access Control (RBAC): implement RBAC policies that define which roles can access or modify specific objects.
- Least Privilege Principle: apply the principle of least privilege to ensure that users can only access the minimum set of objects they need for their role.
- Use UUIDs or Non-Sequential IDs: prefer non-predictable, non-sequential object identifiers (e.g., UUIDs instead of simple integers) to make enumeration and brute-force attacks harder. These identifiers do not provide authorization, so retain object-level authorization checks for every request regardless of identifier predictability.

## Tools

- ZAP: automated scanners or manual proxy tools can help test object references in API requests.
- Burp Suite: use the Repeater or Intruder tools to manipulate object IDs and send multiple requests to test access control.
- [Autorize](https://github.com/PortSwigger/autorize) (Burp extension): Browse the API as a high-privilege user while Autorize repeats each request with a low-privilege user's session and with no session, and flags responses that look the same.
- Postman: send requests with altered object IDs and observe the responses.
- Fuzzing Tools: use the ZAP Fuzzer, Burp Intruder, or [ffuf](https://github.com/ffuf/ffuf) to iterate through object IDs and check for unauthorized access.
- Practice Labs: [OWASP crAPI](https://github.com/OWASP/crAPI) and [VAmPI](https://github.com/erev0s/VAmPI) are intentionally vulnerable APIs for practicing this test.

## References

- [OWASP API Security Top 10: BOLA](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/)
- [RFC 9110, HTTP Semantics: 15.5.2 Unauthorized and 15.5.4 Forbidden](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5)
- [Insecure Direct Object References (IDOR)](../09-Authorization/04-Insecure_Direct_Object_References.md)
- [GraphQL](08-GraphQL.md)
