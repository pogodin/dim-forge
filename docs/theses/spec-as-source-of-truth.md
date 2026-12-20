# Thesis: the spec, not the code, becomes the source of truth

Author: Sergey. Recorded: 2026-12-19 (from a voice note, lightly edited).
Status: working thesis. Research that tests it: [research/spec-as-source-of-truth.md](../research/spec-as-source-of-truth.md).

## The claim

1. **Code stops being the interface between humans and computers, around 2027.** Humans will no longer read or write code as their normal way of telling a machine what to do.
2. **This is already true for experienced practitioners.** Sergey, a programmer with long experience, has already stopped touching code. He works with everything except code; AI writes, reads and analyses the code.
3. **We still need a source of truth.** Today that source of truth is the code. If humans no longer work in code, the source of truth has to move.
4. **It moves to an intermediate layer between natural language and code**, called here the *specification*. It is a set of:
   - functional behaviour,
   - rules and business logic,
   - boundary conditions and edge cases,
   - all the clarifications we normally only express in code.
5. **The spec must be unambiguous and free of conflicts.** It has to carry the same precision that code carries today, but in a form people can own.
6. **Humans maintain the spec; AI does the translation both ways.**
   - Spec → code: AI generates and updates the implementation.
   - Code → spec: AI can read existing code and express it as spec.
7. **The spec doubles as the test suite.** The same artifact checks that the software works: acceptance tests, regression tests, "nothing broke".

## What this means for Factory

- The thing the team (humans plus agents) curates, reviews and versions is the spec. Code is a derived artifact.
- This is already the first principle of the [project charter](../charter/project-charter.md): "Specs are the source of truth. Code is derived from them; if they disagree, fix the spec first."
- The open design question is **what the spec is made of**: prose, structured rules, executable scenarios, properties, formal models, or a mix. The research note proposes a layered answer.

## Open questions

- How precise must the spec be before it effectively *is* code (and loses its advantage of being readable)?
- Can regeneration from the spec be made deterministic enough, or does code need to be kept and only updated?
- Who checks that the spec is right, not just that the code matches it?
- How do we stop the spec from rotting into a pile of stale markdown?
