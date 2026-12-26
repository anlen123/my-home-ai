"""Android arm64 Termux worker. sherpa-onnx C ABI v1.12.20 only."""
import ctypes as c
from functools import lru_cache
import io
import os
import re
import socket
import sys
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT / 'melo')
os.umask(0o077)
P, F, I = c.c_char_p, c.c_float, c.c_int32


class Vits(c.Structure):
    _fields_ = [('model', P), ('lexicon', P), ('tokens', P), ('data_dir', P), ('noise', F), ('noise_w', F), ('length', F), ('dictionary', P)]


class Model(c.Structure):
    # Unused, zero-initialized matcha, kokoro, kitten and zipvoice structures.
    _fields_ = [('vits', Vits), ('threads', I), ('debug', I), ('provider', P), ('matcha', c.c_uint64 * 7), ('kokoro', c.c_uint64 * 8), ('kitten', c.c_uint64 * 5), ('zipvoice', c.c_uint64 * 8)]


class Config(c.Structure):
    _fields_ = [('model', Model), ('rules', P), ('sentences', I), ('fars', P), ('silence', F)]


class Audio(c.Structure):
    _fields_ = [('samples', c.POINTER(F)), ('n', I), ('rate', I)]


assert Config.rules.offset == 296
runtime = c.CDLL('./libonnxruntime.so', mode=c.RTLD_GLOBAL)
lib = c.CDLL('./libsherpa-onnx-c-api.so')
create = lib.SherpaOnnxCreateOfflineTts
create.argtypes, create.restype = [c.POINTER(Config)], c.c_void_p
generate = lib.SherpaOnnxOfflineTtsGenerate
generate.argtypes, generate.restype = [c.c_void_p, P, I, F], c.POINTER(Audio)
release = lib.SherpaOnnxDestroyOfflineTtsGeneratedAudio
release.argtypes, release.restype = [c.POINTER(Audio)], None
engine = None
converter = None


class Resampled(c.Structure):
    _fields_ = [('samples', c.POINTER(F)), ('n', I)]


def resample(a):
    create_filter = lib.SherpaOnnxCreateLinearResampler
    create_filter.argtypes, create_filter.restype = [I,I,F,I], c.c_void_p
    apply_filter = lib.SherpaOnnxLinearResamplerResample
    apply_filter.argtypes, apply_filter.restype = [c.c_void_p,c.POINTER(F),I,I], c.POINTER(Resampled)
    handle = create_filter(a.rate,16000,7300,6)
    if not handle:
        raise ValueError('No resampler')
    try:
        out = apply_filter(handle,a.samples,a.n,1)
        if not out:
            raise ValueError('No output')
        try:
            return out.contents.samples[:out.contents.n]
        finally:
            lib.SherpaOnnxLinearResamplerResampleFree(out)
    finally:
        lib.SherpaOnnxDestroyLinearResampler(c.c_void_p(handle))


@lru_cache(maxsize=12)
def render(text, fish=False):
    global engine, converter
    if not engine:
        vits = Vits(b'model.onnx', b'lexicon.txt', b'tokens.txt', None, .55, .64, 1, None)
        config = Config(Model(vits, 3, 0, b'cpu'), b'date.fst,phone.fst,number.fst,new_heteronym.fst', 1, None, .85)
        engine = create(c.byref(config))
        if not engine:
            raise ValueError('Melo initialization failed')
    text = re.sub(r'[*_#`~]', '', text).replace('°C', '度').replace('℃', '度').replace('°', '度')
    text = re.sub(r'(\d+(?:\.\d+)?)%', r'百分之\1', text)
    # Synthesize closer to the final talking speed to avoid an extra 3s conversion block.
    audio = generate(engine, text.encode(), 0, 1.15 if fish else .98)
    if not audio:
        raise ValueError('Empty speech')
    try:
        a = audio.contents
        if a.n < 1 or not 8000 <= a.rate <= 48000:
            raise ValueError('Invalid speech')
        import array
        samples, rate = a.samples[:a.n], a.rate
        if fish:
            try:
                from fish import Converter, convert
                if converter is None:
                    converter = Converter()
                samples, rate = convert(converter,resample(a)), 40000
            except (OSError, ValueError, ImportError, RuntimeError):
                pass  # Keep the original waveform if the optional voice cannot load.
        gain = 26000 / max(.05, max(map(abs, samples)))
        pcm = array.array('h', (int(x * gain) for x in samples))
        output = io.BytesIO()
        with wave.open(output, 'wb') as wav:
            wav.setparams((1, 2, rate, 0, 'NONE', 'NONE'))
            wav.writeframes(pcm)
        return output.getvalue()
    finally:
        release(audio)


def serve():
    path = ROOT / 'melo.sock'
    with socket.socket(socket.AF_UNIX) as server:
        path.unlink(missing_ok=True)
        server.bind(str(path))
        server.listen(3)
        # Initialize both models before the first user turn; never play this audio.
        if (ROOT/'fish3.onnx').is_file():
            try:
                render('你好。',fish=True)
            except (ValueError,RuntimeError):
                pass
        while True:
            conn, _ = server.accept()
            with conn:
                try:
                    conn.settimeout(10)
                    data = conn.makefile('rb').readline(1024).decode().strip()
                    kind, marker, text = data.partition(':')
                    if not marker or kind not in {'fish','base'}:
                        kind, text = 'base', data
                    if text and len(text) <= 100:
                        conn.sendall(render(text, fish=kind=='fish'))
                except (OSError, ValueError):
                    continue


if __name__ == '__main__':
    if '--check' in sys.argv:
        for t in ('你好，我是小岛。今天成都多云，出门记得添件衣服。', '主卧现在是二十三点五度，客厅有两盏灯亮着。'):
            start = time.monotonic()
            data = render(t)
            print(len(data),round(time.monotonic()-start,2),flush=True)
    else:
        serve()
