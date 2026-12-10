"""
aiGateway 模型调用封装（OpenAI SDK）
"""
from openai import OpenAI

from .config import AIGatewayConfig
from .schemas import ChatRequest, ChatResponse


class AIGatewayError(Exception):
    """AI 网关调用异常"""


class OpenAIClient:
    """OpenAI SDK 封装：统一的大模型调用入口"""

    def __init__(self, config: AIGatewayConfig):
        self._config = config
        self._client = OpenAI(
            base_url=config.base_url,
            api_key=config.api_key,
            timeout=config.timeout,
        )

    @property
    def model(self) -> str:
        return self._config.model

    def embed(self, text: str) -> list[float]:
        """将文本转换为向量（用于 RAG 检索）"""
        try:
            resp = self._client.embeddings.create(
                model=self._config.embedding_model,
                input=text,
            )
            return list(resp.data[0].embedding)
        except Exception as e:
            raise AIGatewayError(
                f"文本向量化失败：{e}"
                f"（base_url={self._config.base_url}, embedding_model={self._config.embedding_model}）"
            ) from e

    def chat(self, request: ChatRequest) -> ChatResponse:
        """执行一次对话补全，返回结构化响应"""
        kwargs = {
            "model": self._config.model,
            "messages": [m.model_dump() for m in request.messages],
            "temperature": request.temperature,
        }
        if request.max_tokens is not None:
            kwargs["max_tokens"] = request.max_tokens

        try:
            resp = self._client.chat.completions.create(**kwargs)
            choice = resp.choices[0].message
            usage = resp.usage
            return ChatResponse(
                content=choice.content or "",
                model=resp.model or self._config.model,
                prompt_tokens=usage.prompt_tokens if usage else 0,
                completion_tokens=usage.completion_tokens if usage else 0,
            )
        except Exception as e:
            raise AIGatewayError(
                f"AI 模型调用失败：{e}（base_url={self._config.base_url}, model={self._config.model}）"
            ) from e
