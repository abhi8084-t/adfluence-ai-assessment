# Challenge 1 Analysis

The compliance checker combines deterministic keyword scanning with an optional Groq-backed LLM summary.

The keyword scanner catches high-risk claims such as unsupported medical claims, financial guarantees, missing disclosure instructions, and broad superlatives. The LLM layer is optional and produces reviewer-friendly summaries when `GROQ_API_KEY` is configured.
