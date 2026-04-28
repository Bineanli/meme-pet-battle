import base64
import json
import logging
import os
import random
import re
from pathlib import Path

import httpx

from app.core.config import Settings, get_settings
from app.schemas.identify import IdentifyResponse

logger = logging.getLogger(__name__)

_SKILLS = [
    "会心一击",
    "表情包护盾",
    "光速烂梗",
    "破防弹幕",
    "嘲讽光环",
    "咸鱼突刺",
    "精神污染",
]

_RARITY = ["普通", "精良", "稀有", "史诗", "传说"]

_EMOTIONS = [
    "愤怒",
    "快乐",
    "无语",
    "震惊",
    "傲娇",
    "呆萌",
    "阴阳怪气",
]

_NAMES = [
    "愤怒的狗头",
    "微笑柴犬",
    "熊猫人",
    "汤姆猫沉思",
    "无语小猫",
    "流汗黄豆",
]


def _rand_stat() -> int:
    return random.randint(1, 100)


def _mock_identify(_: Path) -> tuple[IdentifyResponse, str | None]:
    name = random.choice(_NAMES)
    body = IdentifyResponse(
        name=name,
        attack=_rand_stat(),
        defense=_rand_stat(),
        speed=_rand_stat(),
        hp=_rand_stat(),
        skill=random.choice(_SKILLS),
        rarity=random.choice(_RARITY).strip(),
        emotion=random.choice(_EMOTIONS),
    )
    return body, None


_JSON_BLOCK = re.compile(r"\{[^{}]*\}", re.DOTALL)


def _parse_llm_json(text: str) -> IdentifyResponse | None:
    text = text.strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        m = _JSON_BLOCK.search(text)
        if not m:
            return None
        try:
            data = json.loads(m.group())
        except json.JSONDecodeError:
            return None

    required = {"name", "attack", "defense", "speed", "hp", "skill", "rarity", "emotion"}
    if not required.issubset(data.keys()):
        return None
    return IdentifyResponse(
        name=str(data["name"]),
        attack=max(1, min(100, int(data["attack"]))),
        defense=max(1, min(100, int(data["defense"]))),
        speed=max(1, min(100, int(data["speed"]))),
        hp=max(1, min(100, int(data["hp"]))),
        skill=str(data["skill"]),
        rarity=str(data["rarity"]),
        emotion=str(data["emotion"]),
    )


def _image_to_data_url(image_path: Path) -> str:
    suffix = image_path.suffix.lower()
    mime = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
    }.get(suffix, "image/png")
    raw = image_path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


_VISION_PROMPT = """你是表情包鉴定师。根据图片输出 JSON，键必须齐全：
{"name":"宠物/梗称号","attack":1-100整数,"defense":1-100,"speed":1-100,"hp":1-100,"skill":"技能名","rarity":"稀有度中文","emotion":"情绪"}
只输出 JSON，不要 markdown。"""


def _default_normal_result() -> IdentifyResponse:
    return IdentifyResponse(
        name="普通表情包",
        attack=50,
        defense=50,
        speed=50,
        hp=50,
        skill="普通攻击",
        rarity="普通",
        emotion="平静",
    )


def _build_meme_prompts(style: str) -> tuple[str, str]:
    normalized = style.strip().upper() if style else "MILD"
    if normalized == "MEME_EXTREME":
        system_prompt = (
            "你是顶级梗图鉴定师兼弹幕解说，擅长把画面抽象化、夸张化，"
            "并把网络热梗转成战斗属性。保持好笑但不低俗。"
        )
        user_prompt = (
            "请分析这张表情包，必须只返回 JSON，且字段完整："
            "name, attack, defense, speed, hp, skill, rarity, emotion。"
            "name 必须是夸张梗化称号（例如“破防狂战汪”风格）；"
            "skill 必须是网络热梗风格技能名；"
            "emotion 要有戏剧张力；"
            "rarity 在 普通/稀有/史诗/传说 中选一个；"
            "attack/defense/speed/hp 必须是 1-100 整数。"
            "不要输出 markdown，不要解释。"
        )
        return system_prompt, user_prompt

    system_prompt = "你是一个表情包鉴定师，擅长分析表情包并给出属性。"
    user_prompt = (
        "请分析这张表情包，并仅返回 JSON。"
        "字段必须完整：name, attack, defense, speed, hp, skill, rarity, emotion。"
        "风格要求：轻度梗化、简洁有趣、便于游戏展示。"
        "其中 attack/defense/speed/hp 为 1-100 的整数。"
    )
    return system_prompt, user_prompt


def analyze_meme_image(
    image_path: Path,
    api_key: str | None = None,
) -> tuple[IdentifyResponse, str | None]:
    """
    使用阿里云 DashScope 视觉模型分析表情包图片。
    - API Key 来自环境变量 DASHSCOPE_API_KEY
    - 模型固定为 qwen-vl-plus
    - 返回 (结构化结果, 原始模型文本/错误信息)
    """
    resolved_api_key = (api_key or os.getenv("DASHSCOPE_API_KEY", "")).strip()
    if not resolved_api_key:
        logger.warning("DashScope fallback: missing DASHSCOPE_API_KEY")
        return _default_normal_result(), "[api_error] missing DASHSCOPE_API_KEY"

    meme_style = get_settings().meme_style
    system_prompt, user_prompt = _build_meme_prompts(meme_style)

    data_url = _image_to_data_url(image_path)
    messages = [
        {
            "role": "system",
            "content": system_prompt,
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": user_prompt,
                },
                {"type": "image_url", "image_url": {"url": data_url}},
            ],
        },
    ]
    payload = {
        "model": "qwen-vl-plus",
        "messages": messages,
        "max_tokens": 500,
        "temperature": 0.2,
    }
    headers = {
        "Authorization": f"Bearer {resolved_api_key}",
        "Content-Type": "application/json",
    }
    url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

    try:
        with httpx.Client(timeout=120.0) as client:
            response = client.post(url, headers=headers, json=payload)
            logger.info(
                "DashScope request status=%s model=%s style=%s",
                response.status_code,
                "qwen-vl-plus",
                meme_style,
            )
            response.raise_for_status()
            body = response.json()
        content = body["choices"][0]["message"]["content"]
        parsed = _parse_llm_json(content)
        if parsed:
            logger.info("DashScope parse success: using model result")
            return parsed, content
        logger.warning("DashScope fallback: model response is not valid JSON schema")
        return _default_normal_result(), content
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        logger.exception("DashScope fallback due to request/parse exception")
        return _default_normal_result(), f"[api_error] {exc!s}"


def _vision_openai_compatible(
    *,
    api_key: str,
    base_url: str,
    model: str,
    image_path: Path,
) -> tuple[IdentifyResponse, str | None]:
    """OpenAI 兼容 Chat Completions（支持 GPT-4V、Qwen-VL 兼容模式等）。"""
    data_url = _image_to_data_url(image_path)
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": _VISION_PROMPT},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }
        ],
        "max_tokens": 500,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    url = f"{base_url.rstrip('/')}/chat/completions"
    try:
        with httpx.Client(timeout=120.0) as client:
            r = client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            body = r.json()
        content = body["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        mock, _ = _mock_identify(image_path)
        err = f"[api_error] {exc!s}"
        return mock, err

    parsed = _parse_llm_json(content)
    if parsed:
        return parsed, content
    mock, _ = _mock_identify(image_path)
    return mock, content


def _openai_identify(settings: Settings, image_path: Path) -> tuple[IdentifyResponse, str | None]:
    if not settings.openai_api_key:
        return _mock_identify(image_path)
    return _vision_openai_compatible(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
        model=settings.openai_vision_model,
        image_path=image_path,
    )


def _dashscope_identify(settings: Settings, image_path: Path) -> tuple[IdentifyResponse, str | None]:
    """通义千问 VL：使用阿里云 DashScope OpenAI 兼容接口。"""
    return analyze_meme_image(image_path, api_key=settings.dashscope_api_key)


def identify_meme_image(image_path: Path) -> tuple[IdentifyResponse, str | None]:
    """
    调用视觉模型鉴定图片；默认 mock，也可配置 OpenAI 兼容接口或 DashScope。
    返回 (结构化结果, 原始模型文本或 None)。
    """
    settings = get_settings()
    provider = settings.vision_provider.lower().strip()

    if provider == "openai":
        return _openai_identify(settings, image_path)
    if provider == "dashscope":
        return _dashscope_identify(settings, image_path)
    return _mock_identify(image_path)
