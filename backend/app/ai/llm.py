# LLM client setup
import json

from openai import APIError, OpenAI

from app.core.config import settings

_client = OpenAI(
    api_key=settings.nvidia_api_key,
    base_url=settings.llm_base_url,
)


class LLMError(Exception):
    #Raised when the LLM call fails or the API key isn't configured.
    _THINKING_OFF_DIRECTIVE = "detailed thinking off"


def _ensure_thinking_off(messages: list[dict]) -> list[dict]:
    """
    Our configured model (Nemotron Super) is a "reasoning model": it can
    emit a long internal chain-of-thought before its final answer. NVIDIA
    NIM lets us suppress that with a "detailed thinking off" system
    message. We inject it automatically here instead of requiring every
    caller to remember to add it, and merge with the caller's own system
    message if they already provided one.
    """
    if messages and messages[0].get("role") == "system":
        merged = messages.copy()
        merged[0] = {
            "role": "system",
            "content": f"{_THINKING_OFF_DIRECTIVE}\n\n{merged[0]['content']}",
        }
        return merged
    return [{"role": "system", "content": _THINKING_OFF_DIRECTIVE}, *messages]


def chat(
    messages: list[dict],
    temperature: float = 0.2,
    max_tokens: int = 1024,
) -> str:
    """
    Send a chat completion request and return the assistant's final text
    reply.

    """
    if not settings.nvidia_api_key:
        raise LLMError(
            "NVIDIA_API_KEY is not set. Add it to backend/.env "
            "(get a free key from https://build.nvidia.com)."
        )

    try:
        response = _client.chat.completions.create(
            model=settings.llm_model,
            messages=_ensure_thinking_off(messages),
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except APIError as exc:
        raise LLMError(f"LLM request failed: {exc}") from exc

    choice = response.choices[0]
    message = choice.message

    content = message.content

    if choice.finish_reason == "length":
        raise LLMError(
            "LLM response was cut off before finishing (hit max_tokens). "
            "This model spends tokens on internal reasoning before writing "
            "its final answer - try calling chat() with a larger max_tokens."
        )

    if not content:
        raise LLMError(
            "LLM returned an empty response. It may have used its entire "
            "token budget on internal reasoning - try increasing max_tokens."
        )
    return content


def chat_with_tools(
    messages: list[dict],
    tools: list[dict],
    run_tool_fn,
    max_tokens: int = 1500,
    max_tool_rounds: int = 3,
) -> tuple[str, list[str]]:
    """
    Same idea as chat(), but lets the model call tools (see app/ai/tools.py)
    before giving its final answer. This is the actual "tool calling" loop:

      1. Send the conversation + the list of available tools to the LLM.
      2. If the LLM's reply contains tool_calls, it means "please run
         these functions and tell me the result" - the LLM does NOT run
         anything itself, it only asks.
      3. We run each requested tool with run_tool_fn() (plain Python,
         e.g. a database query) and add the result back into the
         conversation as a "tool" message.
      4. Send the updated conversation back to the LLM. It now has real
         data to work with and can either ask for another tool, or
         write its final answer.
      5. Repeat until the LLM stops asking for tools (or we hit
         max_tool_rounds, a safety limit against infinite loops).

    """
    if not settings.nvidia_api_key:
        raise LLMError(
            "NVIDIA_API_KEY is not set. Add it to backend/.env "
            "(get a free key from https://build.nvidia.com)."
        )

    conversation = _ensure_thinking_off(messages)
    tools_used: list[str] = []

    for _ in range(max_tool_rounds):
        try:
            response = _client.chat.completions.create(
                model=settings.llm_model,
                messages=conversation,
                tools=tools,
                temperature=0.2,
                max_tokens=max_tokens,
            )
        except APIError as exc:
            raise LLMError(f"LLM request failed: {exc}") from exc

        message = response.choices[0].message

        if not message.tool_calls:
            # No more tools requested - this is the final answer.
            if not message.content:
                raise LLMError("LLM returned an empty final response after tool calls.")
            return message.content, tools_used

        conversation.append(
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [tc.model_dump() for tc in message.tool_calls],
            }
        )

        for tool_call in message.tool_calls:
            tool_name = tool_call.function.name
            try:
                arguments = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                arguments = {}

            result = run_tool_fn(tool_name, arguments)
            tools_used.append(tool_name)

            conversation.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result),
                }
            )

    # Safety limit reached: rather than fail the whole request, ask the
    # model one last time to answer with whatever it has learned so far
    # (no more tools offered this time, so it MUST write a final answer).
    conversation.append(
        {
            "role": "user",
            "content": "Please give your best answer now based on the information gathered so far, without calling any more tools.",
        }
    )
    try:
        response = _client.chat.completions.create(
            model=settings.llm_model,
            messages=conversation,
            temperature=0.2,
            max_tokens=max_tokens,
        )
    except APIError as exc:
        raise LLMError(f"LLM request failed: {exc}") from exc

    final_content = response.choices[0].message.content
    if not final_content:
        raise LLMError(f"LLM requested more than {max_tool_rounds} rounds of tool calls without a final answer.")
    return final_content, tools_used
