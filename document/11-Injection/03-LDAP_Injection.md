# LDAP Injection

|ID          |
|------------|
|WSTG-INJT-03|

## Summary

The Lightweight Directory Access Protocol (LDAP) is used to store information about users, hosts, and many other objects. [LDAP injection](https://community.owasp.org/attacks/LDAP_Injection) is a server-side attack, which could allow sensitive information about users and hosts represented in an LDAP structure to be disclosed, modified, or inserted. This is done by manipulating input parameters afterwards passed to internal search, add, and modify functions.

A web application could use LDAP in order to let users authenticate or search other users' information inside a corporate structure. The goal of LDAP injection attacks is to inject LDAP search filters metacharacters in a query which will be executed by the application.

[RFC 4515](https://www.rfc-editor.org/rfc/rfc4515) defines a grammar on how to build a search filter on LDAPv3.

An LDAP search filter is constructed in Polish notation, also known as [Polish notation prefix notation](https://en.wikipedia.org/wiki/Polish_notation).

This means that a pseudo code condition on a search filter like this:

`find("cn=John & userPassword=mypass")`

will be represented as:

`find("(&(cn=John)(userPassword=mypass))")`

Boolean conditions and group aggregations on an LDAP search filter could be applied by using the following metacharacters:

| Metachar |  Meaning              |
|----------|-----------------------|
| &        |  Boolean AND          |
| \|       |  Boolean OR           |
| !        |  Boolean NOT          |
| =        |  Equals               |
| ~=       |  Approx               |
| >=       |  Greater than         |
| <=       |  Less than            |
| *        |  Any character        |
| ()       |  Grouping parenthesis |

More complete examples on how to build a search filter can be found in the related RFC.

A successful exploitation of an LDAP injection vulnerability could allow the tester to:

- Access unauthorized content
- Evade application restrictions
- Gather unauthorized information
- Add or modify Objects inside LDAP tree structure

## Test Objectives

- Identify LDAP injection points.
- Assess the severity of the injection.

## How to Test

### Manipulating Search Filters

Suppose a web application uses a search filter like the following one:

`searchfilter="(cn="+user+")"`

which is instantiated by an HTTP request like this:

`https://www.example.com/ldapsearch?user=John`

If the value `John` is replaced with a `*`, by sending the request:

`https://www.example.com/ldapsearch?user=*`

the filter will look like:

`searchfilter="(cn=*)"`

which matches every object with a 'cn' attribute equals to anything.

If the application is vulnerable to LDAP injection, it will display some or all of the user's attributes, depending on the application's execution flow and the permissions of the LDAP connected user.

A tester could use a trial-and-error approach, by inserting in the parameter `(`, `|`, `&`, `*` and the other characters, in order to check the application for errors.

### Bypassing Login

If a web application uses LDAP to check user credentials during the login process and it is vulnerable to LDAP injection, it is possible to bypass the authentication check by injecting an always true LDAP query (in a similar way to SQL and XPATH injection ).

Suppose a web application uses a filter to match LDAP user/password pair.

`searchlogin= "(&(uid="+user+")(userPassword={MD5}"+base64(pack("H*",md5(pass)))+"))";`

By using the following values:

```txt
user=*)(uid=*))(|(uid=*
pass=password
```

the search filter will results in:

`searchlogin="(&(uid=*)(uid=*))(|(uid=*)(userPassword={MD5}X03MO1qnZdYdgyfeuILPmQ==))";`

This string contains two filters. The first one, `(&(uid=*)(uid=*))`, is always true and no longer checks the password. If only that filter is evaluated, the tester will gain logged-in status as the first user in the LDAP tree.

A search request takes a single filter, so the string as a whole is not valid under [RFC 4515](https://www.rfc-editor.org/rfc/rfc4515), and the result depends on the LDAP client library and server. For example, the OpenLDAP client library rejects it with `Bad search filter (-7)` before sending a request, while the LDAP provider in Java encodes both filters and sends a malformed request, which the server may or may not accept. An error for this payload can therefore still indicate that the input reaches the filter.

If the payload is rejected, try one that keeps the filter valid. With `user=*` and `pass=password`, the filter becomes:

`searchlogin="(&(uid=*)(userPassword={MD5}X03MO1qnZdYdgyfeuILPmQ==))";`

which matches any user who has that password, without knowing a username.

## Tools

- [Apache Directory Studio](https://directory.apache.org/studio/), an LDAP browser and directory client
- `ldapsearch` from [OpenLDAP](https://www.openldap.org/), to send LDAP queries directly when testing a directory in scope

## References

- [LDAP Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LDAP_Injection_Prevention_Cheat_Sheet.html)

### Whitepapers

- [Sacha Faust: LDAP Injection: Are Your Applications Vulnerable?](https://networkdls.com/File/Entity/article-archive/ldap-injection.pdf)
- [IBM paper: Understanding LDAP](https://www.redbooks.ibm.com/redbooks/pdfs/sg244986.pdf)
- [RFC 4515: Lightweight Directory Access Protocol (LDAP): String Representation of Search Filters](https://www.rfc-editor.org/rfc/rfc4515)
- [LDAP injection](https://www.blackhat.com/presentations/bh-europe-08/Alonso-Parada/Whitepaper/bh-eu-08-alonso-parada-WP.pdf)
