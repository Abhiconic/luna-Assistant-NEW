import os
import sys

# Prevent OpenMP / Intel MKL library collision crashes in Windows subprocess environments
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

HAS_TORCH = False
try:
    import torch
    HAS_TORCH = True
except Exception as e:
    print("[VAD Warning] Failed to import PyTorch in luna_stt:", e)

import time
import queue
import json
import wave
import threading
import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel

def save_debug_wav(filename: str, audio_int16: np.ndarray, sample_rate=16000, channels=1):
    """Save raw PCM 16-bit audio to debug.wav for acoustic verification."""
    try:
        with wave.open(filename, 'wb') as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(2)  # 16-bit PCM = 2 bytes
            wf.setframerate(sample_rate)
            wf.writeframes(audio_int16.tobytes())
    except Exception as e:
        print(f"[LunaSTT] Debug WAV save error: {e}", file=sys.stderr)

class LunaSTTEngine:
    def __init__(self, model_size=None):
        # 1. Load DLL paths for CUDA on Windows safely
        if sys.platform == "win32":
            script_dir = os.path.dirname(os.path.abspath(__file__))
            venv_base = os.path.dirname(sys.executable)
            venv_root = os.path.dirname(venv_base)
            paths_to_add = [
                os.path.join(script_dir, ".venv", "Lib", "site-packages", "nvidia", "cublas", "bin"),
                os.path.join(script_dir, ".venv", "Lib", "site-packages", "nvidia", "cudnn", "bin"),
                os.path.join(script_dir, ".venv", "Lib", "site-packages", "nvidia", "cuda_nvrtc", "bin"),
                os.path.join(venv_root, "Lib", "site-packages", "nvidia", "cublas", "bin"),
                os.path.join(venv_root, "Lib", "site-packages", "nvidia", "cudnn", "bin"),
                os.path.join(venv_root, "Lib", "site-packages", "nvidia", "cuda_nvrtc", "bin"),
            ]
            for p in paths_to_add:
                if os.path.exists(p):
                    try:
                        os.add_dll_directory(p)
                        os.environ["PATH"] = p + os.pathsep + os.environ["PATH"]
                    except Exception:
                        pass

        # 2. Hardware Detection & Optimization
        preferred_device = os.getenv("STT_DEVICE", "auto").lower()
        self.device = "cpu"
        self.compute_type = "int8"
        
        if preferred_device != "cpu":
            try:
                import ctranslate2
                if ctranslate2.get_supported_compute_types("cuda"):
                    self.device = "cuda"
                    self.compute_type = "float16"
            except Exception:
                pass

        self.model_size = model_size if model_size else "small"
        print(f"[LunaSTT] Initializing Faster-Whisper '{self.model_size}' on '{self.device}' ({self.compute_type})...")

        loaded = False
        if self.device == "cuda":
            try:
                self.model = WhisperModel(self.model_size, device="cuda", compute_type=self.compute_type)
                loaded = True
            except Exception as e:
                print(f"[LunaSTT] CUDA init failed ({e}), falling back to CPU...")
                self.device = "cpu"

        if not loaded:
            for c_type, threads in [("int8", 4), ("int8", 2), ("float32", 2)]:
                try:
                    self.compute_type = c_type
                    self.model = WhisperModel(self.model_size, device="cpu", compute_type=c_type, cpu_threads=threads)
                    loaded = True
                    print(f"[LunaSTT] Faster-Whisper loaded safely on CPU ({c_type}, threads={threads}).")
                    break
                except Exception as ex:
                    pass
            if not loaded:
                print("[LunaSTT] Warning: Faster-Whisper local model could not be initialized.")
                self.model = None

        # 3. Silero VAD Initialization (Deep Learning Voice Activity Detector)
        print("[LunaSTT] Loading Silero VAD...")
        self.vad_model = None
        if HAS_TORCH:
            try:
                self.vad_model, self.vad_utils = torch.hub.load(
                    repo_or_dir='snakers4/silero-vad',
                    model='silero_vad',
                    force_reload=False,
                    trust_repo=True,
                    verbose=False
                )
                self.vad_model.eval()
                print("[LunaSTT] Silero VAD loaded successfully.")
            except Exception as e:
                print(f"[LunaSTT] Silero VAD load failed ({e}), using fallback energy detection.")
                self.vad_model = None
        else:
            print("[LunaSTT] PyTorch not available, using fallback energy detection.")

        # Shared configuration
        self.sample_rate = 16000
        self.channels = 1
        self.vad_chunk_size = 512 

        # 4. Diagnostic Microphone Verification
        self.verify_microphone_devices()

    def verify_microphone_devices(self):
        """Print available microphones and active input configuration."""
        try:
            devices = sd.query_devices()
            default_in = sd.default.device[0]
            print("\n--- Audio Pipeline Diagnostic ---")
            print(f"[Audio API] Sample Rate: {self.sample_rate} Hz | Channels: {self.channels} (Mono) | Format: PCM 16-bit")
            print(f"[Default Mic Index]: {default_in}")
            if default_in is not None and default_in < len(devices):
                dev_info = devices[default_in]
                print(f"[Active Mic Name]: {dev_info.get('name', 'Unknown')}")
            print("--- Available Input Microphones ---")
            for i, dev in enumerate(devices):
                if dev.get('max_input_channels', 0) > 0:
                    mark = " -> [ACTIVE]" if i == default_in else ""
                    print(f"  [{i}] {dev.get('name')} (inputs: {dev.get('max_input_channels')}){mark}")
            print("---------------------------------\n")
        except Exception as e:
            print(f"[LunaSTT] Mic diagnostic failed: {e}")

    def preprocess_audio(self, audio_float: np.ndarray) -> np.ndarray:
        """
        Clean, remove DC offset, and gracefully normalize peak audio signal.
        Requirements: DC offset removal & peak normalization within [-1.0, 1.0].
        """
        if len(audio_float) == 0:
            return audio_float
        
        # 1. Remove DC Offset (center around zero)
        audio_float = audio_float - np.mean(audio_float)
        
        # 2. Gentle Peak Normalization (target 0.95 peak without clipping distortion)
        peak = np.max(np.abs(audio_float))
        if peak > 0.001:
            audio_float = (audio_float / peak) * 0.95
            
        return audio_float

    def record_and_transcribe(self, timeout=10, phrase_limit=None, on_partial=None) -> str | None:
        """
        Record audio from mic using real-time Silero VAD to detect speech.
        Auto-stops recording ~800ms after the user stops speaking.
        """
        if not self.model:
            return None

        # Playback Guard Delay (Ensure 250ms quiet buffer after playback stops)
        time.sleep(0.25)

        audio_q = queue.Queue()
        try:
            if self.vad_model:
                self.vad_model.reset_states()
        except Exception:
            pass

        def audio_callback(indata, frames, time_info, status):
            if status:
                print(f"[LunaSTT] Recording status: {status}", file=sys.stderr)
            audio_q.put(indata.copy())

        stream = sd.InputStream(
            samplerate=self.sample_rate,
            blocksize=self.vad_chunk_size,
            channels=self.channels,
            dtype='int16',
            callback=audio_callback
        )

        recorded_chunks = []
        speech_started = False
        silence_counter = 0
        last_partial_chunk_count = 0
        # VAD timing constraints (1.5s post-speech silence cutoff — allows natural thinking pauses)
        max_silence_duration_after_speech = 1.5
        max_silence_chunks = int(max_silence_duration_after_speech / (self.vad_chunk_size / self.sample_rate))
        max_leading_chunks = int(3.0 / (self.vad_chunk_size / self.sample_rate)) # 3 seconds leading timeout
        max_total_chunks = int(timeout / (self.vad_chunk_size / self.sample_rate))

        rec_start_time = time.time()
        print(f"[LunaSTT] Recording started at {time.strftime('%H:%M:%S')} (Rate: {self.sample_rate}Hz, Mono)...")

        with stream:
            for _ in range(max_total_chunks):
                try:
                    chunk = audio_q.get(timeout=0.5)
                except queue.Empty:
                    break

                recorded_chunks.append(chunk)
                audio_float = chunk.flatten().astype(np.float32) / 32768.0
                
                is_speaking = False
                if self.vad_model:
                    with torch.no_grad():
                        for offset in range(0, len(audio_float), 512):
                            sub_chunk = audio_float[offset:offset+512]
                            if len(sub_chunk) == 512:
                                tensor_audio = torch.from_numpy(sub_chunk).unsqueeze(0)
                                try:
                                    speech_prob = self.vad_model(tensor_audio, self.sample_rate).item()
                                except Exception:
                                    speech_prob = 0.0
                                if speech_prob > 0.40:
                                    is_speaking = True
                                    break
                else:
                    rms = np.sqrt(np.mean(audio_float**2))
                    if rms > 0.015:
                        is_speaking = True

                if is_speaking:
                    if not speech_started:
                        speech_started = True
                        last_partial_time = time.time()
                    silence_counter = 0
                else:
                    silence_counter += 1

                # Live streaming partials
                if speech_started and (len(recorded_chunks) - last_partial_chunk_count >= 14) and (time.time() - last_partial_time >= 0.4):
                    last_partial_chunk_count = len(recorded_chunks)
                    last_partial_time = time.time()
                    try:
                        temp_audio = np.concatenate(recorded_chunks).flatten().astype(np.float32) / 32768.0
                        temp_audio = self.preprocess_audio(temp_audio)
                        segs, _ = self.model.transcribe(temp_audio, beam_size=1, temperature=0.0, language="en", vad_filter=True)
                        partial_text = " ".join(s.text for s in segs).strip()
                        if partial_text and len(partial_text) > 2:
                            if on_partial:
                                on_partial(partial_text)
                            else:
                                print(f"\r[Speaking] {partial_text}...", end="", flush=True)
                    except Exception:
                        pass

                if speech_started:
                    if silence_counter >= max_silence_chunks:
                        if not on_partial:
                            print("\r" + " " * 80 + "\r", end="", flush=True)
                        break
                else:
                    if silence_counter >= max_leading_chunks:
                        print("[LunaSTT] Recording stopped: Timeout (no speech detected).")
                        return None

        rec_duration = time.time() - rec_start_time
        print(f"[LunaSTT] Recording stopped (Duration: {rec_duration:.2f}s, Detected Silence Cutoff: {max_silence_duration_after_speech*1000:.0f}ms)")

        if not speech_started or not recorded_chunks:
            return None

        # 5. Extract PCM audio and save debug.wav
        raw_pcm_int16 = np.concatenate(recorded_chunks).flatten()
        save_debug_wav("debug.wav", raw_pcm_int16, sample_rate=self.sample_rate, channels=self.channels)

        # 6. Audio Preprocessing (DC offset removal & peak normalization)
        audio_full = raw_pcm_int16.astype(np.float32) / 32768.0
        audio_full = self.preprocess_audio(audio_full)

        # Calculate metrics
        rms_vol = float(np.sqrt(np.mean(audio_full**2)))
        peak_vol = float(np.max(np.abs(audio_full)))
        print(f"[LunaSTT Audio Metrics] RMS Volume: {rms_vol:.4f} | Peak Volume: {peak_vol:.4f} | Saved: debug.wav")

        # 7. Optimized Faster-Whisper Transcription with Luna Keyword Bias
        stt_start_time = time.time()
        try:
            segments, info = self.model.transcribe(
                audio_full,
                language="en",
                beam_size=5,
                best_of=5,
                temperature=0.0,
                vad_filter=True,
                initial_prompt="Luna, okay Luna, hey Luna, open, close, set",
                condition_on_previous_text=False
            )

            text = " ".join(seg.text for seg in segments).strip()
            stt_latency = time.time() - stt_start_time

            hallucinations = [
                "thank you", "thanks for watching", "subtitles by", "amara.org",
                "subscribe", "like and subscribe", "you", "the", "bye", "[music]",
                "[applause]", "[laughter]", "[silence]"
            ]
            clean_text_lower = text.lower().strip('.!?, ')
            if clean_text_lower in hallucinations or len(clean_text_lower) <= 1:
                print(f"[LunaSTT] Discarded noise hallucination: '{text}' (latency: {stt_latency:.2f}s)")
                return None

            if len(text) > 1:
                print(f"[LunaSTT] Final Transcript: '{text}' | Latency: {stt_latency:.2f}s | Lang: {info.language} ({info.language_probability:.2f})")
                return text
        except Exception as e:
            print(f"[LunaSTT] Transcription error: {e}", file=sys.stderr)
            
        return None

if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    print("=== LunaSTT Diagnostic Standalone Test ===")
    try:
        engine = LunaSTTEngine()
        dummy_audio = np.zeros(16000, dtype=np.float32)
        segments, info = engine.model.transcribe(dummy_audio, beam_size=1, temperature=0.0)
        list(segments)
        print("Ready! Listening for speech... (Press Ctrl+C to stop)\n")
        
        while True:
            text = engine.record_and_transcribe(timeout=15)
            if text:
                print(f"Recognized: {text}\n")
    except KeyboardInterrupt:
        print("\nStopped.")
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
