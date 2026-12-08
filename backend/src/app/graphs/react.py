"""A tool-calling agent graph (ReAct loop) with a tool-call limit and a structured final answer.

agent ──tool calls──▶ tools ──▶ agent … ──done──▶ finalize (Pydantic, json_schema) ──▶ END
Safeguards enforced here, in code (not by prompt): each graph's tool allowlist is the list of
tools it was built with (none in a restricted run), the tools node rejects any other tool, and
each run may make at most MAX_TOOL_CALLS tool calls, counted in graph state. Once the budget is
spent the agent answers without tools and any further tool call is dropped.
With check=True: finalize ──▶ self_check (follows the call?) ──issues, once──▶ agent … ──▶ END
Chat graphs end at the agent's streamed text. Long chat threads are trimmed: the last 20
messages stay, older ones are folded into a running summary.
"""

import contextlib
import json
import logging
from typing import Annotated, Any, TypedDict

from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
    RemoveMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.runnables import RunnableConfig
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.types import Command
from pydantic import BaseModel

from app.agents.context import current_ctx
from app.agents.schemas import SelfCheck
from app.errors import LLMOutputError
from app.graphs import runtime
from app.llm import (
    Usage,
    get_chat_model,
    resolve_model,
    structured_call,
    usage_from_message,
    with_fallback,
)
from app.prompts import UNTRUSTED, data_block, render

log = logging.getLogger(__name__)

MAX_TOOL_CALLS = 8
KEEP_MESSAGES = 20
NO_ANSWER = "I could not finish this answer within the tool limit. Please ask a narrower question."


def _progress(text: str) -> None:
    with contextlib.suppress(Exception):  # no stream writer outside a streamed run
        get_stream_writer()({"type": "progress", "text": text})


def _without_tool_calls(response: AIMessage) -> AIMessage:
    """The same answer with its tool calls dropped (they are never run)."""
    content = response.content or NO_ANSWER
    return AIMessage(content=content, id=response.id, usage_metadata=response.usage_metadata)


def _tool_replies(out: Any) -> list[ToolMessage]:
    """The ToolMessages in a ToolNode output: a state update, or a list that may hold Commands
    (a tool that answers with a Command carries its reply in the Command's update)."""
    items = out.get("messages", []) if isinstance(out, dict) else list(out or [])
    found = []
    for item in items:
        if isinstance(item, Command):
            update = item.update if isinstance(item.update, dict) else {}
            found += [m for m in update.get("messages", []) if isinstance(m, ToolMessage)]
        elif isinstance(item, ToolMessage):
            found.append(item)
    return found


def merge_usage(a: dict | None, b: dict | None) -> dict:
    out = dict(a or {})
    for k, v in (b or {}).items():
        out[k] = out.get(k, 0) + v
    return out


class AgentState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    tool_calls: int
    usage: Annotated[dict, merge_usage]
    summary: str
    result: dict | None
    checks: int  # self-check rounds done


def _usage_dict(u: Usage) -> dict:
    return u.model_dump()


def agent_system_text(system_prompt: str, context_text: str) -> str:
    """An agent's system message: its persona, the data rule and what it is always fed."""
    return f"{system_prompt}\n\n{UNTRUSTED}\n\n## What you are always fed\n{context_text}"


def build_agent_graph(
    name: str,
    system_prompt: str,
    tools: list,
    schema: type[BaseModel] | None = None,
    *,
    chat: bool = False,
    check: bool = False,
):
    """Compile a tool-calling agent. The run's AgentContext comes from current_ctx().

    `tools` is the graph's allowlist: no other tool is ever run, whatever the model asks for.
    """
    executor = ToolNode(tools) if tools else None

    def allowed_tools() -> list:
        return [] if current_ctx().restricted else tools

    def system_for(state: AgentState) -> SystemMessage:
        ctx = current_ctx()
        text = agent_system_text(system_prompt, ctx.context_text)
        if ctx.restricted:
            text += "\n\n" + render("restricted_run")
        if state.get("summary"):
            text += f"\n\n## Earlier conversation (summary)\n{state['summary']}"
        return SystemMessage(text)

    async def agent(state: AgentState, config: RunnableConfig) -> dict:
        ctx = current_ctx()
        used = state.get("tool_calls", 0)
        messages = [system_for(state), *state["messages"]]
        offered = allowed_tools() if used < MAX_TOOL_CALLS else []
        if not offered and allowed_tools():  # tools exist but the budget is spent
            messages.append(HumanMessage(render("tool_budget_spent")))

        async def ask(key: str) -> AIMessage:
            llm = get_chat_model(key)
            if offered:
                return await llm.bind_tools(offered).ainvoke(messages, config)
            return await llm.ainvoke(messages, config)

        response, model = await with_fallback(ctx.model, ask)
        if not offered and getattr(response, "tool_calls", None):  # no tools on offer: run none
            log.warning("%s: dropped %d tool calls with no tools on offer (used %d)",
                        name, len(response.tool_calls), used)  # fmt: skip
            response = _without_tool_calls(response)
        if model != resolve_model(ctx.model):  # kept with the answer, so chat history shows it
            meta = {**response.response_metadata, "fallback": [resolve_model(ctx.model), model]}
            response = response.model_copy(update={"response_metadata": meta})
        return {
            "messages": [response],
            "usage": _usage_dict(usage_from_message(response, model)),
        }

    async def run_tools(state: AgentState, config: RunnableConfig) -> dict:
        """Run the requested tool calls that are on the allowlist and within the budget.

        Every call gets a reply (the model API requires one): rejected and over-budget calls
        get a ToolMessage saying why. Run and rejected calls count against the budget; calls
        past the budget are not run and not counted.
        """
        last = state["messages"][-1]
        allowlist = {t.name for t in allowed_tools()}
        used = state.get("tool_calls", 0)
        replies: dict[str, ToolMessage] = {}
        to_run = []
        for call in last.tool_calls:
            if used >= MAX_TOOL_CALLS:
                text = f"Not run: the tool budget of {MAX_TOOL_CALLS} calls for this run is spent."
                replies[call["id"]] = ToolMessage(text, tool_call_id=call["id"], name=call["name"])
                continue
            used += 1
            if call["name"] not in allowlist:
                log.warning("%s: rejected tool '%s' (not on the allowlist)", name, call["name"])
                _progress(f"⛔ Blocked a tool this agent may not use: {call['name']}")
                text = f"Rejected: '{call['name']}' is not one of your tools."
                replies[call["id"]] = ToolMessage(
                    text, tool_call_id=call["id"], name=call["name"], status="error"
                )
            else:
                to_run.append(call)
        if to_run and executor is not None:
            out = await executor.ainvoke(
                {"messages": [AIMessage("", tool_calls=to_run, id=last.id)]}, config
            )
            for message in _tool_replies(out):
                replies[message.tool_call_id] = message
        # a tool that answered with something else (a Command, no id) still gets a reply (C16)
        for call in last.tool_calls:
            if call["id"] not in replies:
                log.warning("%s: tool '%s' gave no reply", name, call["name"])
                replies[call["id"]] = ToolMessage(
                    f"'{call['name']}' gave no answer. Go on without it.",
                    tool_call_id=call["id"], name=call["name"], status="error",
                )  # fmt: skip
        return {
            "messages": [replies[c["id"]] for c in last.tool_calls],
            "tool_calls": used,
        }

    def route(state: AgentState) -> str:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return "finalize" if schema else END

    async def finalize(state: AgentState, config: RunnableConfig) -> dict:
        ctx = current_ctx()
        messages = [
            system_for(state),
            *state["messages"],
            HumanMessage("Now give your final answer in the required structure."),
        ]
        usage = Usage()

        async def ask(key: str) -> BaseModel:
            """Two tries per model; then LLMOutputError (a fallback model passes it on)."""
            llm = get_chat_model(key).with_structured_output(
                schema, method="json_schema", include_raw=True
            )
            error = ""
            for _ in range(2):
                out: Any = await llm.ainvoke(messages, config)
                usage.add(usage_from_message(out.get("raw"), key))
                if isinstance(out.get("parsed"), schema):
                    return out["parsed"]
                error = str(out.get("parsing_error"))
            raise LLMOutputError(detail=f"{name} ({key}): {error}")

        parsed, _ = await with_fallback(ctx.model, ask)
        return {"result": parsed.model_dump(), "usage": _usage_dict(usage)}

    async def trim(state: AgentState, config: RunnableConfig) -> dict:
        messages = state["messages"]
        if len(messages) <= KEEP_MESSAGES + 4:
            return {}
        cut = len(messages) - KEEP_MESSAGES
        # never keep a tool result without the AI message that asked for it
        while cut < len(messages) and messages[cut].type == "tool":
            cut += 1
        old = messages[:cut]
        ctx = current_ctx()
        transcript = "\n".join(
            f"{m.type}: {m.content if isinstance(m.content, str) else ''}"[:600] for m in old
        )
        prompt = (
            "Summarise this earlier part of a conversation in at most 120 words, keeping "
            "decisions, facts and open questions.\n"
            f"Previous summary: {state.get('summary', '')}\n{transcript}"
        )
        reply, model = await with_fallback(
            ctx.model, lambda key: get_chat_model(key).ainvoke([HumanMessage(prompt)], config)
        )
        return {
            "summary": str(reply.content),
            "messages": [RemoveMessage(id=m.id) for m in old if m.id],
            "usage": _usage_dict(usage_from_message(reply, model)),
        }

    async def self_check(state: AgentState, config: RunnableConfig) -> dict:
        """Reflection: does the structured answer follow the selected call? One retry at most."""
        ctx = current_ctx()
        if ctx.target.call is None or state.get("checks", 0) >= 1:
            return {"checks": state.get("checks", 0) + 1}
        with contextlib.suppress(Exception):
            get_stream_writer()({"type": "progress", "text": "🔎 Self-check against the call…"})
        verdict, usage = await structured_call(
            SelfCheck,
            render("self_check"),
            data_block("selected call and consortium", ctx.context_text[:9000])
            + "\n\n"
            + data_block("answer", json.dumps(state.get("result"), ensure_ascii=False)[:9000]),
            model_key=ctx.model,
        )
        out: dict = {"checks": state.get("checks", 0) + 1, "usage": _usage_dict(usage)}
        if not verdict.ok and verdict.issues:
            fixes = "\n".join(f"- {i}" for i in verdict.issues[:6])
            out["messages"] = [
                HumanMessage(
                    "A self-check against the call found these problems. Fix them, then answer "
                    f"again:\n{fixes}"
                )
            ]
            out["result"] = None
        return out

    def after_check(state: AgentState) -> str:
        return "agent" if state.get("result") is None else END

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent)
    graph.add_node("tools", run_tools)
    if chat:
        graph.add_node("trim", trim)
        graph.add_edge(START, "trim")
        graph.add_edge("trim", "agent")
    else:
        graph.add_edge(START, "agent")
    if schema:
        graph.add_node("finalize", finalize)
        if check:
            graph.add_node("self_check", self_check)
            graph.add_edge("finalize", "self_check")
            graph.add_conditional_edges("self_check", after_check)
        else:
            graph.add_edge("finalize", END)
    graph.add_conditional_edges("agent", route)
    graph.add_edge("tools", "agent")
    return graph.compile(checkpointer=runtime.checkpointer(), name=name)
