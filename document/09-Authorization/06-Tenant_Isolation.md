# Tenant Isolation

|ID          |
|------------|
|WSTG-ATHZ-06|

## Summary

A multi-tenant application serves many customers from one deployment. Each customer is a tenant, which the application may call an organization, a workspace, or a team. Tenants share the code, the infrastructure, and often the database. Each tenant still expects that only its own users can see and change its data.

Tenant isolation is the set of controls that keeps tenants apart. It fails when a user of one tenant can read, change, or delete the data, the settings, or the users of another tenant. The impact is often high, because one missing check can expose the data of every customer.

Every component that handles tenant data has to enforce the boundary between tenants. Many applications do this with a tenant filter, which is a condition that limits a query to the records of one tenant. Common causes of failure are:

- A tenant identifier from the request that the application trusts without checking that the user belongs to that tenant.
- A check that covers the tenant in the URL, but not the objects that the same request names.
- A role that the application checks without asking in which tenant the user holds it.
- A shared feature, such as search, export, or a background job, that lacks the tenant filter.
- Access that remains after a user leaves a tenant, or after the removal of a tenant.

This test covers the boundary between tenants. For access to the objects of other users in general, see [Insecure Direct Object References](04-Insecure_Direct_Object_References.md) and [API Broken Object Level Authorization](../16-API_Testing/02-Broken_Object_Level_Authorization.md). This test does not cover the exhaustion of shared resources by one tenant. For rate and resource limits in general, see [API Rate Limiting and Resource Consumption](../16-API_Testing/06-Rate_Limiting_and_Resource_Consumption.md).

## Test Objectives

- Identify how the application decides which tenant a request belongs to, and which values from the client influence that decision.
- Assess whether a user of one tenant can read, change, or delete the data, the settings, or the users of another tenant, directly or through a feature that all tenants share.
- Assess whether the application limits roles and administrative functions to the tenant in which the user holds them.
- Determine whether access ends when a user leaves a tenant and after the removal of a tenant.

## How to Test

Never try to reach the tenant of a real customer, and use a test environment where one is available. Prepare two tenants of your own as follows:

1. Create two tenants for the test, tenant A and tenant B. Make sure that neither tenant can manage the other or share data with it.
2. In each tenant, create an administrator and a standard user.
3. If one user can belong to several tenants, also create a user who is an administrator in tenant A and a standard user in tenant B.
4. In each tenant, create at least one object of every type, and give it a unique marker in its name and content, such as `wstg-a-invoice` and `wstg-b-invoice`. The markers show immediately whose data a response contains.
5. Record the identifiers of the tenants, the users, and the objects in both tenants.

The tests send the identifiers of tenant B in the sessions of users of tenant A. Unless a step names another user, use the standard user of tenant A. First confirm that the same request succeeds for an object of tenant A. If it does not, repeat the step as the administrator of tenant A, so that a role check does not hide a missing tenant check.

A response that contains data from outside tenant A is a failure. Data that belongs to neither test tenant can belong to a real customer. In that case, stop, keep only the evidence that shows the issue, and report it immediately.

Repeat the tests in the other direction when the two tenants differ, for example in plan, region, or sign-on method.

### Map the Tenant Model

Establish the tenant model of the application before you change any request:

- Structure: what the application calls a tenant, whether a tenant contains smaller units such as projects or folders, and whether one tenant can manage others, as a reseller or a parent organization does.
- Tenant identifiers: every place where a request names the tenant. Common places are a subdomain or custom domain, a path segment, a query or body parameter, a header such as `X-Tenant-ID`, and a claim in a token. The server can also keep the selected tenant in the session.
- Object identifiers: whether they are unique across all tenants or only within one tenant. In the second case, the tenant identifier of the request decides which object the application returns.
- Membership: how users join and leave a tenant, and whether one user can belong to several tenants and switch between them. This test does not cover the functions that add users to a tenant, such as invitations and automated provisioning. They belong to [User Registration Process](../07-Identity_Management/02-User_Registration_Process.md) and [Account Provisioning Process](../07-Identity_Management/03-Account_Provisioning_Process.md).
- Intended exceptions: features that cross the boundary by design, such as public links, guest users, shared templates, access of a parent tenant to its children, and access for the support staff of the operator. The operator is the organization that runs the application for all tenants. Record the documented rule for each exception.

Then list the object types, the functions, and the roles of the application. For each one, record the expected result when a user of tenant A names tenant B or one of its objects. In most cases, the application must refuse the request. [Role Definitions](../07-Identity_Management/01-Role_Definitions.md) describes how to identify the roles.

### Tenant Context Manipulation

For each request, the application has to establish the tenant context, which is the tenant whose data the request can use. To test how it does so, sign in as the administrator of tenant A, who can send every type of request. Choose one request that reads data, one that changes data, and one that uses an administrative function. Save the response to each unchanged request as a baseline. Then send each request with the following changes, one change at a time:

- Replaced identifier: replace the tenant identifier with the value of tenant B in each place that names the tenant, such as the hostname, the path, a parameter, and a header. Where the hostname selects the tenant, also send the headers that can override it, such as `X-Forwarded-Host`. See [Host Header Injection](../11-Injection/21-Host_Header_Injection.md#x-forwarded-host-header-bypass).
- Conflicting identifiers: send different tenant identifiers in two places of one request. For example, keep tenant A in the path and name tenant B in the body, or send the session cookie of tenant A to the hostname of tenant B.
- Added identifier: add a tenant identifier that the client does not normally send, such as an `X-Tenant-ID` header or a `tenant_id` parameter. Try the names that the application uses in other requests and in its responses. See [API Mass Assignment](../16-API_Testing/07-Mass_Assignment.md) for fields in a request body and [HTTP Parameter Pollution](../11-Injection/18-HTTP_Parameter_Pollution.md) for repeated parameters.
- Missing identifier: remove the tenant identifier, or replace it with an empty value, `null`, `0`, or a wildcard such as `*`. The application must not fall back to a default tenant or return the records of all tenants. On a production system, apply this change only to requests that read data, because a request that changes data could affect real customers.

After each change, compare the response with the baseline. A record that is not in the baseline is a failure, with or without a marker of tenant B. After each request that changes data, also check in a session of tenant B whether the data of tenant B changed.

Then test the other ways to set the tenant context:

- Tenant switching: if the application has a function to switch tenants, call it with the identifier of tenant B.
- Token claims: if a token carries the tenant as a claim, test whether the application validates the token and the claim, as described in [JSON Web Tokens](../10-Session_Management/10-JSON_Web_Tokens.md). Also send a token that the application issued for tenant A to the hostname or the API of tenant B.
- One-time links: if each tenant has its own users, create a user with the same email address in both tenants. Request a password reset link or a sign-in link for the user of tenant A, and use it at the hostname of tenant B. Check which user the link signs in, or whose password it changes. It must not be the user of tenant B.

Secure behavior derives the tenant context from the authenticated user and the current memberships of that user. It ignores or refuses an identifier of any other tenant, and it refuses a request for which it cannot establish the tenant context.

### Cross-Tenant Object References

[Insecure Direct Object References](04-Insecure_Direct_Object_References.md) and [API Broken Object Level Authorization](../16-API_Testing/02-Broken_Object_Level_Authorization.md) describe how to replace the identifier of an object with one that belongs to another user. Run those tests with the objects of tenant B. In a multi-tenant application, also test the following cases, which a check of the tenant in the URL does not catch:

- Nested routes: keep tenant A in the path and replace the identifier of a child object with one from tenant B. An application that checks only whether the user is a member of the tenant in the path returns the object of tenant B.
- References in the body: create or update an object of tenant A so that it refers to an object of tenant B, such as an assignee, a parent folder, an attachment, or a template. Then read the object of tenant A, and check whether it shows the name or the content of the object of tenant B. Also check tenant B for side effects, such as a notification to the assigned user.
- Source and destination: in functions such as copy, move, import, merge, share, and transfer, use an object of tenant B as the source, and then as the destination. A read from tenant B discloses its data. A write into tenant B places content there that its users trust.
- Lists and filters: change or add the parameters that filter a list by tenant, owner, or parent, so that they name tenant B or one of its objects. Do the same with the parameters that embed related objects, such as `include` or `expand`.
- Bulk operations: send a batch that mixes identifiers of both tenants, and confirm that the application checks every identifier, not only the first.
- GraphQL: request nested fields that lead from an object of tenant A to objects of tenant B, for example from a member of tenant A to the other tenants of that member. Also request an object of tenant B through a lookup by global identifier, such as the `node` field. A nested field can lack the check that the top-level query makes. See [GraphQL](../16-API_Testing/08-GraphQL.md).

In the following request, a user of tenant A keeps tenant A in the path, while `7421` is a project of tenant B:

```http
GET /api/tenants/tenant-a/projects/7421/files HTTP/1.1
Host: app.example.com
Cookie: session=[...]
```

In the following request, a user of tenant A creates a ticket in tenant A. The body refers to a user (`5120`) and a file (`88231`) of tenant B:

```http
POST /api/tenants/tenant-a/tickets HTTP/1.1
Host: app.example.com
Cookie: session=[...]
Content-Type: application/json

{"title": "wstg-a-ticket", "assignee_id": 5120, "attachment_ids": [88231]}
```

Also compare the response for an identifier of tenant B with the response for an identifier that does not exist. For the second request, use the identifier of an object that you created and deleted, because a guessed identifier can belong to a real customer. A difference in the status code, the message, or the response time tells tenant A which identifiers exist in other tenants. A value that must be unique across all tenants, such as a project key, reveals the same through the error for a value that is in use. [Account Enumeration and Guessable User Account](../07-Identity_Management/04-Account_Enumeration_and_Guessable_User_Account.md) describes these techniques.

Finally, test the intended exceptions that you recorded:

- Guests: give the standard user of tenant A guest access to one object of tenant B. As that user, try to reach the search, the user list, and the other objects of tenant B.
- Public links: create a public link for an object of tenant B. Check that the link exposes only that object, and that it stops working after you revoke it.

Secure behavior treats an object of another tenant in the same way as an object that does not exist, for every HTTP method and for every identifier in the path, the query, and the body. An intended exception gives access only to the object that it names.

### Shared Features and Aggregated Data

Some features read many records at once, and all tenants share them. These features often use their own queries, indexes, or services, and can lack the tenant filter even when the access to single records is correct. In a session of tenant A, look for the markers of tenant B in the following places:

- Search: search results, autocomplete, and the lists that offer users, groups, or tags to select. Search for the whole marker, for a part of it, and with the wildcards that the search supports. Keep a part of the marker in every wildcard search, so that the results cannot contain the data of real customers.
- Totals: reports, dashboards, statistics, and counters. Create records in tenant B, and confirm that no total in tenant A changes.
- Messages: activity feeds, audit logs, notifications, and the emails that the application sends.
- AI assistants: assistants based on Artificial Intelligence (AI), and other features that answer questions from indexed data. Ask them for the markers of tenant B. See [Object References Triggered Through AI Assistants and Tool Calls](04-Insecure_Direct_Object_References.md#object-references-triggered-through-ai-assistants-and-tool-calls) and [AI-Generated SQL Queries (Text-to-SQL)](../11-Injection/01-SQL_Injection.md#ai-generated-sql-queries-text-to-sql).
- Real-time channels: subscribe to the channels of tenant B as described in [WebSockets](../15-Client-side/09-WebSockets.md#per-message-authorization) and [Server-Sent Events](../15-Client-side/20-Server-Sent_Events.md#test-authorization-of-channels-and-events).
- Shared caches: for responses that pass through a shared cache, follow the Verify Tenant Isolation section of [Web Cache Poisoning](../06-Configuration_and_Deployment_Management/14-Web_Cache_Poisoning.md#verify-tenant-isolation).

### Files, Exports, and Background Jobs

A storage service or a worker process often handles files and background jobs outside the request that the user sends. These components do not know the tenant context unless the application passes it on.

- Files: upload a file in tenant B, and record its URL, its identifier, and its storage key. Request the file in a session of tenant A, and without a session. Both requests must fail, unless the URL is a signed URL that has not expired. If a request lets the client name the storage key, for example to obtain a signed URL, send the key of the file of tenant B in a session of tenant A. Do this for downloads and for uploads. Also try to reach the folder of tenant B from the folder of tenant A, as described in [Directory Traversal and File Include](01-Directory_Traversal_File_Include.md). [Cloud Storage](../06-Configuration_and_Deployment_Management/09-Cloud_Storage.md#signedpresigned-url-weaknesses) covers signed URLs.
- Exports: start an export or a report in tenant B, and record the identifier of the job and the download URL. Request both in a session of tenant A, and check whether the identifiers are predictable.
- Imports: in tenant A, import a file whose rows refer to tenant B, for example in a column for the tenant, the owner, or the parent object. Afterward, check that the import created or changed nothing in tenant B, and that no data of tenant B appears in tenant A.
- Scheduled jobs: in tenant A, create a scheduled report, an automation rule, or a delayed action that refers to an object of tenant B, and check the result after the run. A worker often runs with a service identity that can access all tenants, so the application has to check the reference again when the job runs.
- Integrations: use an API key or an access token of tenant A with the identifiers and the hostname of tenant B. If tenants can connect a third-party service, connect one to tenant B, and use a different account at that service for tenant A. Then start the connection in tenant A, and replace the identifier of the external installation in the callback with the one that tenant B connected. Tenant A must not gain that connection or receive its events. For events that a third party sends to the application, see the Tenant and Object Binding section of [Inbound Webhooks](../16-API_Testing/09-Inbound_Webhooks.md#tenant-and-object-binding).

### Concurrent Requests

Some failures appear only while requests of several tenants run at the same time. They occur when the application keeps the tenant context in a place that requests share, such as a global variable, a reused worker thread, or a pooled database connection that keeps a session setting. Run this test in a test environment where one is available, because a tenant context that leaks on a production system can belong to a real customer.

1. Choose endpoints whose responses contain the markers of the current tenant.
2. Send requests to these endpoints from sessions of both tenants in parallel for several minutes, at a rate that you agreed with the owner of the application. The test needs requests that overlap, not a high load.
3. In the same period, send requests without a session, and requests that cause an error. A request without a session can use a tenant context that an earlier request left behind, and a request that fails can skip the code that clears it.
4. Use a script to check every response. A response to a request from a session must contain the marker of its own tenant and no marker of the other tenant. A response to a request without a session must contain no tenant data.

One response that contains the data of another tenant is a finding, even if you cannot repeat the result. Record the time, the endpoint, and any request identifier for the developers. A run without such a response does not show that the application is safe. With access to the source code, also use the checks in [Gray-Box Testing](#gray-box-testing).

### Tenant Roles and Operator Functions

In a multi-tenant application, a user holds a role in a tenant, not in the application as a whole. Test whether the application binds each role to its tenant:

- Administrative functions: as the administrator of tenant A, call the administrative functions with the identifiers of tenant B and of its users. Include user management, role changes, resets of passwords and of multi-factor authentication, and tenant settings such as sign-on, billing, API keys, and audit logs.
- Different roles in two tenants: sign in as the user who is an administrator in tenant A and a standard user in tenant B, with tenant A selected. Switch to tenant B, and immediately call its administrative functions. Also send them a token that the application issued before the switch. An application that stores the role in the session or in a token can keep the role of tenant A after the switch.
- Shared users: as the administrator of tenant A, act on the user who belongs to both tenants. Examples are a password reset, a change of the email address, a reset of multi-factor authentication, and impersonation. Then check whether the result gives access to tenant B. If tenant B requires its own sign-on method, also check that it rejects a session that started with the sign-on method of tenant A.
- Operator functions: as the administrator of tenant A, call the functions that belong to the operator. Examples are functions that create, suspend, or delete tenants, list all tenants, or sign in as a user for support purposes. Where a call needs a target, use a spare tenant of your own, because a call that works can suspend or delete it. On a production system, send a call that has no target only once, and keep only the evidence that shows the issue. See [Enumerate Infrastructure and Application Admin Interfaces](../06-Configuration_and_Deployment_Management/04-Enumerate_Infrastructure_and_Application_Admin_Interfaces.md) to find these functions, and [Privilege Escalation](03-Privilege_Escalation.md) and [API Broken Function Level Authorization](../16-API_Testing/04-Broken_Function_Level_Authorization.md) to test them.
- Parent and child tenants: if a parent tenant can manage child tenants, create a parent tenant with two child tenants. Check that a user of one child cannot act on the parent or on the other child, and that a parent can act only on its own children.

Secure behavior checks the role that the user holds in the tenant that the request names, and keeps the functions of the operator out of reach of every tenant role. It does not let the administrator of one tenant reach another tenant through a user who belongs to both.

### Tenant-Managed Sign-On and Domains

Many multi-tenant applications let the administrator of a tenant connect an Identity Provider (IdP) for Single Sign-On (SSO), claim an email domain, or choose a subdomain or a custom domain. The application then trusts what the tenant asserts, such as the identity of a user or the ownership of a domain. It must limit that trust to the tenant.

- Identities from the IdP of another tenant: configure SSO for tenant A with an IdP that you control. Sign in through it with the email address or the identifier of a user who exists only in tenant B, in the Security Assertion Markup Language (SAML) assertion or in the OpenID Connect ID Token. The application may create a separate user in tenant A. The session must not belong to the user of tenant B, and must not reach tenant B. [SAML Authentication](../08-Authentication/11-SAML_Authentication.md#test-nameid-and-attribute-handling) and [OpenID Connect Relying Party](../08-Authentication/13-OpenID_Connect_Relying_Party.md#email-and-account-linking-lifecycle) cover how an application maps these values to users.
- IdP confusion: configure SSO for tenant B with a second IdP. Start the sign-on for tenant B, and answer it from the IdP of tenant A with a response that names the standard user of tenant B. Give the response the values that tenant B expects, such as the `Destination`, the `Recipient`, the `Audience`, and the `InResponseTo` of a SAML response. Only the issuer and the signing key then belong to tenant A. Where all tenants share one endpoint, also set the value that selects the tenant, such as `RelayState`, to tenant B. The application must not create a session in tenant B. For OpenID Connect, follow the Discovery and Issuer Binding section of [OpenID Connect Relying Party](../08-Authentication/13-OpenID_Connect_Relying_Party.md#discovery-and-issuer-binding).
- Issuer collision: in the sign-on settings of tenant A, enter the issuer of the IdP of tenant B together with a signing certificate of your own. Then answer a sign-on for tenant B with a response that names that issuer and the standard user of tenant B, and that you sign with your certificate. The application must not create a session in tenant B, and the sign-on of tenant B through its own IdP must still work.
- Domain claims: verify a domain that you control in tenant B. In tenant A, claim the same domain without adding the proof of control that the application asks for, such as a Domain Name System (DNS) record. The proof value that the application shows to tenant A must differ from the value that tenant B published. Confirm that tenant A receives nothing for the unverified domain, such as automatic membership for new users or control over existing users with an address in that domain, and that nothing changed in tenant B.
- Reserved and registered names: try to create a tenant whose name or subdomain matches a hostname that the application uses, such as `api`, `login`, `admin`, or `static`. On a production system, agree on this test first, and delete the tenant immediately if the application accepts the name. Then, in tenant A, try to add a custom domain that tenant B has already registered. The application must reserve its own names, and must ask each tenant for its own proof of control of a custom domain.

### Tenant Subdomains and Tenant-Supplied Content

A browser separates pages by origin, not by tenant. List the features that let a tenant publish content that a browser runs, such as custom pages, themes with JavaScript, uploaded HTML or SVG files, and embedded widgets. Record the origin that serves this content. A script in such content runs with the session of the person who views it. The content of tenant A must therefore not run in an origin that serves the application to tenant B or to the support staff of the operator.

When each tenant has a subdomain of one parent domain, check whether the parent domain is on the [Public Suffix List](https://publicsuffix.org/). If it is not, the browser treats the subdomains of all tenants as one site. In that case, test the following:

- Cookie scope: check whether the session cookie has a `Domain` attribute for the parent domain. The browser then sends the cookie to the subdomain of every tenant, and a script on any of these subdomains can read it unless it has the `HttpOnly` attribute. See [Cookies Attributes](../10-Session_Management/02-Cookies_Attributes.md#domain-attribute).
- Cookies from another subdomain: if tenant A can publish a script on its subdomain, use the script to set a cookie for the parent domain. Give the cookie the name of the session cookie or of the Cross-Site Request Forgery (CSRF) token cookie. Set it before you sign in to tenant B, and again with a longer `Path`. The application of tenant B must not use the value that tenant A set. Only a cookie with the [`__Host-` prefix](../10-Session_Management/02-Cookies_Attributes.md#host-prefix) is safe from a cookie that another subdomain sets. See the Double-Submit Cookies section of [Cross Site Request Forgery](../10-Session_Management/05-Cross_Site_Request_Forgery.md#double-submit-cookies).
- Same-site requests: when both subdomains use the same scheme, requests from the subdomain of tenant A to the subdomain of tenant B are same-site requests. The browser sends the cookies of tenant B with them, whatever their `SameSite` attribute. Where the schemes differ, for example HTTP and HTTPS, browsers that count the scheme as part of the site treat the requests as cross-site. See the SameSite Cookies section of [Cross Site Request Forgery](../10-Session_Management/05-Cross_Site_Request_Forgery.md#samesite-cookies). Also check whether the application trusts every subdomain, for example in its Cross-Origin Resource Sharing (CORS) policy. See the Impact Beyond Content Control section of [Subdomain Takeover](../06-Configuration_and_Deployment_Management/08-Subdomain_Takeover.md#impact-beyond-content-control).

### Membership Changes and Tenant Removal

1. As the standard user of tenant A, create every kind of credential and long-lived access that the application offers. Examples are a second browser session, an API key, a grant to a third-party application, an open WebSocket or Server-Sent Events stream, a scheduled report, and a notification subscription.
2. As the administrator of tenant A, remove that user from tenant A.
3. Use each credential again for tenant A. Check that requests fail, that open streams stop delivering events, and that scheduled reports and notifications no longer reach the user. Also try to renew each credential, for example with a refresh token.
4. Repeat the test with a second administrator of tenant A, but change the role of that user to standard user instead of removing the user. Then call the administrative functions with each credential.

Access that continues after the change is a finding. Report how long it lasts. A self-contained token, such as a JSON Web Token, often remains valid until it expires. The application must not renew it after the change.

Then test the removal of a whole tenant, if the test agreement covers it:

1. Delete tenant B as its administrator, or ask the operator to delete it.
2. Check that the application rejects the sessions and the API keys of the users of tenant B. Also check that the URLs of the objects, files, public links, and exports of tenant B no longer return data.
3. Create a new tenant with the name, the subdomain, or the custom domain that tenant B used. Check whether the new tenant receives anything that belonged to tenant B, such as cached pages, files, pending invitations, sign-on settings, incoming email, or events from integrations. Run the same check after you rename a tenant and register its old name for another tenant. [Subdomain Takeover](../06-Configuration_and_Deployment_Management/08-Subdomain_Takeover.md) covers names that still point to a removed resource.

Secure behavior ends all access when a membership ends and after the removal of a tenant. It never gives a new tenant that reuses a name access to the data of the earlier tenant.

### Gray-Box Testing

With access to the source code, the configuration, or the database, review where the application applies the tenant filter:

- Enforcement point: identify where the application applies the filter. One component can apply it to every data access, as a scoped data layer or row-level security in the database does. If developers add a condition to each query instead, review the queries for every object type, starting with the queries that the earlier tests could not reach.
- Code that removes the filter: search for raw SQL, and for calls that switch off a default scope, such as `unscoped` in Ruby on Rails, `withoutGlobalScope` in Laravel, and `IgnoreQueryFilters` in Entity Framework Core. Each use needs its own tenant check. A call that removes all filters for another purpose, such as showing deleted records, also removes the tenant filter.
- Request state: check that the application keeps the tenant context in state that belongs to one request, and clears it when the request ends, including after an error.
- Background jobs: check that jobs and messages carry the tenant context of the request that created them, and that the worker sets the tenant context again before it reads or writes data.
- Shared components: check that cache keys, search indexes, storage paths, and log queries include the tenant.
- Database enforcement: where the database enforces the boundary with row-level security, check three things. The policy must cover every table with tenant data. The database role of the application must not be able to bypass the policy. The setting that carries the tenant must not outlive the transaction on a pooled connection. The OWASP [Multi-Tenant Application Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html#verify-tenant-isolation) lists these checks for PostgreSQL. In PostgreSQL, also review views created without `security_invoker`, to which the database applies the policies of the view owner, and functions defined with `SECURITY DEFINER`, which run with the privileges of their owner. An owner that also owns the table bypasses the policy unless the table uses `FORCE ROW LEVEL SECURITY`.

## Related Test Cases

- [Bypassing Authorization Schema](02-Bypassing_Authorization_Schema.md)
- [Privilege Escalation](03-Privilege_Escalation.md)
- [Insecure Direct Object References](04-Insecure_Direct_Object_References.md)
- [Web Cache Poisoning](../06-Configuration_and_Deployment_Management/14-Web_Cache_Poisoning.md)
- [Role Definitions](../07-Identity_Management/01-Role_Definitions.md)
- [Email Address Verification](../07-Identity_Management/05-Email_Address_Verification.md)
- [JSON Web Tokens](../10-Session_Management/10-JSON_Web_Tokens.md)
- [API Broken Object Level Authorization](../16-API_Testing/02-Broken_Object_Level_Authorization.md)
- [API Broken Function Level Authorization](../16-API_Testing/04-Broken_Function_Level_Authorization.md)
- [API Mass Assignment](../16-API_Testing/07-Mass_Assignment.md)
- [Inbound Webhooks](../16-API_Testing/09-Inbound_Webhooks.md)

## Remediation

- Derive the tenant context of each request on the server, from the authenticated user and the current memberships of that user. Treat a tenant identifier from the client as a selection, not as proof of access.
- Enforce the tenant filter at one point that every access to tenant data passes through, and also check the permission of the user on the object.
- Keep the tenant context in state that belongs to one request, and pass it explicitly to caches, search indexes, storage paths, exports, and background jobs.
- Evaluate roles per tenant, and separate the functions of the operator from the functions of a tenant.
- Answer a request for an object of another tenant in the same way as a request for an object that does not exist.
- Bind each sign-on configuration and each verified domain to one tenant, and use a proof value that is unique to the claiming tenant.
- Serve tenant-supplied content from a site that is separate from the application, and use the `__Host-` prefix for session cookies.
- Revoke sessions, tokens, and keys, and stop scheduled jobs, when a membership ends and after the removal of a tenant.
- Run automated tests with two tenants against every new endpoint and feature.

These measures correspond to requirements 8.2.1 (function-level access), 8.2.2 (data-specific access), 8.3.2 (immediate effect of authorization changes), and 8.4.1 (cross-tenant controls) of the OWASP Application Security Verification Standard (ASVS) 5.0. For more detail, see the OWASP [Multi-Tenant Application Security](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html), [Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), and [Insecure Direct Object Reference Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Insecure_Direct_Object_Reference_Prevention_Cheat_Sheet.html) cheat sheets.

## Tools

- [ZAP](https://www.zaproxy.org/) with the [Access Control Testing add-on](https://www.zaproxy.org/docs/desktop/addons/access-control-testing/), which compares the access of several users to the same resources
- [Burp Suite](https://portswigger.net/burp) with the [Autorize](https://github.com/Quitten/Autorize) extension, which repeats each request with the session of a second user
- Burp Suite with the [AuthMatrix](https://github.com/SecurityInnovation/AuthMatrix) extension, which runs a set of requests for a table of users and roles

## References

- [OWASP ASVS 5.0 V8: Authorization](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/en/0x17-V8-Authorization.md)
- [OWASP Top 10:2025 A01 Broken Access Control](https://owasp.org/Top10/2025/A01_2025-Broken_Access_Control/)
- [OWASP API Security Top 10 2023: API1:2023 Broken Object Level Authorization](https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/)
- [AWS Well-Architected SaaS Lens: Tenant Isolation](https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/tenant-isolation.html)
- [Azure Architecture Center: Architect Multitenant Solutions on Azure](https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/overview)
- [CWE-639: Authorization Bypass Through User-Controlled Key](https://cwe.mitre.org/data/definitions/639.html)
- [CWE-862: Missing Authorization](https://cwe.mitre.org/data/definitions/862.html)
- [CWE-863: Incorrect Authorization](https://cwe.mitre.org/data/definitions/863.html)
- [CWE-488: Exposure of Data Element to Wrong Session](https://cwe.mitre.org/data/definitions/488.html)
