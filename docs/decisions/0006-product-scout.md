# Decision 0006: Product scout

Status: **proposed** (accepted when Sergey approves the pull request that adds it).
Related: [operating model](../design/factory-operating-model.md) sections 7 and 8, [how it works](../../factory/scout.md).

## Context

Sergey, 2026-12-22: the factory should come up with ideas itself, look at what competitors have and what people on forums want, and advise what to add, remove or change. An architect should work out how it fits. Then it reaches him as a proposal with an expected impact, "8 out of 10" or "a small change, 2 out of 10". He decides direction and functionality; the factory helps and does not run on its own.

The operating model planned a monthly "outside scan" feeding the idea bank. It was never built, and it had no scoring and no direct path to him.

## Decision

A scheduled workflow, once a month: a **researcher** with web access and nothing else, an **architect** with the code and no web, and a **script** that scores, files ideas and opens one request with the best three.

- **Before:** ideas come from Sergey, or from a weekly writer that sees only our own repositories.
- **After:** ideas also come from competitors, reviews and forums, each with sources, an impact out of 10 and a check of how it fits the code.
- **Gives up:** two long runs of the strongest model per scan; one more request on his dashboard once a month.
- **Risks:** forums over-represent loud users; scores look more exact than they are; web pages may try to steer the model. Answers: the pages behind each proposal are counted and their quotes looked up by the script, every proposal names a number to check, and the model that reads the web has no private files and no right to write.

## Alternatives

| Option | For | Against |
|---|---|---|
| Add web access to the weekly writer | No new workflow | One model would hold web text and private documents together; the weekly review would become slower and less reliable |
| One agent that does everything | Simpler | It would grade its own finds, and could leak or act on what a web page tells it |
| Build the top idea without asking | Faster | Functionality is Sergey's decision |
| Run it by hand when needed | No cost in between | It depends on someone remembering |
