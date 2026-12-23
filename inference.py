"""Float32 inference for the three 12-layer RoBERTa-tokenized Longformers.
One global CLS token. Compute only real tokens, reading each projection on demand.
"""
import os, json, math, time, threading, struct
from pathlib import Path
from functools import lru_cache
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
import numpy as np
from tokenizers import Tokenizer

ROOT=Path(os.getenv('SIGNAL_MODELS',Path(__file__).parent/'models'))
FOLDERS={2:'longformer_2msg_full',5:'longformer_5msg_best',10:'longformer_10msg_best'}
lock=threading.Lock()

def available(k):
    path=ROOT/FOLDERS[k]
    return (path/'model.safetensors').exists() and (path/'tokenizer.json').exists()

@lru_cache(maxsize=3)
def checkpoint(k):
    folder=ROOT/FOLDERS[k]
    tokenizer=Tokenizer.from_file(str(folder/'tokenizer.json'))
    tokenizer.no_padding()
    tokenizer.enable_truncation(max_length=1024 if k==10 else 512)
    file=folder/'model.safetensors'
    with file.open('rb') as reader:
        size=struct.unpack('<Q',reader.read(8))[0]
        if size>2_000_000:raise ValueError('Invalid model header')
        header=json.loads(reader.read(size))
    def read(key):
        spec=header[key]
        if spec['dtype']!='F32':raise ValueError('Expected float32')
        return np.memmap(file,mode='r',dtype='<f4',shape=tuple(spec['shape']),offset=size+8+spec['data_offsets'][0])
    return tokenizer,read

def normalize(x,w,b):
    x=x-x.mean(axis=-1,keepdims=True)
    return (x/np.sqrt(np.mean(x*x,axis=-1,keepdims=True)+1e-5))*w+b

def softmax(x):
    x-=x.max(axis=-1,keepdims=True)
    np.exp(x,out=x)
    x/=x.sum(axis=-1,keepdims=True)
    return x

def gelu(x):
    # Evaluate the Gaussian CDF with a polynomial approximation to erf.
    z=np.abs(x)*np.float32(1/math.sqrt(2))
    t=1/(1+0.3275911*z)
    tail=(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-0.284496736)*t+0.254829592)*t*np.exp(-z*z)
    return 0.5*x*np.where(x<0,tail,2-tail)

def forward(k,text):
    tokenizer,read=checkpoint(k)
    ids=np.asarray(tokenizer.encode(text).ids)
    n=len(ids)
    def linear(x,key):return x@read(key+'.weight').T+read(key+'.bias')
    def norm(x,key):return normalize(x,read(key+'.weight'),read(key+'.bias'))
    def heads(x):return x.reshape(len(x),12,64).transpose(1,0,2)
    prefix='longformer.embeddings.'
    pos=np.cumsum(ids!=1)*(ids!=1)+1
    x=read(prefix+'word_embeddings.weight')[ids]+read(prefix+'token_type_embeddings.weight')[0]
    x+=read(prefix+'position_embeddings.weight')[pos]
    x=norm(x,prefix+'LayerNorm')
    for layer in range(12):
        prefix=f'longformer.encoder.layer.{layer}.'
        att=prefix+'attention.self.'
        q=heads(linear(x,att+'query'))/8
        keys=heads(linear(x,att+'key'))
        values=heads(linear(x,att+'value'))
        out=np.empty_like(q)
        for start in range(1,n,96):
            end=min(start+96,n)
            left=max(1,start-256)
            right=min(n,end+256)
            scores=np.empty((12,end-start,1+right-left),dtype='f')
            scores[:,:,:1]=q[:,start:end]@keys[:,:1].transpose(0,2,1)
            scores[:,:,1:]=q[:,start:end]@keys[:,left:right].transpose(0,2,1)
            outside=np.abs(np.arange(start,end)[:,None]-np.arange(left,right)[None,:])>256
            scores[:,:,1:][:,outside]=-np.inf
            weights=softmax(scores)
            out[:,start:end]=weights[:,:,:1]*values[:,:1]+weights[:,:,1:]@values[:,left:right]
        gq=heads(linear(x[:1],att+'query_global'))/8
        gk=heads(linear(x,att+'key_global'))
        gv=heads(linear(x,att+'value_global'))
        out[:,:1]=softmax(gq @ gk.transpose(0,2,1))@gv
        merged=out.transpose(1,0,2).reshape(n,768)
        x=norm(x+linear(merged,prefix+'attention.output.dense'),prefix+'attention.output.LayerNorm')
        for start in range(0,n,96):
            segment=x[start:start+96]
            inner=gelu(linear(segment,prefix+'intermediate.dense'))
            segment[:]=norm(segment+linear(inner,prefix+'output.dense'),prefix+'output.LayerNorm')
    logits=linear(np.tanh(linear(x[:1],'classifier.dense')),'classifier.out_proj')
    return float(softmax(logits)[0,1])

def predict(k,rows):
    if k not in FOLDERS or not 2<=len(rows)<=500 or any(type(r)!=list or len(r)!=2 or type(r[0])!=int or r[0] not in (0,1) or type(r[1])!=str or not 0<len(r[1])<=3000 for r in rows):
        raise ValueError('Invalid prefix')
    text='\n'.join(('victim' if role else 'attacker')+': '+line for role,line in rows)
    with lock:
        t=time.perf_counter()
        prob=forward(k,text)
        if not math.isfinite(prob):raise ValueError('Invalid prediction')
        return dict(k=k,prob=prob,ms=round(1000*(time.perf_counter()-t)),device='cpu')

