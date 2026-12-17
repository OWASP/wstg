# Bypassing Authentication Schema

|ID          |
|------------|
|WSTG-ATHN-03|

## Summary

In computer security, authentication is the process of attempting to verify the digital identity of the sender of a communication. A common example of such a process is the log on process. Testing the authentication schema means understanding how the authentication process works and using that information to circumvent the authentication mechanism.

While most applications require authentication to gain access to private information or to execute tasks, not every authentication method is able to provide adequate security. Negligence, ignorance, or simple understatement of security threats often result in authentication schemes that can be bypassed by simply skipping the log in page and directly calling an internal page that is supposed to be accessed only after authentication has been performed.

In addition, it is often possible to bypass authentication measures by tampering with requests and tricking the application into thinking that the user is already authenticated. This can be accomplished either by modifying the given URL parameter, by manipulating the form, or by counterfeiting sessions.

Problems related to the authentication schema can be found at different stages of the software development lifecycle (SDLC), like the design, development, and deployment phases:

- In the design phase errors can include a wrong definition of application sections to be protected, the choice of not applying strong encryption protocols for securing the transmission of credentials, and many more.
- In the development phase errors can include the incorrect implementation of input validation functionality or not following the security best practices for the specific language.
- In the application deployment phase, there may be issues during the application setup (installation and configuration activities) due to a lack in required technical skills or due to the lack of good documentation.

## Test Objectives

- Ensure that authentication is applied across all services that require it.

## How to Test

There are several methods of bypassing the authentication schema that is used by a web application:

- Parameter modification
- Session ID prediction
- SQL injection

### Parameter Modification

Another problem related to authentication design is when the application verifies a successful log in on the basis of a fixed value parameters. A user could modify these parameters to gain access to the protected areas without providing valid credentials. In the example below, the "authenticated" parameter is changed to a value of "yes", which allows the user to gain access. In this example, the parameter is in the URL, but a proxy could also be used to modify the parameter, especially when the parameters are sent as form elements in a POST request or when the parameters are stored in a cookie.

A request to `/account?authenticated=no` is redirected to the login page, while the same request with `yes` returns the account page:

```http
GET /account?authenticated=yes HTTP/1.1
Host: www.example.com
User-Agent: curl/8.5.0
Accept: */*

HTTP/1.1 200 OK
Server: nginx/1.24.0 (Ubuntu)
Date: Tue, 15 Dec 2026 16:03:09 GMT
Content-Type: text/html; charset=UTF-8
Transfer-Encoding: chunked
Connection: keep-alive
X-Powered-By: PHP/8.3.6

<!DOCTYPE html>
<html>
<head><title>Account</title></head>
<body><h1>You are authenticated</h1></body>
</html>
```

### Session ID Prediction

Many web applications manage authentication by using session identifiers (session IDs). Therefore, if session ID generation is predictable, a malicious user could be able to find a valid session ID and gain unauthorized access to the application, impersonating a previously authenticated user.

In the following figure, values inside cookies increase linearly, so it could be easy for an attacker to guess a valid session ID.

![Cookie Values Over Time](images/08-basm-sessid.jpg)\
*Figure 8.3-1: Cookie Values Over Time*

In the following figure, values inside cookies change only partially, so it's possible to restrict a brute force attack to the defined fields shown below.

![Partially Changed Cookie Values](images/08-basm-sessid2.jpg)\
*Figure 8.3-2: Partially Changed Cookie Values*

### SQL Injection (HTML Form Authentication)

SQL Injection is a widely known attack technique. This section is not going to describe this technique in detail as there are several sections in this guide that explain injection techniques beyond the scope of this section.

If the application builds its login query by concatenating the input, such as `SELECT id FROM users WHERE username = '$username' AND password = '$hash'`, a username of `admin'-- -` comments out the password check and logs in as `admin`:

```http
POST /login HTTP/1.1
Host: www.example.com
User-Agent: curl/8.5.0
Accept: */*
Content-Length: 41
Content-Type: application/x-www-form-urlencoded

username=admin%27--%20-&password=anything

HTTP/1.1 302 Found
Server: nginx/1.24.0 (Ubuntu)
Date: Tue, 15 Dec 2026 16:03:09 GMT
Content-Type: text/html; charset=UTF-8
Transfer-Encoding: chunked
Connection: keep-alive
X-Powered-By: PHP/8.3.6
Set-Cookie: PHPSESSID=qpfdqihgsq3bv0u3l6gnl9aaui; path=/
Expires: Thu, 19 Nov 1981 08:52:00 GMT
Cache-Control: no-store, no-cache, must-revalidate
Pragma: no-cache
Location: /account
```

The same request with the username `admin` returns `401 Unauthorized`. The space after `--` matters: MySQL treats `--` as a comment only when whitespace follows it (`admin'#` works too). See [Testing for SQL Injection](../11-Injection/01-SQL_Injection.md) for other payloads and techniques.

### PHP Loose Comparison

If an attacker has been able to retrieve the application source code by exploiting a previously discovered vulnerability (for example, directory traversal), or from a web repository (Open Source Applications), it could be possible to perform refined attacks against the implementation of the authentication process. phpBB 2.0.12 had a well-known authentication bypass of this kind, and the same class of bug still appears in code that compares secrets or hashes with the loose `==` operator.

In the following example, a "remember me" cookie holds a JSON object with the user ID and a token. At line 3 the cookie is decoded into the `$cookie` array, and at line 6 the token stored for that user in the back-end database (`$user['remember_token']`) is compared to the one supplied by the user (`$cookie['token']`).

```php
1. <?php
2. if (isset($_COOKIE['remember'])) {
3.     $cookie = json_decode($_COOKIE['remember'], true);
4.     $user = find_user((int) $cookie['userid']);
5.     // Log the user in automatically
6.     if ($user && $cookie['token'] == $user['remember_token']) {
7.         login($user);
8.     }
9. }
```

In PHP, a loose comparison between a non-empty string and the boolean `true` is always `true`, so by supplying the following cookie, it is possible to bypass the authentication control and log in as administrator, whose `userid` is 2:

```text
{"userid":2,"token":true}  // original value: {"userid":1337,"token":"8b8e9715d12e4ca12c4c3eb4865aaf6a"}
```

Here is what changed in this value:

1. `token` is now the boolean `true` instead of the string `"8b8e9715d12e4ca12c4c3eb4865aaf6a"`.
2. `userid` is now set to the admin ID: the regular user ID `1337` is replaced with `2`.

Comparing the token with `hash_equals()` after checking that it is a string, or with the strict `===` operator, prevents this.

### PHP Magic Hashes

A similar issue can occur in PHP when hashes are loosely compared, and end up being evaluated as numbers.

PHP supports the use of [scientific notation](https://en.wikipedia.org/wiki/Scientific_notation) for numbers, so the number `2e4` is treated as "two times ten to the power of four", which equals 20,000. Similarly, a number such as `0e4` would be "zero times ten to the power of four", which equals zero. Because zero times anything is zero, this means that a comparison such as `0e2 == 0e3` would evaluate to true, because both sides equal zero.

This can be exploitable where two password hashes are compared, and both of them are in the form of string of zeros, the letter "e", and then a string of numbers. Consider the following code:

```php
<?php
{
    if (md5('240610708') == md5('QLTHNDT')) {
        print("Passwords match");
    } else {
        print("Passwords are different");
    }                                                                           
}
```

The two passwords are clearly different, but since they both hash to strings that equal zero in scientific notation ("0e462097431906509019562988736854" and "0e405967825401955372549139051580" respectively), the comparison will return true and the user will be logged in.

In order to test for this, first you need to identify the type of hashing used by the application. Then you can set a password on a user account that produces this type of hash, and then attempt to login with a different password that would produce a different hashes that would also evaluate to zero. Strings for various password hashes are available in the [spaze/hashes](https://github.com/spaze/hashes) GitHub repository.

> Note: PHP 8 changed how numbers are compared with non-numeric strings (for example `0 == "abc"` is now `false`). However, two numeric strings such as `"0e462097431906509019562988736854"` and `"0e405967825401955372549139051580"` are still compared as numbers by `==`, so magic hash collisions remain exploitable on current PHP versions. Secure code should use `password_verify()` for passwords, and `hash_equals()` or the strict `===` operator for other secret comparisons.

If this is successful, it not only implies that the application is insecurely comparing password hashes, but also that they're not salting passwords, and most likely that they're using a legacy hashing algorithm.

### Passwords of the Same Length Working

Occasionally applications will allow users to login by entering any password that is the correct length as the actual password. This is a fairly unusual issue, and suggests significant flaws in how passwords are being stored and processed.

One possible cause for this issue is character encoding problems between different parts of the application, as unknown or invalid characters are often represented with a `?` character, which some languages such as SQL treat as a single character wildcard. Thus a comparison of a string like `password` and `????????` may return true if they wildcards are interpreted, such as in a SQL `LIKE` comparison.

> Note: This also implies that passwords are either being stored in plain text, or using reversible encryption.

Testing is simple: try and login to an account with a password that is incorrect, but is the same length as a valid one.

## Tools

- [WebGoat](https://owasp.org/www-project-webgoat/)
- [Zed Attack Proxy (ZAP)](https://www.zaproxy.org)

## References

- [Niels Teusink: phpBB 2.0.12 authentication bypass](http://blog.teusink.net/2008/12/classic-bug-phpbb-2012-authentication.html)
- [David Endler: "Session ID Brute Force Exploitation and Prediction"](https://web.archive.org/web/20250711045439/https://www.cgisecurity.com/lib/SessionIDs.pdf)
