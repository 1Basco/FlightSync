"""Match a hand camera against action-camera audio, independent of image content."""
import av
import numpy as np


def sound(path,language="pt"):
    with av.open(str(path)) as media:
        if not media.streams.audio:
            raise ValueError(f"Stickcam matching needs audio on both cameras. No audio in {path.name}." if language=="en" else f"Stickcam precisa de áudio nas duas câmeras. Sem áudio em {path.name}.")
        sampler = av.AudioResampler(format="s16",layout="mono",rate=3000)
        chunks = [f.to_ndarray().ravel() for frame in media.decode(audio=0)
                  for f in sampler.resample(frame)]
    if not chunks:
        raise ValueError(f"Empty audio in {path.name}" if language=="en" else f"Áudio vazio em {path.name}")
    samples = np.concatenate(chunks)
    samples = samples[:len(samples)//50*50].reshape(-1,50).astype(float)
    energy = np.log1p(np.sqrt(np.mean(samples**2,axis=1)))
    return energy - np.convolve(energy,np.ones(31)/31,"same")[:len(energy)]


def match(a,b):
    n,m=len(a),len(b)
    minimum=max(600,min(n,m)//3)
    if min(n,m)<minimum:
        return None
    length=1 << (n+m-2).bit_length()
    cross=np.fft.irfft(np.fft.rfft(a,length)*np.fft.rfft(b[::-1],length),length)
    shifts=np.arange(minimum-m,n-minimum+1)
    x,y=np.maximum(shifts,0),np.maximum(-shifts,0)
    count=np.minimum(n-x,m-y)
    def energy(signal,start):
        sums=np.r_[0.,np.cumsum(signal**2)]
        return sums[start+count]-sums[start]
    scores=cross[shifts+m-1]/np.sqrt(energy(a,x)*energy(b,y)+1e-8)
    k=scores.argmax()
    lag=int(shifts[k])
    if scores[k]<.30 or scores[k]-scores[abs(shifts-lag)>30].max(initial=0)<.12:
        return None
    return dict(lag=lag,rate=1.0,score=float(scores[k]))
