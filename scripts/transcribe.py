"""Transcribes the song on this computer with Whisper and saves every word with its time and confidence.
Run: tools/whisper-env/Scripts/python.exe scripts/transcribe.py full,voice [language]
'voice' first strengthens the centre of the stereo picture, where singing usually sits. Writes captions/whisper_<mode>_<language>.json"""
import json, os, sys, time
import numpy as np
os.environ.setdefault("HF_HUB_OFFLINE", "1")
from faster_whisper import WhisperModel
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); modes = sys.argv[1].split(","); langs = sys.argv[2].split(",") if len(sys.argv) > 2 else ["ta"]
song = os.path.join(ROOT, json.load(open(os.path.join(ROOT, "config.json")))["audio"]); t = time.time()
def decode_audio(path, rate, split_stereo=False):
    """Reads the song as 16 kHz samples (faster-whisper's own reader does not work with PyAV 19)."""
    import av
    rs = av.AudioResampler(format="fltp", layout="stereo", rate=rate); parts = []
    with av.open(path) as c:
        for fr in c.decode(audio=0): parts += [q.to_ndarray() for q in rs.resample(fr)]
        parts += [q.to_ndarray() for q in rs.resample(None)]
    x = np.concatenate(parts, 1).astype(np.float32); return (x[0], x[1]) if split_stereo else x.mean(0)
def sound(mode):
    if mode == "voice":
        L, R = decode_audio(song, 16000, split_stereo=True); n = 1024; h = 256; w = np.hanning(n).astype(np.float32); pad = lambda x: np.pad(x, n); L, R = pad(L), pad(R); idx = np.arange(0, len(L) - n, h); out = np.zeros(len(L)); norm = np.zeros(len(L)); f = np.fft.rfftfreq(n, 1 / 16000)
        for i in idx:
            a, b = np.fft.rfft(L[i:i + n] * w), np.fft.rfft(R[i:i + n] * w); same = np.clip(2 * (a * b.conj()).real / (abs(a) ** 2 + abs(b) ** 2 + 1e-9), 0, 1) ** 2; m = (a + b) / 2 * (same * .85 + .15) * np.clip((f - 90) / 90, 0, 1); out[i:i + n] += np.fft.irfft(m, n) * w; norm[i:i + n] += w ** 2
        x = (out / np.maximum(norm, 1e-3))[n:-n].astype(np.float32); x /= np.abs(x).max() + 1e-6
    else: x = decode_audio(song, 16000)
    return x
m = WhisperModel(os.path.join(ROOT, "tools", "whisper-large-v3"), device="cpu", compute_type="int8", cpu_threads=8); print("LOADED", round(time.time() - t), "s", flush=True)
for mode, lg in [(q, g) for g in langs for q in modes]:
    x = sound(mode); t = time.time(); seg, info = m.transcribe(x, language=lg, task="transcribe", beam_size=5, word_timestamps=True, condition_on_previous_text=False, vad_filter=False, temperature=[0, .2, .4]); W = []
    for s in seg:
        for w_ in s.words: W.append(dict(a=round(w_.start, 2), b=round(w_.end, 2), text=w_.word.strip(), p=round(w_.probability, 2), avg=round(s.avg_logprob, 2), silent=round(s.no_speech_prob, 2)))
    json.dump(W, open(os.path.join(ROOT, "captions", f"whisper_{mode}_{lg}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0); print("WORDS", mode, lg, len(W), "mean confidence", round(float(np.mean([q["p"] for q in W])) if W else 0, 2), round(time.time() - t), "s", flush=True)
