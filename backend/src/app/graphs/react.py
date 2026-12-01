"""A tool-calling agent graph (ReAct loop) with a tool-call limit and a structured final answer.

agent ──tool calls──▶ tools ──▶ agent … ──done──▶ finalize (Pydantic, json_schema) ──▶ END
With check=True: finalize ──▶ self_check (follows the call?) ──issues, once──▶ agent … ──▶ END
Chat graphs end at the agent's streamed text. Long chat threads are trimmed: the last 20
messages stay, older ones are folded into a running summary.
"""

import contextlib
import json
from typing import Annotated, Any, TypedDict

from langchain_core.messages import (
    AIMessage,
    AnyMessage,
    HumanMessage,
    RemoveMessage,
    SystemMessage,
)
from langchain_core.runnables import RunnableConfig
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from pydantic import BaseModel

from app.agents.context import ctx_for
from app.agents.schemas import SelfCheck
from app.errors import LLMOutputError
from app.graphs import runtime
from app.llm import Usage, get_chat_model, structured_call, usage_from_message
from app.prompts import UNTRUSTED, data_block, render

MAX_TOOL_CALLS = 8
KEEP_MESSAGES = 20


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


def build_agent_graph(
    name: str,
    system_prompt: str,
    tools: list,
    schema: type[BaseModel] | None = None,
    *,
    chat: bool = False,
    check: bool = False,
):
    """Compile a tool-calling agent. The run's AgentContext comes in config['configurable']."""

    def system_for(config: RunnableConfig, state: AgentState) -> SystemMessage:
        ctx = ctx_for(config)
        text = f"{system_prompt}\n\n{UNTRUSTED}\n\n## What you are always fed\n{ctx.context_text}"
        if state.get("summary"):
            text += f"\n\n## Earlier conversation (summary)\n{state['summary']}"
        return SystemMessage(text)

    async def agent(state: AgentState, config: RunnableConfig) -> dict:
        ctx = ctx_for(config)
        llm = get_chat_model(ctx.model)
        used = state.get("tool_calls", 0)
        messages = [system_for(config, state), *state["messages"]]
        if used >= MAX_TOOL_CALLS or not tools:
            if used >= MAX_TOOL_CALLS:
                messages.append(
                    HumanMessage("Tool limit reached: answer now with what you have, and say so.")
                )
            response = await llm.ainvoke(messages, config)
        else:
            response = await llm.bind_tools(tools).ainvoke(messages, config)
        calls = len(getattr(response, "tool_calls", []) or [])
        return {
            "messages": [response],
            "tool_calls": used + calls,
            "usage": _usage_dict(usage_from_message(response, ctx.model)),
        }

    def route(state: AgentState) -> str:
        last = state["messages"][-1]
        if isinstance(last, AIMessage) and last.tool_calls:
            return "tools"
        return "finalize" if schema else END

    async def finalize(state: AgentState, config: RunnableConfig) -> dict:
        ctx = ctx_for(config)
        llm = get_chat_model(ctx.model).with_structured_output(
            schema, method="json_schema", include_raw=True
        )
        messages = [
            system_for(config, state),
            *state["messages"],
            HumanMessage("Now give your final answer in the required structure."),
        ]
        usage = Usage()
        error = ""
        for _ in range(2):
            out: Any = await llm.ainvoke(messages, config)
            usage.add(usage_from_message(out.get("raw"), ctx.model))
            if isinstance(out.get("parsed"), schema):
                return {"result": out["parsed"].model_dump(), "usage": _usage_dict(usage)}
            error = str(out.get("parsing_error"))
        raise LLMOutputError(detail=f"{name}: {error}")

    async def trim(state: AgentState, config: RunnableConfig) -> dict:
        messages = state["messages"]
        if len(messages) <= KEEP_MESSAGES + 4:
            return {}
        cut = len(messages) - KEEP_MESSAGES
        # never keep a tool result without the AI message that asked for it
        while cut < len(messages) and messages[cut].type == "tool":
            cut += 1
        old = messages[:cut]
        ctx = ctx_for(config)
        transcript = "\n".join(
            f"{m.type}: {m.content if isinstance(m.content, str) else ''}"[:600] for m in old
        )
        prompt = (
            "Summarise this earlier part of a conversation in at most 120 words, keeping "
            "decisions, facts and open questions.\n"
            f"Previous summary: {state.get('summary', '')}\n{transcript}"
        )
        reply = await get_chat_model(ctx.model).ainvoke([HumanMessage(prompt)], config)
        return {
            "summary": str(reply.content),
            "messages": [RemoveMessage(id=m.id) for m in old if m.id],
            "usage": _usage_dict(usage_from_message(reply, ctx.model)),
        }

    async def self_check(state: AgentState, config: RunnableConfig) -> dict:
        """Reflection: does the structured answer follow the selected call? One retry at most."""
        ctx = ctx_for(config)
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
    graph.add_node("tools", ToolNode(tools) if tools else (lambda s: {}))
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
