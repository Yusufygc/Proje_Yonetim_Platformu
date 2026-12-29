"""Saf NumPy ses ön işleme ve konuşma bandı VAD (Voice Activity Detection) modülü.

Harici bağımlılık gerektirmez. Düşük frekanslı fan/AC uğultusunu keser, konuşma
bandı enerji oranı ve spektral düzlük ile gürültüyü eler, uzun iç sessizlikleri
sıkıştırır ve düşük seviyeli mikrofon sesini güvenli aralığa normalize eder.
"""
from __future__ import annotations

import numpy as np
import numpy.typing as npt

SAMPLE_RATE = 16000
MIN_AUDIO_SAMPLES = int(SAMPLE_RATE * 0.3)
SILENCE_RMS_THRESHOLD = 0.002
MIN_SPEECH_RMS = 0.0035
BLOCK_SAMPLES = int(SAMPLE_RATE * 0.1)  # 100 ms
_LEGACY_PAD_BLOCKS = 2  # 0.2 sn pay (trim_silence geriye uyumluluk)
TRIM_PAD_BLOCKS = 3  # 0.3 sn pay (kelime başı/sonu ünsüzleri korur)
MAX_INTERNAL_SILENCE_BLOCKS = 8  # 0.8 sn üstü boşluklar sıkıştırılır
COMPACT_SILENCE_BLOCKS = 4  # 0.4 sn'ye indirilir

TARGET_SPEECH_RMS = 0.07
MAX_NORMALIZATION_GAIN = 15.0
MAX_PEAK_AMPLITUDE = 0.92

SPEECH_BAND_MIN_HZ = 150.0
SPEECH_BAND_MAX_HZ = 3600.0
HIGHPASS_CUTOFF_HZ = 80.0
_HIGHPASS_LOW_HZ = 60.0
_HIGHPASS_HIGH_HZ = 100.0
MIN_SPEECH_BAND_RATIO = 0.48
MAX_SPEECH_FLATNESS = 0.62
_SUBFRAME_COUNT = 4
_NOISE_FLOOR_MIN = 0.0005
_NOISE_FLOOR_MAX = 0.025
_MIN_ACTIVE_BLOCKS = 2


def block_rms(samples: npt.NDArray[np.float32]) -> float:
    """Örnek dizisinin güvenli RMS enerjisini döndürür."""
    if samples.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(samples * samples)))


def highpass_filter(
    samples: npt.NDArray[np.float32],
    sample_rate: int = SAMPLE_RATE,
) -> npt.NDArray[np.float32]:
    """DC sapmasını ve 80 Hz altı uğultuyu yumuşak geçiş rampasıyla bastırır."""
    if samples.size < 64:
        return np.ascontiguousarray(samples, dtype=np.float32)
    centered = samples.astype(np.float32, copy=False) - float(np.mean(samples))
    spectrum = np.fft.rfft(centered)
    freqs = np.fft.rfftfreq(centered.size, d=1.0 / sample_rate)
    gain = np.ones(freqs.size, dtype=np.float32)
    gain[freqs <= _HIGHPASS_LOW_HZ] = 0.0
    ramp = (freqs > _HIGHPASS_LOW_HZ) & (freqs < _HIGHPASS_HIGH_HZ)
    gain[ramp] = (freqs[ramp] - _HIGHPASS_LOW_HZ) / (_HIGHPASS_HIGH_HZ - _HIGHPASS_LOW_HZ)
    filtered = np.fft.irfft(spectrum * gain, n=centered.size)
    return np.ascontiguousarray(filtered, dtype=np.float32)


def is_speech_like_block(
    block: npt.NDArray[np.float32],
    sample_rate: int = SAMPLE_RATE,
) -> bool:
    """Konuşma bandı enerji oranı ve spektral düzlük ile bloğun sese benzeyip benzemediğini ölçer."""
    sub_len = block.size // _SUBFRAME_COUNT
    if sub_len < 32:
        return False
    frames = block[: sub_len * _SUBFRAME_COUNT].reshape(_SUBFRAME_COUNT, sub_len)
    window = np.hanning(sub_len).astype(np.float32)
    power = np.mean(np.abs(np.fft.rfft(frames * window, axis=1)) ** 2, axis=0)
    freqs = np.fft.rfftfreq(sub_len, d=1.0 / sample_rate)
    total_power = float(np.sum(power[freqs >= _HIGHPASS_LOW_HZ]))
    if total_power <= 1e-12:
        return False
    band_power = power[(freqs >= SPEECH_BAND_MIN_HZ) & (freqs <= SPEECH_BAND_MAX_HZ)]
    if band_power.size == 0 or (float(np.sum(band_power)) / total_power) < MIN_SPEECH_BAND_RATIO:
        return False
    geo_mean = float(np.exp(np.mean(np.log(band_power + 1e-12))))
    arith_mean = float(np.mean(band_power)) + 1e-12
    return (geo_mean / arith_mean) <= MAX_SPEECH_FLATNESS


def is_speech_block(block: npt.NDArray[np.float32], noise_floor_rms: float) -> bool:
    """Uyarlamalı gürültü tabanı ve spektral kontrolle 100 ms blokta konuşma var mı belirler."""
    if block.size == 0:
        return False
    centered = block - float(np.mean(block))
    threshold = max(MIN_SPEECH_RMS, noise_floor_rms * 2.6)
    return block_rms(centered) >= threshold and is_speech_like_block(centered)


def trim_silence(samples: npt.NDArray[np.float32]) -> npt.NDArray[np.float32]:
    """Baş ve sondaki sessiz 0.1 sn bloklarını 0.2 sn pay bırakarak kırpar."""
    block_count = samples.size // BLOCK_SAMPLES
    if block_count == 0:
        return samples
    blocks = samples[: block_count * BLOCK_SAMPLES].reshape(block_count, BLOCK_SAMPLES)
    rms_values = np.sqrt(np.mean(blocks * blocks, axis=1))
    active = np.flatnonzero(rms_values >= SILENCE_RMS_THRESHOLD)
    if active.size == 0:
        return np.empty(0, dtype=np.float32)
    start_block = max(0, int(active[0]) - _LEGACY_PAD_BLOCKS)
    end_block = min(block_count, int(active[-1]) + 1 + _LEGACY_PAD_BLOCKS)
    start = start_block * BLOCK_SAMPLES
    end = min(samples.size, end_block * BLOCK_SAMPLES)
    return np.ascontiguousarray(samples[start:end], dtype=np.float32)


def normalize_speech_audio(
    samples: npt.NDArray[np.float32],
    speech_rms: float,
) -> npt.NDArray[np.float32]:
    """Konuşma enerjisini tepe taşması olmadan hedef RMS seviyesine ölçekler."""
    if samples.size == 0:
        return samples
    peak = float(np.max(np.abs(samples)))
    if peak <= 1e-6:
        return samples
    gain = min(MAX_NORMALIZATION_GAIN, TARGET_SPEECH_RMS / max(speech_rms, 1e-6))
    if peak * gain > MAX_PEAK_AMPLITUDE:
        gain = MAX_PEAK_AMPLITUDE / peak
    if peak > MAX_PEAK_AMPLITUDE or gain > 1.0:
        return np.ascontiguousarray(samples * gain, dtype=np.float32)
    return np.ascontiguousarray(samples, dtype=np.float32)


def _compact_blocks(
    blocks: npt.NDArray[np.float32],
    active_mask: npt.NDArray[np.bool_],
) -> npt.NDArray[np.float32]:
    """Baş/son sessizliği kırpar ve uzun iç sessizlik boşluklarını 0.4 sn'ye sıkıştırır."""
    active_idx = np.flatnonzero(active_mask)
    start = max(0, int(active_idx[0]) - TRIM_PAD_BLOCKS)
    end = min(blocks.shape[0], int(active_idx[-1]) + 1 + TRIM_PAD_BLOCKS)
    segments: list[npt.NDArray[np.float32]] = []
    silent_run = 0
    for idx in range(start, end):
        if bool(active_mask[idx]):
            if silent_run > 0:
                kept = min(silent_run, COMPACT_SILENCE_BLOCKS) if silent_run > MAX_INTERNAL_SILENCE_BLOCKS else silent_run
                if silent_run > MAX_INTERNAL_SILENCE_BLOCKS:
                    segments.append(np.zeros((kept, BLOCK_SAMPLES), dtype=np.float32))
                else:
                    segments.append(blocks[idx - silent_run : idx])
                silent_run = 0
            segments.append(blocks[idx : idx + 1])
        else:
            silent_run += 1
    if silent_run > 0:
        segments.append(blocks[end - silent_run : end])
    return np.ascontiguousarray(np.concatenate(segments, axis=0).reshape(-1), dtype=np.float32)


def _estimate_noise_floor(
    rms_values: npt.NDArray[np.float32],
    speech_like: npt.NDArray[np.bool_],
) -> float:
    """Konuşma dışı bloklardan gürültü tabanını kestirir; kesintisiz konuşmada alt sınırı kullanır."""
    non_speech_rms = rms_values[~speech_like]
    if non_speech_rms.size == 0:
        return _NOISE_FLOOR_MIN
    return float(np.clip(np.median(non_speech_rms), _NOISE_FLOOR_MIN, _NOISE_FLOOR_MAX))


def prepare_audio_for_whisper(
    audio: npt.NDArray[np.float32],
) -> tuple[npt.NDArray[np.float32], float]:
    """Sesi filtreler, gürültüyü eler, sessizliği sıkıştırır ve normalize ederek döndürür."""
    empty = np.empty(0, dtype=np.float32)
    if audio.size < MIN_AUDIO_SAMPLES:
        return empty, 0.0
    raw = np.ascontiguousarray(audio.reshape(-1), dtype=np.float32)
    filtered = highpass_filter(raw)
    block_count = filtered.size // BLOCK_SAMPLES
    if block_count == 0:
        return empty, 0.0
    blocks = filtered[: block_count * BLOCK_SAMPLES].reshape(block_count, BLOCK_SAMPLES)
    rms_values = np.sqrt(np.mean(blocks * blocks, axis=1))
    speech_like = np.array([is_speech_like_block(b) for b in blocks], dtype=bool)
    noise_floor = _estimate_noise_floor(rms_values, speech_like)
    threshold = max(SILENCE_RMS_THRESHOLD, noise_floor * 2.2)
    active_mask = (rms_values >= threshold) & speech_like
    if int(np.sum(active_mask)) < _MIN_ACTIVE_BLOCKS:
        return empty, 0.0
    speech_rms = block_rms(blocks[active_mask].reshape(-1))
    compacted = _compact_blocks(blocks, active_mask)
    if compacted.size < MIN_AUDIO_SAMPLES:
        return empty, 0.0
    return normalize_speech_audio(compacted, speech_rms), speech_rms
