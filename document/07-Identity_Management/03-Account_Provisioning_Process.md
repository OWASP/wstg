# Account Provisioning Process
 
|ID          |
|------------|
|WSTG-IDNT-03|
 
## Summary
 
The provisioning of accounts presents an opportunity for an attacker to create a valid account without application of the proper identification and authorization process.
 
Applications can provision accounts through several channels:
 
- Manual: an administrator creates, changes, and removes accounts in the user interface.
- System for Cross-domain Identity Management (SCIM): an identity provider (IdP), such as Okta or Microsoft Entra ID, manages accounts and groups through an API that the application exposes. [RFC 7643](https://datatracker.ietf.org/doc/html/rfc7643) defines the SCIM 2.0 schema, and [RFC 7644](https://datatracker.ietf.org/doc/html/rfc7644) defines the protocol.
- Just-in-time (JIT): the application creates or updates an account when a user signs in through single sign-on (SSO). It takes the values from a Security Assertion Markup Language (SAML) assertion or an OpenID Connect (OIDC) ID Token.
 
SCIM and JIT provisioning run without a person who reviews each change. They can also skip checks that the user interface enforces, such as email verification or limits on the roles that an administrator can grant. Weaknesses in these channels can let an attacker create privileged accounts, take over existing accounts, reach other tenants, or keep access that should have ended.
 
This test covers what the application does with the provisioning data. For the validation of the assertion or the ID Token itself, see [SAML Authentication](../08-Authentication/11-SAML_Authentication.md) and [OpenID Connect Relying Party](../08-Authentication/13-OpenID_Connect_Relying_Party.md). For accounts that members create by invitation, see [User Registration Process](02-User_Registration_Process.md#test-invitation-flows).
 
## Test Objectives
 
- Verify which accounts may provision other accounts and of what type.
- Identify every channel that creates, changes, or removes accounts.
- Assess whether the SCIM API authenticates its clients, and limits each client to its own tenant and to the roles it may grant.
- Assess whether JIT provisioning limits who can get an account, which roles they get, and which existing accounts they can reach.
- Verify that de-provisioning ends all access of the account.
 
## How to Test
 
Determine which roles are able to provision users and what sort of accounts they can provision.
 
- Is there any verification, vetting, and authorization of provisioning requests?
- Is there any verification, vetting, and authorization of de-provisioning requests?
- Can an administrator provision other administrators or just users?
- Can an administrator or other user provision accounts with privileges greater than their own?
- Can an administrator or user de-provision themselves?
- How are the files or resources owned by the de-provisioned user managed? Are they deleted? Is access transferred?
 
### Example
 
In WordPress, only a username and an email address are required to provision a user, as shown below:
 
![WordPress User Add](images/07-wordpress_useradd.png)\
*Figure 7.3-1: WordPress User Add*
 
De-provisioning of users requires the administrator to select the users to be de-provisioned, select **Delete** from the **Bulk actions** menu, and then apply this action. WordPress then asks what to do with the content owned by each user: delete it, or attribute it to another user.
 
![WordPress Delete Users](images/07-wordpress_delete_users.png)\
*Figure 7.3-2: WordPress Delete Users*
 
### Identify Automated Provisioning
 
Find out whether the application provisions accounts automatically:
 
- Look for settings such as "SCIM", "directory sync", "user provisioning", or "automatic account creation" in the administration pages and the product documentation. Some applications offer these features only in certain plans, so ask for a test tenant that includes them.
- Sign in through SSO with an identity that has no account in the application. If the sign-in creates an account, JIT provisioning is active.
- Ask the application owner which channel controls each account attribute, and which role a new account gets.
 
If more than one channel is active, compare them. A limit in the user interface does not protect the application if SCIM or JIT provisioning accepts the same change without that limit.
 
The following tests create, change, and delete accounts. Use only tenants, accounts, mailboxes, and IdPs that you control, and prefer a test environment.
 
### Test SCIM Provisioning
 
A SCIM client is privileged by design, because it manages the accounts of its tenant. That alone is not a finding. Look for access without a valid SCIM credential, access outside the tenant, and changes that exceed the rights of the tenant administrator who configured the client.
 
Prepare two tenants, A and B, each with a SCIM token and a standard user.
 
#### Discover the SCIM Endpoints
 
The administration page where a tenant configures SCIM usually shows the base URL. If it does not, try common base paths such as `/scim/v2`, `/api/scim/v2`, and `/scim`. The path or the hostname can also contain a tenant identifier. Below the base path, request the endpoints that RFC 7644 defines:
 
- `/ServiceProviderConfig`, `/ResourceTypes`, and `/Schemas`: describe the supported features, resources, and attributes.
- `/Users` and `/Groups`: manage accounts and groups.
- `/Bulk`, `/.search`, and `/Me`: send several operations in one request, search with `POST`, and refer to the account of the caller. These endpoints are optional.
 
For example:
 
```http
GET /scim/v2/ServiceProviderConfig HTTP/1.1
Host: example.com
```
 
```http
HTTP/1.1 200 OK
Content-Type: application/scim+json
 
{
  "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServiceProviderConfig"],
  "patch": {"supported": true},
  "bulk": {"supported": true, "maxOperations": 1000, "maxPayloadSize": 1048576},
  "changePassword": {"supported": true},
  [...]
}
```
 
Record whether the server supports `patch`, `bulk`, and `changePassword`, because these features decide which of the following tests apply. In the response of `/Schemas`, look for attributes that can control access, including those in custom extensions.
 
A response from `/ServiceProviderConfig` without authentication is not a finding by itself. [RFC 7643 section 5](https://datatracker.ietf.org/doc/html/rfc7643#section-5) recommends that clients can read the supported authentication schemes before they authenticate.
 
#### Test SCIM Authentication
 
1. Send a request to each endpoint without an `Authorization` header, with an empty token, and with an invalid token. Repeat the test with every HTTP method that the endpoint supports, because a server can protect `GET /Users` but not `POST /Users` or `/Bulk`. For example:
 
    ```http
    POST /scim/v2/Users HTTP/1.1
    Host: example.com
    Content-Type: application/scim+json
 
    {
      "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
      "userName": "scim-test@example.org",
      "active": true
    }
    ```
 
    The server must respond with `401 Unauthorized` and must not create the account.
 
2. Send the same requests with the session cookie and with the regular API token of a standard user. These credentials must not give access to other accounts. If users can manage their own account through `/Me`, check that they cannot change attributes such as `roles` or `active`.
3. Sign in with each role, and try to create, view, and revoke a SCIM token. Only a role that can manage all accounts of the tenant should be able to do this. The application should show the full token only once, when it creates the token.
4. Send the SCIM token to the regular API of the application. The token should not give access to functions or data that provisioning does not need.
5. Check the lifetime of the token. [RFC 7644 section 7.4](https://datatracker.ietf.org/doc/html/rfc7644#section-7.4) requires a limited lifetime for bearer tokens, but some applications issue static tokens that never expire. Replace the token, revoke it, and turn off SCIM for the tenant. After each step, check that the server rejects the old token.
6. Create a token as one administrator, and then remove that administrator from the tenant. The removed administrator can still have a copy of the token. If the token still works, check that the other administrators can see it and revoke it.
 
For other tests of token transmission, scope, and exposure, see [Testing API Authentication Mechanisms](../16-API_Testing/05-Authentication_Mechanisms.md#test-api-key-security).
 
#### Test Tenant Isolation in SCIM
 
SCIM does not define how a server separates tenants ([RFC 7644 section 6](https://datatracker.ietf.org/doc/html/rfc7644#section-6)), so each application implements its own checks. Use the token of tenant A in all of these tests:
 
1. Request a user of tenant B by ID:
 
    ```http
    GET /scim/v2/Users/<tenant-b-user-id> HTTP/1.1
    Host: example.com
    Authorization: Bearer <tenant-a-scim-token>
    ```
 
    Repeat the test with `PUT`, `PATCH`, and `DELETE`, and with a group of tenant B. The response must be the same as for an ID that does not exist, and nothing must change in tenant B.
 
2. If the path, the hostname, or a header names the tenant, replace that value with the identifier of tenant B.
3. List all users, and then search for a user of tenant B, for example with `GET /scim/v2/Users?filter=userName%20eq%20%22user-b%40example.net%22`. Repeat the search with `POST /scim/v2/Users/.search`. The values in `Resources` and `totalResults` must cover only tenant A.
4. Add the ID of a user of tenant B to the `members` of a group in tenant A. The server must refuse the ID, and must not disclose the name or the email address of that user.
5. If the server supports `/Bulk`, send one request that contains operations for users of both tenants. The server must check each operation. Read the `status` of each operation in the response body, because the response itself can be `200 OK` when an operation fails.
6. Create a user in tenant A with the `userName` and the email address of a user of tenant B. A `409 Conflict` response tells tenant A that the account exists. See [Account Enumeration and Guessable User Account](04-Account_Enumeration_and_Guessable_User_Account.md). If the server returns or links the existing account instead, check whether tenant A can now change it, as described in [Test Account Takeover Through SCIM](#test-account-takeover-through-scim).
 
See also [API Broken Object Level Authorization](../16-API_Testing/02-Broken_Object_Level_Authorization.md).
 
#### Test Privilege Escalation Through SCIM
 
First, find out which roles a tenant administrator can grant in the user interface. Then try to give a test user of tenant A a role above that limit, such as the owner of the tenant or a role for the staff of the application vendor. For example:
 
```http
PATCH /scim/v2/Users/<user-id> HTTP/1.1
Host: example.com
Authorization: Bearer <tenant-a-scim-token>
Content-Type: application/scim+json
 
{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
  "Operations": [
    {"op": "replace", "path": "roles", "value": [{"value": "owner"}]}
  ]
}
```
 
A success status is not proof, because a server can ignore an attribute that it does not support. Read the user again, and sign in as the user to check the effective permissions.
 
Test each attribute that can affect access:
 
- `roles`, `entitlements`, and custom extension attributes: these have no standard values, so use the role names that the application shows in its user interface, API responses, or documentation.
- `groups`: this attribute is read-only on a user ([RFC 7643 section 4.1.2](https://datatracker.ietf.org/doc/html/rfc7643#section-4.1.2)). A request that changes it on `/Users` must not change the membership.
- `members` and `displayName` of a group: add the test user to a group that maps to a privileged role. Also create a group with the name of a built-in role, such as `admin`, or rename an existing group to that name. The name alone must not grant the role.
- `active`: check whether the client can reactivate an account that the application suspended for another reason, such as abuse.
- `id` and `externalId`: the server must assign the `id` itself and must not use a value from the client. The client chooses the `externalId`, so the server must not use it as an internal identifier. Create a user whose `externalId` is the internal ID of another account that you control, and check which account the new user can access. In [CVE-2025-41115](https://grafana.com/security/security-advisories/cve-2025-41115/), a numeric `externalId` could override internal user IDs in Grafana and lead to impersonation or privilege escalation.
 
Repeat the successful and the rejected changes in the other forms that the protocol allows, because the server can validate each form in different code:
 
- `POST` when you create the user, and `PUT` when you replace it.
- `PATCH` without a `path`, where the attribute name is part of the value: `{"op": "replace", "value": {"roles": [{"value": "owner"}]}}`.
- The same operation inside a `/Bulk` request.
 
See also [API Mass Assignment](../16-API_Testing/07-Mass_Assignment.md).
 
#### Test Account Takeover Through SCIM
 
A tenant should control only the accounts that it owns. Test whether its SCIM client can also take over an account that existed before, or that has access outside the tenant:
 
1. Register account C with an address in a mailbox that you control, and do not add it to a tenant. Store recognizable test data in it, or add it to tenant B.
2. Bring account C into tenant A through every way that the application offers, such as an invitation or a SCIM request that creates a user with the same email address. Record whether the owner of account C has to agree.
3. With the token of tenant A, change the email address of account C to a second mailbox that you control:
 
    ```http
    PATCH /scim/v2/Users/<account-c-id> HTTP/1.1
    Host: example.com
    Authorization: Bearer <tenant-a-scim-token>
    Content-Type: application/scim+json
 
    {
      "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
      "Operations": [
        {"op": "replace", "path": "emails[type eq \"work\"].value", "value": "second-mailbox@example.net"}
      ]
    }
    ```
 
4. Request a password reset or a sign-in link for the new address. If it opens account C with the data from step 1, tenant A can take over the account. [CVE-2022-1680](https://nvd.nist.gov/vuln/detail/CVE-2022-1680) describes this problem in GitLab.
5. Repeat steps 3 and 4 with `userName`. If the server supports `changePassword`, also set the `password` attribute, and try to sign in with the new password.
 
Then test whether the application treats an address from SCIM as verified. In tenant A, create a user with an address in a domain that tenant A has not verified. The user must not get anything that depends on the ownership of that address or domain. See [Email Address Verification](05-Email_Address_Verification.md#identify-email-based-trust).
 
#### Test De-Provisioning Through SCIM
 
An IdP can de-provision a user in two ways. It can set `active` to `false`, or it can send a `DELETE` request. Test both, because clients differ. For example, Okta [does not send `DELETE` requests for users](https://developer.okta.com/docs/api/openapi/okta-scim/guides/scim-20/), so an application that revokes access only on `DELETE` never revokes the access of these users.
 
1. As a test user, create every kind of access that the application offers, such as two browser sessions, a mobile session, an API token, and an OAuth grant with a refresh token. If the user can also have a local password, set one.
2. Deactivate the user:
 
    ```http
    PATCH /scim/v2/Users/<user-id> HTTP/1.1
    Host: example.com
    Authorization: Bearer <tenant-a-scim-token>
    Content-Type: application/scim+json
 
    {
      "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
      "Operations": [
        {"op": "replace", "path": "active", "value": false}
      ]
    }
    ```
 
3. Use every session and token from step 1 again, immediately and then at intervals. Record how long each one still works. A self-contained access token can remain valid until it expires, but the application must not renew it.
4. Try to sign in again with every method that the application offers, such as a local password, a password reset, a social login, and SSO.
5. Reactivate the user, and use the old sessions and tokens again. If an old session works, the application only blocked it and did not end it.
6. Repeat steps 1 to 4 with `DELETE /scim/v2/Users/<user-id>`. After the request, SCIM must return `404 Not Found` for the user ([RFC 7644 section 3.6](https://datatracker.ietf.org/doc/html/rfc7644#section-3.6)). This status shows only that SCIM hides the user, so check the sessions and tokens too.
7. Create a new user with the same `userName` and email address as the deleted user. Check whether the new user gets the old roles, tokens, or data.
8. Remove a user from a group that grants a role, and check whether the user loses the role in the current session.
 
Also deactivate users with the request formats that common IdPs send. Okta can use `PUT` with the whole user or `PATCH` without a `path`, and Microsoft Entra ID can [send the value as a string](https://learn.microsoft.com/en-us/entra/identity/app-provisioning/application-provisioning-config-problem-scim-compatibility):
 
```json
{"op": "replace", "value": {"active": false}}
```
 
```json
{"op": "Replace", "path": "active", "value": "False"}
```
 
The server must either deactivate the user or respond with an error. If it responds with a success status and the user stays active, the IdP reports that the user has no access while the account still works.
 
### Test JIT Provisioning
 
These tests need an IdP where you control the claims, such as a local [Keycloak](https://www.keycloak.org/) server that you connect to tenant A.
 
#### Test Who Can Get an Account
 
1. Sign in with an identity from an IdP or an IdP tenant that nobody connected to the application. A shared IdP can issue valid tokens for users of any organization, so a valid signature is not enough. For example, the application must check the [`tid` claim](https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation) from Microsoft Entra ID, or the [`hd` claim](https://developers.google.com/identity/openid-connect/openid-connect) from Google. The new identity must not join an existing tenant.
2. If the application selects the tenant by email domain, sign in through the IdP of tenant A with an address in the domain of tenant B. The account must not join tenant B.
3. Turn off JIT provisioning for tenant A, and sign in with a new identity. The application must not create an account.
4. Remove a user in the application or through SCIM, and then sign in as that user through SSO. JIT provisioning must not reactivate or create the account, unless the application owner documents this as intended.
 
#### Test Trust in Claims
 
Add claims that the application could use for authorization. The following ID Token payload contains role and group claims that the administrator of tenant A did not map to a role:
 
```json
{
  "iss": "https://idp.example.net",
  "sub": "tester-a",
  "aud": "example-app",
  "email": "tester-a@example.org",
  "email_verified": false,
  "role": "owner",
  "groups": ["admin"],
  [...]
}
```
 
For SAML, add the same values as attributes in the `AttributeStatement` of the assertion.
 
1. Sign in with a new identity and these claims. The account must get the default role with the lowest privileges, and the application must ignore the claims without a mapping.
2. As the tenant administrator, map a group to a role. The application must refuse a role that this administrator cannot grant to a user directly. Then sign in with a group whose name only contains the mapped name, such as `not-admin` for `admin`. The application must not assign the role.
3. Remove the user from the group in the IdP, and sign in again. Repeat the test with a token that has no `groups` claim. If the application keeps the old role, a user who lost the group still has the privileges.
4. In the IdP, sign in as the test user and change the values that users can edit, such as the display name or the email address. Then sign in to the application. These values must not change the role, the tenant, or the account that you get.
 
#### Test Links to Existing Accounts
 
1. Create a local account with an address in a mailbox that you control.
2. Sign in through the IdP of tenant A with a new identity that has the same address. Send `email_verified` with the value `false`, and then omit the claim.
3. Check which account you get. The application must not open or link the existing account until its owner proves control of it, for example by signing in to it first.
4. Repeat the test with an existing account that belongs to tenant B, and with one that has a privileged role.
 
For more cases, see [Email and Account-Linking Lifecycle](../08-Authentication/13-OpenID_Connect_Relying_Party.md#email-and-account-linking-lifecycle) for OIDC and [Test NameID and Attribute Handling](../08-Authentication/11-SAML_Authentication.md#test-nameid-and-attribute-handling) for SAML.
 
#### Test Access After Removal at the IdP
 
JIT provisioning runs only when a user signs in. The application therefore does not learn that the IdP disabled or deleted a user, unless it also uses another channel such as SCIM.
 
1. Sign in as a JIT-provisioned user, and create every kind of access that the application offers, such as a session, an API token, and an OAuth grant with a refresh token.
2. Disable the user at the IdP.
3. Check how long each session and token still works. Report access without an expiry date, such as a personal API token that works until an administrator removes it.
 
## Related Test Cases
 
- [Role Definitions](01-Role_Definitions.md)
- [User Registration Process](02-User_Registration_Process.md)
- [Email Address Verification](05-Email_Address_Verification.md)
- [SAML Authentication](../08-Authentication/11-SAML_Authentication.md)
- [OpenID Connect Relying Party](../08-Authentication/13-OpenID_Connect_Relying_Party.md)
- [Privilege Escalation](../09-Authorization/03-Privilege_Escalation.md)
- [API Broken Object Level Authorization](../16-API_Testing/02-Broken_Object_Level_Authorization.md)
- [API Mass Assignment](../16-API_Testing/07-Mass_Assignment.md)
 
## Remediation
 
- Enforce the same authorization rules, role limits, and email verification on every provisioning channel.
- Accept only dedicated credentials on the SCIM API. Limit each credential to one tenant and to provisioning, set an expiry date, and let administrators replace and revoke it.
- Derive the tenant from the credential. If the request names a different tenant, refuse the request. Check the tenant of every ID in the path, the body, and each bulk operation.
- Use an allowlist of the attributes and roles that SCIM and JIT provisioning can set. Treat `externalId` as an opaque value of the tenant, and never as an internal identifier.
- Do not let a tenant change the email address, the username, or the password of an account that has access outside the tenant.
- When a user is deactivated or deleted, end all sessions and revoke all API tokens, refresh tokens, and grants. Respond with an error to a SCIM value that the application cannot process.
- For JIT provisioning, accept identities only from the IdP that the tenant connected, and identify users by the issuer and the subject. Assign the lowest role by default, and update mapped roles at every sign-in.
- Log every change with the channel and the credential that made it, and alert on new privileged accounts.
 
## Tools
 
While the most thorough and accurate approach to completing this test is to conduct it manually, HTTP proxy tools can also be useful.
 
- [Zed Attack Proxy (ZAP)](https://www.zaproxy.org/)
- [Burp Suite](https://portswigger.net/burp)
- [scim2-cli](https://github.com/python-scim/scim2-cli), a command-line client that sends SCIM requests
- [Keycloak](https://www.keycloak.org/), an open source IdP where you can set the claims and attributes for a test user
 
## References
 
- [RFC 7643 - SCIM: Core Schema](https://datatracker.ietf.org/doc/html/rfc7643)
- [RFC 7644 - SCIM: Protocol](https://datatracker.ietf.org/doc/html/rfc7644)
- [OWASP Application Security Verification Standard (ASVS) 5.0](https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en), requirements 6.8.1, 7.4.2, and 8.4.1
- [OWASP Multi-Tenant Application Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html)
- [Doyensec: SCIM Hunting - Beyond SSO](https://blog.doyensec.com/2025/05/08/scim-hunting.html)
