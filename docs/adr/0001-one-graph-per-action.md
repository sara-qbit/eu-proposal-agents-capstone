# One LangGraph graph per Action, no supervisor router

Each user Action (Search, Check eligibility, Generate ideas, key questions, chats, Best Partners,
Generate Pager / Four Page) runs its own compiled LangGraph graph, built from agent modules written
once in `agents/` and reused as nodes or subgraphs. There is no LLM supervisor that routes requests.

The user already picks the agent by clicking a button, so an LLM router would only repeat that choice,
costing tokens and adding a failure point. Separate graphs are testable on their own and trace cleanly
in LangSmith, while still showing several agent types (rule-based nodes, tool-calling agents, a
multi-agent drafting graph with an Evaluator loop and human-in-the-loop interrupts).

The Workspace is owned by the backend (its own PostgreSQL table, a typed Pydantic model); graphs read
it and write back only the fields they own. Paused runs (drafting review, arXiv consent) resume from
the LangGraph PostgreSQL checkpointer, one thread per Action run.

## Considered options

- One supervisor graph routing every request: rejected (duplicates the UI's choice, harder to test).
- Browser-owned shared data sent with every request: rejected (memory, saving, RAG and evaluation need one backend source).
