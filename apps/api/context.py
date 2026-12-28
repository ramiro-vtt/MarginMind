from strands.context_manager import ContextManager, Offload

def context_config(mode):
    if mode == "auto":
        return "auto"
    if mode == "drop":
        return ContextManager(strategies=[
            Offload.drop("tool_results").when(preserve_recent=3)])
    if mode == "summarize":
        return ContextManager(strategies=[
            Offload.summarize("*").when(context_utilization=0.65, preserve_recent=4)])
    raise ValueError("Invalid context mode")
