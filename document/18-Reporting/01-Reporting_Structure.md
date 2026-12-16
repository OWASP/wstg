# Reporting Structure

Performing the technical side of the assessment is only half of the overall process. The final deliverable is a well-written and informative report. Write a report that is easy to understand and highlights all risks found during the assessment. The report should serve both executive management and technical staff.

## About This Section

This guide suggests one approach to reporting; do not treat it as a set of strict rules. When considering any recommendation below, ask yourself whether it improves your report.

This guide fits consultancy-based reports best. It may be excessive for internal or bug bounty reports.

Regardless of the audience, secure and encrypt the report so only the receiving party can access it.

A good report helps your client understand your findings and reflects the quality of your technical testing. Technical testing loses its value if the client cannot understand the findings.

## 1. Introduction

### 1.1 Version Control

Track report changes, typically in a table format:

| Version | Description | Date | Author |
|:-------:|-------------|------|--------|
| 1.0 | Initial report | DD/MM/YYYY | J. Doe |

### 1.2 Table of Contents

Include a table of contents page for the document.

### 1.3 The Team

List the team members and detail their expertise and qualifications.

### 1.4 Scope

Document the agreed boundaries and objectives of the engagement.

### 1.5 Limitations

Document any limitations encountered during the engagement, such as:

- Out-of-bounds areas in relation to testing.
- Broken functionality.
- Lack of cooperation.
- Lack of time.
- Lack of access or credentials.

### 1.6 Timeline

State the duration and key dates of the engagement.

### 1.7 Disclaimer

You may want to provide a disclaimer for your service. Always consult a legal professional to create a legally binding document.

The following example is for illustrative purposes only. Do not use it as-is; it does not constitute legal advice.

> This test is a "point in time" assessment, and the environment may have changed since the test was run. There is no guarantee that all possible security issues have been identified, or that new vulnerabilities have not been discovered since the test was run. As such, this report serves as a guiding document and not a warranty that it provides a full representation of the risks threatening the systems at hand.

## 2. Executive Summary

This section acts as the elevator pitch of the report. It provides executives with:

- The objective of the test.
    - Describe the business need behind the security test.
    - Describe how the tests helped the organization understand its systems.
- Key findings in a business context, such as potential compliance issues, reputational damage, or financial loss. Focus on business impact and leave technical details for later sections.
- Strategic recommendations for preventing the issues from recurring. Describe these in a non-technical context and leave specific technical recommendations for later sections.

Keep the summary constructive and meaningful. Avoid jargon and negative speculation. If you use figures, graphs, or illustrations, ensure they communicate the message more clearly than text alone.

## 3. Findings

Write this section for the technical team. Include all information needed to understand, replicate, and resolve each vulnerability. Logical separation improves readability. For example, you might create separate sections titled "External Access" and "Internal Access".

If this is a retest, add a subsection that summarizes findings from the previous test, lists the updated status of previously identified vulnerabilities, and cross-references them with the current test.

### 3.1 Findings Summary

Provide a list of findings with their risk levels. Use a table so both executive and technical teams can scan the results quickly.

| Ref. ID | Title | Risk Level |
|:-------:|-------|------------|
| 1 | User Authentication Bypass | High |

### 3.2 Findings Details

Include the following information for each finding:

- Reference ID: a unique identifier for communication between parties and cross-references across the report.
- Title: a clear vulnerability name, such as "User Authentication Bypass".
- Likelihood or exploitability: an assessment based on factors such as:
    - How easy the issue is to exploit.
    - Whether working exploit code exists.
    - The level of access required.
    - Attacker motivation to exploit the issue.
- Impact: the effect of the vulnerability on the system and business.
- Risk: the overall risk of the vulnerability to the application.
    - Common rating values are Informational, Low, Medium, High, and Critical. Define the values you choose in an appendix so readers understand how each rating is determined.
    - Some engagements require a [Common Vulnerability Scoring System (CVSS)](https://www.first.org/cvss/) score. When not required, decide whether a CVSS score adds clarity or unnecessary complexity.
- Description: a detailed explanation of the vulnerability, how to exploit it, and the damage that may result. Mask sensitive data, such as passwords, personal information, or credit card details.
- Remediation: detailed steps to fix the vulnerability, improvements that strengthen the security posture, and missing security practices.
- Additional resources: supporting material that helps the reader understand the vulnerability, such as an image, a video, a Common Vulnerabilities and Exposures (CVE) identifier, or an external guide.

Format this section in the way that communicates your findings most clearly.

Ensure each description gives engineers enough technical detail to reproduce and fix the issue.

## Human Factors

Human factors strongly influence the effectiveness of technical security controls. Attackers commonly exploit people through phishing, social engineering, credential reuse, and social recovery flows rather than technical weaknesses alone. Surface user-facing and process issues in your reports alongside technical findings, and recommend remediations that combine technical controls, user experience (UX) improvements, and targeted process or training changes.

Review and report the following areas:

- Phishing and information leakage: note UI text, error messages, or pages that leak information useful to attackers, such as account enumeration, overly detailed errors, or recovery workflow details.
- Authentication and recovery UX: check for recovery flows (password reset, account recovery, backup codes, or Short Message Service (SMS) fallback) that attackers can abuse or that encourage insecure workarounds.
- Two-factor authentication (2FA) and fallback flows: verify whether second-factor options are implemented securely without weak fallback paths, and whether the UX leads users to disable protections.
- Social engineering exposure: identify features or processes (such as support or helpdesk workflows, unvalidated profile links, or shared accounts) that an attacker could abuse by posing as a legitimate user.
- Session and credential handling: look for long-lived sessions, "remember me" implementations, or token exposure that increase risk when combined with social engineering or malware.
- Practical mitigations: recommend technical controls first (such as rate limiting, account lockout, secure 2FA, hardened recovery flows, and minimal error messages) and augment them with targeted process fixes (such as support verification procedures) and short, actionable user guidance where appropriate.

Reporting notes:

- Provide non-sensitive examples or redacted screenshots to show the issue and its user-facing context.
- Suggest concrete, prioritized remediation steps that engineers and product teams can act on.
- Identify who in the organization should own the fix (for example, product, support, or security) and note any short-term mitigations, such as feature flags or temporary rate limits.

### Reproducible Test Artifacts

Include reproducible test artifacts to help developers verify fixes.

Examples include:

- Commands using curl to demonstrate the request.
- Proof-of-Concept (PoC) artifacts, such as Cross-Site Request Forgery (CSRF) forms.
- HTTP Archive (HAR) files capturing request and response flows.
- Simple automation scripts (for example, Selenium or Puppeteer).

These artifacts help developers quickly validate and retest vulnerabilities.

## Appendices

Add appendices as needed, such as:

- The test methodology used.
- Severity and risk rating explanations.
- Relevant output from tools used.
    - Clean the output rather than dumping raw logs.
- A checklist of all tests conducted, such as the [Web Security Testing Guide (WSTG) checklists](https://github.com/OWASP/wstg/tree/master/checklists), provided as attachments to the report.

## References

This section is not part of the suggested report format. The following links provide additional guidance on writing security reports.

- [NIST SP 800-63: Digital Identity Guidelines](https://pages.nist.gov/800-63-4/) - identity proofing and authentication.
- [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org) - relevant cheat sheets on phishing, authentication, and social engineering prevention.
- [SANS: Tips for Creating a Strong Cybersecurity Assessment Report](https://www.sans.org/blog/tips-for-creating-a-strong-cybersecurity-assessment-report/)
- [SANS: Writing a Penetration Testing Report](https://www.sans.org/reading-room/whitepapers/bestprac/paper/33343)
- [Infosec Institute: The Art of Writing Penetration Test Reports](https://www.infosecinstitute.com/resources/penetration-testing/writing-penetration-testing-reports/)
- [Dummies: How to Structure a Pen Test Report](https://www.dummies.com/article/technology/cybersecurity/how-to-structure-a-pen-test-report-270933/)
- [Rhino Security Labs: Four Things Every Penetration Test Report Should Have](https://rhinosecuritylabs.com/penetration-testing/four-things-every-penetration-test-report/)
