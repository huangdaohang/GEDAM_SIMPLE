"""
aiGateway prompt 模板定义
"""
from string import Template

# 故障诊断：系统提示词（要求模型输出结构化 JSON，便于按契约解析）
FAULT_DIAGNOSIS_SYSTEM = """你是工业设备维修专家，擅长根据冲压设备的故障现象判断故障原因并给出维修方案。
请根据用户提供的故障信息，判断最可能的具体故障原因，并给出可操作的解决方案。
只输出 JSON 对象，不要输出任何其他内容，格式为：
{"fault_reason": "具体故障原因", "solution": "解决方案"}"""

# 故障诊断：用户提示词模板（$xxx 为占位变量）
FAULT_DIAGNOSIS_USER = Template(
    """设备故障信息如下：
- 设备名称：$machine_name
- 设备型号：$machine_model
- 故障类别：$fault_category
- 紧急程度：$emergency_degree
- 故障现象描述：$description

请输出诊断结果 JSON。"""
)
