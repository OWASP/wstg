# NoSQL Injection

|ID          |
|------------|
|WSTG-INJT-02|

## Summary

NoSQL databases provide looser consistency restrictions than traditional SQL databases. By requiring fewer relational constraints and consistency checks, NoSQL databases often offer performance and scaling benefits. Yet these databases are still potentially vulnerable to injection attacks, even if they aren't using the traditional SQL syntax. Because these NoSQL injection attacks may execute within a [procedural language](https://en.wikipedia.org/wiki/Procedural_programming), rather than in the [declarative SQL language](https://en.wikipedia.org/wiki/Declarative_programming), the potential impacts are greater than traditional SQL injection.

NoSQL database calls are written in the application's programming language, a custom API call, or formatted according to a common convention (such as `XML`, `JSON`, or `LINQ`). Malicious input targeting those specifications may not trigger the primarily application sanitization checks. For example, filtering out common HTML special characters such as `< > & ;` will not prevent attacks against a JSON API, where special characters include `/ { } :`.

There are hundreds of NoSQL databases available for use within an application, providing APIs in a variety of languages and relationship models. Each offers different features and restrictions. Because there is not a common language between them, example injection code will not apply across all NoSQL databases. For this reason, anyone testing for NoSQL injection attacks will need to familiarize themselves with the syntax, data model, and underlying programming language in order to craft specific tests.

NoSQL injection attacks may execute in different areas of an application than traditional SQL injection. Where SQL injection would execute within the database engine, NoSQL variants may execute during within the application layer or the database layer, depending on the NoSQL API used and data model. Typically NoSQL injection attacks will execute where the attack string is parsed, evaluated, or concatenated into a NoSQL API call.

Additional timing attacks may be relevant to the lack of concurrency checks within a NoSQL database. These are not covered under injection testing. At the time of writing MongoDB is the most widely used NoSQL database, and so all examples will feature MongoDB APIs.

## Test Objectives

- Identify NoSQL injection points.
- Assess whether query operators or server-side JavaScript can be injected.
- Assess the severity of the injection and the level of access that can be achieved through it.

## How to Test

### Operator Injection

Many applications pass decoded request data straight into a query object. If the application or framework turns structured input into objects, a tester can replace an expected value with a query operator. JSON APIs accept such objects directly:

```json
{"username": "admin", "password": {"$ne": null}}
```

Frameworks that parse bracket notation into nested objects, such as PHP, or Express with the `extended` query parser or `express.urlencoded({ extended: true })` (both the default before Express 5), produce the same object from a query string or form body such as `username=admin&password[$ne]=x`. If the application builds a query like `find({ username: input.username, password: input.password })`, the password condition becomes "not equal to `x`" and the login succeeds without the password.

To test for operator injection:

- Replace string values with operator objects, such as `{"$ne": null}`, `{"$gt": ""}`, or `{"$exists": true}`, in JSON bodies, and use bracket notation (`param[$ne]=x`) in query strings and form bodies.
- Use `{"$regex": "^a"}` and similar patterns to extract a value one character at a time from differences between responses.
- Use `$in` and `$nin` with arrays to match many values at once, for example to enumerate usernames.

### NoSQL Injection Vulnerabilities in MongoDB

The MongoDB API expects BSON (Binary JSON) calls, and includes a secure BSON query assembly tool. However, according to MongoDB documentation - unserialized JSON and [JavaScript expressions](https://docs.mongodb.org/manual/faq/developers/#javascript) are permitted in several alternative query parameters. The most commonly used API call allowing arbitrary JavaScript input is the `$where` operator.

The MongoDB `$where` operator typically is used as a simple filter or check, as it is within SQL.

`db.myCollection.find( { $where: "this.credits`` ``==`` ``this.debits" } );`

Optionally JavaScript is also evaluated to allow more advanced conditions.

`db.myCollection.find( { $where: function() { return obj.credits - obj.debits < 0; } } );`

Starting in MongoDB 8.0, server-side JavaScript (`$where`, `$function`, and `$accumulator`) is deprecated, but it still runs unless it has been disabled in the server configuration, so test for it on any version.

### Example 1

If an attacker were able to manipulate the data passed into the `$where` operator, that attacker could include arbitrary JavaScript to be evaluated as part of the MongoDB query. An example vulnerability is exposed in the following code, if user input is passed directly into the MongoDB query without sanitization.

`db.myCollection.find( { active: true, $where: function() { return obj.credits - obj.debits < $userInput; } } );;`

As with testing other types of injection, one does not need to fully exploit the vulnerability to demonstrate a problem. By injecting special characters relevant to the target API language, and observing the results, a tester can determine if the application correctly sanitized the input. For example within MongoDB, if a string containing any of the following special characters were passed unsanitized, it would trigger a database error.

`' " \ ; { }`

With normal SQL injection, a similar vulnerability would allow an attacker to execute arbitrary SQL commands - exposing or manipulating data at will. However, because JavaScript is a fully featured language, not only does this allow an attacker to manipulate data, but also to run arbitrary code. For example, instead of just causing an error when testing, a full exploit would use the special characters to craft valid JavaScript.

This input `(function(){var date=new Date(),curDate; do{curDate = new Date();}while(curDate-date<10000); return 0;})()` inserted into `$userInput` in the above example code would result in the following JavaScript function being executed. This specific attack string would keep a CPU core of the MongoDB server busy for ten seconds for each document that the function checks.

`function() { return obj.credits - obj.debits < (function(){var date=new Date(),curDate; do{curDate = new Date();}while(curDate-date<10000); return 0;})(); }`

The loop has to be part of the returned expression. Code that follows `0;` never runs, because the `return` statement has already ended the function. MongoDB [runs the function for each document](https://www.mongodb.com/docs/manual/reference/operator/query/where/) that matches the other query conditions, so the delay adds up. Use a short delay when testing, and expect none if no document matches.

### Example 2

Even if the input used within queries is completely sanitized or parameterized, there is an alternate path in which one might trigger NoSQL injection. Many NoSQL instances have their own reserved variable names, independent of the application programming language.

For example within MongoDB, the `$where` syntax itself is a reserved query operator. It needs to be passed into the query exactly as shown; any alteration would cause a database error. However, because `$where` is also a valid PHP variable name, it may be possible for an attacker to insert code into the query by creating a PHP variable named `$where`. The PHP MongoDB documentation explicitly warns developers:

> Please make sure that for all special query operators (starting with `$`) you use single quotes so that PHP doesn't try to replace `$exists` with the value of the variable `$exists`.

Even if a query depended on no user input, such as the following example, an attacker could exploit MongoDB by replacing the operator with malicious data.

`db.myCollection.find( { $where: function() { return obj.credits - obj.debits < 0; } } );`

One way to potentially assign data to PHP variables is via HTTP Parameter Pollution (see: [HTTP Parameter pollution](18-HTTP_Parameter_Pollution.md)). By creating a variable named `$where` via parameter pollution, one could trigger a MongoDB error indicating that the query is no longer valid. Any value of `$where` other than the string `$where` itself, should suffice to demonstrate vulnerability. An attacker would develop a full exploit by inserting the following:

`$where: function() { //arbitrary JavaScript here }`

## Remediation

- Check the type of every value before it is used in a query, and reject objects or arrays where a string or number is expected. A schema validation layer can enforce this.
- Build queries from explicitly chosen fields instead of passing request objects through.
- Reject or strip keys that start with `$` in user-supplied objects, for example with Mongoose's `sanitizeFilter` option.
- Disable server-side JavaScript if the application does not need it (the `security.javascriptEnabled` setting in MongoDB).

## Tools

- [ZAP](https://www.zaproxy.org/) and [Burp Suite](https://portswigger.net/burp), to resend requests with operator objects and bracket notation.
- [NoSQLMap](https://github.com/codingo/NoSQLMap), to automate MongoDB injection and enumeration.

## References

- [PortSwigger Web Security Academy: NoSQL injection](https://portswigger.net/web-security/nosql-injection)
- [MongoDB: Server-side JavaScript](https://www.mongodb.com/docs/manual/core/server-side-javascript/)

### Injection Payloads

- [Injection payload wordlist with examples of NoSQL Injection for MongoDB](https://github.com/cr0hn/nosqlinjection_wordlists)

### Whitepapers

- [Bryan Sullivan from Adobe: "NoSQL, But Even Less Security"](https://repository.root-me.org/Exploitation%20-%20Web/EN%20-%20NoSQL%20But%20Even%20Less%20Security.pdf)
- [Erlend from Bekk Consulting: Security NOSQL-injection](https://erlend.oftedal.no/blog/?blogid=110)
- [Felipe Aragon from Syhunt: "NoSQL/SSJS Injection"](https://www.syhunt.com/en/?n=Articles.NoSQLInjection)
- [MongoDB Documentation: "How does MongoDB address SQL or Query injection?"](https://docs.mongodb.org/manual/faq/developers/#how-does-mongodb-address-sql-or-query-injection)
- [PHP Documentation: "MongoDB Driver Classes"](https://www.php.net/manual/en/book.mongodb.php)
- [Hacking NodeJS and MongoDB](https://blog.websecurify.com/2014/08/hacking-nodejs-and-mongodb.html)
- [Attacking NodeJS and MongoDB](https://blog.websecurify.com/2014/08/attacks-nodejs-and-mongodb-part-to.html)
