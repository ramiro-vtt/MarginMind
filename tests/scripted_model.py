"""Modelo de test que emite eventos preprogramados; NO es un LLM."""
import json
from uuid import uuid4
from strands.models.model import Model

class ScriptedModel(Model):
    def __init__(self, actions):
        self.actions=iter(actions)
        self.config={"model_id":"test-scripted","context_window_limit":100000}
    def update_config(self,**kwargs):self.config.update(kwargs)
    def get_config(self):return self.config
    async def structured_output(self, output_model, prompt, **kwargs):
        yield {"output":output_model(summary="Informe de prueba",findings=[],recommendations=[],limitations=[])}
    async def stream(self,messages,tool_specs=None,system_prompt=None,**kwargs):
        choice=kwargs.get("tool_choice") or {}
        forced=choice.get("tool",{}).get("name")
        if forced:
            name=forced
            args={"summary":"Informe de prueba","findings":[],"recommendations":[],"limitations":[]}
        else:
            action=next(self.actions,("text","Informe de prueba"))
            name,args=action
        yield {"messageStart":{"role":"assistant"}}
        if name=="text":
            yield {"contentBlockDelta":{"delta":{"text":args}}}
            stop="end_turn"
        else:
            yield {"contentBlockStart":{"start":{"toolUse":{"toolUseId":str(uuid4()),"name":name}}}}
            yield {"contentBlockDelta":{"delta":{"toolUse":{"input":json.dumps(args)}}}}
            stop="tool_use"
        yield {"contentBlockStop":{}}
        yield {"messageStop":{"stopReason":stop}}
        yield {"metadata":{"usage":{"inputTokens":10,"outputTokens":10,"totalTokens":20},"metrics":{"latencyMs":1}}}
