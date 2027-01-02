# Circumvention of Work Flows

|ID          |
|------------|
|WSTG-BUSL-06|

## Summary

Workflow vulnerabilities involve any type of vulnerability that allows the attacker to misuse an application/system in a way that will allow them to circumvent (not follow) the designed/intended workflow.

[Definition of a workflow on Wikipedia](https://en.wikipedia.org/wiki/Workflow):

> A workflow consists of a sequence of connected steps where each step follows without delay or gap and ends just before the subsequent step may begin. It is a depiction of a sequence of operations, declared as work of a person or group, an organization of staff, or one or more simple or complex mechanisms. Workflow may be seen as any abstraction of real work.

The application’s business logic must require that the user complete specific steps in the correct/specific order and if the workflow is terminated without correctly completing, all actions and spawned actions are "rolled back" or canceled. Vulnerabilities related to the circumvention of workflows or bypassing the correct business logic workflow are unique in that they are very application/system specific and careful manual misuse cases must be developed using requirements and use cases.

The applications business process must have checks to ensure that the user's transactions/actions are proceeding in the correct/acceptable order and if a transaction triggers some sort of action, that action will be "rolled back" and removed if the transaction is not successfully completed.

### Keeping Loyalty Points after Cancellation

Many users receive some type of "club/loyalty points" for purchases from grocery stores and gas stations. Suppose a user was able to start a transaction linked to their account and then after points have been added to their club/loyalty account cancel out of the transaction or remove items from their "basket" and tender. In this case the system either should not apply points/credits to the account until it is tendered or points/credits should be "rolled back" if the point/credit increment does not match the final tender. With this in mind, an attacker may start transactions and cancel them to build their point levels without actually buying anything.

### Bypassing the Profanity Filter by Editing

An electronic bulletin board system may be designed to ensure that initial posts do not contain profanity based on a list that the post is compared against. If a word on a deny list is found in the user entered text the submission is not posted. But, once a submission is posted the submitter can access, edit, and change the submission contents to include words included in the profanity/deny list since on edit the posting is never compared again. Keeping this in mind, attackers may open an initial blank or minimal discussion then add in whatever they like as an update.

## Test Objectives

- Review the project documentation for methods to skip or go through steps in the application process in a different order from the intended business logic flow.
- Develop a misuse case and try to circumvent every logic flow identified.

## How to Test

### Method 1

- Start a transaction going through the application past the points that triggers credits/points to the users account.
- Cancel out of the transaction or reduce the final tender so that the point values should be decreased and check the points/credit system to ensure that the proper points/credits were recorded.

### Method 2

- On a content management or bulletin board system enter and save valid initial text or values.
- Then try to append, edit and remove data that would leave the existing data in an invalid state or with invalid values to ensure that the user is not allowed to save the incorrect information. Some "invalid" data or information may be specific words (profanity) or specific topics (such as political issues).

### Method 3: Multi-Step Workflow and State Transition Abuse

Modern applications often implement workflows that span multiple requests, APIs, or back-end services.
In such cases, workflow state may be inferred from client-controlled parameters or distributed system state rather than being strictly enforced server-side.

Attackers may attempt to abuse these workflows by skipping required steps, reordering requests, or manipulating state transitions to reach unauthorized or unintended application states.

Common workflow and state transition abuse patterns include:

- Skipping required workflow steps by directly invoking later-stage functionality
- Reordering requests to bypass enforced sequence controls
- Replaying or reusing state identifiers across workflow steps
- Manipulating status, phase, or step parameters supplied by the client
- Executing dependent actions in parallel to bypass sequence validation

Test Steps:

- Identify multi-step workflows and the functionality involved at each stage.
- Capture requests associated with each workflow step and note any state or status parameters.
- Attempt to invoke later-stage functionality without completing prerequisite steps.
- Replay or reorder requests to determine whether sequence enforcement exists.
- Modify state or status parameters to invalid, future, or unauthorized values.
- Verify whether the application enforces workflow state validation server-side.

Examples include:

- Triggering order shipment or fulfillment actions without a confirmed payment step.
- Accessing restricted or premium features by directly invoking activation or enablement endpoints.

### Method 4: Bypassing Workflows Through AI Assistants and Tool Calls

Applications increasingly expose back-end operations (such as issuing refunds, canceling orders, modifying subscriptions, or approving requests) as callable tools for Artificial Intelligence (AI) support bots and copilots. While standard web forms enforce multi-step validation, approval gates, or prerequisite checks in the UI and dedicated endpoints, AI tool integrations sometimes invoke back end state-changing functions directly and rely on natural-language system prompts rather than server-side workflow enforcement.

Common AI-assisted workflow bypass patterns include:

- Triggering terminal actions (such as refunds, account credits, or order cancellations) without completing required verification or approval steps
- Convincing the assistant to invoke privileged or exception-handling tools through social engineering or authority claims in natural language
- Splitting or rephrasing restricted actions across multiple conversational turns to bypass prompt-level guardrails

To test for this condition:

- Identify all state-changing actions and back-end tools accessible to the AI assistant (for example, customer support bots or workflow copilots).
- Map the prerequisites and business rules enforced when performing those same actions through the standard web UI.
- Attempt to instruct the assistant to execute the final state transition directly without satisfying prerequisites (for example, requesting an immediate full refund on an ineligible order or bypassing a manager approval step).
- Verify whether the back end enforces workflow state, eligibility rules, and role checks server-side regardless of whether the request originates from the web UI or an AI tool call.

### Method 5: Idempotency, Asynchronous and Distributed Workflow Abuse

Workflows implemented across multiple services, message queues, or background jobs may enforce sequence in one component while another component accepts requests or events out of order. A failure partway through a multi-step operation can also leave the system in an intermediate state that an attacker can exploit.

Common patterns include:

- Replaying or retrying a state-changing request so that the action takes effect more than once (for example, a duplicate refund or credit)
- Sending dependent requests concurrently or in reverse order so that a later-stage service acts before earlier validation completes
- Interrupting a multi-step operation (through cancellation, timeout, or forced failure) so that earlier side effects remain without the final step completing
- Calling older, internal, or alternate API versions that do not enforce the same sequence checks as the current user interface

To test for this condition:

- Identify workflows that span multiple services, APIs, or asynchronous jobs (for example order, payment, fulfillment, and refund).
- For each state-changing step, resend the identical request several times and verify that duplicate execution does not violate the business rules (for example, an order is charged or fulfilled only once). Some operations are intentionally repeatable and should not be flagged.
- Where possible, submit dependent requests concurrently or in reverse order and verify that the application rejects them or holds them until prerequisites complete.
- Cancel or abort the workflow after an intermediate side effect (such as a reservation or credit) but before the final step, and verify that the side effect is rolled back or compensated.
- Repeat skipped-step and replay attempts against older versions or alternate endpoints that provide the same function.

## Related Test Cases

- [Directory Traversal and File Include](../09-Authorization/01-Directory_Traversal_File_Include.md)
- [Bypassing Authorization Schema](../09-Authorization/02-Bypassing_Authorization_Schema.md)
- [Session Management Schema](../10-Session_Management/01-Session_Management_Schema.md)
- [Business Logic Data Validation](01-Business_Logic_Data_Validation.md)
- [Ability to Forge Requests](02-Ability_to_Forge_Requests.md)
- [Integrity Checks](03-Integrity_Checks.md)
- [Process Timing](04-Process_Timing.md)
- [Number of Times a Function Can Be Used Limits](05-Number_of_Times_a_Function_Can_Be_Used_Limits.md)
- [Defenses Against Application Misuse](07-Defenses_Against_Application_Misuse.md)
- [Upload of Unexpected File Types](08-Upload_of_Unexpected_File_Types.md)
- [Upload of Malicious Files](09-Upload_of_Malicious_Files.md)

## Remediation

The application must be self-aware and have checks in place ensuring that the users complete each step in the work flow process in the correct order and prevent attackers from circumventing/skipping/or repeating any steps/processes in the workflow. Test for workflow vulnerabilities involves developing business logic abuse/misuse cases with the goal of successfully completing the business process while not completing the correct steps in the correct order.

Maintain workflow state on the server and base the validity of each action on that stored state, never on client-supplied status or step parameters. Define the permitted state transitions explicitly and reject any request that does not match the current state. Where duplicate execution would violate the business rules, make state-changing operations idempotent by using idempotency keys or an equivalent deduplication mechanism, and design asynchronous handlers to tolerate duplicate, delayed, or out-of-order messages. Some operations are intentionally repeatable and do not need this. Use transactions or compensating actions so that partial failures do not leave exploitable intermediate states. Re-check authorization and eligibility at every step, and apply the same rules to every entry point, including the web interface, all API versions, and AI tool calls.

## References

- [OWASP Abuse Case Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Abuse_Case_Cheat_Sheet.html)
- [CWE-840: Business Logic Errors](https://cwe.mitre.org/data/definitions/840.html)
- [OWASP Top 10 for Large Language Model Applications (LLM06: Excessive Agency)](https://owasp.org/www-project-top-10-for-large-language-model-applications/)
- [OWASP AI Agent Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html)
- [OWASP AI Testing Guide](https://owasp.org/projects/ai-testing-guide)
- [CWE-841: Improper Enforcement of Behavioral Workflow](https://cwe.mitre.org/data/definitions/841.html)
