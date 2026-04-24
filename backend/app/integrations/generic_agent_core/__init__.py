"""
GenericAgent Core Module - Copied from GenericAgent project for pid-agent integration.

This module contains the core Agent execution chain:
- llmcore.py: LLM client layer (NativeToolClient, NativeOAISession, LLMSession, etc.)
- agent_loop.py: Agent execution engine (agent_runner_loop, BaseHandler, StepOutcome)
- ga.py: Tool library (GenericAgentHandler with all do_* tool functions)
- assets/: Tool schemas and system prompts

Usage:
    # Option 1: Import individual components
    sys.path.insert(0, 'path/to/generic_agent_core')
    from agent_loop import agent_runner_loop, BaseHandler
    from ga import GenericAgentHandler
    from llmcore import NativeToolClient, NativeOAISession
    
    # Option 2: Use helper functions (defined below)
    from app.integrations.generic_agent_core import (
        create_llm_client,
        get_system_prompt,
        get_tools_schema,
    )
"""

import os
import sys
import json

# Path to this module's directory
CORE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(CORE_DIR, "assets")

# Ensure this module's directory is in path for sub-imports
if CORE_DIR not in sys.path:
    sys.path.insert(0, CORE_DIR)


# ─── Helper functions ─────────────────────────────────────────────────────

def get_tools_schema(lang: str = "zh") -> list:
    """Load tools_schema JSON."""
    suffix = "_cn" if lang == "zh" else ""
    path = os.path.join(ASSETS_DIR, f"tools_schema{suffix}.json")
    fallback = os.path.join(ASSETS_DIR, "tools_schema.json")
    target = path if os.path.exists(path) else fallback
    with open(target, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Normalize format: each element should be {type:"function", function:{name,...}}
    result = []
    for item in data:
        if isinstance(item, str):
            try:
                item = json.loads(item)
            except json.JSONDecodeError:
                continue
        if "function" in item and isinstance(item["function"], str):
            try:
                item["function"] = json.loads(item["function"])
            except json.JSONDecodeError:
                continue
        result.append(item)
    return result


def get_system_prompt(lang: str = "zh") -> str:
    """Load system prompt text."""
    suffix = "_en" if lang == "en" else ""
    path = os.path.join(ASSETS_DIR, f"sys_prompt{suffix}.txt")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return "You are a helpful AI assistant with tool-calling capabilities."


def create_llm_client(model_config: dict):
    """
    Create an LLM client (NativeToolClient) from pid-agent model configuration.

    :param model_config: Dict with keys:
        - base_url: API endpoint URL
        - model_name: Model identifier
        - api_key: API key
        - Optional: temperature, max_tokens, context_win, proxy, etc.
    :return: NativeToolClient instance ready for chat()
    """
    # Lazy imports to avoid circular issues
    from llmcore import (  # noqa: E402
        NativeToolClient,
        NativeOAISession,
        NativeClaudeSession,
        ClaudeSession,
        LLMSession,
        ToolClient,
    )

    base_url = model_config.get("base_url", "").rstrip("/")
    model_name = model_config.get("model_name", "")
    api_key = model_config.get("api_key", "")

    cfg = {
        "name": model_name,
        "apikey": api_key,
        "apibase": base_url,
        "model": model_name,
        "context_win": model_config.get("context_win", 24000),
        "max_retries": model_config.get("max_retries", 2),
        "temperature": model_config.get("temperature", 1.0),
        "max_tokens": model_config.get("max_tokens", 8192),
        "stream": True,
        "connect_timeout": model_config.get("connect_timeout", 10),
        "read_timeout": model_config.get("read_timeout", 120),
        "api_mode": model_config.get("api_mode", "chat_completions"),
        "proxy": model_config.get("proxy", ""),
        "reasoning_effort": model_config.get("reasoning_effort", ""),
        "thinking_type": model_config.get("thinking_type", ""),
        "thinking_budget_tokens": model_config.get("thinking_budget_tokens"),
    }

    session_type = model_config.get("session_type", "native_oai")

    if session_type == "native_claude":
        backend = NativeClaudeSession(cfg)
    elif session_type == "claude":
        return ToolClient(ClaudeSession(cfg))
    elif session_type == "oai":
        return ToolClient(LLMSession(cfg))
    else:
        backend = NativeOAISession(cfg)

    return NativeToolClient(backend)


__all__ = [
    "get_tools_schema",
    "get_system_prompt",
    "create_llm_client",
    "CORE_DIR",
    "ASSETS_DIR",
]
