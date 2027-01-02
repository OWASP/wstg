# B. Testing Tools Resource

## Introduction

This appendix is intended to provide a list of common tools that are used for web application testing. It does not aim to be a complete tool reference, and the inclusion of a tool here should not be seen as a specific endorsement of that tool by OWASP.

The list contains only tools that are freely available to download and use (although they may have licenses restricting their use for commercial activity).

## General Web Testing

### Web Proxies

- [ZAP](https://www.zaproxy.org)
    - The Zed Attack Proxy (ZAP) is an easy-to-use integrated penetration testing tool for finding vulnerabilities in web applications. It is designed to be used by people with a wide range of security experience and as such is ideal for developers and functional testers who are new to penetration testing.
        - ZAP provides automated scanners as well as a set of tools that allow you to find security vulnerabilities manually.
        - The [Automation Framework](https://www.zaproxy.org/docs/automate/automation-framework/) runs ZAP from a YAML plan, which suits repeatable scans in CI/CD pipelines.
- [Caido](https://caido.io/)
    - Caido is an intercepting proxy with a free Basic plan. Its core tools include HTTP history, Replay, Automate, and the HTTPQL query language for filtering traffic.
- [Burp Suite Community Edition](https://portswigger.net/burp/communitydownload)
    - Burp Suite is an intercepting proxy for security testing. It allows intercepting and modifying all HTTP(S) traffic passing in both directions, and it can work with custom TLS certificates and non-proxy-aware clients.
- [Telerik Fiddler](https://www.telerik.com/fiddler)
    - Fiddler is an intercepting web proxy that is primarily aimed at developers rather than penetration testers, but still provides useful functionality. It also hooks directly into the Windows HTTP APIs, allowing it to intercept traffic from some software that doesn't allow custom proxies to be set.
- [Gori](https://github.com/hahwul/gori)
    - Gori is an open-source intercepting proxy for HTTP/1.1, HTTP/2, WebSocket, gRPC, and server-sent events. It also supports HTTP/3 in transparent and reverse proxy modes. Its terminal user interface (TUI), command-line interface (`gori run`), and Model Context Protocol (MCP) server share the same engine and project data.
- [mitmproxy](https://mitmproxy.org/)
    - mitmproxy is an open-source intercepting proxy with a console interface, a web interface (`mitmweb`), and a Python API for scripting changes to requests and responses.

### Firefox Extensions

- [Firefox HTTP Header Live](https://addons.mozilla.org/en-US/firefox/addon/http-header-live)
    - View HTTP headers of a page and while browsing.
- [Firefox Multi-Account Containers](https://addons.mozilla.org/en-GB/firefox/addon/multi-account-containers/)
    - Create multiple containers, each of which have their own isolated cookies and sessions. Useful for testing access control between different users.
- [Firefox Web Developer](https://addons.mozilla.org/en-US/firefox/addon/web-developer/)
    - The Web Developer extension adds various web developer tools to the browser.
- [Spoof Me](https://addons.mozilla.org/en-US/firefox/addon/spoof-me/)
    - Applies a consistent device and locale profile (User-Agent and Client Hints, Accept-Language, navigator, screen, timezone and hardware values) to both HTTP headers and JavaScript, across all tabs and before page scripts run. Includes ready-made presets, shows which fingerprinting APIs a page reads, and can be scripted from Puppeteer/Playwright. Useful for testing device-, locale- and fingerprint-based controls.

### Chrome Extensions

- [Chrome Web Developer](https://chromewebstore.google.com/detail/bfbameneiokkgbdmiekhjnmfkcnldhhm)
    - The Web Developer extension adds a toolbar button to the browser with various web developer tools. This is the official port of the Web Developer extension for Chrome.
- [Cookie Editor](https://chromewebstore.google.com/detail/cookie-editor/hlkenndednhfkekhgcdicdfddnkalmdm)
    - A powerful and easy-to-use browser extension that allows you to quickly create, edit, and delete cookies for the current tab. Useful for developing, testing, or manually managing cookies.
- [Spoof Me](https://chromewebstore.google.com/detail/spoof-me/onbjkmhileedchimkcmieeiomipdljki)
    - Applies a consistent device and locale profile (User-Agent and Client Hints, Accept-Language, navigator, screen, timezone and hardware values) to both HTTP headers and JavaScript, across all tabs and before page scripts run. Includes ready-made presets, shows which fingerprinting APIs a page reads, and can be scripted from Puppeteer/Playwright. Useful for testing device-, locale- and fingerprint-based controls.

### Encoding and Decoding

- [CyberChef](https://gchq.github.io/CyberChef/)
    - Combine encoding and decoding operations into a reusable recipe.
- [OWASP DecodeBox](https://owasp.org/projects/decodebox)
    - Identify possible encodings and compare the output of each decoding step.
- [Hackvertor](https://hackvertor.co.uk/)
    - Apply tagged encoding, decoding, and obfuscation conversions to input, nested in any order. Also available as a [Burp Suite extension](https://portswigger.net/bappstore/65033cbd2c344fbabe57ac060b5dd100).

### Specific Vulnerabilities

#### SQL Injection

- [sqlmap](https://sqlmap.org)

#### TLS

- [OWASP O-Saft](https://owasp.org/www-project-o-saft/)
- [sslyze](https://github.com/nabla-c0d3/sslyze)
- [testssl.sh](https://github.com/testssl/testssl.sh)
- [SSLScan](https://github.com/rbsec/sslscan)
- [SSLLabs](https://www.ssllabs.com/ssltest/)

#### Brute Force Attacks

##### Hash Crackers

- [John the Ripper](https://github.com/openwall/john)
- [hashcat](https://hashcat.net/hashcat/)

##### Remote Brute Force

- [ZAP](https://www.zaproxy.org)
- [Patator](https://github.com/lanjelot/patator)
- [THC Hydra](https://github.com/vanhauser-thc/thc-hydra)
- [Burp Suite Community Edition (Intruder)](https://portswigger.net/burp/communitydownload)

#### Fuzzers

- [Ffuf](https://github.com/ffuf/ffuf)
- [Wfuzz](https://github.com/xmendez/wfuzz)
- [Jdam](https://gitlab.com/michenriksen/jdam)

#### Google Hacking

- [Google Hacking database](https://www.exploit-db.com/google-hacking-database/)

#### Slow HTTP

- [Slowloris](https://github.com/gkbrk/slowloris)
- [slowhttptest](https://github.com/shekyan/slowhttptest)

### Site Mirroring

- [wget](https://www.gnu.org/software/wget)
- [curl](https://curl.se)

### Content Discovery

- [Gobuster](https://github.com/OJ/gobuster)
- [feroxbuster](https://github.com/epi052/feroxbuster)
    - feroxbuster is a recursive content discovery tool that finds unlinked files and directories using wordlists.
- [Katana](https://github.com/projectdiscovery/katana)
    - Katana is a web crawler that can run a headless browser to find endpoints in JavaScript-heavy applications.
- [Waybackurls](https://github.com/tomnomnom/waybackurls)
    - Waybackurls fetches all URLs known to the Wayback Machine for a given domain, useful for reconnaissance.
    - Usage:

```bash
waybackurls example.com
```

- [GAU (Get All URLs)](https://github.com/lc/gau)
    - GAU collects URLs from multiple public archives, including the Wayback Machine and Common Crawl.
    - Usage:

```bash
gau example.com
```

- [Unfurl](https://github.com/tomnomnom/unfurl)
    - Unfurl extracts subdomains, paths, and parameters from URLs for deeper analysis.
    - Usage:

```bash
echo "https://example.com/page?query=123" | unfurl keys
```

### Attack Surface Detection

- [OWASP Noir](https://github.com/owasp-noir/noir)
    - Noir analyzes source code to list endpoints, methods, and parameters for many languages and frameworks. It outputs plain text, JSON, OpenAPI, or curl commands, and can replay the discovered endpoints through ZAP or Burp Suite.
- [OWASP Attack Surface Detector](https://owasp.org/projects/attack-surface-detector)
    - The Attack Surface Detector uses static code analysis to identify endpoints and parameters, and is available as a command-line tool and as plugins for ZAP and Burp Suite.

### Port and Service Discovery

- [Nmap](https://nmap.org/)

## Vulnerability Scanners

- [ZAP](https://www.zaproxy.org)
- [Nikto](https://github.com/sullo/nikto)
- [Nuclei](https://nuclei.projectdiscovery.io/)

## Exploitation Frameworks

- [Metasploit](https://github.com/rapid7/metasploit-framework)
- [BeEF](https://github.com/beefproject/beef/)

## Linux Distributions

- [Kali](https://www.kali.org)
- [Parrot](https://www.parrotsec.org)
- [Samurai](https://github.com/SamuraiWTF/samuraiwtf)
- [BlackArch](https://blackarch.org/downloads.html)

## Source Code Analyzers

- [Spotbugs](https://spotbugs.github.io)
- [Find Security Bugs](https://find-sec-bugs.github.io)
- [PMD](https://pmd.github.io)
- [Microsoft's .NET Analyzers](https://learn.microsoft.com/en-us/visualstudio/code-quality/install-net-analyzers)
- [SonarQube Community Edition](https://www.sonarsource.com/products/sonarqube/)
- [Semgrep Community Edition](https://github.com/semgrep/semgrep)
- [CodeQL](https://codeql.github.com/)
- [Bandit](https://github.com/PyCQA/bandit) (Python)
- [gosec](https://github.com/securego/gosec) (Go)
- [Brakeman](https://github.com/presidentbeef/brakeman) (Ruby on Rails)

## Dependency and Secret Scanners

- [OWASP Dependency-Check](https://owasp.org/www-project-dependency-check/)
- [OSV-Scanner](https://github.com/google/osv-scanner)
- [Trivy](https://github.com/aquasecurity/trivy)
- [Retire.js](https://github.com/RetireJS/retire.js)
- [Gitleaks](https://github.com/gitleaks/gitleaks)
- [TruffleHog](https://github.com/trufflesecurity/trufflehog)

## Browser Automation Tools

Browser automation tools are used to validate the functionality of web applications. Some follow a scripted approach and typically make use of a unit testing framework to construct test suites and test cases. Most, if not all, can be adapted to perform security-specific tests in addition to functional tests.

### Open Source Tools

- [HtmlUnit](https://htmlunit.sourceforge.io) - HtmlUnit is a GUI-less browser for Java programs. It models HTML documents and provides an API to invoke pages, fill out forms, click links, and interact with JavaScript and complex AJAX libraries. It can simulate Chrome, Firefox, or Edge depending on configuration, and is typically used for automated testing or web scraping. HtmlUnit can also be used as a Selenium-compatible browser via the [htmlunit-driver](https://github.com/SeleniumHQ/htmlunit-driver).
    - GitHub Repository: [HtmlUnit/htmlunit](https://github.com/HtmlUnit/htmlunit)
- [Selenium](https://www.selenium.dev)
    - Browser automation framework with WebDriver bindings for several languages. Selenium IDE records and replays tests from the browser.
- [Playwright](https://playwright.dev/)
    - Browser automation framework for Chromium, Firefox, and WebKit, with APIs for JavaScript, Python, Java, and .NET.
- [Puppeteer](https://pptr.dev/)
    - Node.js library that controls Chrome or Firefox, often used to script authenticated flows and client-side checks.

## Online Resources for Security Testing Tool Comparison

In addition to individual tools listed in this appendix, practitioners often need resources that help compare and evaluate security testing tools across categories such as static application security testing (SAST), dynamic application security testing (DAST), software composition analysis (SCA), and API security.

The following freely available resources provide curated comparisons and evaluation guidance.

### AppSec Santa Tool Comparison

- [AppSec Santa](https://appsecsanta.com)
    - A curated comparison of more than 160 application security tools across categories such as SAST, DAST, SCA, API security, and container security.

### Security Headers Analyzer

- [SecurityHeaders](https://securityheaders.com)
    - A free online tool that analyzes HTTP response headers and highlights missing or misconfigured security protections such as Content Security Policy, HSTS, and X-Frame-Options.

### ZAP (Zed Attack Proxy) Documentation

Official documentation and learning resources for the ZAP (Zed Attack Proxy) dynamic application security testing tool.

- [ZAP Documentation](https://www.zaproxy.org/docs/)

### Nuclei Templates Project

A large open-source repository of vulnerability detection templates used for automated security scanning.

- [Nuclei Templates](https://github.com/projectdiscovery/nuclei-templates)
