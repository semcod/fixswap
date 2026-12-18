"""Bounded native userspace codecs, never changes kernel settings."""
import ctypes as C
from ctypes.util import find_library

def native_codecs():
    out=[]; missing=[]
    for name in ('lz4','zstd'):
        try:
            lib=C.CDLL(find_library(name) or {'lz4':'liblz4.so.1','zstd':'libzstd.so.1'}[name])
            if name=='lz4':
                bound=lib.LZ4_compressBound; bound.argtypes=[C.c_int]; bound.restype=C.c_int
                enc=lib.LZ4_compress_default; dec=lib.LZ4_decompress_safe
                for f in (enc,dec): f.argtypes=[C.c_void_p,C.c_void_p,C.c_int,C.c_int]; f.restype=C.c_int
                def encode(data,bound=bound,enc=enc):
                    buf=C.create_string_buffer(bound(len(data))); n=enc(data,buf,len(data),len(buf))
                    if n<=0: raise ValueError('LZ4 encode failed')
                    return buf.raw[:n]
                def decode(data,size,dec=dec):
                    buf=C.create_string_buffer(size); n=dec(data,buf,len(data),size)
                    if n!=size: raise ValueError('LZ4 decode failed')
                    return buf.raw
            else:
                bound=lib.ZSTD_compressBound; bound.argtypes=[C.c_size_t]; bound.restype=C.c_size_t
                enc=lib.ZSTD_compress; enc.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_int]; enc.restype=C.c_size_t
                dec=lib.ZSTD_decompress; dec.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t]; dec.restype=C.c_size_t
                err=lib.ZSTD_isError; err.argtypes=[C.c_size_t]; err.restype=C.c_uint
                def encode(data,bound=bound,enc=enc,err=err):
                    buf=C.create_string_buffer(bound(len(data))); n=enc(buf,len(buf),data,len(data),1)
                    if err(n) or n>len(buf): raise ValueError('ZSTD encode failed')
                    return buf.raw[:n]
                def decode(data,size,dec=dec,err=err):
                    buf=C.create_string_buffer(size); n=dec(buf,size,data,len(data))
                    if err(n) or n!=size: raise ValueError('ZSTD decode failed')
                    return buf.raw
            out.append((name,encode,decode))
        except (OSError,AttributeError): missing.append(name)
    return out,missing
