from pydantic import BaseModel, Field

class Narrative(BaseModel):
    summary: str = Field(description="Respuesta ejecutiva en español, sin importes numéricos inventados.")
    findings: list[str] = Field(description="Hallazgos sustentados en tools.")
    recommendations: list[str] = Field(description="Acciones sugeridas y supuestos, no acciones ejecutadas.")
    limitations: list[str] = Field(description="Límites del análisis y datos ficticios.")

class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=1800)
    context_mode: str = Field(default="auto", pattern="^(auto|drop|summarize)$")

class ResumeRequest(BaseModel):
    interrupt_id: str = Field(min_length=1, max_length=300)
    approved: bool
    context_mode: str = Field(default="auto", pattern="^(auto|drop|summarize)$")
