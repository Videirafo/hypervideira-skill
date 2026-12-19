"""CTC forced-path decoder; accepts externally produced acoustic logits.

No model is installed or invoked. Frame boundaries are model-grid estimates.
"""
import math

def align(logits, targets, blank, frame_seconds=.02):
    import numpy as np
    a=np.asarray(logits,dtype=np.float64)
    if a.ndim!=2 or not 1<=a.shape[0]<=1500 or not 2<=a.shape[1]<=1024 or not np.isfinite(a).all():raise ValueError("Invalid acoustic scores")
    T,V=a.shape
    if type(blank) is not int or not 0<=blank<V or not isinstance(targets,list) or not 1<=len(targets)<=300 or any(type(t) is not int or not 0<=t<V or t==blank for t in targets):raise ValueError("Invalid phoneme sequence")
    if not math.isfinite(frame_seconds) or not .005<=frame_seconds<=.1:raise ValueError("Invalid acoustic stride")
    if len(targets)+sum(x==y for x,y in zip(targets,targets[1:]))>T:raise ValueError("Impossible alignment")
    logp=a-a.max(axis=1,keepdims=True)
    logp-=np.log(np.exp(logp).sum(axis=1,keepdims=True))
    states=[blank]
    for t in targets:states.extend((t,blank))
    S=len(states);back=np.full((T,S),-1,dtype=np.int16);prev=np.full(S,-np.inf);prev[0]=logp[0,blank];prev[1]=logp[0,states[1]]
    for f in range(1,T):
        nxt=np.full(S,-np.inf)
        for j,t in enumerate(states):
            choices=[(prev[j],j)]
            if j:choices.append((prev[j-1],j-1))
            if j>=2 and t!=blank and t!=states[j-2]:choices.append((prev[j-2],j-2))
            val,k=max(choices)
            if np.isfinite(val):nxt[j]=val+logp[f,t];back[f,j]=k
        prev=nxt
    j=max((S-1,S-2),key=lambda k:prev[k])
    if not np.isfinite(prev[j]):raise ValueError("No valid CTC path")
    path=[j]
    for f in range(T-1,0,-1):
        j=int(back[f,j])
        if j<0:raise ValueError("Broken CTC path")
        path.append(j)
    path.reverse();out=[]
    for i,t in enumerate(targets):
        indices=[f for f,j in enumerate(path) if j==2*i+1]
        if not indices:raise ValueError("Missing phoneme")
        out.append({"token_id":t,"start":round(indices[0]*frame_seconds,5),"end":round((indices[-1]+1)*frame_seconds,5),"mean_posterior":round(float(np.exp(logp[indices,t]).mean()),5)})
    return {"phones":out,"method":"ctc_forced_path","model_inference_verified":False,"review_required":True,"publication_authorized":False}
