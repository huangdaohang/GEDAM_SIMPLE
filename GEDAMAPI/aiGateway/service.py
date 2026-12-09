"""
aiGateway 面向业务的接口
供 Celery 等外部异步任务直接调用，屏蔽模型调用与 prompt 组装细节
"""
from pydantic import ValidationError

from .client import OpenAIClient
from .config import get_config
from .prompts import FAULT_DIAGNOSIS_SYSTEM, FAULT_DIAGNOSIS_USER
from .schemas import (
    ChatMessage,
    ChatRequest,
    FaultDiagnosisInput,
    FaultDiagnosisOutput,
)

_client: OpenAIClient | None = None


def _get_client() -> OpenAIClient:
    global _client
    if _client is None:
        _client = OpenAIClient(get_config())
    return _client


def diagnose_fault(input_data: FaultDiagnosisInput) -> FaultDiagnosisOutput:
    """
    故障诊断业务接口（同步，适合在 Celery worker 中调用）：
    组装 prompt -> 调用大模型 -> 按契约解析结构化结果
    模型未按 JSON 格式输出时，降级为纯文本结果（solution 置空）
    """
    user_prompt = FAULT_DIAGNOSIS_USER.substitute(
        machine_name=input_data.machine_name or "未知",
        machine_model=input_data.machine_model or "未知",
        fault_category=input_data.fault_category_name or "未指定",
        emergency_degree=input_data.emergency_degree_name or "未指定",
        description=input_data.fault_description,
    )

    request = ChatRequest(
        messages=[
            ChatMessage(role="system", content=FAULT_DIAGNOSIS_SYSTEM),
            ChatMessage(role="user", content=user_prompt),
        ]
    )

    response = _get_client().chat(request)

    try:
        return FaultDiagnosisOutput.model_validate_json(response.content)
    except ValidationError:
        # 模型输出非结构化 JSON 时降级：整体作为故障原因
        return FaultDiagnosisOutput(
            fault_reason=response.content,
            solution="",
        )
