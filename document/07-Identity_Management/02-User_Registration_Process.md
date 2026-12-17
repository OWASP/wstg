# User Registration Process

|ID          |
|------------|
|WSTG-IDNT-02|

## Summary

Some websites offer a user registration process that automates (or semi-automates) the provisioning of system access to users. The identity requirements for access vary from positive identification to none at all, depending on the security requirements of the system. Many public applications completely automate the registration and provisioning process because the size of the user base makes it impossible to manage manually. However, many corporate applications will provision users manually, so this test case may not apply.

## Test Objectives

- Verify that the identity requirements for user registration are aligned with business and security requirements.
- Validate the registration process.

## How to Test

Verify that the identity requirements for user registration are aligned with business and security requirements:

1. Can anyone register for access?
2. Are registrations vetted by a human prior to provisioning, or are they automatically granted if the criteria are met?
3. Can the same person or identity register multiple times?
4. Can users register for different roles or permissions?
5. What proof of identity is required for a registration to be successful?
6. Are registered identities verified?

Validate the registration process:

1. Can identity information be easily forged or faked?
2. Can the exchange of identity information be manipulated during registration?

### Example

In the WordPress example below, registration asks only for a username and an email address. The password is set through a link sent to that address, so the only identification requirement is access to the mailbox.

![WordPress Registration Page](images/07-wordpress_registration_page.png)\
*Figure 7.2-1: WordPress Registration Page*

In contrast, [creating a Google Account](https://support.google.com/accounts/answer/27441) requires a name, birthday, gender, username, and password, and offers to add and verify a phone number. The username can be a new Gmail address or an existing email address. Only the phone number and an existing email address can be verified, but the identification requirements are still stricter than WordPress.

Some applications may also automatically grant privileged roles to users when they register an account with an email address from a trusted domain. If ownership of the email address is not validated as part of the registration process, this could allow an attacker to gain access to a privileged account by registering a new user on that domain.

Alternatively, if the application only performs partial matching of the domain, it may be possible to register a privileged account using other similar domains. For example, if the application checks for email addresses ending in `example.org`, it may be possible to use the `notexample.org` domain. If it checks for `@example.org` anywhere in the email address, it may be possible to use `@example.org.attacker.com`.

## Remediation

Implement identification and verification requirements that correspond to the security requirements of the information the credentials protect.

## Tools

An HTTP proxy can be a useful tool to test this control.

## References

- [User Registration Design](https://mashable.com/2011/06/09/user-registration-design/)
