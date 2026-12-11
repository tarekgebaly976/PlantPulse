# Original background music for the ads (synthesised, no samples): pad + pulse + arpeggio, 16.5 s, 44.1 kHz stereo.
import numpy as np, wave, sys
SR=44100; DUR=16.5; N=int(SR*DUR); t=np.arange(N)/SR
rng=np.random.default_rng(7)
def hz(m): return 440*2**((m-69)/12)
def env(n,a,r):
    e=np.ones(n); na=int(a*SR); nr=int(r*SR)
    if na: e[:na]=np.linspace(0,1,na)
    if nr: e[-nr:]*=np.linspace(1,0,nr)
    return e
def note(f,dur,a=.01,r=.1,h=(1,.4,.2,.1),det=0.0):
    n=int(dur*SR); x=np.arange(n)/SR
    y=sum(hk*np.sin(2*np.pi*f*(k+1)*x*(1+det)) for k,hk in enumerate(h))
    return y*env(n,a,r)
mix=np.zeros(N)
def put(sig,start,gain):
    i=int(start*SR); j=min(N,i+len(sig)); mix[i:j]+=gain*sig[:j-i]
# chords: (start,end, midi notes, arp?)
Am=[45,52,57,60,64]; F=[41,48,53,57,60]; C=[48,55,60,64,67]; Cadd=[48,55,60,64,67,74]
chords=[(0,4.6,Am,False),(4.6,8,F,False),(8,13.4,C,True),(13.4,16.5,Cadd,True)]
for s,e,notes,arp in chords:
    d=e-s+0.6
    for m in notes:
        for det in (-0.002,0.002):
            put(note(hz(m),d,a=.7,r=.8,h=(1,.25,.1),det=det),s,.05)
    if arp:
        seq=[notes[1],notes[2],notes[3],notes[2]+12,notes[3],notes[2]]
        k=0;x=s+0.15
        while x<e-.1:
            put(note(hz(seq[k%len(seq)]+12),.55,a=.004,r=.45,h=(1,.5,.25,.12)),x,.11);k+=1;x+=.25
# soft pulse (low sine thump) on every beat at 120 bpm, growing; light ticks from the solution beat
x=0.0
while x<DUR-.2:
    g=.18 if x<8 else .26
    th=np.sin(2*np.pi*(55+40*np.exp(-np.arange(int(.18*SR))/SR*40))*np.arange(int(.18*SR))/SR)*np.exp(-np.arange(int(.18*SR))/SR*22)
    put(th,x,g); x+=0.5
x=8.25
while x<13.3:
    tick=rng.standard_normal(int(.03*SR))*np.exp(-np.arange(int(.03*SR))/SR*140); put(tick,x,.05); x+=.5
# tension riser in beat 2 (soft noise swell)
n=int(3.4*SR); ns=rng.standard_normal(n); ns=np.convolve(ns,np.ones(40)/40,mode='same')*np.linspace(0,1,n)**2
put(ns,4.6,.35)
# stereo reverb-ish
ir=rng.standard_normal(int(1.2*SR))*np.exp(-np.arange(int(1.2*SR))/SR*4); ir/=np.abs(ir).sum()
def verb(x): return np.fft.irfft(np.fft.rfft(x,N+len(ir))*np.fft.rfft(ir,N+len(ir)))[:N]
wet=verb(mix)
L=mix*.8+wet*18*.3; R=np.roll(mix,60)*.8+np.roll(wet,150)*18*.3
st=np.stack([L,R],1)
st*=np.minimum(1,np.minimum(t/.5,(DUR-t)/1.6))[:,None]   # fade in / out
st*=10**(-22/20)/np.sqrt((st**2).mean())   # RMS -22 dBFS: room for a voice on top
assert np.abs(st).max()<0.95, "clipping"
pcm=(st*32767).astype('<i2')
with wave.open(sys.argv[1],'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('rms dBFS',20*np.log10(np.sqrt((st**2).mean())),'peak',20*np.log10(np.abs(st).max()))
