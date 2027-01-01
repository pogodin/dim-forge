# Product brief: NAME

One page, before any code ([why](../lifecycle.md#1-starting-a-product)). Copy it to the product's `docs/product/brief.md`. An agent fills in what it can find out; the developer answers the rest.

| Question | Answer |
|---|---|
| **Who is it for?** One kind of person, in one situation | |
| **What do they do today instead?** | |
| **What gets better for them?** | |
| **The one number** that shows it works, and the value we hope for | |
| **The assumption that sinks it** if it is wrong | |
| **The cheapest test of that assumption**, before building (five conversations, a landing page, a prototype) | |
| **What we will not build** | |
| **What is likely to change** in the first year | |

## Qualities, with numbers

Write "does not matter" where it does not.

| Quality | Needed at the start | In a year |
|---|---|---|
| People using it each month | | |
| Slowest acceptable answer | | |
| Works without internet? | | |
| How much data may be lost in a disaster | | |
| Personal or sensitive data? Which laws and store rules follow | | |
| Phones, browsers, languages | | |
| Cost a month we accept | | |

## Setup, before the first build

- [ ] Package name on a domain we own, free in the stores
- [ ] `<product>-dev`: server, database, Firebase project, keys
- [ ] `<product>-prod`: the same, before the first outside user
- [ ] `dev` app with its own package, name and icon
- [ ] The product's file in `factory/memory/products/`
