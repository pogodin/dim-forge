# What Sergey must do with a message: three labels

Part of the [factory operating model](../docs/design/factory-operating-model.md), section 6.1 (the picture is there and on the dashboard Map). Agreed with Sergey on 2026-12-21.

**The problem.** Sergey got a long status message that needed nothing from him, in a place that looked like it was waiting for him. He could not tell whether he had to read it, act on it, or ignore it. And when something really is critical, nothing confirmed that he had read and understood it.

**The rule.** Every message an agent sends Sergey, in chat or on the dashboard, opens with one of three labels (in Russian, because he reads them). The label tells him what is expected before he reads anything else.

| Label | Use it when | What Sergey does | Where it shows | Does work wait? |
|---|---|---|---|---|
| **К сведению** (FYI) | Nothing is needed from him and nothing bad happens if he skips it | Nothing. A 👍 means "read" | One chat message; a line in the daily digest | No |
| **Нужно решение** (decision or action needed) | Only he can decide or do it | Picks an option or does the steps | A decision card in chat; "Где нужно ваше участие" on the dashboard ([needs-you.md](needs-you.md), [review-policy.md](review-policy.md)) | Yes, for the part that depends on it |
| **Важно, прочитать** (must read and understand) | No decision is needed, but missing or misreading it can cost data, money or security, or it changes how he works with the factory | Reads, then answers 1 or 2 check questions | Chat and the dashboard, with the questions at the end | No, unless the message says so |

## Choosing the label

1. Is a decision or an action needed from him? Then **Нужно решение**. Architecture decisions come with a before/after diagram, shown before he decides.
2. If not: would it do harm if he skipped it or understood it wrongly (data, money, security, the way he works)? Then **Важно, прочитать**.
3. Otherwise **К сведению**. When in doubt between 2 and 3, choose **К сведению**: a must-read label that is used often stops meaning anything.

One message carries one label. If a status update contains a decision, split it: the decision goes on a card, the rest is FYI.

## Rules for each label

**К сведению**
- Short. Lead with the outcome. Never end with a question, and never leave the thread looking as if it waits for him.
- Routine progress does not need a chat message at all: it belongs in the daily digest.

**Нужно решение**
- Card format (Sergey, 2026-12-21): Проблема / Решение / (Было / Станет, only when a side-by-side helps) / Trade-offs (what we give up by choosing this option, not pros and cons) / Альтернативы as a numbered list / Совет ревьюера. Problem first, never the change first.

**Важно, прочитать**
- Rare: at most one a day across the whole factory. If two compete, the less urgent one waits a day or is downgraded.
- Self-contained and short enough to read in two minutes. Plain words.
- Ends with 1 or 2 check questions, each with 2 to 4 answer options. A question tests the one thing he must take away ("What happens to workouts on the second phone if...?"), never a detail of wording.
- **Right answer**: closed, nothing else happens.
- **Wrong answer**: this means the agent explained badly, not that Sergey failed. Show the right answer with one sentence of explanation, and the agent rewrites the text so the next reader gets it.
- **No answer**: the item stays open and is repeated as a line in the daily digest every day until answered.

## Where each label lives

| | Chat | Dashboard | Daily digest |
|---|---|---|---|
| К сведению | message, 👍 optional | not shown as a task | a line |
| Нужно решение | decision card | "Где нужно ваше участие", "Решения" | "waits for you" line |
| Важно, прочитать | message with check questions | its own list with the questions (planned, see below) | repeated until answered |

## Status

- The convention applies from 2026-12-21 in chat and in issues for Sergey.
- Not built yet: the dashboard list for **Важно, прочитать** with answer buttons, and the digest reminder for unanswered items. Until then the check questions are asked in chat only.
