# Account Provisioning Process

|ID          |
|------------|
|WSTG-IDNT-03|

## Summary

The provisioning of accounts presents an opportunity for an attacker to create a valid account without application of the proper identification and authorization process.

## Test Objectives

- Verify which accounts may provision other accounts and of what type.

## How to Test

Determine which roles are able to provision users and what sort of accounts they can provision.

- Is there any verification, vetting, and authorization of provisioning requests?
- Is there any verification, vetting, and authorization of de-provisioning requests?
- Can an administrator provision other administrators or just users?
- Can an administrator or other user provision accounts with privileges greater than their own?
- Can an administrator or user de-provision themselves?
- How are the files or resources owned by the de-provisioned user managed? Are they deleted? Is access transferred?

### Example

In WordPress, only a username and an email address are required to provision a user, as shown below:

![WordPress User Add](images/07-wordpress_useradd.png)\
*Figure 7.3-1: WordPress User Add*

De-provisioning of users requires the administrator to select the users to be de-provisioned, select **Delete** from the **Bulk actions** menu, and then apply this action. WordPress then asks what to do with the content owned by each user: delete it, or attribute it to another user.

![WordPress Delete Users](images/07-wordpress_delete_users.png)\
*Figure 7.3-2: WordPress Delete Users*

## Tools

While the most thorough and accurate approach to completing this test is to conduct it manually, HTTP proxy tools can also be useful.
