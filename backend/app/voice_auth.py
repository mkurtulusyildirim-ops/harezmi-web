"""Proje bazlı hafif ses izi (voiceprint) doğrulaması.

Bu modül biyometrik güvenlik iddiasında değildir; tarayıcıdan gelen kısa WAV
kaydından MFCC tabanlı bir vektör çıkarıp kayıtlı profil ile kosinüs
benzerliğini ölçer. Amaç, sesli komutun yanlışlıkla başka bir kişi/cihaz
tarafından kullanılmasını azaltmaya yardımcı olmaktır. Profil proje verisinde
yerel olarak tutulur ve üçüncü tarafa gönderilmez.
"""
from __future__ import annotations

import io
import math
import wave
from typing import Any

import numpy as np

TARGET_RATE = 16000
FRAME = 400
HOP = 160
NFFT = 512
N_MEL = 26
N_MFCC = 12


def _read_wav(content: bytes) -> tuple[np.ndarray, int]:
    try:
        with wave.open(io.BytesIO(content), "rb") as source:
            channels = source.getnchannels()
            width = source.getsampwidth()
            rate = source.getframerate()
            frames = source.readframes(source.getnframes())
    except (wave.Error, EOFError) as exc:
        raise ValueError("Ses dosyası geçerli bir PCM WAV olmalıdır.") from exc
    if rate < 8000 or rate > 48000:
        raise ValueError("Örnekleme hızı 8–48 kHz aralığında olmalıdır.")
    if width not in (1, 2, 4):
        raise ValueError("Desteklenmeyen WAV örnek genişliği (8/16/32 bit PCM kullanın).")
    dtype = {1: np.uint8, 2: np.int16, 4: np.int32}[width]
    data = np.frombuffer(frames, dtype=dtype).astype(np.float32)
    if not data.size:
        raise ValueError("Ses kaydı boş.")
    if width == 1:
        data = (data - 128.0) / 128.0
    elif width == 2:
        data /= 32768.0
    else:
        data /= 2147483648.0
    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    if len(data) < rate * 0.5:
        raise ValueError("Ses kaydı en az 0,5 saniye olmalıdır.")
    if rate != TARGET_RATE:
        target_len = max(1, int(len(data) * TARGET_RATE / rate))
        data = np.interp(np.linspace(0, len(data) - 1, target_len), np.arange(len(data)), data).astype(np.float32)
    peak = float(np.max(np.abs(data)))
    if peak < 0.005:
        raise ValueError("Ses kaydı çok sessiz; mikrofon seviyesini kontrol edin.")
    return data / peak, TARGET_RATE


def _mel_filterbank() -> np.ndarray:
    low, high = 20.0, 7600.0

    def mel(freq: float) -> float:
        return 2595.0 * math.log10(1.0 + freq / 700.0)

    def hz(value: float) -> float:
        return 700.0 * (10.0 ** (value / 2595.0) - 1.0)

    points = np.linspace(mel(low), mel(high), N_MEL + 2)
    bins = np.floor((NFFT + 1) * np.array([hz(x) for x in points]) / TARGET_RATE).astype(int)
    filters = np.zeros((N_MEL, NFFT // 2 + 1), dtype=np.float32)
    for index in range(1, N_MEL + 1):
        left, center, right = bins[index - 1], bins[index], bins[index + 1]
        center = max(center, left + 1)
        right = max(right, center + 1)
        for k in range(left, min(center, filters.shape[1])):
            filters[index - 1, k] = (k - left) / max(1, center - left)
        for k in range(center, min(right, filters.shape[1])):
            filters[index - 1, k] = (right - k) / max(1, right - center)
    return filters


def embedding(content: bytes) -> list[float]:
    """WAV kaydından L2 normalize edilmiş MFCC ortalama/std vektörü üretir."""
    samples, rate = _read_wav(content)
    if len(samples) < FRAME:
        samples = np.pad(samples, (0, FRAME - len(samples)))
    frames = []
    for start in range(0, len(samples) - FRAME + 1, HOP):
        frame = samples[start:start + FRAME] * np.hamming(FRAME)
        frames.append(frame)
    if not frames:
        raise ValueError("Ses kaydı çözümlenemedi.")
    matrix = np.stack(frames)
    spectrum = np.abs(np.fft.rfft(matrix, n=NFFT, axis=1)) ** 2
    mel = spectrum @ _mel_filterbank().T
    log_mel = np.log(mel + 1e-10)
    n_range = np.arange(N_MEL)
    dct = np.cos(np.pi / N_MEL * (n_range[None, :] + 0.5) * np.arange(1, N_MFCC + 1)[:, None])
    mfcc = log_mel @ dct.T
    vector = np.concatenate([mfcc.mean(axis=0), mfcc.std(axis=0)])
    vector = np.nan_to_num(vector, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
    norm = float(np.linalg.norm(vector))
    if norm < 1e-8:
        raise ValueError("Ses kaydından anlamlı bir ses izi çıkarılamadı.")
    return [round(float(value), 8) for value in vector / norm]


def similarity(left: list[float], right: list[float]) -> float:
    a, b = np.asarray(left, dtype=np.float32), np.asarray(right, dtype=np.float32)
    if a.shape != b.shape or a.size == 0:
        return 0.0
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return round(float(np.dot(a, b) / denom), 6) if denom else 0.0


def enroll(contents: list[bytes]) -> dict[str, Any]:
    vectors = [embedding(content) for content in contents if content]
    if not vectors:
        raise ValueError("En az bir ses kaydı gerekir.")
    matrix = np.asarray(vectors, dtype=np.float32)
    mean = matrix.mean(axis=0)
    norm = float(np.linalg.norm(mean))
    if norm < 1e-8:
        raise ValueError("Ses profili oluşturulamadı.")
    profile = [round(float(value), 8) for value in mean / norm]
    consistency = [similarity(profile, vector) for vector in vectors]
    return {
        "embedding": profile,
        "ornek_sayisi": len(vectors),
        "tutarlilik": round(float(np.mean(consistency)), 4),
    }


def verify(profile: list[float], content: bytes, threshold: float = 0.82) -> dict[str, Any]:
    if not profile:
        raise ValueError("Önce ses profili kaydedin.")
    score = similarity(profile, embedding(content))
    return {
        "dogrulandi": score >= threshold,
        "benzerlik": score,
        "esik": threshold,
        "uyari": "Bu hafif ses izi kontrolü biyometrik güvenlik sertifikası değildir; kritik işlemlerde parola/onay kullanın.",
    }
