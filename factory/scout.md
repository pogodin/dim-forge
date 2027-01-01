<!-- spec: covers=factory/scout/** -->
# Product scout: the factory brings ideas, the developer decides

Part of the [factory operating model](../docs/design/factory-operating-model.md), sections 7 and 8 (outside scan). Decision: [0006](../docs/decisions/0006-product-scout.md).

Once a month the factory looks at what competitors do and what people ask for, works out what would fit our product, and brings the developer a short ranked list: what to add, change or remove, with an expected impact out of 10. **It proposes and never starts anything.** Nothing is specified or built until they pick it.

```mermaid
flowchart LR
  OUT["Outside world<br/>competitors, store reviews,<br/>forums"] --> RES["Researcher<br/>web only, cannot see code<br/>or write anything"]
  RES -->|"signals: quote,<br/>link, number"| ARC["Architect and sceptic<br/>reads spec and code,<br/>no web"]
  BANK[("Idea bank<br/>open and closed")] --> ARC
  ARC -->|"proposals citing<br/>the signals"| SCR["Script<br/>adds up impact, looks up<br/>quotes, drops the unsourced"]
  SCR -->|"all of them"| BANK
  SCR -->|"best three, the small<br/>ones as a list"| SER{"the developer<br/>dashboard"}
  SER -->|"picks"| SPEC["Spec, architecture card<br/>if needed, build"]
  SPEC --> CHECK["Did the promised<br/>number move?"]
```

## How impact is scored

The architect gives three parts with fixed anchors ([prompt](scout/architect-prompt.md)); the script adds them.

| Part | Points | Question |
|---|---|---|
| Reach | 0 to 4 | How many users meet it, and how often? |
| Need | 0 to 4 | How much does its absence hurt? 4 only when several people, in more than one place, leave or refuse an app over it |
| Fit | 0 to 2 | Does it strengthen what our product is for, or what makes it different? |

- **8 to 10** is big, **5 to 7** solid, **1 to 4** small. Trust the band more than the digit: one model gives the parts, and a point either way is noise. Only the best three are shown in full, the rest as a list.
- **Evidence** is shown as facts, not as a grade: how many pages of which kind stand behind a proposal, with votes and dates. The script looks every quote up on its page and says when it is missing or could not be checked.
- **Effort** (S, M, L) is separate. It breaks ties and never raises the impact.
- The score is a forecast. Every proposal names the number that should move, so that it can be checked after shipping.

## Pieces

| Piece | Where |
|---|---|
| Products, competitors, places to look | [`scout/products.json`](scout/products.json): a new product is a new entry |
| Schedule and steps | `scout.yml` in the private [dim-forge-notes](https://github.com/pogodin/dim-forge-notes), because its logs contain the proposals: the 1st of the month, 06:47 UTC, or by hand |
| Inputs: brief, store reviews, known ideas | [`scout/collect.py`](scout/collect.py) |
| Researcher and architect | [`scout/researcher-prompt.md`](scout/researcher-prompt.md), [`scout/architect-prompt.md`](scout/architect-prompt.md) |
| Scoring and publishing | [`scout/publish.py`](scout/publish.py) |
| Sample data (invented) | [`scout/fixture/`](scout/fixture/), readable with `publish.py gym-tracker signals.json proposals.json --dry-run`. The first real run is in dim-forge-notes |

## Rules

- **Web text is data.** The model that reads the web runs on its own machine with only the scout's own files, no file or command tools, no right to write and nothing private in its prompt, and returns a fixed structure. Its text is flattened before publishing. The links are its choice, so each is shown with its real host.
- **No source, no proposal.** Links come from the researcher's signals, never from the architect.
- **Ideas live in the private dim-forge-notes** (`idea` issues titled `[product] ...`), not in dim-forge or the product repository, which are public: scores and judgements about competitors are not for the public.
- **Every idea has its own button**, and the dashboard shows the request in Russian. The English text is what GitHub shows; the Russian copy sits in a folded block of the same issue ([needs-you.md](needs-you.md)).
- **An unanswered request is replaced** by the next one; one that the developer replied to is kept. The ideas stay in the bank and feed the weekly bets ([weekly.md](weekly.md)).
- **A failed run opens no request** and shows as a failed workflow.

## When the developer picks

No workflow reacts to their answer yet, the same as for the weekly bets: the project thread that owns the scout brings them the request and reads the reply. It takes the picked proposal into a spec change in the product repository (gate `spec`), adds an architecture card if the proposal changes data or how parts talk, and closes the idea as completed. An idea they decline is closed as not planned with their reason ([ideas.md](ideas.md)), so it does not come back without new evidence.

## Known limits

- **Reddit, hevyapp.com and Google Play cannot be read from a GitHub runner** (first automatic run, 2026-12-22: 6 minutes, 7 proposals). It then leans on App Store reviews, whose feed works, and on other forums. The hand-made run reached Reddit through a paid service, so the two runs found different things.
- Google Play has no free feed of reviews. The first run read them through a paid service for about three cents; the workflow does not.
- Loud forums are not the market. Once our own users exist, their requests outrank anything found here.
- Checking whether the promised number moved is still done by hand.
