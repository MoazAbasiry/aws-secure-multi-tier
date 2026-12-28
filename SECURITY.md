# Security policy

This repository describes an educational AWS workload. Its examples assume an isolated account, synthetic data and scoped roles. Review changes to resource policies, deployment parameters and automation targets before applying them.

## Reporting a problem

If GitHub displays **Security → Report a vulnerability**, use it to report a suspected vulnerability privately. Otherwise contact the repository owner privately through an established channel. Include the affected file, revision, expected behavior and a minimal example using synthetic data.

Do not post passwords, authentication tokens, full resource ARNs, raw GuardDuty findings, private logs or customer records in public issues. If a credential was exposed, revoke it through the issuing service and notify the account owner immediately. Removing a file from the latest commit alone does not invalidate a leaked credential.

## What the automation can change

The responder writes reports and updates the workflow status of qualifying findings. The Config repair changes bucket versioning on a designated lab bucket. The source has no permission to isolate instances, disable identities or remove logs by design. Actual permissions depend on the roles configured at deployment.
