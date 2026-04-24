"""
Agent Executor - Uses GenericAgent's core Agent chain (NOT direct API calls).

Architecture:
    pid-agent Model Config
            |
            v
    create_llm_client()  -->  NativeToolClient(NativeOAISession(cfg))
            |
            v
    GenericAgentHandler  -->  Tools: code_run, file_read, file_write, ...
            |
            v
    agent_runner_loop()  -->  Multi-turn LLM + tool execution loop
            |                         |
            v                         v
        callback(chunks)        Task completed / max turns reached

This module does NOT call OpenAI API directly.
All LLM communication goes through GenericAgent's llmcore layer,
and all tool execution goes through GenericAgentHandler's do_* methods.
"""
import os
import sys
import json
import time
import threading
from pathlib import Path
from typing import Optional, Callable, Any, Dict, List

# Import from our local copy of GenericAgent core
CORE_DIR = Path(__file__).resolve().parent / "generic_agent_core"
sys.path.insert(0, str(CORE_DIR))

# Try importing core components
try:
    from agent_loop import agent_runner_loop, BaseHandler, StepOutcome  # noqa: E402
    from ga import GenericAgentHandler  # noqa: E402
    from __init__ import create_llm_client, get_system_prompt, get_tools_schema  # noqa: E402

    AGENT_CHAIN_AVAILABLE = True
except ImportError as e:
    print(f"[AgentExecutor] WARNING: Failed to import GenericAgent core: {e}")
    print("[AgentExecutor] Will fall back to direct mode.")
    agent_runner_loop = None
    BaseHandler = None
    StepOutcome = None
    GenericAgentHandler = None
    create_llm_client = None
    get_system_prompt = None
    get_tools_schema = None
    AGENT_CHAIN_AVAILABLE = False


class PidAgentHandler(GenericAgentHandler):
    """
    Adapter class that extends GenericAgentHandler for pid-agent integration.

    Adds:
    - Callback support for streaming output back to pid-agent frontend
    - Output buffering: small chunks are merged within a time window to reduce SSE spam
    - Sandbox working directory management
    - Turn-based progress reporting
    """

    OUTPUT_BUFFER_WINDOW = 0.2   # seconds to accumulate before auto-flush
    OUTPUT_BUFFER_MIN_SIZE = 30  # flush immediately when buffer exceeds this

    def __init__(self, parent=None, last_history=None, cwd: str = "./temp",
                 callback: Optional[Callable[[str, str], None]] = None):
        super().__init__(parent=parent, last_history=last_history, cwd=cwd)
        self.callback = callback
        self._start_time = time.time()
        self._buffer: str = ""
        self._buffer_type: Optional[str] = None
        self._buffer_timer: Optional[threading.Timer] = None
        self._buffer_lock = threading.Lock()

    def _flush_buffer(self):
        """Flush the accumulated output buffer as one callback."""
        with self._buffer_lock:
            if not self._buffer or not self.callback:
                self._buffer = ""
                self._buffer_type = None
                return
            content = self._buffer.strip()
            otype = self._buffer_type or "output"
            self._buffer = ""
            self._buffer_type = None
        if content:
            try:
                # Clean up excessive blank lines but keep structure
                lines = content.split("\n")
                cleaned = []
                for line in lines:
                    s = line.rstrip()
                    if s or (cleaned and cleaned[-1] != ""):
                        cleaned.append(s)
                content = "\n".join(cleaned).strip()
                if content:
                    self.callback(otype, content)
            except Exception:
                pass

    def _emit(self, output_type: str, content: str):
        """Emit output. Log/thinking/error types are sent immediately.
        'output' type is buffered to avoid per-token SSE messages."""
        if not self.callback:
            return
        content = content.strip()
        if not content:
            return

        # Non-output types: always immediate (log, thinking, error, result, etc.)
        if output_type != "output":
            try:
                self.callback(output_type, content)
            except Exception:
                pass
            return

        # Buffer output type to merge small chunks into fewer SSE messages
        with self._buffer_lock:
            if self._buffer_type and self._buffer_type != output_type:
                self._flush_buffer_unlocked()
            self._buffer_type = output_type
            self._buffer += ("\n" if self._buffer else "") + content
            if len(self._buffer) >= self.OUTPUT_BUFFER_MIN_SIZE:
                buf = self._buffer.strip()
                btype = self._buffer_type
                self._buffer = ""
                self._buffer_type = None
                if self._buffer_timer:
                    self._buffer_timer.cancel()
                    self._buffer_timer = None
                try:
                    self.callback(btype, buf)
                except Exception:
                    pass
                return
            if self._buffer_timer is None:
                self._buffer_timer = threading.Timer(
                    self.OUTPUT_BUFFER_WINDOW, self._flush_buffer
                )
                self._buffer_timer.daemon = True
                self._buffer_timer.start()

    def _flush_buffer_unlocked(self):
        """Flush buffer (caller must hold _buffer_lock)."""
        if not self._buffer or not self.callback:
            self._buffer = ""
            self._buffer_type = None
            return
        content = self._buffer.strip()
        otype = self._buffer_type or "output"
        self._buffer = ""
        self._buffer_type = None
        if content:
            try:
                self.callback(otype, content)
            except Exception:
                pass

    def _do_tool_wrapper(self, original_method, args, response):
        """Wrapper around tool calls to capture and stream output."""
        tool_name = getattr(original_method, '__name__', 'unknown')
        
        # Emit tool start event
        elapsed = time.time() - self._start_time
        self._emit("log", f"[{elapsed:.1f}s] [Tool] {tool_name}({json.dumps(args, ensure_ascii=False)[:200]})")

        # Call original method
        result = yield from original_method(args, response)

        # Emit tool result summary
        elapsed = time.time() - self._start_time
        result_str = str(result.data) if hasattr(result, 'data') else str(result)
        if len(result_str) > 500:
            result_str = result_str[:500] + "..."
        self._emit("log", f"[{elapsed:.1f}s] [Result] {result_str}")
        
        return result

    # Override key tools to add streaming support
    def do_code_run(self, args, response):
        """Override code_run to stream output in real-time."""
        gen = super().do_code_run(args, response)
        try:
            while True:
                chunk = next(gen)
                if isinstance(chunk, str):
                    self._emit("output", chunk)
                elif isinstance(chunk, StepOutcome):
                    return chunk
                else:
                    # Yield non-string, non-StepOutcome values
                    # This shouldn't normally happen but handle gracefully
                    yield chunk
        except StopIteration as e:
            return e.value

    def do_file_read(self, args, response):
        """Override file_read to emit file contents."""
        gen = super().do_file_read(args, response)
        try:
            while True:
                chunk = next(gen)
                if isinstance(chunk, str):
                    self._emit("thinking", f"[Reading file: {args.get('path', '?')}]")
                elif isinstance(chunk, StepOutcome):
                    return chunk
                else:
                    yield chunk
        except StopIteration as e:
            return e.value

    def do_file_write(self, args, response):
        """Override file_write to track file changes."""
        path = args.get("path", "?")
        self._emit("log", f"[Writing file: {os.path.basename(path)}]")
        gen = super().do_file_write(args, response)
        try:
            while True:
                chunk = next(gen)
                if isinstance(chunk, StepOutcome):
                    return chunk
                else:
                    yield chunk
        except StopIteration as e:
            return e.value

    def do_file_patch(self, args, response):
        """Override file_patch to track patches."""
        path = args.get("path", "?")
        self._emit("log", f"[Patching file: {os.path.basename(path)}]")
        gen = super().do_file_patch(args, response)
        try:
            while True:
                chunk = next(gen)
                if isinstance(chunk, StepOutcome):
                    return chunk
                else:
                    yield chunk
        except StopIteration as e:
            return e.value


class AgentExecutor:
    """
    Agent Executor - Runs tasks through the full GenericAgent Agent chain.

    The execution flow is:
    1. Create LLM client (NativeToolClient + NativeOAISession) from model config
    2. Load system prompt and tools schema
    3. Create PidAgentHandler with sandbox working directory
    4. Run agent_runner_loop():
       - LLM generates response (with thinking/tool_use)
       - Handler dispatches tool calls (code_run, file_*, etc.)
       - Tool results fed back to LLM
       - Repeat until task complete or max turns reached
    5. All output streamed back via callback to SSE/frontend
    """

    def __init__(self, model_config: dict, sandbox_path: Optional[str] = None):
        """
        :param model_config: Model configuration dict with keys:
            - base_url: API endpoint URL
            - model_name: Model identifier  
            - api_key: Authentication key
            - Optional: temperature, max_tokens, context_win, proxy, etc.
        :param sandbox_path: Local directory path for tool execution (git repo)
        """
        self.model_config = model_config
        self.sandbox_path = sandbox_path

        # Normalize base_url
        base_url = model_config.get("base_url", "").rstrip("/")
        if not base_url.startswith(("http://", "https://")):
            base_url = f"https://{base_url}"
        self.base_url = base_url
        self.model_name = model_config.get("model_name", "")
        self.api_key = model_config.get("api_key", "")

        # Working directory for tool execution
        if sandbox_path and os.path.isdir(sandbox_path):
            self.cwd = sandbox_path
        else:
            self.cwd = os.path.join(os.path.dirname(__file__), "workspace")
            os.makedirs(self.cwd, exist_ok=True)

        # Initialize core components lazily
        self._client = None
        self._tools_schema = None
        self._system_prompt = None

    @property
    def is_available(self) -> bool:
        """Check if the Agent chain is properly initialized."""
        return AGENT_CHAIN_AVAILABLE

    def _ensure_initialized(self):
        """Lazy initialization of LLM client and configs."""
        if self._client is not None:
            return

        if not AGENT_CHAIN_AVAILABLE:
            raise RuntimeError(
                "GenericAgent core modules are not available. "
                "Check that generic_agent_core/ directory contains all required files."
            )

        if self._callback:
            self._callback("log", "[AgentExecutor] Initializing Agent chain...")
            self._callback("log", f"[AgentExecutor]   Model: {self.model_name}")
            self._callback("log", f"[AgentExecutor]   Endpoint: {self.base_url}")
            self._callback("log", f"[AgentExecutor]   WorkDir: {self.cwd}")

        # Create LLM client
        self._client = create_llm_client(self.model_config)
        if not self._client:
            raise RuntimeError("Failed to create LLM client from model config")

        # Load tools schema
        self._tools_schema = get_tools_schema()
        if not self._tools_schema:
            raise RuntimeError("Failed to load tools schema")

        # Build system prompt (combine default with custom instructions)
        base_prompt = get_system_prompt()
        custom_instruction = self.model_config.get("system_prompt", "")
        if custom_instruction:
            self._system_prompt = f"{base_prompt}\n\n## User-Specific Instructions\n{custom_instruction}"
        else:
            self._system_prompt = base_prompt

        if self._callback:
            self._callback("log", f"[AgentExecutor] System prompt length: {len(self._system_prompt)} chars")
            self._callback("log", f"[AgentExecutor] Tools loaded: {[t.get('function', {}).get('name', '?') for t in self._tools_schema]}")
            self._callback("log", "[AgentExecutor] Initialization complete, ready to execute.")

    def execute(self, prompt: str, callback: Optional[Callable[[str, str], None]] = None) -> dict:
        """
        Execute an agent task through the full Agent chain.
        
        :param prompt: User task description/prompt
        :param callback: Streaming callback(type, content) for real-time output
            Types: "log" (info), "output" (LLM text), "thinking" (reasoning),
                   "error" (errors), "result" (final), "git_changes"
        :return: Execution result dict with keys: success, content, turns, mode
        """
        self._callback = callback

        if not AGENT_CHAIN_AVAILABLE:
            # Fallback: should not happen now, but just in case
            error_msg = "Agent chain core modules unavailable"
            if callback:
                callback("error", error_msg)
            return {"success": False, "error": error_msg, "mode": "unavailable"}

        try:
            self._ensure_initialized()

            if callback:
                callback("log", "=" * 60)
                callback("log", f"[AgentExecutor] Starting task execution")
                callback("log", f"[AgentExecutor] Prompt: {prompt[:200]}{'...' if len(prompt) > 200 else ''}")
                callback("log", "=" * 60)

            # Create handler with callback support
            handler = PidAgentHandler(
                parent=None,
                last_history=[],
                cwd=self.cwd,
                callback=callback
            )

            # Set max turns from config or default to 40
            max_turns = self.model_config.get("max_turns", 40)
            handler.max_turns = max_turns

            # Record start time
            start_time = time.time()
            
            # Run the agent loop (this is a generator!)
            final_result = None
            full_output = []

            gen = agent_runner_loop(
                client=self._client,
                system_prompt=self._system_prompt,
                user_input=prompt,
                handler=handler,
                tools_schema=self._tools_schema,
                max_turns=max_turns,
                verbose=True  # Verbose gives us detailed output including tool calls
            )

            # Consume the generator
            # NOTE: Do NOT call callback per-chunk here!
            # PidAgentHandler's _emit() already streams output via callback
            # inside do_code_run/do_file_read/etc. Calling callback again here
            # would duplicate every message and cause "one word per line" display.
            turn_count = 0
            for chunk in gen:
                if chunk:
                    full_output.append(chunk)
                    # Only emit turn-boundary markers (not content)
                    if callback and chunk.startswith("**LLM Running"):
                        turn_count += 1
                        # Flush any pending output buffer before new turn marker
                        handler._flush_buffer()
                        callback("log", f"\n--- Turn {turn_count}/{max_turns} ---")

            # Flush any remaining buffered output before final summary
            handler._flush_buffer()

            elapsed = time.time() - start_time
            
            # Combine all output
            combined_output = "".join(full_output)

            # Parse final result
            if isinstance(final_result, dict):
                result_data = final_result.get("data")
                exit_reason = final_result.get("result", "UNKNOWN")
            else:
                result_data = combined_output
                exit_reason = "COMPLETED"

            if callback:
                callback("log", f"\n{'=' * 60}")
                callback("log", f"[AgentExecutor] Execution finished")
                callback("log", f"[AgentExecutor]   Duration: {elapsed:.1f}s")
                callback("log", f"[AgentExecutor]   Turns: ~{turn_count}")
                callback("log", f"[AgentExecutor]   Reason: {exit_reason}")
                callback("log", f"[AgentExecutor]   Output size: {len(combined_output)} chars")
                callback("log", f"{'=' * 60}")

            return {
                "success": exit_reason not in ("ERROR", "FAILED"),
                "content": combined_output,
                "result_data": result_data,
                "exit_reason": exit_reason,
                "turns": turn_count,
                "duration_seconds": round(elapsed, 1),
                "mode": "agent_chain",
                "model": self.model_name,
            }

        except Exception as e:
            error_msg = f"Agent chain execution error: {e}"
            import traceback
            tb = traceback.format_exc()
            
            if callback:
                callback("error", error_msg)
                callback("error", tb[-1000:] if len(tb) > 1000 else tb)

            return {
                "success": False,
                "error": error_msg,
                "traceback": tb,
                "mode": "agent_chain_error",
            }

    def execute_with_git_tracking(self, prompt: str, git_repo_path: str,
                                   callback: Optional[Callable[[str, str], None]] = None) -> dict:
        """
        Execute in a Git repo and track file changes.
        
        Wraps execute() with before/after git status comparison.
        """
        import subprocess

        if callback:
            callback("log", f"\n[Git Tracker] Repository: {git_repo_path}")

        # Ensure directory exists
        if not os.path.isdir(git_repo_path):
            error_msg = f"Git repo path does not exist: {git_repo_path}"
            if callback:
                callback("error", error_msg)
            return {"success": False, "error": error_msg}

        # Get git status before execution
        def get_git_status() -> List[str]:
            try:
                result = subprocess.run(
                    ["git", "status", "--porcelain"],
                    cwd=git_repo_path,
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                return [l.strip() for l in result.stdout.strip().split("\n") if l.strip()] or []
            except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as e:
                if callback:
                    callback("log", f"[Git Tracker] Git status failed: {e}")
                return []

        before_changes = get_git_status()
        if callback:
            callback("log", f"[Git Tracker] Before: {len(before_changes)} changed files")
            if before_changes:
                for c in before_changes[:10]:
                    callback("log", f"   {c}")
                if len(before_changes) > 10:
                    callback("log", f"   ... total {len(before_changes)} files")

        # Execute task (use git_repo_path as working dir)
        original_cwd = self.cwd
        self.cwd = git_repo_path
        
        result = self.execute(prompt, callback)
        
        self.cwd = original_cwd

        # Get git status after execution
        after_changes = get_git_status()

        if callback:
            callback("log", f"\n[Git Tracker] After: {len(after_changes)} changed files")

        # Calculate diff
        new_files = list(set(after_changes) - set(before_changes))

        if callback:
            if new_files:
                callback("log", "\n[Git Tracker] Changed files:")
                for f in new_files:
                    callback("git_changes", f)
            else:
                callback("log", "[Git Tracker] No new file changes")

        return {
            **result,
            "changed_files": new_files,
            "git_before_count": len(before_changes),
            "git_after_count": len(after_changes),
        }

    def list_available_tools(self) -> List[dict]:
        """List all tools from the tools schema."""
        try:
            self._ensure_initialized()
            return [
                {
                    "name": t.get("function", {}).get("name", ""),
                    "description": t.get("function", {}).get("description", "")[:100],
                }
                for t in self._tools_schema
                if t.get("function", {}).get("name") != "no_tool"
            ]
        except Exception:
            return []

    def chat(self, message: str, history: Optional[List[dict]] = None,
              callback: Optional[Callable[[str, str], None]] = None) -> dict:
        """
        Send a chat message with conversation history.

        Unlike execute() which runs from scratch with a single prompt,
        this method sends the user message along with full conversation
        history to maintain context across turns.

        :param message: Current user message
        :param history: List of {"role": "user"|"assistant"|"system", "content": "..."}
                       messages. If None/empty, behaves like execute().
        :param callback: Streaming callback(type, content)
        :return: Execution result dict
        """
        self._callback = callback

        if not AGENT_CHAIN_AVAILABLE:
            error_msg = "Agent chain core unavailable"
            if callback:
                callback("error", error_msg)
            return {"success": False, "error": error_msg}

        try:
            self._ensure_initialized()

            if callback:
                callback("log", f"[Chat] User: {message[:200]}")
                if history:
                    callback("log", f"[Chat] History: {len(history)} messages loaded")

            # Create handler with callback support
            handler = PidAgentHandler(
                parent=None,
                last_history=[],
                cwd=self.cwd,
                callback=callback
            )
            max_turns = self.model_config.get("max_turns_chat", 15)  # Chat uses fewer turns
            handler.max_turns = max_turns

            start_time = time.time()
            full_output = []

            # Build prompt that includes history context for the agent loop
            # The agent_runner_loop will use this as user_input and build its own messages array.
            # For multi-turn chat, we prepend history as context.
            if history and len(history) > 0:
                # Format previous conversation into a context string
                context_parts = []
                for h in history[-20:]:  # Last 20 messages to avoid token overflow
                    role_label = {"user": "User", "assistant": "Assistant", "system": "System"}
                    label = role_label.get(h.get("role", ""), h["role"])
                    content = h.get("content", "")
                    # Truncate very long content
                    if len(content) > 1000:
                        content = content[:1000] + "..."
                    context_parts.append(f"{label}: {content}")

                # Combine: history context + current message
                context_text = "\n\n".join(context_parts)
                effective_prompt = f"[Previous Conversation]\n{context_text}\n\n[Current Message]\n{message}"
            else:
                effective_prompt = message

            gen = agent_runner_loop(
                client=self._client,
                system_prompt=self._system_prompt,
                user_input=effective_prompt,
                handler=handler,
                tools_schema=self._tools_schema,
                max_turns=max_turns,
                verbose=True,
            )

            # Consume generator - only emit turn markers (handler does streaming)
            turn_count = 0
            for chunk in gen:
                if chunk:
                    full_output.append(chunk)
                    if callback and chunk.startswith("**LLM Running"):
                        turn_count += 1
                        handler._flush_buffer()

            # Flush remaining buffer
            handler._flush_buffer()

            elapsed = time.time() - start_time
            combined_output = "".join(full_output)

            if callback:
                callback("log", f"[Chat] Response complete ({elapsed:.1f}s, {turn_count} turns)")

            return {
                "success": True,
                "content": combined_output,
                "turns": turn_count,
                "duration_seconds": round(elapsed, 1),
                "mode": "chat",
            }

        except Exception as e:
            error_msg = f"Chat execution error: {e}"
            import traceback
            tb = traceback.format_exc()
            if callback:
                callback("error", error_msg)
                callback("error", tb[-500:] if len(tb) > 500 else tb)
            return {"success": False, "error": error_msg}
