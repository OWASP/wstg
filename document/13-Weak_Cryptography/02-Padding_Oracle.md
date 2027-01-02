# Padding Oracle

|ID          |
|------------|
|WSTG-CRYP-02|

## Summary

A padding oracle is a function of an application which decrypts encrypted data provided by the client, for example internal session state stored on the client, and leaks the state of the validity of the padding after decryption. The existence of a padding oracle allows an attacker to decrypt encrypted data and encrypt arbitrary data without knowledge of the key used for these cryptographic operations. This can lead to leakage of sensitive data or to privilege escalation vulnerabilities, if integrity of the encrypted data is assumed by the application.

Block ciphers encrypt data only in blocks of certain sizes. Block sizes used by common ciphers are 8 and 16 bytes. Data where the size doesn't match a multiple of the block size of the used cipher has to be padded in a specific manner so the decryptor is able to strip the padding. A commonly used padding scheme is PKCS#7. It fills the remaining bytes with the value of the padding length.

Padding oracles are only possible with padded block cipher modes such as CBC. Authenticated encryption modes such as AES-GCM and ChaCha20-Poly1305 do not use padding and verify integrity before releasing any plaintext, and TLS 1.3 removed CBC cipher suites entirely, so the issue is now mostly found in application-level cryptography and legacy systems. Common places to look include encrypted cookies, tokens, hidden fields and URL parameters that use custom or framework-provided CBC encryption (for example legacy ASP.NET ViewState and resource handlers, or Java code using `AES/CBC/PKCS5Padding` without a MAC), JSON Web Encryption (JWE) implementations using `A128CBC-HS256` and similar algorithms where the MAC is not verified before decryption, and older appliances or TLS stacks that still offer CBC cipher suites (see [Zombie POODLE and GOLDENDOODLE](https://blog.qualys.com/product-tech/2019/04/22/zombie-poodle-and-goldendoodle-vulnerabilities)).

### Padding Errors as an Oracle

If the padding has a length of five bytes, the byte value `0x05` is repeated five times after the plain text.

An error condition is present if the padding doesn't match the syntax of the used padding scheme. A padding oracle is present if an application leaks this specific padding error condition for encrypted data provided by the client. This can happen by exposing exceptions (for example, `BadPaddingException` in Java) directly, by subtle differences in the responses sent to the client, or by another side channel like timing behavior.

Certain modes of operation of cryptography allow bit-flipping attacks, where flipping of a bit in the cipher text causes that the bit is also flipped in the plain text. Flipping a bit in the n-th block of CBC encrypted data causes that the same bit in the (n+1)-th block is flipped in the decrypted data. The n-th block of the decrypted cipher text is garbaged by this manipulation.

The padding oracle attack enables an attacker to decrypt encrypted data without knowledge of the encryption key and used cipher by sending skillfully manipulated cipher texts to the padding oracle and observing the results returned by it. This causes loss of confidentiality of the encrypted data. For example, in the case of session data stored client-side, the attacker can gain information about the internal state and structure of the application.

A padding oracle attack also enables an attacker to encrypt arbitrary plain texts without knowledge of the used key and cipher. If the application assumes that integrity and authenticity of the decrypted data is given, an attacker could be able to manipulate internal session state and possibly gain higher privileges.

## Test Objectives

- Identify encrypted messages that rely on padding.
- Attempt to break the padding of the encrypted messages and analyze the returned error messages for further analysis.

## How to Test

### Black-Box Testing

First, identify the possible input points for padding oracles. Generally, the following conditions must be met:

1. The data is encrypted. Good candidates are values which appear to be random.
2. A block cipher is used. The length of the decoded (Base64 is used often) cipher text is a multiple of common cipher block sizes like 8 or 16 bytes. Different cipher texts (for example, gathered by different sessions or manipulation of session state) share a common divisor in the length.

#### Bit-Flipping the Initialization Vector

`Dg6W8OiWMIdVokIDH15T/A==` results after base64 decoding in `0e 0e 96 f0 e8 96 30 87 55 a2 42 03 1f 5e 53 fc`. This seems to be random and 16 bytes long.

If such an input value candidate is identified, the behavior of the application to bit-wise tampering of the encrypted value should be verified. Normally this base64 encoded value will include the initialization vector (IV) prepended to the cipher text. Given a plaintext `p` and a cipher with a block size `n`, the number of blocks will be `b = floor( length(p) / n) + 1`, because PKCS#7 adds a full block of padding when the plaintext length is already a multiple of `n`. The length of the encrypted string will be `y=(b+1)*n` due to the initialization vector. To verify the presence of the oracle, decode the string, flip the last bit of the second-to-last block `b-1` (the least significant bit of the byte at `y-n-1`), re-encode and send. Next, decode the original string, flip the last bit of the block `b-2` (the least significant bit of the byte at `y-2*n-1`), re-encode and send.

If it is known that the encrypted string is a single block (the IV is stored on the server or the application is using a bad practice hardcoded IV), several bit flips must be performed in turn. An alternative approach could be to prepend a random block, and flip bits in order to make the last byte of the added block take all possible values (0 to 255).

The tests and the base value should at least cause three different states while and after decryption:

- Cipher text gets decrypted, resulting data is correct.
- Cipher text gets decrypted, resulting data is garbled and causes some exception or error handling in the application logic.
- Cipher text decryption fails due to padding errors.

Compare the responses carefully. Search especially for exceptions and messages which state that something is wrong with the padding. If such messages appear, the application contains a padding oracle. If the three different states described above are observable implicitly (different error messages, timing side-channels), there is a high probability that there is a padding oracle present at this point. Try to perform the padding oracle attack to ensure this.

##### Padding Error Messages by Platform

Common messages when the padding of a decrypted cipher text is broken:

- .NET throws `System.Security.Cryptography.CryptographicException: Padding is invalid and cannot be removed.`
- Java throws `javax.crypto.BadPaddingException: Given final block not properly padded. Such issues can arise if a bad key is used during decryption.`
- Node.js with OpenSSL 3 throws `Error: error:1C800064:Provider routines::bad decrypt`.
- Python's `cryptography` package raises `ValueError: Invalid padding bytes.` from its PKCS7 unpadder.
- PHP's `openssl_decrypt()` returns `false`, and `openssl_error_string()` reports `bad decrypt`.

Other decryption errors, or any difference in status code, response body or timing between these cases, can also point to a padding oracle.

> A secure implementation will check for integrity and cause only two responses: `ok` and `failed`. There are no side channels which can be used to determine internal error states.

### Gray-Box Testing

Verify that all places where encrypted data from the client, that should only be known by the server, is decrypted. The following conditions should be met by such code:

1. The integrity of the cipher text should be verified by a secure mechanism, like HMAC (verified in constant time, before decryption, i.e. encrypt-then-MAC) or, preferably, authenticated encryption (AEAD) modes like AES-GCM, AES-CCM or ChaCha20-Poly1305, which do not use padding at all.
2. All error states while decryption and further processing are handled uniformly.

### Visualizing the Decryption Process

[Visualization of the decryption process](https://erlend.oftedal.no/blog/poet/)

## Tools

- [PadBuster](https://github.com/AonCyberLabs/PadBuster)
- [padre](https://github.com/glebarez/padre)
- [python-paddingoracle](https://github.com/mwielgoszewski/python-paddingoracle)

## References

- [Wikipedia - Padding Oracle Attack](https://en.wikipedia.org/wiki/Padding_oracle_attack)
- [OWASP Cryptographic Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html)
- [Juliano Rizzo, Thai Duong, "Practical Padding Oracle Attacks"](https://www.usenix.org/event/woot10/tech/full_papers/Rizzo.pdf)
