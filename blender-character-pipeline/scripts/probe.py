"""Read evaluated Blender geometry without saving the scene. Run with blender -b."""
import argparse, hashlib, json, math, sys
from pathlib import Path
import bpy
import numpy as np

def parse():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--out",required=True,type=Path)
    a.add_argument("--frame",required=True,type=int)
    a.add_argument("--walk",type=int,nargs=2,metavar=("START","END"))
    a.add_argument("--soles",nargs=2,metavar=("LEFT","RIGHT"))
    a.add_argument("--forward",choices=("X","Y","-X","-Y"))
    a.add_argument("--contacts",help="comma-separated landing frame:side pairs, e.g. 26:L,42:R")
    a.add_argument("--floor",type=float,default=0.)
    a.add_argument("--track", action="append", default=[], help="object origin in world space")
    a.add_argument("--span",type=int,nargs=2,metavar=("START","END"))
    x=a.parse_args(sys.argv[sys.argv.index("--")+1:])
    if bool(x.span)!=bool(x.track) or len(x.track)!=len(set(x.track)):
        a.error("Use distinct tracked objects and supply both --track and --span.")
    if x.out.exists() or x.out.is_symlink():
        a.error("Output already exists, choose another report.")
    opts=(x.walk,x.soles,x.forward,x.contacts)
    if any(opts) and not all(opts):
        a.error("Need walk range, soles, forward and contacts together.")
    return x

def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):
            h.update(chunk)
    return h.hexdigest()

def coords(o,graph):
    e=o.evaluated_get(graph)
    m=e.to_mesh()
    try:
        a=np.empty(len(m.vertices)*3,dtype=np.float32)
        m.vertices.foreach_get("co",a)
        w=np.asarray(e.matrix_world)
        q=a.reshape(-1,3)@w[:3,:3].T+w[:3,3]
        if not np.isfinite(q).all():
            raise ValueError("Non-finite geometry: "+o.name)
        return q,len(m.polygons)
    finally:
        e.to_mesh_clear()

def rig(o,graph):
    e=o.evaluated_get(graph)
    return {p.name:[list(e.matrix_world@pt) for pt in (p.head,p.tail)] for p in e.pose.bones}

def walk(x,s,g):
    lo,hi=x.walk
    events=[(int(a),b) for a,b in (v.split(":") for v in x.contacts.split(","))]
    if (not s.frame_start<=lo<hi<=s.frame_end or len(set(x.soles))!=2 or
        len(events)<2 or events[0][0]!=lo or events[-1][0]>=hi or
        any(side not in ("L","R") for _,side in events) or
        any(t>=u or a==b for (t,a),(u,b) in zip(events,events[1:]))):
        raise ValueError("Invalid straight walk or alternating contact schedule")
    axis="XY".index(x.forward[-1])
    sign=-1 if x.forward.startswith("-") else 1
    feet=[]
    for t in range(2*lo,2*hi+1):
        s.frame_set(t//2,subframe=(t%2)/2)
        pair=[]
        for name in x.soles:
            q,_=coords(s.objects[name],g)
            pair.append([sign*q[:,axis].mean(),q[:,1-axis].mean(),q[:,2].min()-x.floor])
        feet.append(pair)
    a=np.asarray(feet)
    rows=[]
    for (f,k),(n,_) in zip(events,events[1:]+[(hi,"")]):
        i="LR".index(k)
        segment=a[(f-lo)*2:(n-lo)*2+1]
        track=segment[:,i,:2]
        rows.append(dict(frame=f,side=k,lead=float(track[0,0]-segment[0,1-i,0]),
             contact_z=float(segment[0,i,2]),swing_peak=float(segment[:,1-i,2].max()),
             drift_xy=float(np.linalg.norm(track-track[0],axis=1).max())))
    return dict(steps=rows,minimum_z=float(a[:,:,2].min()),
        lateral=float(np.abs(a[:,:,1]-a[0,:,1]).max()),samples=len(feet))

def main():
    x=parse()
    s=bpy.context.scene
    p=Path(bpy.data.filepath)
    if not p.is_file() or not s.frame_start<=x.frame<=s.frame_end:
        raise ValueError("Need a saved model and an in-range frame")
    source=sha(p)
    s.frame_set(x.frame)
    g=bpy.context.evaluated_depsgraph_get()
    data=dict(sha256=source,scene=s.name,frame=x.frame,blender=bpy.app.version_string,
        fps=s.render.fps/s.render.fps_base,range=[s.frame_start,s.frame_end],
        packed_images=sum(bool(i.packed_file) for i in bpy.data.images),
        geometry={},rigs={})
    for o in s.objects:
        if o.type=="ARMATURE":
            data["rigs"][o.name]=rig(o,g)
        elif o.type in {"MESH","CURVE"}:
            q,faces=coords(o,g)
            entry=dict(vertices=len(q),faces=faces,hidden_render=o.hide_render,
                xyz_sha256=hashlib.sha256(np.rint(q*1e5).astype("<i8").tobytes()).hexdigest())
            if len(q):
                entry["bounds"]=[q.min(axis=0).tolist(),q.max(axis=0).tolist()]
            data["geometry"][o.name]=entry
    if x.track:
        start,end=x.span
        if not s.frame_start<=start<=end<=s.frame_end:
            raise ValueError("Tracking span outside scene")
        targets={name:s.objects[name] for name in x.track}
        tracks={name:[] for name in targets}
        for f in range(start,end+1):
            s.frame_set(f)
            for name,o in targets.items():
                tracks[name].append(list(o.evaluated_get(g).matrix_world.translation))
        data["tracking"]={"span":x.span,"origins_xyz":tracks}
    if x.walk:
        data["walk"]=walk(x,s,g)
        data["parameters"]={k:v for k,v in vars(x).items() if k!="out"}
    if sha(p)!=source:
        raise RuntimeError("Input changed during inspection")
    report=json.dumps(data,ensure_ascii=False,indent=1,allow_nan=False)
    with x.out.open("x",encoding="utf8") as f:
        f.write(report)
    print("REPORT",x.out,len(data["geometry"]),data.get("walk",""))
main()
