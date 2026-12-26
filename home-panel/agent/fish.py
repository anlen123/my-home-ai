"""Single-threaded caller for the fixed-shape yu01 ONNX graph on Android ARM64."""
import array
import ctypes as c
from pathlib import Path

ROOT = Path(__file__).resolve().parent
V, I, P, Z = c.c_void_p, c.c_int, c.c_char_p, c.c_size_t
# Stable OrtApi v17 function-table slots, onnxruntime_c_api.h.
rt = c.CDLL(str(ROOT/'melo/libonnxruntime.so'))
rt.OrtGetApiBase.restype = c.POINTER(V)
api = c.CFUNCTYPE(c.POINTER(V), c.c_uint32)(rt.OrtGetApiBase()[0])(17)
if not api:
    raise RuntimeError('ORT 17 required')


def call(slot, types, *args):
    status = c.CFUNCTYPE(V, *types)(api[slot])(*args)
    if status:
        message = c.CFUNCTYPE(P,V)(api[2])(status).decode(errors='replace')
        c.CFUNCTYPE(None,V)(api[93])(status)
        raise RuntimeError(message)


class Converter:
    def __init__(self):
        self.env, self.session, self.memory = V(), V(), V()
        opts = V()
        call(3,(I,P,V),3,b'fish',c.byref(self.env))
        call(10,(V,),c.byref(opts))
        try:
            call(17,(V,),opts)  # no memory pattern or arena on the tablet
            call(19,(V,),opts)
            for slot, value in [(23,99),(24,4),(25,1)]:
                call(slot,(V,I),opts,value)
            call(7,(V,P,V,V),self.env,bytes(ROOT/'fish3.onnx'),opts,c.byref(self.session))
        finally:
            c.CFUNCTYPE(None,V)(api[100])(opts)
        call(69,(I,I,V),0,0,c.byref(self.memory))

    def block(self, samples):
        if samples.typecode!='f' or len(samples)!=48000:
            raise ValueError('Expected 3s mono f32 at 16k')
        out = array.array('f',[0])*120000
        src, dst = V(), V()
        try:
            for data, tensor in [(samples,src),(out,dst)]:
                shape = c.c_int64(len(data))
                call(49,(V,V,Z,V,Z,I,V),self.memory,data.buffer_info()[0],len(data)*4,c.byref(shape),1,1,c.byref(tensor))
            call(9,(V,V,V,V,Z,V,Z,V),self.session,None,(P*1)(b'pcm'),c.byref(src),1,(P*1)(b'voice'),1,c.byref(dst))
            return out
        finally:
            for tensor in (src,dst):
                if tensor.value:c.CFUNCTYPE(None,V)(api[96])(tensor)


def convert(net, mono):
    gain=.85/max(.01,max(map(abs,mono)))
    mono=array.array('f',(x*gain for x in mono))
    start=0;result=array.array('f');overlap=480
    while start<len(mono):
        end=min(start+43200,len(mono))
        if end<len(mono):
            # Cut near a quiet sound instead of the middle of a syllable.
            end=min(range(end-6400,end+1,160), key=lambda i:sum(map(abs,mono[i-160:i+160])))
        lo=max(0,start-2400);hi=min(len(mono),end+2400)
        block=array.array('f',[0])*48000
        pad=2400-(start-lo);block[pad:pad+hi-lo]=mono[lo:hi]
        y=net.block(block)[6000:6000+(end-start)*5//2]
        if result:
            size=overlap*5//2
            for i in range(size):
                t=i/size;result[i-size]=result[i-size]*(1-t)+y[i]*t
            result.extend(y[size:])
        else: result.extend(y)
        if end==len(mono):break
        start=end-overlap
    if max(map(abs,result))<.01:raise ValueError('No speech')
    return result


if __name__=='__main__':
    import time,sys,resource
    start=time.monotonic();net=Converter();print('load',time.monotonic()-start,flush=True)
    samples=array.array('f',Path(sys.argv[1]).read_bytes())
    for _ in range(2):
        start=time.monotonic();out=net.block(samples)
        print('convert',time.monotonic()-start,'peak',max(map(abs,out)),'maxrss',resource.getrusage(0).ru_maxrss,flush=True)
    Path('out.f32').write_bytes(out.tobytes())
