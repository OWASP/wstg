# Clickjacking

|ID          |
|------------|
|WSTG-CLNT-08|

## Summary

Clickjacking, a subset of UI redressing, is a malicious technique whereby a web user is deceived into interacting (in most cases by clicking) with something other than what the user believes they are interacting with. This type of attack, either alone or in conjunction with other attacks, could potentially send unauthorized commands or reveal confidential information while the victim is interacting with seemingly-harmless web pages. The term clickjacking was coined by Jeremiah Grossman and Robert Hansen in 2008.

A clickjacking attack uses seemingly-harmless features of HTML and JavaScript to force the victim to perform undesired actions, such as clicking an invisible button that performs an unintended operation. This is a client-side security issue that affects a variety of browsers and platforms.

To carry out this attack, an attacker creates a seemingly-harmless web page that loads the target application through the use of an inline frame (concealed with CSS code). Once this is done, an attacker may induce the victim to interact with the web page by other means (through, for example, social engineering). Like other attacks, a common prerequisite is that the victim is authenticated against the attacker’s target application. Variants that don't use frames are covered in [Clickjacking Without Frames](#clickjacking-without-frames).

![Clickjacking illustration](images/15-clickjacking_description.png)\
*Figure 15.8-1: Clickjacking inline frame illustration*

The victim surfs the attacker's web page with the intention of interacting with the visible user interface, but is inadvertently performing actions on the hidden web page. Using the hidden page, an attacker can deceive users into performing actions they never intended to perform through the positioning of the hidden elements in the web page.

![Masked inline frame illustration](images/15-masked_iframe.png)\
*Figure 15.8-2: Masked inline frame illustration*

The power of this method is that the actions performed by the victim are originated from the hidden but authentic target web page. Consequently, some of the anti-CSRF protections deployed by the developers to protect the web page from CSRF attacks could be bypassed.

## Test Objectives

- Assess application vulnerability to clickjacking attacks.

## How to Test

As mentioned above, this type of attack is often designed to allow an attacker to induce users’ actions on the target site, even if anti-CSRF tokens are being used.

### Load Target Web Page on an HTML Interpreter Using HTML iframe Tag

If the `https://www.target.site` web page is successfully loaded into a frame, then the site is vulnerable to clickjacking. An example of HTML code to create this testing web page is displayed in the following snippet:

```html
<html>
    <head>
        <title>Clickjack test web page</title>
    </head>
    <body>
        <iframe src="https://www.target.site" width="400" height="400"></iframe>
    </body>
</html>
```

### Test Application against Disabled JavaScript

Since client-side protections against clickjacking rely on JavaScript frame busting code, if the victim has JavaScript disabled or it is possible for an attacker to disable JavaScript code, the web page may not have any protection mechanism against clickjacking.

There are few deactivation techniques that can be used with frames. More in depth techniques can be found on the [Clickjacking Defense Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Clickjacking_Defense_Cheat_Sheet.html).

### Sandbox Attribute

With HTML5 a new attribute called “sandbox” is available. This is designed to protect the page from a malicious iframe and enables a set of restrictions on content loaded into the frame.
Notably in the case of clickjacking, this disables JavaScript by default.

Example:

```html
<iframe src="https://example.org" sandbox></iframe>
```

If the attribute is specified by itself, all restrictions will be enabled. A developer may specify a list of [exceptions](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/iframe#sandbox) as the attribute's value to fine-tune what the iframe is allowed to do:

```html
<iframe src="https://example.org" sandbox="allow-forms allow-same-origin"></iframe>
```

This example loads an iframe which can submit forms but cannot run JavaScript. Allowing forms to be submitted but not allowing potentially frame busting JavaScript is ideal for a clickjacking attack. `allow-same-origin` is also required here for targets that check the `Origin` header, as by default sandboxed iframes send `Origin: null` and will usually be rejected. Tuning this attribute with appropriate exceptions can be used to pick precisely what functionality is available in the target application.

A good way to leverage this for an attack is to begin with a broad allow list, then filter down until the target application works but any client-side protections against clickjacking fail.

### Test Application on Compatibility and Accessibility Mode

Mobile versions of the web page are usually smaller and faster than the desktop ones, and they have to be less complex than the main application. Mobile variants often have less protection. However, an attacker can fake the real origin given by a web browser, and a non-mobile victim may be able to visit an application made for mobile users. This scenario could allow the attacker to exploit a mobile version of the web page.
Applications running on accessibility mode should also be tested against clickjacking, because site framing could be affected.

### Server-Side Protection: Using Frame-Ancestors Directive of Content Security Policy

The HTTP Content-Security-Policy (CSP) response header allows web page administrators to control resources the user agent is allowed to load for a given web page. The `frame-ancestors` directive in the HTTP CSP specifies the acceptable parents that may embed a web page using the `<frame>`, `<iframe>`, `<object>`, or `<embed>` tags.

#### Content Security Policy Response Header

- Using a browser, open developer tools and access the target web page. Navigate to the Network tab.
- Look for the request that loads the web page. It should have the same domain as the web page - usually the first item on the Network tab.
- Once you click on the file, more information will come up. Look for a 200 OK response code.
- Scroll down to the Response Header Section. The `Content-Security-Policy` header indicates the level of protection adopted.

Note that browsers ignore the `frame-ancestors` directive when `Content-Security-Policy` is delivered in a `<meta>` tag rather than an HTTP response header, so a `<meta>` tag does not provide clickjacking protection. WSTG has detailed information on [Content Security Policy](../06-Configuration_and_Deployment_Management/10-Content_Security_Policy.md).

##### Proxies

Web proxies are known for adding and stripping headers. In the case in which a web proxy strips the `X-FRAME-OPTIONS` header then the site loses its framing protection.

##### Mobile Version of the Application

In this case, because the `X-FRAME-OPTIONS` HTTP header has to be implemented in every page of the application, developers may have not protected every single page on the mobile version.

### Clickjacking Without Frames

Framing protections only apply when the target page is loaded in a frame. In DoubleClickjacking, described by Paulos Yibelo in 2024, the attacker's page asks the victim to double-click and, between the two clicks, navigates another of the victim's windows to a page of the target application, so the second click lands on a control on that page. The target page is loaded as a top-level page, so `X-Frame-Options` and the `frame-ancestors` directive don't apply, and cookies with `SameSite=Lax` are sent with the navigation.

To assess the exposure:

1. List the actions that complete with a single click on a page that another site can open with a top-level navigation, such as OAuth consent screens, permission grants, account deletion, and payment confirmation. Pages that need typed input or a separate confirmation step are less exposed.
2. Check whether these controls accept a click that arrives right after the page is displayed, without any earlier interaction with the page. For example, open the page from a link in another window, keep the pointer still where the control will appear, and click as soon as it renders. If the action completes, the page is exposed.
3. Note whether these pages rely only on framing protections, since those don't cover this case.

## Remediation

- For measures to prevent clickjacking, see the [Clickjacking Defense Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Clickjacking_Defense_Cheat_Sheet.html).
- Framing protections don't prevent clickjacking without frames. For sensitive actions, see [Defending against DoubleClickjacking](https://cheatsheetseries.owasp.org/cheatsheets/Clickjacking_Defense_Cheat_Sheet.html#defending-against-doubleclickjacking) in the same cheat sheet.
- For interactive labs on clickjacking, visit the [PortSwigger Web Security Academy](https://portswigger.net/web-security/clickjacking).
- For additional resources on clickjacking, visit the [OWASP community](https://owasp.org/www-community/attacks/Clickjacking).

## Tools

- [Burp Clickbandit](https://portswigger.net/burp/documentation/desktop/tools/clickbandit), to record clicks on the target page and generate a clickjacking proof of concept
- Browser developer tools, to check the `X-Frame-Options` and `Content-Security-Policy: frame-ancestors` response headers

## References

- [OWASP Clickjacking](https://owasp.org/www-community/attacks/Clickjacking)
- [Wikipedia Clickjacking](https://en.wikipedia.org/wiki/Clickjacking)
- [Gustav Rydstedt, Elie Bursztein, Dan Boneh, and Collin Jackson: "Busting Frame Busting: a Study of Clickjacking Vulnerabilities on Popular Sites"](https://seclab.stanford.edu/websec/framebusting/framebust.pdf)
- [Paulos Yibelo: "DoubleClickjacking: A New Era of UI Redressing"](https://www.paulosyibelo.com/2024/12/doubleclickjacking-what.html)
