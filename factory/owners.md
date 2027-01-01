<!-- spec: covers=factory/decision/people.json,dashboard/server/people.ts -->
# The owner, and what happens when there are several

[decision/people.json](decision/people.json) is the one place that says who the owner is: name, GitHub account, language, and who owns which product. Accepted rules: [decision 0010](../docs/decisions/0010-several-owners.md).

## In force

- **Every card has one person who decides**: the owner of the product for a pull request in that product, the owner of the factory for everything else. Today this is one person.
- **An approval names that person.** The dashboard signs the name together with the pull request and the commit, and writes `by=<account>` beside the signature. The reviewer merges only if the name belongs to the one who decides there. An approval without a name, from before this rule, counts only while the file knows one person, because then it can be nobody else.
- The file is protected like the rules of merging: a change to it is always the owner's decision.

## Waits for a second person

Logins for several people, cards with an addressee, objections, deputies, and a name on "Not mine". Until then the dashboard lets in one address, and every press counts as the factory owner's. **Do not add a second person to the file before that is built**: a product given to somebody else could be approved by nobody.

## Running your own copy

1. Put your account, name, language and products into `people.json`.
2. Replace `pogodin/dim-forge` and `pogodin/gym-tracker` in `.github/workflows/`, in `dashboard/server/notes.ts`, `dashboard/server/shots.ts`, `factory/pipeline.yaml`, `factory/scout/products.json` and the areas in `factory/decision/policy.yaml`. GitHub does not allow a setting in a `uses:` line.
3. Enter your own keys and email address as secrets: [ops/factory-secrets.md](../ops/factory-secrets.md).
4. Russian texts for the dashboard and the `_ru` fields are still fixed to Russian, whatever `language` says; agents follow it in chat.
