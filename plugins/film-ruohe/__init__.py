from __future__ import annotations

def register(ctx):
    from .guard import pre_llm_call

    def _pre_llm_call(**kwargs):
        return pre_llm_call(ctx=ctx, **kwargs)

    ctx.register_hook("pre_llm_call", _pre_llm_call)
