"""语音 API —— STT、发音评分、转述翻译。"""
from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from ..deps import get_current_user, get_llm, get_store, get_pronunciation, get_stt, get_tts
from ..schemas import PronunciationOut, SpeakOut, SpeechCapabilitiesOut, TranscriptOut, TranslateOut

router = APIRouter(prefix="/api/speech", tags=["speech"])

SPEAKING_PROMPTS = [
    {
        "id": "daily",
        "title_en": "Talk about your day",
        "title_zh": "聊聊你今天做了什么",
        "prompt_en": "Hi! Tell me about your day. What did you do today?",
    },
    {
        "id": "weekend",
        "title_en": "Weekend plans",
        "title_zh": "周末计划",
        "prompt_en": "What are you going to do this weekend? Tell me your plans.",
    },
    {
        "id": "food",
        "title_en": "Favorite food",
        "title_zh": "最喜欢的食物",
        "prompt_en": "What's your favorite food? Why do you like it?",
    },
]


class SpeakingPromptOut(BaseModel):
    id: str
    title_en: str
    title_zh: str
    prompt_en: str


@router.get("/capabilities", response_model=SpeechCapabilitiesOut)
def speech_capabilities(
    user: Annotated[dict, Depends(get_current_user)],
    stt=Depends(get_stt),
    pronunciation=Depends(get_pronunciation),
    tts=Depends(get_tts),
):
    return SpeechCapabilitiesOut(
        stt_server=stt.has_server_provider(),
        pronunciation_server=pronunciation.provider.available(),
        tts_server=tts.enabled(),
    )


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    speed: float = Field(default=1.0, ge=0.5, le=2.0)


@router.post("/speak", response_model=SpeakOut)
def speak_text(
    body: SpeakRequest,
    user: Annotated[dict, Depends(get_current_user)],
    tts=Depends(get_tts),
):
    """带读 / 示范发音：优先 Kokoro / MiniMax，失败时前端降级 Web Speech。"""
    ref = tts.synthesize(body.text.strip(), speed=body.speed)
    if not ref:
        raise HTTPException(503, "服务端 TTS 不可用")
    return SpeakOut(url=ref.url, voice=ref.voice, speed=ref.speed)


@router.get("/speaking/prompts", response_model=list[SpeakingPromptOut])
def speaking_prompts(user: Annotated[dict, Depends(get_current_user)]):
    return [SpeakingPromptOut(**p) for p in SPEAKING_PROMPTS]


@router.post("/transcribe", response_model=TranscriptOut)
async def transcribe_audio(
    user: Annotated[dict, Depends(get_current_user)],
    stt=Depends(get_stt),
    file: UploadFile = File(...),
    language: str = Form("en"),
):
    data = await file.read()
    if not data:
        raise HTTPException(400, "音频为空")
    mime = file.content_type or "audio/webm"
    result = stt.transcribe(data, mime=mime, language=language)
    if not result:
        raise HTTPException(
            503,
            "服务端 STT 不可用,请使用浏览器语音识别或在设置中配置 Voicebox/Whisper",
        )
    return TranscriptOut(text=result.text, provider=result.provider, language=result.language)


@router.post("/pronounce", response_model=PronunciationOut)
async def pronounce_score(
    user: Annotated[dict, Depends(get_current_user)],
    pronunciation=Depends(get_pronunciation),
    store=Depends(get_store),
    file: UploadFile = File(...),
    reference: str = Form(..., min_length=1),
    language: str = Form("en"),
):
    data = await file.read()
    if not data:
        raise HTTPException(400, "音频为空")
    mime = file.content_type or "audio/webm"
    result = pronunciation.score(
        data, reference=reference.strip(), mime=mime, language=language, store=store,
    )
    if not result:
        raise HTTPException(503, "发音评分不可用,请配置 Echoic 或 Whisper STT")
    return PronunciationOut(
        overall=result.overall,
        transcript=result.transcript,
        reference=result.reference,
        provider=result.provider,
        words=[{"word": w.word, "score": w.score, "issue": w.issue} for w in result.words],
    )


class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    target: str = Field(default="zh")


@router.post("/translate", response_model=TranslateOut)
def translate_text(
    body: TranslateRequest,
    user: Annotated[dict, Depends(get_current_user)],
    llm=Depends(get_llm),
):
    """转述辅助:将听到的英文转为中文对照(可选功能)。"""
    prompt = (
        f"Translate the following English to {body.target} Chinese. "
        f"Return JSON only: {{\"translation\":\"...\"}}\n\nEnglish:\n{body.text}"
    )
    data = llm.complete(
        system="You are a concise translator for English learners.",
        messages=[{"role": "user", "content": prompt}],
        schema={"translation": "string"},
    )
    translation = str(data.get("translation", "")).strip()
    if not translation:
        raise HTTPException(502, "翻译失败")
    return TranslateOut(translation=translation, source=body.text)
