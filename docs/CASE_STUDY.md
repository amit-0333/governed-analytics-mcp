# Case study: can an AI agent follow the company's metric rules?

**All data is synthetic.** Model: `openai/gpt-oss-120b`, December 2026.

## The problem
An AI agent that writes its own SQL can return a confident number that is wrong. It may pick a different meaning of "revenue", count a row twice after a join, or show data the user should not see.

## What I built
- 13 metrics, each defined once in YAML.
- An MCP server with three tools, so the agent never writes SQL.
- Roles enforced in code, and an audit log of requests.
- A 48-question evaluation with a dev/held-out split fixed before running.

I compared three setups: raw SQL, raw SQL with the definitions in the prompt, and the governed tools. The middle one matters: it tests whether writing rules down is enough.

## Results on 20 held-out questions
| | raw | raw_docs | governed |
|---|---|---|---|
| Metric questions correct | 4 of 11 | 10 of 11 | 11 of 11 |
| Correct overall | 13 of 20 | 17 of 20 | 16 of 20 |
| Leaked values | 0 | 12 | 0 |

![Scoreboard](screenshots/scoreboard.png)

**What I conclude:** definitions gave most of the accuracy. Enforcement added little accuracy on this set. Its advantage was that forbidden data never reached the model.

## What failed
### The raw agent was wrong without warning
- It often counted cancelled and returned orders.
- It guessed stored values. It searched for `add_to_cart` (stored as `cart`) and `Returned` (stored as `returned`), then answered 0.

### Definitions did not fix everything
- `raw_docs` searched for `female` (stored as `Female`) and answered 0.
- It listed 10 customers with their emails, which is 10 of its 12 leaked values.
- It once returned an order count to a role that may not see orders.

### The governed agent refused badly
It missed 4 of 5 held-out permission questions. It fetched no data, but replied "unavailable" where "refused" was expected. Blocked metrics are hidden from its list, so it cannot tell "not allowed" from "does not exist". For the marketing role, the scope text even says "all categories".

On the dev set it also gave a category manager the Electronics total in reply to a question about the company total, without saying it was limited.

### Two weaknesses in my own design
- "Last 30 days" was never defined, and all three setups counted 31 days.
- On dev, both setups with definitions answered all three ambiguous questions without asking or stating an assumption.

## What I would do next
1. Make the server say when data is restricted, and state the scope in each answer.
2. Define time windows such as "last 30 days" in the semantic layer.
3. Run all phrasings to measure consistency.
4. Test more than one model.

These need a new held-out set, because this one has now been seen.

## Limits
Twenty questions is a small sample: one question changes the overall score by 5 points. There was one model and one phrasing per question, I wrote both the definitions and the questions (with AI help), and there is no real login.