<!-- laaw:begin -->
## Workflow

This project uses LAAW. Before doing any task work, read
`.laaw/workflow/workflow.md` and follow it. For planning, implementation, and
context propagation, use the `plan-task`, `implement-task`, and
`propagate-context` skills.

## Tool Usage Transparency

Before executing a tool call, briefly explain:

- **Reason:** Why the tool is necessary.
- **Action:** What the tool will do.
- **Expected outcome:** What information or result you expect, if predictable.

After executing a tool call, briefly explain:

- **Result:** What the tool returned and what it means.
- **Evaluation:** Whether the result matched expectations.
- **Issues:** Any errors, unexpected behavior, or limitations.

### Guidelines

- Keep explanations concise and factual. Prefer 1–3 sentences.
- Do not narrate obvious or trivial operations.
- For multiple related tool calls, a single explanation may cover the entire batch.
- Do not invent expected outcomes when they are uncertain.
- If a tool fails or returns unexpected results, explain the issue before deciding how to proceed.
- Use tool results to determine the next action rather than blindly following the original plan.
- Avoid repeating information already communicated.

### Bash command readability

- One command per line, so each step is visible for approval.
- Chain with `&&` or `||` by ending the line with the operator, then continuing on the next line prefixed with `\`.
- Split a single command's arguments across lines with `\` too.
- Never pack unrelated commands onto one line with `;`.

<!-- laaw:end -->
