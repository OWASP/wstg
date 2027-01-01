# Payment Functionality

|ID          |
|------------|
|WSTG-BUSL-10|

## Summary

Many applications implement payment functionality, including e-commerce sites, subscriptions, charities, donation sites and currency exchanges. The security of this functionality is critical, as vulnerabilities could allow attackers to steal from the organization, make fraudulent purchases, or even to steal payment card details from other users. These issue could result in not only reputational damage to the organization, but also significant financial losses, both from direct losses and fines from industry regulators.

## Test Objectives

- Determine whether the business logic for the e-commerce functionality is robust.
- Understand how the payment functionality works.
- Determine whether the payment functionality is secure.
- Determine whether concurrent requests can bypass limits, reuse single-use values or reach states the workflow should not allow.

## How to Test

### Payment Gateway Integration Methods

There are several different ways that applications can integrate payment functionality, and the testing approach will vary depending on which one is used. The most common methods are:

- Redirecting the user to a third-party payment gateway.
- Loading a third-party payment gateway in an IFRAME on the application.
- Having an HTML form that makes a cross-domain POST request to a third-party payment gateway.
- Accepting the card details directly, and then making a POST from the application back end to the payment gateway's API.

### PCI DSS

The Payment Card Industry Data Security Standard (PCI DSS) is a standard that organizations are required to follow in order process debit and card payments (although it's important to note that it is not a law). A full discussion of this standard is outside of the scope of this guide (and of most penetration tests) - but it's useful for testers to understand a few key points.

The most common misconception about PCI DSS is that it only applies to systems that store cardholder data (i.e, debit or credit card details). This is incorrect: it applies to any system that "stores, processes or transmits" this information. Exactly which requirements need to be followed depends on how which of the payment gateway integration methods are used. The [Visa Processing E-Commerce Payments guidance](https://web.archive.org/web/2023/https://www.visa.co.uk/dam/VCOM/regional/ve/unitedkingdom/PDF/risk/processing-e-commerce-payments-guide-73-17337.pdf) provides further details on this, but as a brief summary:

| Integration Method | Self Assessment Questionnaire (SAQ) |
|--------------------|-------------------------------------|
| Redirect | SAQ A |
| IFRAME | SAQ A |
| Cross-domain POST | SAQ A-EP |
| Back-end API | SAQ D |

The current versions of these questionnaires are available from the [PCI SSC Document Library](https://www.pcisecuritystandards.org/document_library/?category=saqs).

In addition to the differences in the attack surface and risk profile of each approach, there is also a significant difference in the number of requirements between SAQ A and SAQ D that the organization needs to meet. As such, it's worth highlighting applications that are not using an redirect or IFRAME, as they represent increased technical and compliance risks.

PCI DSS v4.0.1, published in June 2024, is the current version of the standard at the time of writing, and v4.0 was retired on 31 December 2024. The requirements that v4.x introduced as future-dated, including the payment page script requirements 6.4.3 and 11.6.1, have applied since 31 March 2025 (see the [PCI SSC announcement of v4.0.1](https://blog.pcisecuritystandards.org/just-published-pci-dss-v4-0-1) and the [e-commerce guidance post](https://blog.pcisecuritystandards.org/new-guidance-coming-for-e-commerce-security-requirements-in-pci-dss-v-4-x)). For SAQ A, the PCI SSC [FAQ 1588](https://www.pcisecuritystandards.org/faqs/1588) explains that e-commerce merchants whose pages embed a third-party payment page or form (such as an IFRAME) must confirm that their site is not susceptible to attacks from scripts that could affect the merchant's e-commerce system. This can be met by implementing the PCI DSS payment page script management and change and tamper detection requirements (6.4.3 and 11.6.1), or by obtaining confirmation from the compliant third-party service provider. The criterion does not apply to pure redirects or fully outsourced payment pages. The PCI SSC information supplement [Payment Page Security and Preventing E-Skimming](https://blog.pcisecuritystandards.org/new-information-supplement-payment-page-security-and-preventing-e-skimming) explains how 6.4.3 and 11.6.1 can be met.

When testing a checkout page that embeds a payment form:

- List every script loaded on the page (including those loaded by tag managers, analytics and chat widgets), and check that each one is expected and loaded from a trusted origin.
- Check whether the page uses a restrictive Content Security Policy (see [Content Security Policy](../06-Configuration_and_Deployment_Management/10-Content_Security_Policy.md)) and [Subresource Integrity](https://developer.mozilla.org/en-US/docs/Web/Security/Subresource_Integrity) for third-party scripts.

### Quantity Tampering

Most e-commerce sites allow users to add items to a basket before they start the checkout process. This basket should keep track of which items that have been added, and the quantity of each item. The quantity should normally be a positive integer, but if the site does not properly validate this then it may be possible to specify a decimal quantity of an item (such as `0.1`), or a negative quantity (such as `-1`). Depending on the back-end processing, adding negative quantities of an item may result in a negative value, reducing the overall cost of the basket.

There are usually multiple ways to modify the contents of the basket that should be tested, such as:

- Adding a negative quantity of an item.
- Repeatedly removing items until the quantity is negative.
- Updating the quantity to a negative value.

Some sites may also provide a drop-down menu of valid quantities (such as items that must be bought in packs of 10), and it may be possible to tamper these requests to add other quantities of items.

If the full basket details are passed to the payment gateway (rather than simply passing a total value), it may also be possible to tamper the values at that stage.

Finally, if the application is vulnerable to [HTTP parameter pollution](../11-Injection/18-HTTP_Parameter_Pollution.md) then it may be possible to cause unexpected behavior by passing a parameter multiple times, such as:

```http
POST /api/basket/add
Host: example.org

item_id=1&quantity=5&quantity=4
```

### Price Tampering

#### On the Application

When adding an item to the basket, the application should only include the item and a quantity, such as the example request below:

```http
POST /api/basket/add HTTP/1.1
Host: example.org

item_id=1&quantity=5
```

However, in some cases the application may also include the price, meaning that it may be possible to tamper it:

```http
POST /api/basket/add HTTP/1.1
Host: example.org

item_id=1&quantity=5&price=2.00
```

Different types of items may have different validation rules, so each type needs to be separately tested. Some applications also allow users to add an optional donation to charity as part of their purchase, and this donation can usually be an arbitrary amount. If this amount is not validated, it may be possible to add a negative donation amount, which would then reduce the total value of the basket.

#### On the Payment Gateway

If the checkout process is performed on a third-party payment gateway, then it may be possible to tamper with the prices between the application and the gateway.

The transfer to the gateway may be performed using a cross-domain POST to the gateway, as shown in the HTML example below.

> Note: The card details are not included in this request - the user will be prompted for them on the payment gateway:

```html
<form action="https://example.org/process_payment" method="POST">
    <input type="hidden" name="merchant_id" value="123" />
    <input type="hidden" name="basket_id" value="456" />
    <input type="hidden" name="item_id" value="1" />
    <input type="hidden" name="item_quantity" value="5" />
    <input type="hidden" name="item_total" value="20.00" />
    <input type="hidden" name="shipping_total" value="2.00" />
    <input type="hidden" name="basket_total" value="22.00" />
    <input type="hidden" name="currency" value="GBP" />
    <input type="submit" id="submit" value="submit" />
</form>
```

By modifying the HTML form or intercepting the POST request, it may be possible to modify the prices of items, and to effectively purchase them for less. Consider many payment gateways will reject a transaction with a value of zero, so a total of 0.01 is more likely to succeed. However, some payment gateways may accept negative values (used to process refunds). Where there are multiple values (such as item prices, a shipping cost, and the total basket cost), all of these should be tested.

If the payment gateway uses an IFRAME instead, it may be possible to perform a similar type of attack by modifying the IFRAME URL:

```html
<iframe src="https://example.org/payment_iframe?merchant_id=123&basket_total=22.00" />
```

> Note: Payment gateways are usually run by a third-parties, and as such may not be included in the scope of testing. This means that while price tampering may be acceptable, other types of attacks (such as SQL injection) should not be performed without explicit written approval.

#### Encrypted Transaction Details

In order to prevent the transaction being tampered with, some older payment gateway integrations encrypt the details of the request that is made to them, for example the legacy [PayPal Encrypted Website Payments](https://developer.paypal.com/archive/paypal-payments-standard/integration-guide/encryptedwebpayments#using-ewp-to-protect-manually-created-payment-buttons) buttons, which use public key cryptography. Most current gateways avoid the problem by having the application create the payment or checkout session with a server-to-server API call, so the amount is sent to the gateway by the application rather than directly from the browser. In that case, test whether any amount, currency or item value sent from the browser to the application is used when it creates the session.

The first thing to try is making an unencrypted request, as some payment gateways allow insecure transactions unless they have been specifically configured to reject them.

If this doesn't work, then you need to find the public key that is used to encrypt the transaction details, which could be exposed in a backup of the application, or if you can find a directory traversal vulnerability.

Alternatively, it's possible that the application re-uses the same public/private key pair for the payment gateway and its digital certificate. You can obtain the public key from the server with the following command:

```bash
echo -e '\0' | openssl s_client -connect example.org:443 2>/dev/null | openssl x509 -pubkey -noout
```

Once you have this key, you can then try and create an encrypted request (based on the payment gateway's documentation), and submit it to the gateway to see if it's accepted.

#### Secure Hashes

Other payment gateways use a secure hash (or a HMAC) of the transaction details to prevent tampering. The exact details of how this is done will vary between providers (for example, [Peach Payments](https://developer.peachpayments.com/docs/checkout-authentication) uses HMAC-SHA256), but it will normally include the details of the transaction and a secret value. For example, a hash may be calculated as:

```php
$secure_hash = hash_hmac('sha256', json_encode([$merchant_id, $transaction_id, $items, $total_value]), $secret);
```

Older integrations may instead use a plain hash with the secret appended, such as `md5($merchant_id . $transaction_id . $items . $total_value . $secret)`, which is weaker and easier to brute-force.

This value is then added to the POST request that is sent to the payment gateway, and verified to ensure that the transaction hasn't been tampered with.

The fields need an unambiguous encoding, such as a structured serialization or length-prefixed values. If they're simply concatenated, different values can produce the same input (for example, `merchant_id=12` and `transaction_id=3` versus `merchant_id=1` and `transaction_id=23`), so check whether the gateway lets you move characters between fields without invalidating the hash.

The first thing to try is removing the secure hash, as some payment gateways allow insecure transactions unless a specific configuration option has been set.

The POST request should contain all of the values required to calculate this hash, other than the secret key. This means that if you know how the hash is calculated (which should be included in the payment gateway's documentation), then you can attempt to brute-force the secret. Alternatively, if the site is running an off-the-shelf application, there may be a default secret in the configuration files or source code. Finally, if you can find a backup of the site, or otherwise gain access to the configuration files, you may be able to find the secret there.

If you can obtain this secret, you can then tamper the transaction details, and then generate your own secure hash which will be accepted by the payment gateway.

Webhook signatures are a separate mechanism that works in the other direction: the payment gateway signs the notification it sends back to the application, such as a "payment succeeded" event. For example, [Stripe](https://docs.stripe.com/webhooks) signs the timestamp and the raw JSON payload with HMAC-SHA256. Check that the application verifies this signature and rejects old timestamps, otherwise you may be able to forge or replay a notification and have an unpaid order marked as paid.

#### Currency Tampering

If it's not possible to tamper with the actual prices, it may be possible to change the currency that is used, especially where applications support multiple currencies. For example, the application may validate that the price is 10, but if you can change the currency so that you pay 10 USD rather than 10 GBP, this would allow you to purchase items more cheaply.

#### Time Delayed Requests

If the value of items on the site changes over time (for example on a currency exchange), then it may be possible to buy or sell at an old price by intercepting requests using a local proxy and delaying them. In order for this to be exploitable, the price would need to either be included in the request, or linked to something in the request (such as session or transaction ID). The example below shows how this could potentially be exploited on an application that allows users to buy and sell gold:

- View the current price of gold on the site.
- Initiate a buy request for 1oz of gold.
- Intercept and freeze the request.
- Wait one minute to check the price of gold again:
    - If it increases, allow the transaction to complete, and buy the gold for less than its current value.
    - If it decreases, drop the request.

Applications that show a locked price or quote should tie it to a server-side quote ID with a short expiry, and reject the order once that quote has expired. Test whether an expired quote ID, or an old price sent in the request, is still accepted.

If the site allows the user to make payments using cryptocurrencies (which are usually far more volatile), it may be possible to exploit this by obtaining a fixed price in that cryptocurrency, and then waiting to see if the value rises or falls compared to the main currency used by the site.

### 3-D Secure and Strong Customer Authentication

Many card payments are protected with 3-D Secure and, in some regions, Strong Customer Authentication (SCA) requirements. Major card brands no longer support 3-D Secure 1, so current integrations use EMV 3-D Secure (version 2.x). The version used for a transaction is sent in the `messageVersion` field, for example `2.2.0`. [EMVCo](https://www.emvco.com/emv-technologies/3-d-secure/) recommends version 2.2 or later, and a version 2.4.0 specification is in draft at the time of writing. The application must verify the outcome of the authentication with the payment provider on the server, rather than trusting what the browser returns. Test whether:

- Tampering with, replaying or omitting the authentication result passed back to the application allows the order to complete.
- Completing authentication for a low-value order, and then changing the amount, currency or basket contents before the payment is captured, is still accepted.
- A successful authentication can be reused for a second order.
- Force-browsing the post-authentication return URL (as described in [Breaking Payment Flows](#breaking-payment-flows)) marks the order as paid.
- Client-supplied parameters can request that authentication be skipped or reduced.
- A failed or abandoned authentication challenge can be bypassed by switching payment method or retrying with the same basket.

Some applications receive the 3-D Secure result themselves and forward it to the payment provider, instead of letting the provider run the whole flow. In that case, look for the following fields in requests that pass through the browser. The names vary between providers, and the [Adyen 3D Secure 2 API reference](https://docs.adyen.com/online-payments/3d-secure/api-reference) shows how one provider maps them to the names in the EMVCo specification.

| Field | Meaning |
|-------|---------|
| `transStatus` | Result of the authentication, such as `Y` (authenticated), `A` (authentication attempted), `N` (not authenticated), `U` (authentication could not be performed), `C` (challenge required) or `R` (rejected by the issuer) |
| `authenticationValue` (often called `cavv` or `cryptogram`) | Cryptographic proof of the authentication |
| `eci` | Electronic Commerce Indicator, a code for the authentication result that differs between card schemes |
| `dsTransID` | Transaction identifier assigned by the card scheme's Directory Server |

Change `transStatus` from `N` to `Y` or `A`, and replace the other values with ones captured from an earlier successful payment. The order should not complete in either case.

In the European Union, [Commission Delegated Regulation (EU) 2018/389](https://eur-lex.europa.eu/eli/reg_del/2018/389/oj/eng) defines the SCA rules. Article 5 requires the authentication code to be specific to the amount and the payee, so a change to either one must invalidate it. The regulation also allows payment service providers to skip SCA for some payments, including:

- Payments to a payee on the payer's list of trusted beneficiaries (Article 13).
- Later payments in a recurring series with the same amount and payee (Article 14).
- Remote payments of up to EUR 30, subject to limits on the total amount or number of payments since SCA was last applied (Article 16).
- Corporate payments made through dedicated processes that are not available to consumers (Article 17).
- Remote payments that the payment service provider identifies as low risk (Article 18).

The browser should not be able to choose an exemption. Look for parameters that request one, such as `scaExemption` or `threeDSRequestorChallengeInd` in Adyen integrations, and test whether adding or changing them affects whether a challenge is shown. A missing challenge is not a vulnerability by itself, because the provider or the issuer may have applied a valid exemption.

### Digital Wallets

Wallets such as Google Pay and Apple Pay return a payment token to the website, which the application passes to its back end and on to the payment service provider (see the [Google Pay web overview](https://developers.google.com/pay/api/web/overview)). Test whether the application:

- Takes the amount and currency from the server-side basket rather than from values sent by the client in the wallet payment request.
- Rejects a payment token that has been replayed, or that was generated for a different amount or merchant.
- Treats a client-side "payment succeeded" event as proof of payment, rather than waiting for confirmation from the payment provider.

Wallet flows often bypass the application's own card entry form and its validation, so the price, currency and quantity tests described above should be repeated through this path.

#### Apple Pay Merchant Validation

When the Apple Pay payment sheet opens on a website, the merchant's server must request a session from Apple before the payment can continue. In the Apple Pay JS API, the browser receives a `validationURL` and passes it to the server, which [sends a request to that URL](https://developer.apple.com/documentation/applepayontheweb/requesting-an-apple-pay-payment-session) using its merchant identity certificate. If the server does not restrict the URL, this is a [Server-Side Request Forgery](../11-Injection/23-Server-Side_Request_Forgery.md) vulnerability.

To test this, start an Apple Pay payment, intercept the request that contains the validation URL, and replace it with a host that you control. The endpoint and parameter names are specific to each application. For example:

```http
POST /api/applepay/validate-merchant HTTP/1.1
Host: www.example.com
Content-Type: application/json

{"validationURL":"https://attacker.example.net/paymentSession"}
```

The application is vulnerable if your host receives a request. Also check whether the response from your host is returned to the browser, as this may make it possible to read the content of internal services.

If the server rejects the URL, test whether the check can be bypassed, for example with `https://apple-pay-gateway.apple.com.attacker.example.net/` or `https://apple-pay-gateway.apple.com@attacker.example.net/`. Apple publishes the [list of domains](https://developer.apple.com/documentation/applepayontheweb/setting-up-your-server) that the server needs to reach, and recommends a strict allow list.

### Discount Codes

If the application supports discount codes, then there are various checks that should be carried out:

- Are the codes easily guessable (TEST, TEST10, SORRY, SORRY10, company name)?
    - If a code has a number in, can more codes be found by increasing the number?
- Is there any brute-force protection?
- Can multiple discount codes be applied at once?
- Can discount codes be applied multiple times?
- Can you [inject wildcard characters](../11-Injection/01-SQL_Injection.md#sql-wildcard-injection) such as `%` or `*`?
- Are discount codes exposed in the HTML source or hidden `<input>` fields anywhere on the application?

In addition to these, the usual vulnerabilities such as SQL injection should be tested for.

### Breaking Payment Flows

If the checkout or payment process on an application involves multiple stages (such as adding items to a basket, entering discount codes, entering shipping details, and entering billing information), then it may be possible to cause unintended behavior by performing these steps outside of the expected sequence. For example, you could try:

- Modifying the shipping address after the billing details have been entered to reduce shipping costs.
- Removing items after entering shipping details, to avoid a minimum basket value.
- Modifying the contents of the basket after applying a discount code.
- Modifying the contents of a basket after completing the checkout process.

It may also be possible to skip the entire payment process for the transaction. For example, if the application redirects to a third-party payment gateway, the payment flow may be:

- The user enters details on the application.
- The user is redirected to the third-party payment gateway.
- The user enters their card details.
    - If the payment is successful, they are redirected to `success.php` on the application.
    - If the payment is unsuccessful, they are redirected to `failure.php` on the application
- The application updates its order database, and processes the order if it was successful.

Depending on whether the application actually validates that the payment on the gateway was successful, it may be possible to force-browse to the `success.php` page (possibly including a transaction ID if one is required), which would cause the site to process the order as though the payment was successful. Additionally, it may be possible to make repeated requests to the `success.php` page to cause an order to be processed multiple times.

Many payment providers also notify the application of payment events asynchronously using webhooks. If the application does not verify these, it may be possible to mark orders as paid or refunded by sending forged requests to the webhook endpoint. For example, [Stripe](https://docs.stripe.com/webhooks) includes a signature in the `Stripe-Signature` header, which is an HMAC-SHA256 over the payload and a timestamp using a signing secret. Test whether the application:

- Accepts webhook requests with a missing, invalid or truncated signature.
- Accepts a validly signed request that has been replayed after the timestamp tolerance (the default is five minutes in Stripe's libraries) has passed.
- Processes the same event more than once, or processes events out of order (for example, a "paid" event after a "refunded" event).

### Exploiting Transaction Processing Fees

Merchants normally have to pay fees for every transaction processed, which are typically made up of a small fixed fee, and a percentage of the total value. This means that receiving very small payments (such as $0.01) may result in the merchant actually losing money, as the transaction processing fees are greater than the total value of the transaction.

This issue is rarely exploitable on e-commerce sites, as the price of the cheapest item is usually high enough to prevent it. However, if the site allows customers to make payments with arbitrary amounts (such as donations), check that it enforces a sensible minimum value.

### Rounding and Precision Errors

Applications round amounts when they convert currencies, calculate fees, or split a total between items. If the rounding favors the customer, each operation can gain part of the smallest currency unit, and repeating the operation adds up those gains. The same can happen when two components, such as a wallet and a payment gateway, round the same amount differently.

Identify the functions that calculate an amount, then test each one with small values. For example, convert the smallest amount that the application accepts:

```http
POST /api/wallet/convert HTTP/1.1
Host: example.org
Content-Type: application/x-www-form-urlencoded

from=USD&to=EUR&amount=0.01
```

At a rate of 1.25 USD to 1 EUR, 0.01 USD is worth 0.008 EUR. If the application credits 0.01 EUR, 100 of these requests turn 1.00 USD into 1.00 EUR, which converts back to 1.25 USD at the same rate.

If the smallest amount gives no gain, try slightly larger amounts whose exact result would be rounded up. Test both directions, and also test requests that specify the amount to receive instead of the amount to pay.

Also test the following cases:

- Fees: split one transfer into many small ones. A 1% fee on 0.49 USD is 0.0049 USD, which the application may round down to zero.
- Partial refunds: refund the items of an order one at a time. If three equally priced items cost 20.00 USD in total after a discount, three refunds of 6.67 USD return 20.01 USD. See also [Refunds and Partial Captures](#refunds-and-partial-captures).
- Extra decimal places: send an amount such as `0.019`. If one component truncates it and another rounds it, the application may charge 0.01 USD and credit 0.02 USD.
- Currencies without two decimal places: some payment APIs take the amount as an integer in the smallest unit of the currency, so `500` means 5.00 USD but 500 JPY, because JPY is a [zero-decimal currency](https://docs.stripe.com/currencies#zero-decimal). If the application supports such a currency, check that the amounts shown, charged, credited, and refunded all match.

Compare the final balances with the exact calculation. Do not rely only on the responses. Repeat the operation until the difference is larger than one unit, which takes about ten conversions in the example above. This also rules out an application that only rounds the displayed balance.

A difference of one unit in a single operation is often normal. Report it if repeating the operation gives a real gain after fees, minimum amounts, and usage limits. Report a larger difference, such as an amount that is 100 times too high, even if it happens only once.

### Refunds and Partial Captures

If the application allows refunds, cancellations or partial captures, test whether it is possible to:

- Refund more than the original amount, or refund the same transaction more than once (including with concurrent requests, see [Race Conditions](#race-conditions)).
- Refund an item that was not part of the order, or that was already returned.
- Direct a refund to a different card or account than the one used for the original payment.
- Capture more than the authorized amount, or capture after canceling the order.

### Test Payment Cards

Most payment gateways have a set of defined test card details, which can be used by developers during testing and debugging. These should only be usable on development or sandbox versions of the gateways, but may be accepted on live sites if they have been misconfigured.

Examples of these test details for various payment gateways are listed below:

- [Adyen - Test Card Numbers](https://docs.adyen.com/development-resources/test-cards-and-credentials/test-card-numbers)
- [Globalpay - Test Cards](https://developer.globalpayments.com/resources/test-cards)
- [Stripe - Basic Test Card Numbers](https://docs.stripe.com/testing#cards)
- [Stripe - Regulatory test cards (including 3D Secure authentication)](https://docs.stripe.com/testing#regulatory-cards)

### Logistics

Testing payment functionality on applications can introduce additional complexity, especially if a live site is being tested. Areas that need to be considered include:

- Obtaining test card payment details for the application.
    - If these are not available, then it may be possible to obtain a pre-paid card or an alternative.
- Keeping a record of any orders that are made so that they can be cancelled and refunded.
- Not placing orders that can't be cancelled, or that will cause other actions (such as goods being immediately dispatched from a warehouse).

#### Source Equals Destination

If the source of the transfer is equal to the destination, it may result in simply adding value to the account without any actual transfer occurring. This scenario should be tested to ensure that the application prevents such operations.

#### Two-Step Payments or Transfers

For payments or transfers requiring two steps (initiation and confirmation), ensure that checks are performed during both phases. For example:

- Initiate two separate payments.
- Confirm them individually.

Verify that necessary checks, such as daily limits or balance validations, are performed during the confirmation phase. Failure to do so may lead to negative balances or bypassing limits.

#### Adding Items After Payment Initiation

Test the scenario where a payment is initiated, and items are added to the cart afterward. Confirming the payment may result in marking the added items as paid, which could lead to inconsistencies in the payment process.

#### Multi-Input Systems (Bulk Payments)

In systems that support bulk payments, test scenarios where the total amount remains positive, but individual inputs include negative values. For example:

```plaintext
account_id_1 = $5
account_id_2 = -$4
Total = $1 paid, but $5 credited
```

Ensure that the application correctly handles such cases and prevents exploitation.

### Race Conditions

A race condition occurs when the behavior of an application depends on the timing or sequence of events that are not properly controlled. In payment contexts, this typically manifests when multiple concurrent requests interact with shared state (such as an account balance, an inventory count, or a one-time-use coupon code) without adequate synchronization, allowing an attacker to exploit the time gap between a check and the subsequent action. This is commonly referred to as a Time-of-Check to Time-of-Use (TOCTOU) flaw.

The same flaw is not limited to payments, and the techniques in this section apply to any functionality where the application must remember that something has already happened. Race conditions are particularly impactful in:

- Financial transactions (transfers, payments, withdrawals)
- One-time-use tokens or codes (coupons, gift cards, referral bonuses, password reset and email confirmation links)
- Resource allocation with limited availability (inventory, seats, registrations)
- Limits on attempts or actions (login and MFA attempt counters, votes, invitation quotas, API rate limits)
- State transitions that should happen exactly once (account activation, approval workflows, role changes)
- Objects that are created in several steps, where the object exists for a short time before all of its fields are set

Older guidance treated many of these windows as too small to exploit over the internet, because network jitter spread the requests out. Two techniques changed that. With last-byte synchronization, the client sends each request except its final byte, then sends all the final bytes together. With the single-packet attack, the client sends each HTTP/2 request except its final frame, then sends all the final frames in one TCP packet, so the requests arrive at the server together, reducing the effect of network latency. Both are now built into common testing tools, which makes many races reliable to reproduce.

Race condition testing sends bursts of requests that can create duplicate records, emails or transactions. In addition to the precautions in [Logistics](#logistics), use test accounts and keep bursts small, for example 20 to 30 requests.

#### Sending Requests in Parallel

To test, focus on endpoints where a value is checked and then modified, or where an action should only succeed once. Responses that take noticeably longer than others often involve several database queries or calls to other services, which widens the window. Background jobs, such as sending a confirmation email after a change, also suggest that state is updated in more than one step.

Before testing for the race, send the same request a few times in sequence and note the normal responses. This baseline makes it easier to spot when a parallel burst produces something different.

A simple loop with curl is enough for a first check, but it often spreads the requests out by more than the race window:

```bash
# Send 20 near-concurrent requests to redeem a single-use coupon
for i in $(seq 1 20); do
  curl -s -X POST https://example.com/api/redeem-coupon \
    -H "Cookie: session=USER_SESSION" \
    -H "Content-Type: application/json" \
    -d '{"code":"SINGLE-USE-CODE"}' &
done
wait
```

For more precise timing, use a tool that synchronizes the requests:

- In Burp Suite Repeater, add copies of the request to a tab group and use "Send group in parallel". Over HTTP/2 this uses a single-packet attack. Over HTTP/1.1 it uses last-byte synchronization.
- In [Turbo Intruder](https://github.com/PortSwigger/turbo-intruder), queue the requests behind a gate and release them together. The following script sends 20 copies of the request as a single-packet attack over HTTP/2:

```python
def queueRequests(target, wordlists):
    engine = RequestEngine(endpoint=target.endpoint,
                           concurrentConnections=1,
                           engine=Engine.BURP2)
    for i in range(20):
        engine.queue(target.req, gate='race')
    engine.openGate('race')

def handleResponse(req, interesting):
    table.add(req)
```

If the server only supports HTTP/1.1, use several connections with last-byte synchronization instead, for example `concurrentConnections=20` with the default engine.

#### Payment Scenarios

Common test scenarios include:

- Concurrent Payment Confirmations:
  Initiate multiple confirmation requests (e.g., `POST /confirm-payment`) simultaneously for the same order. This may result in the same order being processed multiple times.

- Callback Replay or Flooding:
  Intercept the gateway's callback request (e.g., to `success.php` or `/payment/callback`) and replay it rapidly in parallel. If the back end lacks proper idempotency checks, this can:
    - Trigger multiple order fulfillment events (e.g., shipping, credits).
    - Mark the same order as "paid" multiple times.
    - Cause balance inflation or inventory errors.

- Balance Operations:
  If an account has 100 credits, send multiple concurrent requests that each spend the full balance. If the total debited exceeds the original balance (e.g., balance goes to -100), the application is vulnerable.

- One-Time-Use Tokens:
  For coupon codes, gift cards or referral bonuses, send multiple concurrent requests that each attempt to use the token. If more than one succeeds, the application fails to atomically invalidate the token.

#### Limit Overrun

Outside payments, choose a function that should only succeed a limited number of times, then send more requests than the limit in a single burst. Examples include:

- Redeeming the same invitation link, password reset link or email confirmation token.
- Guessing a login password or an MFA code, where the account should lock or the code should expire after a few attempts. Send a burst that contains the valid value among many wrong ones and check whether more guesses were accepted than the limit allows.
- Voting, rating or liking the same item more than once.
- Creating more resources than the account's quota allows.

The application is vulnerable if more requests succeed than the limit allows, or if the counter that enforces the limit ends up lower than the number of successful requests.

#### Single-Endpoint State Races

Some functions read the current state, compute something from it and write it back. Sending two different requests to the same endpoint at the same time can mix their effects. For example, send two password reset requests for two different accounts in the same packet, using the same session cookie for both requests, then check whether either reset email contains a token for the other account. Similarly, send two email change requests for the same account and check whether the confirmation link sent to one address confirms the other.

#### Multi-Endpoint Races

Look for two actions that are each safe on their own, but not when they overlap. Common examples:

- Adding an item to a cart while the checkout request for the same cart is being processed (see also [Adding Items After Payment Initiation](#adding-items-after-payment-initiation)).
- Changing the email address of an account while a confirmation or invitation for the old address is being accepted.
- Removing a user from a group while that user uses a permission granted by the group.

Different endpoints may take different times to reach the critical point, so the requests may not line up even when they are sent together. Warm up the connection by sending a harmless request first, and if needed add a short delay before the faster request, then repeat the test several times.

#### Partial Construction

When an object is created in several steps, other requests may see it before it is complete. For example, a registration flow might insert the user record first and generate the API key or confirmation token in a second query. A request that arrives in between can see an empty or default value. Test this by sending the creating request together with requests that use the new object, such as a confirmation request with an empty token, `token=` or a JSON `null`, or an API call with an empty key.

#### Interpreting the Results

A single unexpected response is not proof of a race. Repeat the burst several times and check the final state of the application, not only the responses. Indicators of vulnerability include multiple success responses for a single-use action, negative balances after concurrent debits, resources allocated beyond stated capacity, a counter that does not match the number of successful requests, duplicate side effects (multiple emails, double charges), or an object in a state the workflow should not allow. Error responses in the middle of a burst, such as database deadlocks or unique constraint violations, may indicate concurrent processing or contention even when the test has not yet produced a duplicate, so investigate them alongside the final state of the application.

## Related Test Cases

- [HTTP Parameter Pollution](../11-Injection/18-HTTP_Parameter_Pollution.md)
- [SQL Injection](../11-Injection/01-SQL_Injection.md)
- [Circumvention of Work Flows](06-Circumvention_of_Work_Flows.md)
- [Server-Side Request Forgery](../11-Injection/23-Server-Side_Request_Forgery.md)
- [Content Security Policy](../06-Configuration_and_Deployment_Management/10-Content_Security_Policy.md)
- [Race Conditions](#race-conditions) (earlier in this document)

## Remediation

- Avoid storing, transmitting or processing card details wherever possible.
    - Use a redirect or IFRAME for the payment gateway.
- Review payment gateway documentation and use all available security features (such as encryption and secure hashes).
- Handle all pricing related information on server-side:
    - The only things included in client-side requests should be item IDs and quantities.
- Implement appropriate input validation and business logic constraints (such as checking for negative item numbers or values).
- Prevent gains from rounding:
    - Use integers in the smallest currency unit or a decimal type for amounts, not binary floating point.
    - Reject amounts with more decimal places than the currency supports, and make sure that every component uses the same rounded amount.
    - When converting, round amounts credited to the customer down and amounts debited from the customer up.
    - Round percentage fees up, or set a minimum transfer amount that is high enough to make splitting a transfer pointless.
    - Use the number of decimal places that the payment provider defines for each currency, rather than assuming two.
    - Limit the sum of all refunds for an order to the amount paid.
- Ensure that application payment flow is robust and that steps can't be performed out of sequence.
- Confirm the payment status with the payment provider server-to-server before fulfilling an order, and do not rely on browser redirects or client-side events.
- Bind any 3-D Secure or wallet authentication result to the order, amount and currency it was issued for, and reject reuse.
- Decide on the server whether to request an SCA exemption, and ignore any exemption values sent by the client.
- Only send Apple Pay merchant validation requests to the domains published by Apple, using a strict allow list.
- Verify the signature and timestamp of all payment provider webhooks, and process each event idempotently.
- Where an embedded payment form is used, maintain an inventory of scripts on the payment page and protect them with a restrictive Content Security Policy and Subresource Integrity.
- Prevent race conditions by making each check and the update that depends on it a single atomic operation:
    - Use a conditional update, such as `UPDATE coupons SET used = true WHERE code = ? AND used = false`, and check the number of affected rows.
    - Use database transactions with row-level locking (`SELECT ... FOR UPDATE`) or optimistic locking with version columns.
    - Enforce uniqueness with database constraints rather than only checking for an existing record in application code.
    - Require idempotency keys for state-changing requests and payment callbacks, and store them with a unique constraint.
    - Consume single-use tokens in the same statement that reads them, for example `DELETE FROM tokens WHERE token = ? RETURNING *`.
    - Create objects with all security-relevant fields set in one step, and never treat an empty or null token as valid.

## Tools

- [Burp Suite Repeater](https://portswigger.net/burp/documentation/desktop/tools/repeater/send-group), which can send a group of requests in parallel
- [Turbo Intruder](https://github.com/PortSwigger/turbo-intruder), which supports gates and the single-packet attack
- [h2spacex](https://github.com/nxenon/h2spacex), a Python library for HTTP/2 single-packet attacks

## References

- [Payment Card Industry Data Security Standard (PCI DSS)](https://www.pcisecuritystandards.org/document_library/)
- [PCI SSC FAQ 1588: SAQ A script requirements](https://www.pcisecuritystandards.org/faqs/1588)
- [Google Pay API for the web: Overview](https://developers.google.com/pay/api/web/overview)
- [Apple Pay on the Web: Requesting an Apple Pay payment session](https://developer.apple.com/documentation/applepayontheweb/requesting-an-apple-pay-payment-session)
- [Apple Pay on the Web: Setting up your server](https://developer.apple.com/documentation/applepayontheweb/setting-up-your-server)
- [Commission Delegated Regulation (EU) 2018/389 on strong customer authentication](https://eur-lex.europa.eu/eli/reg_del/2018/389/oj/eng)
- [Adyen: 3D Secure 2 API reference](https://docs.adyen.com/online-payments/3d-secure/api-reference)
- [EMVCo: EMV 3-D Secure](https://www.emvco.com/emv-technologies/3-d-secure/)
- [PCI SSC: Payment Page Security and Preventing E-Skimming](https://blog.pcisecuritystandards.org/new-information-supplement-payment-page-security-and-preventing-e-skimming)
- [Stripe: Receive Stripe events in your webhook endpoint](https://docs.stripe.com/webhooks)
- [Stripe: Supported currencies](https://docs.stripe.com/currencies)
- [Visa Processing E-Commerce Payments guidance](https://web.archive.org/web/2023/https://www.visa.co.uk/dam/VCOM/regional/ve/unitedkingdom/PDF/risk/processing-e-commerce-payments-guide-73-17337.pdf)
- [PortSwigger Research: Smashing the state machine: the true potential of web race conditions](https://portswigger.net/research/smashing-the-state-machine)
- [PortSwigger Web Security Academy: Race conditions](https://portswigger.net/web-security/race-conditions)
- [CWE-362: Concurrent Execution using Shared Resource with Improper Synchronization](https://cwe.mitre.org/data/definitions/362.html)
- [CWE-367: Time-of-check Time-of-use (TOCTOU) Race Condition](https://cwe.mitre.org/data/definitions/367.html)
- [CWE-1339: Insufficient Precision or Accuracy of a Real Number](https://cwe.mitre.org/data/definitions/1339.html)
- [NCC Group: Common Security Issues in Financially-Oriented Web Applications](https://soroush.me/downloadable/common-security-issues-in-financially-orientated-web-applications.pdf)
