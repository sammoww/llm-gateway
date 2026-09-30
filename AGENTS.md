# LLM Gateway Agent Context

This file contains the context and rules for AI agents working on the LLM Gateway project.

## Context
- **Project Goal:** Build a resilient, high-performance, OpenAI-compatible LLM Gateway with multi-provider routing (Gemini + Groq fallback), latency/token tracking, and caching.
- **Architecture:** FastAPI reverse-proxy implementing OpenAI `/v1/chat/completions` specification, intelligent failover on 429/5xx/timeout errors, and response caching.

## Project Rules & Guidelines
1. **Self-Contained Standards:** Follow all project specifications in `ARCHITECTURE.md` and keep all project dependencies and rules self-contained within this repository.
2. **OpenAI Protocol Compatibility:** Ensure request and response payloads adhere strictly to the OpenAI API specification (`/v1/chat/completions`).
3. **Resilience & Testing:** Maintain test coverage across provider adapters, fallback routers, and cache layers. All tests in `tests/` must pass before marking tasks complete.
4. **Documentation & Worklog:** Update `worklog.md` after any significant implementation, test addition, or architectural milestone.
5. **User Overrides (Optional):** Agents may optionally check `~/.agents/global-rules.md` (user home directory) for local developer preferences if present, but must not depend on hardcoded machine-specific paths.
