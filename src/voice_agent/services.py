"""Factory tạo service STT / LLM / TTS / VAD từ AgentConfig.

Muốn thêm provider mới: thêm nhánh trong hàm tương ứng, thêm tên vào
``*_PROVIDERS`` trong config.py, thêm API key vào ``API_KEY_ENV`` và viết test.
Constructor của Pipecat không mở kết nối mạng, nên test được với key giả.
"""

from __future__ import annotations

import io
from collections.abc import AsyncGenerator
from typing import Any

from .config import AgentConfig


def _language(code: str):
    from pipecat.transcriptions.language import Language

    return Language(code)


def _drop_empty(**kwargs: Any) -> dict[str, Any]:
    return {k: v for k, v in kwargs.items() if v not in (None, "")}


def build_stt(cfg: AgentConfig):
    model = cfg.model_for("stt")
    if cfg.stt_provider == "openai":
        from pipecat.services.openai.stt import OpenAISTTService

        return OpenAISTTService(
            api_key=cfg.api_key("openai"),
            settings=OpenAISTTService.Settings(
                **_drop_empty(model=model, language=_language(cfg.language))
            ),
        )
    if cfg.stt_provider == "deepgram":
        from pipecat.services.deepgram.stt import DeepgramSTTService

        return DeepgramSTTService(
            api_key=cfg.api_key("deepgram"),
            settings=DeepgramSTTService.Settings(
                **_drop_empty(model=model, language=_language(cfg.language))
            ),
        )
    if cfg.stt_provider == "groq":
        from pipecat.services.groq.stt import GroqSTTService

        return GroqSTTService(
            api_key=cfg.api_key("groq"),
            settings=GroqSTTService.Settings(
                **_drop_empty(model=model, language=_language(cfg.language))
            ),
        )
    raise ValueError(f"STT provider không hỗ trợ: {cfg.stt_provider}")


def build_llm(cfg: AgentConfig, system_instruction: str):
    common = _drop_empty(
        model=cfg.model_for("llm"),
        system_instruction=system_instruction,
        temperature=cfg.llm_temperature,
        max_tokens=cfg.llm_max_tokens,
    )
    if cfg.llm_provider == "openai":
        from pipecat.services.openai.llm import OpenAILLMService

        return OpenAILLMService(
            **_drop_empty(api_key=cfg.api_key("openai"), base_url=cfg.llm_base_url),
            settings=OpenAILLMService.Settings(**common),
        )
    if cfg.llm_provider == "anthropic":
        from pipecat.services.anthropic.llm import AnthropicLLMService

        return AnthropicLLMService(
            api_key=cfg.api_key("anthropic"),
            settings=AnthropicLLMService.Settings(**common),
        )
    raise ValueError(f"LLM provider không hỗ trợ: {cfg.llm_provider}")


def build_tts(cfg: AgentConfig):
    model = cfg.model_for("tts")
    if cfg.tts_provider == "openai":
        from pipecat.services.openai.tts import OpenAIRealtimeTTSService

        return OpenAIRealtimeTTSService(
            api_key=cfg.api_key("openai"),
            settings=OpenAIRealtimeTTSService.Settings(
                **_drop_empty(
                    model=model,
                    voice=cfg.tts_voice,
                    language=_language(cfg.language),
                    speed=cfg.tts_speed,
                    instructions=cfg.tts_instructions,
                )
            ),
        )
    if cfg.tts_provider == "cartesia":
        from pipecat.services.cartesia.tts import CartesiaTTSService

        return CartesiaTTSService(
            api_key=cfg.api_key("cartesia"),
            settings=CartesiaTTSService.Settings(
                **_drop_empty(model=model, voice=cfg.tts_voice, language=_language(cfg.language))
            ),
        )
    if cfg.tts_provider in ("edge", "gtts"):
        return _build_free_tts(
            provider=cfg.tts_provider,
            voice=cfg.tts_voice or "vi-VN-HoaiMyNeural",
            speed=cfg.tts_speed,
            language=cfg.language or "vi",
        )
    raise ValueError(f"TTS provider không hỗ trợ: {cfg.tts_provider}")


def _decode_mp3_to_pcm(mp3_bytes: bytes, sample_rate: int) -> bytes:
    import av

    buf = io.BytesIO(mp3_bytes)
    resampler = av.AudioResampler(format="s16", layout="mono", rate=sample_rate)
    pcm = bytearray()
    with av.open(buf, format="mp3") as container:
        for audio_frame in container.decode(audio=0):
            for resampled in resampler.resample(audio_frame):
                pcm.extend(resampled.to_ndarray().tobytes())
    return bytes(pcm)


def _synth_gtts_mp3(text: str, language: str) -> bytes:
    from gtts import gTTS

    buf = io.BytesIO()
    gTTS(text=text, lang=language).write_to_fp(buf)
    return buf.getvalue()


def _build_free_tts(provider: str, voice: str, speed: float, language: str):
    """Tạo Pipecat TTSService miễn phí (Edge-TTS có fallback gTTS, hoặc gTTS trực tiếp)."""
    from pipecat.frames.frames import (
        ErrorFrame,
        Frame,
        TTSAudioRawFrame,
        TTSStartedFrame,
        TTSStoppedFrame,
    )
    from pipecat.services.tts_service import TTSService

    class EdgeTTSService(TTSService):
        def __init__(
            self,
            *,
            provider: str,
            voice: str,
            speed: float,
            language: str,
            sample_rate: int = 24000,
            **kwargs,
        ):
            super().__init__(sample_rate=sample_rate, **kwargs)
            self._provider = provider
            self._edge_voice = voice
            self._edge_rate = f"{round((speed - 1.0) * 100):+d}%"
            self._language = language

        def can_generate_metrics(self) -> bool:
            return True

        async def _synth_edge_mp3(self, text: str) -> bytes:
            import edge_tts

            buf = io.BytesIO()
            communicate = edge_tts.Communicate(text, voice=self._edge_voice, rate=self._edge_rate)
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    buf.write(chunk["data"])
            return buf.getvalue()

        async def run_tts(self, text: str, context_id: str) -> AsyncGenerator[Frame, None]:
            import asyncio

            await self.start_ttfb_metrics()
            await self.start_tts_usage_metrics(text)
            yield TTSStartedFrame(context_id=context_id)
            try:
                mp3_bytes = b""
                if self._provider == "edge":
                    try:
                        mp3_bytes = await asyncio.wait_for(self._synth_edge_mp3(text), timeout=5.0)
                    except Exception:
                        mp3_bytes = b""
                if not mp3_bytes:
                    mp3_bytes = await asyncio.to_thread(_synth_gtts_mp3, text, self._language)
                if not mp3_bytes:
                    yield TTSStoppedFrame(context_id=context_id)
                    return

                pcm = await asyncio.to_thread(_decode_mp3_to_pcm, mp3_bytes, self.sample_rate)
                await self.stop_ttfb_metrics()
                chunk_size = 8192
                for i in range(0, len(pcm), chunk_size):
                    yield TTSAudioRawFrame(
                        audio=pcm[i : i + chunk_size],
                        sample_rate=self.sample_rate,
                        num_channels=1,
                        context_id=context_id,
                    )
            except Exception as exc:
                yield ErrorFrame(error=f"FreeTTS error: {exc}")
            finally:
                yield TTSStoppedFrame(context_id=context_id)

    return EdgeTTSService(provider=provider, voice=voice, speed=speed, language=language)


def build_vad(cfg: AgentConfig):
    from pipecat.audio.vad.silero import SileroVADAnalyzer
    from pipecat.audio.vad.vad_analyzer import VADParams

    return SileroVADAnalyzer(
        params=VADParams(confidence=cfg.vad_confidence, stop_secs=cfg.vad_stop_secs)
    )
