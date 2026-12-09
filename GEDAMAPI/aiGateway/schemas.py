"""
aiGateway 请求/响应结构化契约（pydantic）
"""
from typing import Literal

from pydantic import BaseModel, Field

Role = Literal["system", "user", "assistant"]


class ChatMessage(BaseModel):
    """单条对话消息"""
    role: Role
    content: str


class ChatRequest(BaseModel):
    """模型调用请求契约"""
    messages: list[ChatMessage]
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int | None = Field(default=None, ge=1)


class ChatResponse(BaseModel):
    """模型调用响应契约"""
    content: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


# -------------------- 业务级契约：故障诊断 --------------------

class FaultDiagnosisInput(BaseModel):
    """故障诊断请求：来自报修单的故障信息"""
    fault_description: str = Field(..., description="故障现象描述")
    machine_name: str | None = Field(default=None, description="设备名称")
    machine_model: str | None = Field(default=None, description="设备规格型号")
    fault_category_name: str | None = Field(default=None, description="报修单选择的故障类别")
    emergency_degree_name: str | None = Field(default=None, description="紧急程度")


class FaultDiagnosisOutput(BaseModel):
    """故障诊断结果：AI 判断的故障具体原因与解决方案"""
    fault_reason: str = Field(..., description="具体故障原因")
    solution: str = Field(..., description="解决方案")
