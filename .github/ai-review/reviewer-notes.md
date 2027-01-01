
## This repository: dim-forge, the factory itself
- factory/status.json is updated when the work changes project status. Text that the developer reads (dashboard,
  factory/status.json) is in Russian; everything else is in English.
- The reviewer, `ui-shots-refresh`, `conflicts`, `secret-scan`, `test-keeper` and `proof` are called by every product from
  this repository's main. A change there that assumes dim-forge's own files, or needs something new from a
  product (a file, a secret, a permission, a job name) without saying so in the description, is a "major" finding.
- In Step 2 also escalate when the PR changes factory rules (pipeline, gates) in a file that the table of rules does not protect.
