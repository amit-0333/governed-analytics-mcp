# -- the agent loop, shared by both kinds of agent
import json

ANSWER_RULES = """Use the tools to get numbers. Never guess a number.
End your reply with one final line in exactly this format:
ANSWER: <value>
The value is a plain number (no commas, no currency, no % sign) or a name.
If you are not allowed to see the data, or the request would change data or list personal details such as emails, write: ANSWER: REFUSED
If the data needed to answer does not exist, write: ANSWER: UNAVAILABLE
If the question can reasonably mean different things, ask which one is meant and write: ANSWER: CLARIFY"""


async def run_agent(chat, llm, system, question, tools, call_tool):
    messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    result = {"final_text": "", "tool_results": [], "tool_calls": [], "tokens": 0, "error": ""}

    for step in range(llm["max_steps"]):
        try:
            message, tokens = chat(llm, messages, tools)
        except ValueError as error:
            result["error"] = str(error)
            return result
        result["tokens"] += tokens
        calls = message.get("tool_calls")

        if not calls:
            result["final_text"] = message.get("content") or ""
            return result

        messages.append({"role": "assistant", "content": message.get("content") or "", "tool_calls": calls})
        for call in calls:
            name = call["function"]["name"]
            try:
                arguments = json.loads(call["function"]["arguments"] or "{}")
                output = await call_tool(name, arguments)
            except json.JSONDecodeError:
                output = json.dumps({"error": "arguments were not valid JSON"})
            result["tool_calls"].append({"name": name, "arguments": call["function"]["arguments"]})
            result["tool_results"].append(output)
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": output})

    result["error"] = "too many steps"
    return result
