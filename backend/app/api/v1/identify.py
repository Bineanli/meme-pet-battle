from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.meme_identification import MemeIdentification
from app.schemas.identify import IdentifyResponse
from app.services.storage import save_uploaded_image
from app.services.vision_service import identify_meme_image

router = APIRouter()


@router.post(
    "/identify",
    response_model=IdentifyResponse,
    summary="上传表情包并鉴定属性",
)
def identify_meme(
    file: UploadFile = File(..., description="表情包图片"),
    db: Session = Depends(get_db),
) -> IdentifyResponse:
    rel_path, abs_path = save_uploaded_image(file)
    result, raw = identify_meme_image(abs_path)

    row = MemeIdentification(
        file_path=rel_path,
        original_filename=file.filename,
        name=result.name,
        attack=result.attack,
        defense=result.defense,
        speed=result.speed,
        hp=result.hp,
        skill=result.skill,
        rarity=result.rarity,
        emotion=result.emotion,
        raw_model_response=raw,
    )
    db.add(row)
    db.commit()

    return result
