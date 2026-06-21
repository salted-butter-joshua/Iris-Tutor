"""
LLMClient 实现 —— 唯一与模型通信的接缝。
v0 接 MiniMax 系列(M3 / M2.7 / M2.7-highspeed),走 OpenAI 兼容接口。
策略:"提示式 JSON + 解析 + 一次纠正重试";后续可换 tool-use 强约束(接口不变)。

换模型/换供应商只动这一文件 + config 里的 MODEL/BASE_URL。
grammar.py / teacher.py / engine.py 只认 `complete(...)` 这个方法,一律不动。
"""
from __future__ import annotations
import json
import re
from typing import Optional

from . import config

# MiniMax M2.x 会在 content 里夹带思考块（think / redacted_thinking），需先剔除再解析 JSON。
_THINK_TAG = "think"
_THINKING_BLOCK_RE = re.compile(
    rf"<\s*{_THINK_TAG}\s*>.*?</\s*{_THINK_TAG}\s*>",
    re.DOTALL | re.IGNORECASE,
)
_REDACTED_THINKING_BLOCK_RE = re.compile(
    r"<\s*redacted_thinking\s*>.*?</\s*redacted_thinking\s*>",
    re.DOTALL | re.IGNORECASE,
)
_THINKING_PREFIX_RE = re.compile(
    rf"^<\s*(?:{_THINK_TAG}|redacted_thinking)\s*>",
    re.DOTALL | re.IGNORECASE,
)


def _strip_model_noise(text: str) -> str:
    t = text.replace("```json", "").replace("```", "")
    # 推理模型(MiniMax M2.x)的思考块:优先按最后一个 </think> 截断,取其后正文。
    # 这样即便前面有多段思考、或思考里出现 '{',都不会污染 JSON 抽取。
    end = t.lower().rfind("</think>")
    if end != -1:
        t = t[end + len("</think>"):]
    else:
        # 没有闭合标签(成对块/前缀块的兼容路径)
        t = _REDACTED_THINKING_BLOCK_RE.sub("", t)
        t = _THINKING_BLOCK_RE.sub("", t)
        t = _THINKING_PREFIX_RE.sub("", t)
    return t.strip()


def _extract_json(text: str) -> dict:
    """从模型输出里抠出 JSON（去掉 thinking、markdown fence 和前后文）。"""
    t = _strip_model_noise(text)
    start = t.find("{")
    if start < 0:
        raise ValueError(f"no JSON found in response: {text[:200]}")

    depth = 0
    in_str = False
    escape = False
    for i in range(start, len(t)):
        ch = t[i]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(t[start : i + 1])
    raise ValueError(f"unbalanced JSON in response: {text[:200]}")


class MiniMaxLLM:
    """实现 interfaces.LLMClient。MiniMax 走 OpenAI 兼容的 chat.completions。"""

    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None,
                 base_url: Optional[str] = None):
        from openai import OpenAI  # 延迟导入:跑确定性测试(mock LLM)时无需安装
        key = api_key or config.API_KEY
        if not key:
            raise RuntimeError(
                "未找到 API key。请设置环境变量 MINIMAX_API_KEY=你的key "
                "(PowerShell: $env:MINIMAX_API_KEY=\"...\")。"
            )
        self.client = OpenAI(
            api_key=key,                              # MINIMAX_API_KEY / TUTOR_API_KEY
            base_url=base_url or config.BASE_URL,     # MiniMax OpenAI 兼容端点
        )
        self.model = model or config.MODEL

    def complete(self, *, system: str, messages: list[dict],
                 schema: Optional[dict] = None) -> dict:
        sys = system
        if schema:
            sys += ("\n\n只返回合法 JSON，匹配下面的结构，不要任何多余文字、不要 markdown：\n"
                    + json.dumps(schema, ensure_ascii=False))
        # OpenAI 格式:system 作为一条 role=system 的消息放在最前。
        base_msgs = [{"role": "system", "content": sys}] + list(messages)
        msgs = base_msgs
        for attempt in range(2):  # 最多一次纠正重试
            resp = self.client.chat.completions.create(
                model=self.model,
                max_tokens=config.MAX_TOKENS,
                messages=msgs,
                extra_body={"reasoning_split": True},
            )
            msg = resp.choices[0].message
            text = (msg.content or "").strip()
            try:
                return _extract_json(text)
            except (ValueError, json.JSONDecodeError):
                if attempt == 0:
                    msgs = base_msgs + [
                        {"role": "assistant", "content": text},
                        {"role": "user", "content": "你上一条不是合法 JSON。只输出 JSON，别的都不要。"},
                    ]
                    continue
                raise
        raise RuntimeError("unreachable")


# 向后兼容旧名(早期代码/文档里叫 AnthropicLLM)。
AnthropicLLM = MiniMaxLLM
