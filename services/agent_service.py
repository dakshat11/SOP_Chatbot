from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, END
from core.config import settings
from typing import TypedDict, Annotated, List
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph.message import add_messages
from services.sops_service import shared_retriever
from core.constants import SYSTEM_PROMPT, MAX_TOKEN_COUNT


class AgentService:
    def __init__(self):
        self._llm = ChatOpenAI(
            model=settings.model_name,
            api_key=settings.openai_api_key
        )
        self.graph = self._build_agent()

    # -- Graph State
    class AgentState(TypedDict):
        messages: Annotated[List[BaseMessage], add_messages]
        context: str

    # -- Graph Nodes
    def _retriever_node(self, state: AgentState) -> dict:
        """Retrieve relevant SOP chunks based on the latest user message"""
        if not state["messages"]:
            return {'context': ""}  # Return empty context if no messages exist

        last_message = state["messages"][-1]
        query = last_message.content

        docs = shared_retriever.invoke(query)

        context = "\n\n --- \n\n".join([doc.page_content for doc in docs])

        return {'context': context}

    def _answers_node(self, state: AgentState) -> dict:
        """Generated answers using retrieved context + chat history"""
        context = state.get("context", " ")

        if not state["messages"]:
            return {"messages": []}  # Return empty messages if no history exists

        # building a system with sop context injected
        system_msg = SystemMessage(content=f"{SYSTEM_PROMPT} \n\n  SOP Context: \n {context}")

        # use only the last n messages to control toke usage
        recent_history = state["messages"][-MAX_TOKEN_COUNT:]

        response = self._llm.invoke([system_msg] + recent_history)

        return {"messages": [response]}

    # -- build agents
    def _build_agent(self):
        graph = StateGraph(self.AgentState)

        graph.add_node("retrieve_node", self._retriever_node)
        graph.add_node("answer_node", self._answers_node)

        graph.add_edge(START, "retrieve_node")
        graph.add_edge("retrieve_node", "answer_node")
        graph.add_edge("answer_node", END)

        return graph.compile()

    def invoke(self, thread_id: str, user_message: str, history: List[dict]) -> str:
        messages = []
        for msg in history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
        messages.append(HumanMessage(content=user_message))
        result = self.graph.invoke({"messages": messages, "context": ""})
        return result["messages"][-1].content


agent_service = AgentService()