"""
SafeSphere AI – ReAct Agent
Implements the ReAct (Reason + Act) pattern using Llama 3.2 via Ollama.
The agent reasons over detected incidents, retrieves relevant safety protocols
from ChromaDB, and produces structured safety recommendations.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any

from loguru import logger

from src.ai_agent.prompts import SYSTEM_PROMPT, format_incident_prompt
from src.ai_agent.retriever import (
    get_emergency_contacts,
    get_evacuation_procedure,
    search_safety_knowledge,
)

OLLAMA_HOST  = os.getenv("OLLAMA_HOST",  "localhost")
OLLAMA_PORT  = int(os.getenv("OLLAMA_PORT", "11434"))
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
MAX_STEPS    = 5       # maximum ReAct steps before forcing an answer
TIMEOUT_S    = 60.0    # per-call timeout

OLLAMA_BASE_URL = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}"

# ── Tool registry ──────────────────────────────────────────────────────────────
TOOL_REGISTRY = {
    "search_safety_knowledge": search_safety_knowledge,
    "get_evacuation_procedure": get_evacuation_procedure,
    "get_emergency_contacts":   get_emergency_contacts,
}


def _call_ollama(messages: list[dict], temperature: float = 0.1) -> str:
    """Send messages to Ollama and return the assistant's response text."""
    try:
        import ollama
        resp = ollama.chat(
            model=OLLAMA_MODEL,
            messages=messages,
            options={"temperature": temperature, "num_predict": 1024},
        )
        return resp["message"]["content"]
    except Exception as exc:
        logger.error("Ollama call failed: {}", exc)
        return f"[LLM ERROR: {exc}]"


def _parse_action(text: str) -> tuple[str | None, dict[str, Any]]:
    """
    Extract a tool call from the agent's output.
    Supports two patterns:
      Action: tool_name("arg")
      Action: tool_name(arg="value")
    """
    pattern = r"Action:\s*(\w+)\(([^)]*)\)"
    match   = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return None, {}

    tool_name = match.group(1)
    args_str  = match.group(2).strip()

    # Try to parse keyword arguments
    kwargs: dict[str, Any] = {}
    if args_str:
        # Simple: extract quoted string argument
        quoted = re.findall(r'"([^"]*)"', args_str)
        if quoted:
            kwargs["query"] = quoted[0]       # default first kwarg
        # Check for explicit keyword
        kw_match = re.search(r'(\w+)\s*=\s*"([^"]*)"', args_str)
        if kw_match:
            kwargs[kw_match.group(1)] = kw_match.group(2)

    return tool_name, kwargs


class ReActAgent:
    """
    ReAct agent for industrial safety incident analysis.

    Usage::

        agent = ReActAgent()
        result = agent.analyze(incident_dict)
        print(result["recommendation"])
    """

    def __init__(self, max_steps: int = MAX_STEPS) -> None:
        self.max_steps = max_steps

    def analyze(self, incident: dict) -> dict:
        """
        Analyze an incident and return a safety recommendation.

        Args:
            incident: dict with keys: type, severity, description, etc.

        Returns:
            dict with keys: recommendation, steps, elapsed_s
        """
        t0 = time.time()
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": format_incident_prompt(incident)},
        ]

        steps  = []
        answer = None

        for step_i in range(self.max_steps):
            response = _call_ollama(messages)
            steps.append({"step": step_i + 1, "model_output": response})
            logger.debug("[ReAct] Step {}: {}", step_i + 1, response[:200])

            # Check if agent produced final answer
            if "Answer:" in response or "IMMEDIATE ACTIONS:" in response:
                answer = response
                break

            # Parse and execute tool call
            tool_name, kwargs = _parse_action(response)
            if tool_name and tool_name in TOOL_REGISTRY:
                tool_fn = TOOL_REGISTRY[tool_name]
                try:
                    observation = tool_fn(**kwargs)
                except Exception as exc:
                    observation = f"Tool error: {exc}"

                observation_msg = f"Observation: {observation}"
                steps[-1]["tool_call"]   = {"name": tool_name, "args": kwargs}
                steps[-1]["observation"] = observation

                # Add model response + observation to conversation
                messages.append({"role": "assistant", "content": response})
                messages.append({"role": "user", "content": observation_msg})
            else:
                # No valid tool call found → force answer
                answer = response
                break

        if answer is None:
            answer = _call_ollama(messages + [
                {"role": "user", "content": "Please provide your final Answer now."}
            ])

        elapsed = round(time.time() - t0, 2)
        logger.info("[ReAct] Completed in {:.2f}s ({} steps)", elapsed, len(steps))

        return {
            "incident":       incident,
            "recommendation": answer,
            "steps":          steps,
            "elapsed_s":      elapsed,
        }

    def analyze_batch(self, incidents: list[dict]) -> list[dict]:
        """Analyze a list of incidents sequentially."""
        return [self.analyze(inc) for inc in incidents]
