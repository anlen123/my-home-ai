"""Local SenseVoice int8, Android arm64 sherpa-onnx 1.12.20 C API."""
import array
import ctypes as c
import json
import os
from pathlib import Path
import socket
import struct
import sys
import time
import wave

root = Path(__file__).resolve().parent
os.chdir(root / 'sense')
os.umask(0o077)
P, I, F, V = c.c_char_p, c.c_int32, c.c_float, c.c_void_p


class Model(c.Structure):
    _fields_ = [('unused_models', V*11), ('tokens', P), ('threads', I), ('debug', I),
                ('provider', P), ('model_type', P), ('unit', P), ('bpe', P), ('telespeech', P),
                ('sense', P), ('language', P), ('itn', I), ('other_models', V*15)]


class Config(c.Structure):
    _fields_ = [('rate', I), ('features', I), ('model', Model), ('lm', P), ('scale', F),
                ('method', P), ('paths', I), ('hotwords', P), ('score', F), ('rules', P),
                ('fars', P), ('blank', F), ('homophones', V*3)]


assert Model.sense.offset == 144 and Config.method.offset == 312
ort = c.CDLL('../melo/libonnxruntime.so', mode=c.RTLD_GLOBAL)
lib = c.CDLL('../melo/libsherpa-onnx-c-api.so')


def api(name, ret, *args):
    fn = getattr(lib, 'SherpaOnnx'+name)
    fn.argtypes, fn.restype = args, ret
    return fn


model = Model(tokens=b'tokens.txt', threads=3, provider=b'cpu', sense=b'model.int8.onnx', language=b'zh', itn=1)
config = Config(16000, 80, model, method=b'greedy_search', paths=4)
engine = api('CreateOfflineRecognizer', V, c.POINTER(Config))(c.byref(config))
if not engine:
    raise ValueError('SenseVoice unavailable')
create = api('CreateOfflineStream', V, V)
accept = api('AcceptWaveformOffline', None, V, I, c.POINTER(F), I)
decode = api('DecodeOfflineStream', None, V, V)
get_json = api('GetOfflineStreamResultAsJson', V, V)
release = api('DestroyOfflineStreamResultJson', None, V)
close = api('DestroyOfflineStream', None, V)


def transcribe(data, rate=16000):
    stream = create(engine)
    try:
        samples = array.array('f', (x/32768 for x in array.array('h', data)))
        accept(stream, rate, (F*len(samples)).from_buffer(samples), len(samples))
        decode(engine, stream)
        ptr = get_json(stream)
        if not ptr:
            raise ValueError('No recognition result')
        try:
            return json.loads(c.string_at(ptr))['text'].strip()
        finally:
            release(ptr)
    finally:
        close(stream)


if len(sys.argv)>1:
    for path in sys.argv[1:]:
        with wave.open(path) as wav:
            assert wav.getnchannels()==1 and wav.getsampwidth()==2
            start=time.monotonic()
            print(transcribe(wav.readframes(wav.getnframes()), wav.getframerate()), round(time.monotonic()-start, 3))
else:
    path = root/'sense.sock'
    with socket.socket(socket.AF_UNIX) as server:
        path.unlink(missing_ok=True)
        server.bind(str(path))
        server.listen(2)
        while True:
            conn, _ = server.accept()
            with conn:
                try:
                    conn.settimeout(8)
                    with conn.makefile('rb') as f:
                        n, = struct.unpack('!I', f.read(4))
                        if 3200 <= n <= 512000 and n%2==0:
                            pcm=f.read(n)
                            if len(pcm)==n:
                                conn.sendall(json.dumps({'text':transcribe(pcm)}).encode())
                except (ValueError, OSError, struct.error):
                    pass
