from pydantic import BaseModel, Field


class IdentifyResponse(BaseModel):
    """鉴定接口返回的属性数据。"""

    name: str = Field(..., description="宠物名字 / 表情包称号")
    attack: int = Field(..., ge=1, le=100, description="攻击力")
    defense: int = Field(..., ge=1, le=100, description="防御力")
    speed: int = Field(..., ge=1, le=100, description="速度")
    hp: int = Field(..., ge=1, le=100, description="生命值")
    skill: str = Field(..., description="技能名称")
    rarity: str = Field(..., description="稀有度")
    emotion: str = Field(..., description="识别出的情绪")

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "愤怒的狗头",
                "attack": 72,
                "defense": 45,
                "speed": 88,
                "hp": 60,
                "skill": "会心一击",
                "rarity": "稀有",
                "emotion": "愤怒",
            }
        }
    }
