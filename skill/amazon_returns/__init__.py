"""Amazon Returns automation built on browser-harness.

All browser interaction lives in Python (JS selectors, coordinate clicks) so
the LLM is only engaged for orchestration and recovery. This keeps token
usage orders of magnitude lower than screenshot-driven agent loops.
"""
