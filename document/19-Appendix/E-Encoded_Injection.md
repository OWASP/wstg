# E. Encoded Injection {#encoded-injection}

## Background

Character encoding is the process of mapping characters, numbers, and other symbols to a standard format. Typically, this is done to create a message ready for transmission between sender and receiver. It is, in simple terms, the conversion of characters (belonging to different languages like English, Chinese, Greek, or any other known language) into bytes. An example of a widely used character encoding scheme is the American Standard Code for Information Interchange (ASCII) that initially used 7-bit codes. More recent examples of encoding schemes would be the Unicode `UTF-8` and `UTF-16` computing industry standards.

In the space of application security and due to the plethora of encoding schemes available, character encoding has a popular misuse. It is being used for encoding malicious injection strings in a way that obfuscates them. This can lead to the bypass of input validation filters, or take advantage of particular ways in which browsers render encoded text.

## Input Encoding - Filter Evasion

Web applications usually employ different types of input filtering mechanisms to limit the input that can be submitted by the user. If these input filters are not implemented sufficiently well, it is possible to slip a character or two through these filters. For instance, a `/` is the byte `2F` (hex) in ASCII and UTF-8. Older UTF-8 decoders also accepted the two-byte sequence `C0` `AF` for the same character. That sequence is an overlong encoding: it uses more bytes than needed, and [RFC 3629](https://www.rfc-editor.org/rfc/rfc3629) makes it invalid UTF-8, so modern decoders reject it or replace it with U+FFFD. Overlong sequences still matter as a historical class of bug, where a filter checked the raw bytes for `/` or `../` while a later, more lenient decoder turned `C0 AF` into `/`. The directory traversal flaws in old versions of Microsoft IIS worked this way. Today, look for the same pattern wherever two components disagree about how to decode the input, as described in [Canonicalization and Decoding Order](#canonicalization-and-decoding-order). It is important for the input filtering control to be aware of the encoding scheme used. If the filter only detects one encoding of an injection, a different encoding may bypass it.

## Output Encoding - Server & Browser Consensus

Web browsers need to be aware of the encoding scheme used to coherently display a web page. Ideally, this information should be provided to the browser in the HTTP header (`Content-Type`) field, as shown below:

```http
Content-Type: text/html; charset=UTF-8
```

or through an HTML `meta` element in the first 1024 bytes of the document, as shown below:

``` html
<meta charset="utf-8">
```

Older pages use the longer form `<meta http-equiv="Content-Type" content="text/html; charset=ISO-8859-1">`, which declares the charset the same way.

It is through these character encoding declarations that the browser understands which set of characters to use when converting bytes to characters. Browsers that follow the HTML standard pick the encoding in this order:

1. A byte order mark (BOM) at the start of the response. A BOM overrides everything else, including the `Content-Type` header.
2. The `charset` parameter of the `Content-Type` header.
3. A `meta` charset declaration in the document.
4. Encoding sniffing and a locale-dependent default when none of the above is present.

Older standards handled a missing declaration differently. CERT describes it here as follows:

Many web pages leave the character encoding (`charset` parameter in HTTP) undefined. In earlier versions of HTML and HTTP, the character encoding was supposed to default to `ISO-8859-1` if it wasn't defined. In fact, many browsers had a different default, so it was not possible to rely on the default being `ISO-8859-1`. HTML version 4 legitimizes this - if the character encoding isn't specified, any character encoding can be used.

If the web server doesn't specify which character encoding is in use, it can't tell which characters are special. Web pages with unspecified character encoding work most of the time because most character sets assign the same characters to byte values below 128. But which of the values above 128 are special? Some 16-bit `character-encoding` schemes have additional multi-byte representations for special characters such as `<`. Some browsers recognize this alternative encoding and act on it. This is "correct" behavior, but it makes attacks using malicious scripts much harder to prevent. The server simply doesn't know which byte sequences represent the special characters.

Therefore, in the event of not receiving the character encoding information from the server, the browser either attempts to guess the encoding scheme or reverts to a default scheme. In some cases, the user explicitly sets the default encoding in the browser to a different scheme. Any such mismatch in the encoding scheme used by the web page (server) and the browser may cause the browser to interpret the page in a manner that is unintended or unexpected.

### Character Encoding in Modern Applications

The [HTML standard](https://html.spec.whatwg.org/multipage/semantics.html#charset) requires conforming documents to use UTF-8, and the [WHATWG Encoding Standard](https://encoding.spec.whatwg.org/) lists the only encodings browsers support. Treat UTF-8 as the expected encoding and anything else as something to look at more closely. When testing, check that:

- Every HTML response, including error pages and redirects, declares `charset=utf-8` in the `Content-Type` header.
- The declared charset matches the bytes the server actually sends. A template that adds a `meta` declaration for one encoding to a response sent in another gives the browser two answers.
- Responses that reflect user input can't start with attacker-controlled bytes that look like a BOM, since a BOM overrides the header.
- JSON, CSS, JavaScript and file download responses also have the right `Content-Type`, so the browser doesn't fall back to sniffing.
- The server reads the request in the same encoding the browser used to send it. A form submitted as UTF-8 and decoded as Windows-1252 or Shift_JIS by the application can change which characters reach a filter.

Legacy encodings still matter when testing older systems, embedded devices and back ends that store or convert text in a single-byte or East Asian multi-byte encoding.

### Encoded Injections

All the scenarios given below form only a subset of the various ways obfuscation can be achieved to bypass input filters. Also, the success of encoded injections depends on the browser in use. For example, `US-ASCII` encoded injections were previously successful only in Internet Explorer but not in Firefox. Therefore, encoded injections are, to a large extent, browser-dependent.

### Basic Encoding

Consider a basic input validation filter that protects against injection of the single quote character. In this case, the following injection would easily bypass this filter:

``` html
<script>alert(String.fromCharCode(88,83,83))</script>
```

`String.fromCharCode` JavaScript function takes the given Unicode values and returns the corresponding string. This is one of the most basic forms of encoded injections. Another vector that can be used to bypass this filter is:

``` html
<IMG src="" onerror=javascript:alert(&quot;XSS&quot;)>
```

Or by using the respective [HTML character codes](https://www.rapidtables.com/code/text/unicode-characters.html):

``` html
<IMG src="" onerror="javascript:alert(&#34;XSS&#34;)">
```

The above uses HTML entities to construct the injection string. HTML entity encoding is used to display characters that have a special meaning in HTML. For instance, `>` works as a closing bracket for an HTML tag. To display this character on the web page, insert HTML character entities in the page source. The injections mentioned above are one way of encoding. There are numerous other ways in which a string can be encoded (obfuscated) in order to bypass the above filter.

### Hex Encoding

Hex, short for Hexadecimal, is a base 16 numbering system, meaning it has 16 different values from `0` to `9` and `A` to `F` to represent various characters. Hex encoding is another form of obfuscation that is sometimes used to bypass input validation filters. For instance, the hex-encoded version of the string `<a href=javascript:alert('XSS')>Link</a>` is

``` html
<a href=%6A%61%76%61%73%63%72%69%70%74%3A%61%6C%65%72%74%28%27%58%53%53%27%29>Link</a>
```

This form only works if the application percent-decodes the value before writing it to the page. Browsers don't decode percent encoding when they look for the URL scheme, so they treat the encoded string as a relative URL instead of a `javascript:` URL.

A variation that uses HTML character references is given below. The HTML parser decodes these before the URL is read, so it doesn't depend on the application decoding the value. Use it also when `%` is being filtered. The script runs when the link is selected:

``` html
<a href=&#x6A&#x61&#x76&#x61&#x73&#x63&#x72&#x69&#x70&#x74&#x3A&#x61&#x6C&#x65&#x72&#x74&#x28&#x27&#x58&#x53&#x53&#x27&#x29>Link</a>
```

Older references often show these payloads in `<IMG SRC=...>`. Current browsers don't run `javascript:` URLs in an image source, so that form only applies to very old browsers.

There are other encoding schemes, such as Base64 and Octal, that may be used for obfuscation. Not every encoding scheme works every time, but a bit of trial and error coupled with intelligent manipulations can reveal the loophole in a weakly built input validation filter.

### UTF-7 Encoding

UTF-7 is a legacy encoding. Current browsers don't support it as a web encoding, and the WHATWG Encoding Standard doesn't include it, so this example only applies to very old browsers and to back-end components that still decode UTF-7, such as some mail and legacy text processing libraries. It is kept here as historical context.

UTF-7 encoding of

``` html
<SCRIPT>
    alert('XSS');
</SCRIPT>
```

is:

`+ADw-SCRIPT+AD4-alert('XSS');+ADw-/SCRIPT+AD4-`

For the above script to work, the browser has to interpret the web page as encoded in `UTF-7`.

### Multi-byte Encoding

Variable-width encoding is another type of character encoding scheme that uses codes of varying lengths to encode characters. Multi-byte encoding is a type of variable-width encoding that uses varying number of bytes to represent a character. Multi-byte encoding is primarily used to encode characters that belong to a large character set, such as Chinese, Japanese, and Korean.

Multibyte encoding has been used in the past to bypass standard input validation functions and carry out cross-site scripting and SQL injection attacks.

## Canonicalization and Decoding Order

An input often passes through several components before it reaches the code that uses it: a CDN or reverse proxy, a web application firewall (WAF), the web server, the application framework, and back-end services such as a database or a file system. Each one may decode the input again, decode it differently, or not decode it at all. A filter only sees the input in the form it has at that point, so a payload can pass the check in one form and become dangerous after a later decoding step. Test the actual processing chain instead of assuming that every layer decodes the same way.

Try the following variations against each filter or validation step you can identify:

- Repeated percent encoding. `%252e%252e%252f` decodes to `%2e%2e%2f` after one pass and to `../` after a second pass. If a component decodes twice, a filter that runs between the two passes won't see `../`.
- Mixed encoding. Encode only part of the payload, or combine percent encoding with HTML entities or Unicode escapes, such as `..%2f`, `%2e./`, or `\u002e\u002e/` in a JSON value.
- Malformed encoding. Send invalid percent sequences (`%2`, `%zz`), overlong or truncated UTF-8 sequences, and lone surrogates. Note whether each component rejects the input, drops the bad bytes, or replaces them with U+FFFD, since a filter that drops bytes can join the remaining characters into something it would have blocked.
- Unicode normalization. Characters that look different can become the same after [normalization](https://www.unicode.org/reports/tr15/). NFKC normalization turns the fullwidth `＜` (U+FF1C) into `<` and the fullwidth `／` (U+FF0F) into `/`. If the application normalizes after the filter runs, these characters get through as harmless text and come out as markup or path separators.
- Case and path variations, such as `%2F` against `%2f`, backslashes against slashes, and encoded characters in different URL components.

Compare where each component decodes, what it considers invalid, and whether it validates before or after decoding. Differences between the proxy, the WAF, the application and the back end are where most encoding bypasses come from.

## Context-Specific Encoding

Encoding only protects data in the context it was made for. An encoding that neutralizes a payload in one context can be useless in another, or can change what the payload means. Identify where the input ends up and test the encoding the application uses for that context. The [OWASP XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html) lists the rules per context.

HTML body: HTML entity encoding of `<`, `>` and `&` stops new tags from being created.

``` html
<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>
```

HTML attribute: the browser decodes entities in attribute values before it uses them. An encoded quote stays inside the value, but entities inside an event handler attribute are decoded before the JavaScript runs, so they don't protect it.

``` html
<a href="#" onclick="search('&#39;);alert(1);//')">Search</a>
```

JavaScript string: HTML entities have no meaning inside a `<script>` block, so `&quot;` stays as text and a raw `"` still ends the string. JavaScript escapes such as `\x22` keep a quote inside the string.

``` html
<script>var q = "";alert(1)//";</script>
```

Script block termination: this is a separate check, and it happens before any JavaScript runs. The HTML parser ends the `<script>` element at the first `</script>` it sees, wherever that appears, so data that contains `</script>` closes the block even when it sits inside a correctly escaped JavaScript string. Escape `<` (for example as `\x3c`) or `/` in data written into an inline script.

``` html
<script>var q = "</script><script>alert(1)//";</script>
```

URL components: percent encoding protects a value in a query parameter, but it doesn't make a URL safe. A `javascript:` URL still runs when it is placed in an `href`, whatever its query string contains.

``` html
<a href="javascript:alert(1)">Profile</a>
```

CSS: CSS has its own escapes (`\3c` for `<`), and the browser decodes them inside the style sheet, so HTML encoding doesn't help in a `style` attribute or block.

JSON: a JSON response that is served as `text/html`, or JSON data copied into an inline `<script>` block, is read by the HTML parser first. Escape `<` as `\u003c` and serve JSON with `Content-Type: application/json`.

DOM insertion: client-side code can move a value into a new context. The HTML parser has already decoded the character references, so a value that the server encoded correctly for the HTML body comes back as plain text from `textContent` or `getAttribute`. If script then writes that text with `innerHTML`, the browser parses it as HTML again, and the markup the server encoding neutralized becomes live.

``` javascript
el.innerHTML = document.getElementById("name").textContent;
```

## References

- [Encoding (Semiotics)](https://en.wikipedia.org/wiki/Encoding_(semiotics))
- [HTML Entities](https://www.w3schools.com/HTML/html_entities.asp)
- [Unicode and Character Sets](https://www.joelonsoftware.com/2003/10/08/the-absolute-minimum-every-software-developer-absolutely-positively-must-know-about-unicode-and-character-sets-no-excuses/)
- [WHATWG Encoding Standard](https://encoding.spec.whatwg.org/)
- [RFC 3629: UTF-8, a transformation format of ISO 10646](https://www.rfc-editor.org/rfc/rfc3629)
- [Unicode Standard Annex #15: Unicode Normalization Forms](https://www.unicode.org/reports/tr15/)
- [OWASP Cross Site Scripting Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)
