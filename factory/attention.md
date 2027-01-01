# What the developer must do with a message: three labels

Part of the [factory operating model](../docs/design/factory-operating-model.md), section 6.1 (the picture is there and on the dashboard Map). Agreed with the developer on 2026-12-21.

**The problem.** The developer got a long status message that needed nothing from them, in a place that looked like it was waiting for them. They could not tell whether they had to read it, act on it, or ignore it. And when something really is critical, nothing confirmed that they had read and understood it.

**The rule.** Every message an agent sends the developer, in chat or on the dashboard, opens with one of three labels (in Russian, because they read them). The label tells them what is expected before they read anything else.

| Label | Use it when | What the developer does | Where it shows | Does work wait? |
|---|---|---|---|---|
| **К сведению** (FYI) | Nothing is needed from them and nothing bad happens if they skip it | Nothing. A 👍 means "read" | One chat message; a line in the daily digest | No |
| **Нужно решение** (decision or action needed) | Only they can decide or do it | Picks an option or does the steps | A decision card in chat; "Где нужно ваше участие" on the dashboard ([needs-you.md](needs-you.md), [review-policy.md](review-policy.md)) | Yes, for the part that depends on it |
| **Важно, прочитать** (must read and understand) | No decision is needed, but missing or misreading it can cost data, money or security, or it changes how they work with the factory | Reads, then answers 1 or 2 check questions | Chat and the dashboard, with the questions at the end | No, unless the message says so |

## Choosing the label

1. Is a decision or an action needed from them? Then **Нужно решение**. Architecture decisions come with a before/after diagram, shown before they decide.
2. If not: would it do harm if they skipped it or understood it wrongly (data, money, security, the way they work)? Then **Важно, прочитать**.
3. Otherwise **К сведению**. When in doubt between 2 and 3, choose **К сведению**: a must-read label that is used often stops meaning anything.

One message carries one label. If a status update contains a decision, split it: the decision goes on a card, the rest is FYI.

## Rules for each label

**К сведению**
- Short. Lead with the outcome. Never end with a question, and never leave the thread looking as if it waits for them.
- Routine progress does not need a chat message at all: it belongs in the daily digest.

**Нужно решение**
- Card format (the developer, 2026-12-21): Проблема / Решение / Плюсы / Trade-offs (what we give up by choosing this option, not pros and cons) / Альтернативы (numbered, each with a short Плюс / Минус / Чем жертвуем) / optional Было / Станет / Совет ревьюера. Problem first, never the change first.
- An interface change always comes with before/after screenshots side by side and one or two sentences on exactly what changed ([ui-shots.md](ui-shots.md)). The pictures replace the Было / Станет text.

**Важно, прочитать**
- Rare: at most one a day across the whole factory. If two compete, the less urgent one waits a day or is downgraded.
- Self-contained and short enough to read in two minutes. Plain words.
- Ends with 1 or 2 check questions, each with 2 to 4 answer options. A question tests the one thing they must take away ("What happens to workouts on the second phone if...?"), never a detail of wording.
- **Right answer**: closed, nothing else happens.
- **Wrong answer**: this means the agent explained badly, not that the developer failed. Show the right answer with one sentence of explanation, and the agent rewrites the text so the next reader gets it.
- **No answer**: the item stays open and is repeated as a line in the daily digest every day until answered.

## Where each label lives

| | Chat | Dashboard | Daily digest |
|---|---|---|---|
| К сведению | message, 👍 optional | not shown as a task | a line |
| Нужно решение | decision card | "Где нужно ваше участие", "Решения" | "waits for you" line |
| Важно, прочитать | message with check questions | top of "Где нужно ваше участие", tagged, with the questions | named every day until answered |

## How to post a must-read item

Open an issue in the [needs-you format](needs-you.md) with **two** labels: `status:needs-sergey` and `must-read`. Put the check questions anywhere in the body, usually at the end:

```
Title: what they must know, in plain words

Time: 2 min

The text: what changed, what it means for them, what they should do differently.

Q: What happens to workouts on the second phone after this change?
- [ ] They are deleted
- [x] They stay and sync as before
- [ ] They must be exported by hand
Why: Nothing is deleted; only the sync order changed.
```

- `Q:` starts a question. Then 2 to 4 options as a task list, exactly one ticked with `[x]`. `Why:` is optional and is shown after a wrong answer. A block that breaks these rules is shown as plain text.
- On the dashboard the item is tagged **Важно, прочитать** and listed above ordinary requests. The questions are shown as choices and the ticks are hidden. The main button («Прочитал и понял», or the `Done:` text) unlocks when every question is answered right, and closes the issue.
- A wrong pick shows the `Why:` text and posts one reply on the issue ("Check question answered wrongly", with the question and the chosen option), which adds `status:sergey-replied`. The agent then rewrites the text more clearly and removes that label, as for any reply.
- While the issue is open, the daily digest names it every day.
- The issue is public text in English like all GitHub text; the answer is visible there. The check is a reading aid for the developer, not a test to be guarded.

In chat, the same item is a message that opens with **Важно, прочитать** and ends with the questions as a choice card.

## Status

- The convention applies from 2026-12-21 in chat and in issues for the developer.
- Built: the dashboard view with check questions (`dashboard/server/needs.ts`, `dashboard/src/NeedsYou.tsx`) and the digest reminder (`factory/digest/`).
- Limit: the "at most one a day" budget is a rule for agents; nothing enforces it yet.
