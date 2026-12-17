# F. Leveraging Dev Tools {#leveraging-dev-tools}

This appendix outlines various details for using in-browser Developer Tools functionality to aid in security testing activities.

In-browser functionality is not a substitute for Dynamic Application Security Testing (DAST) tools, Static Application Security Testing (SAST) tools, or a tester's experience. However, it can be leveraged for some testing activities and report production related tasks.

## Accessing Dev Tools

You can open Dev Tools in several ways.

1. Via the keyboard shortcut `F12`.
2. Via the keyboard shortcut `ctrl` + `shift` + `i` on Windows.
3. Via the keyboard shortcut `cmd` + `option` + `i` on Mac.
4. Via the web page right-click context menu and then selecting `Inspect` in Google Chrome.
5. Via the web page right-click context menu and then selecting `Inspect Element` in Mozilla Firefox.
6. Via the triple dot 'kabob' menu in Google Chrome then selecting `More Tools` and then `Developer Tools`.
7. Via the triple line 'hamburger' (or 'pancake') menu in Mozilla Firefox then selecting `More tools` and then `Web Developer Tools`.

> Note: The majority of the instructions below assume that Dev Tools is already open or active.

## Capabilities

| Functionality         | Chrome* | Firefox | Safari |
|-----------------------|:-------:|:-------:|:------:|
| User-Agent Switching  | Y       | Y       | Y      |
| Edit/Resend Requests  | Y       | Y       | N      |
| Cookie Editing        | Y       | Y       | N      |
| Local Storage Editing | Y       | Y       | N      |
| Disable CSS           | Y       | Y       | Y      |
| Disable JavaScript    | Y       | Y       | Y      |
| View HTTP Headers     | Y       | Y       | Y      |
| Screenshots           | Y       | Y       | N      |
| Offline Mode          | Y       | Y       | N      |
| Encoding and Decoding | Y       | Y       | Y      |
| Responsive Design Mode| Y       | Y       | Y      |

`*` Anything that applies to Google Chrome should be applicable to all Chromium-based applications. This includes Microsoft Edge, which moved to Chromium around 2019 and 2020.

## User-Agent Switching

### Related Testing

- [Browser Cache Weaknesses](../08-Authentication/05-Browser_Cache_Weaknesses.md)

### Google Chrome

1. Click on triple dot 'kabob' menu on the right side of the Developer Tools pane, select `More tools` then select `Network conditions`.
2. In the `User agent` section, clear the `Use browser default` checkbox.
3. Select the user agent from dropdown menu or enter a custom user agent.

The override only applies while Dev Tools is open in that tab.

### Mozilla Firefox

1. Open `Responsive Design Mode` (see [Responsive Design Mode](#responsive-design-mode)).
2. Enter the [User-Agent](https://developers.whatismybrowser.com/useragents/explore/) you need in the user agent field of the toolbar at the top of the page.

To change it for the whole browser instead:

1. Navigate to Firefox’s `about:config` page and click `Accept the Risk and Continue`.
2. Enter `general.useragent.override` into the search field.
3. If the preference doesn't exist, select `String` and click the `+` (Add) button.
4. Set the value to the user agent you need.

Later click the `Delete` button to the right of the `general.useragent.override` preference to switch back to the default user agent.

## Edit/Resend Requests

### Related Testing

- [Authentication Testing](../08-Authentication/README.md)
- [Authorization Testing](../09-Authorization/README.md)
- [Session Management Testing](../10-Session_Management/README.md)
- [Injection Testing](../11-Injection/README.md)
- [Business Logic Testing](../14-Business_Logic/README.md)

### Mozilla Firefox

1. Select the `Network` tab.
2. Perform any action in the web application.
3. Right-click on the HTTP request from the list and select `Edit and Resend`.
4. Make desired modifications and click on the `Send` button.
5. Right-click on the modified request and select `Open in New Tab`.

### Google Chrome

1. Select the `Network` tab.
2. Perform any action in the web application.
3. Right-click on the HTTP request from the list and select `Copy > Copy as fetch`.
4. Paste the provided JavaScript code into the `Console` tab.
5. Make any required modifications, and then hit enter to send the request.

## Cookie Editing

### Related Testing

- [Authentication Testing](../08-Authentication/README.md)
- [Authorization Testing](../09-Authorization/README.md)
- [Session Management Testing](../10-Session_Management/README.md)
- [Cookies Attributes](../10-Session_Management/02-Cookies_Attributes.md)

### Google Chrome

1. Click the `Application` tab.
2. Expand `Cookies` under the `Storage` heading.
3. Select the relevant domain name.
4. Double-click in the `Value` column to edit any cookie value.

> Note: Cookies can be deleted once selected by pressing the `delete` key, or from the right-click context menu.

### Mozilla Firefox

1. Click the `Storage` tab.
2. Expand the `Cookies` section.
3. Select the relevant domain name.
4. Double-click in the `Value` column to edit any cookie value.

> Note: Cookies can be deleted once selected by pressing the `delete` key, or with various options from the right-click context menu.

## Local Storage Editing

### Related Testing

- [Browser Storage](../15-Client-side/11-Browser_Storage.md)

### Google Chrome

1. Click the `Application` tab.
2. Expand `Local Storage` under the `Storage` heading.
3. Select the relevant domain name.
4. Double-click in the applicable Cell to edit the `Key` or `Value`.

> Note: Editing `Session Storage` or `IndexedDB` follows essentially the same steps.
>
> Note: Items can be added or deleted via the right-click context menu.

### Mozilla Firefox

1. Click the `Storage` tab.
2. Expand the `Local Storage` section.
3. Select the relevant domain name.
4. Double-click in the applicable Cell to edit the `Key` or `Value`.

> Note: Editing `Session Storage` or `IndexedDB` follows essentially the same steps.
>
> Note: Items can be added or deleted via the right-click context menu.

## Disable CSS

### Related Testing

- [Client-side Resource Manipulation](../15-Client-side/06-Client-side_Resource_Manipulation.md)

### General

All major browsers support manipulating CSS leveraging the Dev Tools Console and JavaScript functionality. In the Console, `$` is a shortcut for `document.querySelector()` and only returns the first match unless the page loads jQuery, so these use `document.querySelectorAll()`:

- To remove all external style sheets: `document.querySelectorAll('link[rel="stylesheet"]').forEach(el => el.remove());`
- To remove all internal style sheets: `document.querySelectorAll('style').forEach(el => el.remove());`
- To remove all in-line styles: `document.querySelectorAll('[style]').forEach(el => el.removeAttribute('style'));`
- To remove everything from head tag: `document.head.remove();`

### Mozilla Firefox

Firefox can also turn off all page styles without the Console: press `alt` to show the menu bar, then select `View`, `Page Style` and `No Style`.

## Disable JavaScript

### Google Chrome

1. Click on triple dot 'kabob' menu on the right side of the web developer toolbar and click on `Settings`.
2. On the `Preferences` tab, under the `Debugger` section, check the `Disable JavaScript` checkbox.

Alternatively, open the Command Menu with `ctrl` + `shift` + `p` (`cmd` + `shift` + `p` on Mac), type `Disable JavaScript` and press enter.

### Mozilla Firefox

1. On the dev tools `Debugger` tab, click on the settings gear button in the upper right corner of the developer toolbar.
2. Select `Disable JavaScript` from the dropdown (this is an enable/disable menu item; when JavaScript is disabled, the menu item has a check mark).

## View HTTP Headers

### Related Testing

- [Information Gathering](../05-Information_Gathering/README.md)

### Google Chrome

1. On the `Network` tab in Dev Tools select any URL or request.
2. In the pane that opens next to the request list, select the `Headers` tab.

### Mozilla Firefox

1. On the `Network` tab in Dev Tools select any URL or request.
2. In the pane that opens next to the request list, select the `Headers` tab. Turn on the `Raw` toggle to see the headers as they were sent.

## Screenshots

### Related Testing

- [Reporting](../18-Reporting/README.md)

### Google Chrome

1. Press on the `Toggle Device Toolbar` button or press `ctrl` + `shift` + `m`.
2. Click the triple dot 'kabob' menu in the Device Toolbar.
3. Select `Capture screenshot` or `Capture full size screenshot`.

The same commands are available from the Command Menu (`ctrl` + `shift` + `p`) without the Device Toolbar.

### Mozilla Firefox

1. Press `ctrl` + `shift` + `s` (`cmd` + `shift` + `s` on Mac), or right-click the page and select `Take Screenshot`.
2. Select either the `Save full page` or `Save visible` option, or drag to select an area.

## Offline Mode

### Google Chrome

1. Navigate to `Network` tab.
2. In the throttling dropdown (`No throttling` by default) select `Offline`.

### Mozilla Firefox

1. Press `alt` to show the menu bar, then select `File` and `Work Offline`.

## Encoding and Decoding

### Related Testing

- Many (perhaps even most) types of [Web Application Security Testing](../04-Introduction_and_Objectives/README.md) can benefit from various types of encoding.

### General

All major browsers support encoding and decoding strings in various ways leveraging the Dev Tools Console and JavaScript functionality:

- base64 encode: `btoa("string-to-encode")` & base64 decode: `atob("string-to-decode")` - built-in JavaScript functions that are used to encode a string to base64 and decode a string from base64.
- URL encode: `encodeURIComponent("string-to-encode")` & URL decode: `decodeURIComponent("string-to-decode")` - It encodes and decodes user-supplied input that will be used as a part of a URL, and it encodes all characters that have special meanings in a URL, including reserved characters.
- URI encode: `encodeURI()` and URI decode: `decodeURI()` are functions used to encode and decode a complete URI, such as query parameters, path segments, or fragments, including special characters but excluding the reserved characters such as `:/?#[]@!$'()*+,;=` which have special meanings in a URL.

For an example that combines percent-encoding and Base64, see [Layered Encoding](D-Fuzzing.md#layered-encoding).

## Responsive Design Mode

### Related Testing

- [Browser Cache Weaknesses](../08-Authentication/05-Browser_Cache_Weaknesses.md)
- [Weaker Authentication in Alternative Channel](../08-Authentication/09-Weaker_Authentication_in_Alternative_Channel.md)
- [Clickjacking](../15-Client-side/08-Clickjacking.md)

### Google Chrome

1. Click the `Toggle device toolbar` button or press `ctrl` + `shift` + `m`.

### Mozilla Firefox

1. Click the `Responsive Design Mode` button or press `ctrl` + `shift` + `m`.

## References

- [Web App Security Testing with Browsers](https://web.archive.org/web/20240228195355/https://getmantra.com/web-app-security-testing-with-browsers/)
- [Black Hills Information Security - Webcast: Free Tools! How to Use Developer Tools and JavaScript in Webapp Pentests](https://www.blackhillsinfosec.com/webcast-free-tools-how-to-use-developer-tools-and-javascript-in-webapp-pentests/)
- [Greg Malcolm - Chrome Developer Tools: Raiding the Armory](https://github.com/gregmalcolm/wacky-wandas-wicked-weapons-frontend/blob/fix-it/README.md)
- [List of UserAgent Strings](https://techblog.willshouse.com/2012/01/03/most-common-user-agents/)
