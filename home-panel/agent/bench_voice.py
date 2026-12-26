"""Benchmark synthetic prompts through the local worker; no playback or persistent data."""
import socket, time, io, wave
from pathlib import Path
for kind,phrase in [('fish','你好，今天过得怎么样？'),('base','地球绕太阳公转一周大约需要三百六十五天。'),('fish','地球绕太阳公转一周大约需要三百六十五天。'),('fish','地球绕太阳公转一周大约需要三百六十五天。'),('fish','天空为什么是蓝色的？'),('fish','地球绕太阳公转一周'),('fish','大约需要三百六十五天。')]:
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(45)
        s.connect(str(Path(__file__).resolve().parent/'melo.sock'))
        start=time.monotonic();s.sendall(f'{kind}:{phrase}\n'.encode())
        data=s.makefile('rb').read()
        with wave.open(io.BytesIO(data)) as wav:
            print(kind,len(phrase),wav.getframerate(),round(wav.getnframes()/wav.getframerate(),2),'elapsed',round(time.monotonic()-start,3),flush=True)
