import sys, numpy as np
from scipy.io import wavfile
r, a = wavfile.read(sys.argv[1]); r, b = wavfile.read(sys.argv[2])
a = a/32768; b = b/32768
print("len", len(a), len(b), "identical:", np.array_equal(a, b))
def rms(x): return 20*np.log10(np.sqrt(np.mean(x**2))+1e-12)
for t0,t1 in [(0.5,1.5),(2.5,4.5),(5.5,7.5),(8.5,10.5),(11.2,12.5),(12.5,13)]:
    i0,i1 = int(t0*r), int(t1*r)
    print(f"{t0:5}-{t1:5}s  in L {rms(a[i0:i1,0]):7.2f}  out L {rms(b[i0:i1,0]):7.2f}  out R {rms(b[i0:i1,1]):7.2f}  side {rms((b[i0:i1,0]-b[i0:i1,1])/2):7.2f}")
