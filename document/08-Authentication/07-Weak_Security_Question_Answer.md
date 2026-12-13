# Weak Security Question Answer

|ID          |
|------------|
|WSTG-ATHN-07|

## Summary

Often called "secret" questions and answers, security questions and answers are often used to recover forgotten passwords (see [weak password change or reset functionalities](08-Weak_Password_Change_or_Reset_Functionalities.md), or as extra security on top of the password.

They are typically generated upon account creation and require the user to select from some pre-generated questions and supply an appropriate answer. They may allow the user to generate their own question and answer pairs. Both methods are prone to insecurities. Ideally, security questions should generate answers that are only known by the user, and not guessable or discoverable by anybody else. This is harder than it sounds.
Security questions and answers rely on the secrecy of the answer. Questions and answers should be chosen so that the answers are only known by the account holder. However, although a lot of answers may not be publicly known, most of the questions that sites implement promote answers that are pseudo-private.

### Current Guidance

Security questions are no longer considered good practice:

- [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html) states that verifiers and credential service providers (CSPs) SHALL NOT prompt subscribers to use knowledge-based authentication (KBA) or security questions when choosing passwords. KBA and security questions are also not among the permitted authenticator types or the account recovery methods it defines.
- [OWASP ASVS](https://github.com/OWASP/ASVS) 5.0 requirement 6.4.2 (Level 1) states: "Verify that password hints or knowledge-based authentication (so-called "secret questions") are not present."
- ASVS 5.0 requirement 6.4.3 (Level 2) requires a secure password reset process that does not bypass any enabled multi-factor authentication mechanism.

The presence of security questions in an application should therefore be reported in its own right, in addition to any weaknesses found in the questions themselves. They may still be found in legacy systems, and the tests below remain applicable.

### Pre-generated Questions

The majority of pre-generated questions are fairly simplistic in nature and can lead to insecure answers. For example:

- The answers may be known to family members or close friends of the user, for example "What is your mother's maiden name?", "What is your date of birth?"
- The answers may be easily guessable, for example "What is your favorite color?", "What is your favorite baseball team?"
- The answers may be brute forcible, for example "What is the first name of your favorite high school teacher?" - the answer is probably on some easily downloadable lists of popular first names, and therefore a simple brute force attack can be scripted.
- The answers may be publicly discoverable, for example "What is your favorite movie?" - the answer may easily be found on the user's social media profile page.

### Self-generated Questions

The problem with having users to generate their own questions is that it allows them to generate very insecure questions, or even bypass the whole point of having a security question in the first place. Here are some real world examples that illustrate this point:

- "What is 1+1?"
- "What is your username?"
- "My password is S3curIty!"

## Test Objectives

- Determine the complexity and how straight-forward the questions are.
- Assess possible user answers and brute force capabilities.
- Identify whether security questions are used at all (as an authenticator, as a recovery step, or as step-up verification) and whether they can be the sole factor for account recovery.
- Determine whether answers can be discovered through open source intelligence (OSINT) or previously breached data.

## How to Test

### Weak Pre-generated Questions

Try to obtain a list of security questions by creating a new account or by following the "I don’t remember my password"-process. Try to generate as many questions as possible to get a good idea of the type of security questions that are asked. If any of the security questions fall in the categories described above, they are vulnerable to being attacked (guessed, brute-forced, available on social media, etc.).

### Weak Self-Generated Questions

Try to create security questions by creating a new account or by configuring your existing account’s password recovery properties. If the system allows the user to generate their own security questions, it is vulnerable to having insecure questions created. If the system uses the self-generated security questions during the forgotten password functionality and if usernames can be enumerated (see [Account Enumeration and Guessable User Account](../07-Identity_Management/04-Account_Enumeration_and_Guessable_User_Account.md), then it should be easy for the tester to enumerate a number of self-generated questions. It should be expected to find several weak self-generated questions using this method.

### Recovery Flow Bypass and Downgrade

Determine whether security questions weaken stronger recovery or authentication mechanisms:

- Check whether answering a security question can replace a stronger factor. For example, if the application normally requires MFA or an emailed reset link, test whether choosing "answer a security question instead" (or a similar fallback) skips that step. See also [Weak Password Change or Reset Functionalities](08-Weak_Password_Change_or_Reset_Functionalities.md) and [Multi-Factor Authentication](10-Multi-Factor_Authentication.md).
- Check whether the answers are stored or returned in a recoverable form, for example in API responses, profile pages, or the DOM.
- Check whether answer comparison is case-insensitive or ignores whitespace and punctuation, which reduces the number of guesses needed.
- Check whether the question text is returned for unknown usernames, and whether responses differ between valid and invalid users (user enumeration).

### Brute-forcible Answers

Use the methods described in [Weak Lock Out Mechanism](02-Weak_Lock_Out_Mechanism.md) to determine if a number of incorrectly supplied security answers trigger a lockout mechanism.

The first thing to take into consideration when trying to exploit security questions is the number of questions that need to be answered. The majority of applications only need the user to answer a single question, whereas some critical applications may require the user to answer two or even more questions.

The next step is to assess the strength of the security questions. Could the answers be obtained by a simple Google search or with social engineering attack? As a penetration tester, here is a step-by-step walkthrough of exploiting a security question scheme:

- Does the application allow the end user to choose the question that needs to be answered? If so, focus on questions which have:

    - A "public" answer; for example, something that could be find with a simple search-engine query.
    - A factual answer such as a "first school" or other facts which can be looked up.
    - Few possible answers, such as "what model was your first car". These questions would present the attacker with a short list of possible answers, and based on statistics the attacker could rank answers from most to least likely.

- Determine how many guesses you have if possible.
    - Does the password reset allow unlimited attempts?
    - Is there a lockout period after X incorrect answers? Keep in mind that a lockout system can be a security problem in itself, as it can be exploited by an attacker to launch a Denial of Service against legitimate users.
    - Are limits applied per account, per IP address, and per session? Test whether the counter can be reset by restarting the reset process, by requesting a new reset token, or by starting a new session.
    - Test whether sending several guesses in parallel (for example, concurrent requests) allows more attempts than the limit permits.
    - Pick the appropriate question based on analysis from the above points, and do research to determine the most likely answers.

The key to successfully exploiting and bypassing a weak security question scheme is to find a question or set of questions which give the possibility of easily finding the answers. Always look for questions which can give you the greatest statistical chance of guessing the correct answer, if you are completely unsure of any of the answers. In the end, a security question scheme is only as strong as the weakest question.

### OSINT Assessment

Assess how easily the answers could be discovered without any interaction with the application, for example from public social media profiles, public records, or data from previous breaches. Only perform this research on accounts owned by the tester, or where the rules of engagement and scope explicitly permit it. Searching for information about real users without authorization is not appropriate.

## Remediation

- Do not use security questions. Recover accounts through a verified channel (for example a time-limited link or code) or through a recovery process that preserves multi-factor authentication.
- If security questions cannot be removed immediately, treat each answer as a low-entropy password: store only a hash, apply rate limiting and lockout, never use them as the sole recovery factor, and do not allow user-defined questions.
- Ensure recovery fallbacks cannot be used to bypass stronger factors.

## References

- [The Curse of the Secret Question](https://www.schneier.com/essay-081.html)
- [The OWASP Security Questions Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Choosing_and_Using_Security_Questions_Cheat_Sheet.html)
- [OWASP Forgot Password Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html)
- [NIST SP 800-63B-4: Authentication and Authenticator Management](https://pages.nist.gov/800-63-4/sp800-63b.html)
- [OWASP Application Security Verification Standard (ASVS)](https://github.com/OWASP/ASVS)
