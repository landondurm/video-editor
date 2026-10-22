# /// script
# dependencies = ["numpy"]
# ///
import json, subprocess, sys, numpy as np
FPS=30
PUNCH={'brent-unsearchable-5641':['d','f','g'],'brent-unsearchable-5648':['i']}   # joins at 16.43/30.30/32.33 s and 31.30 s
OVR={('brent-unsearchable-5641','c'):{'in':32.0},             # only silence after 'located,' (31.945–32.045)
     ('brent-unsearchable-5641','e'):{'out':62.3},             # head turns from ~62.3
     ('brent-unsearchable-5641','f'):{'out':68.0667,'audio_tail':0.2333},  # blink 68.07, look-away 68.17; 'section.' ends 68.21 → L-cut
     ('brent-unsearchable-5641','g'):{'in':70.3},              # 0.233 s earlier picture to carry f's tail (silence until 70.64)
('brent-unsearchable-5648','j'):{'out':99.8667}}
def env(src):
    raw=subprocess.run(["ffmpeg","-v","error","-i",src,"-map","0:a:0","-ac","1","-ar","48000","-f","f32le","-"],capture_output=True).stdout
    x=np.frombuffer(raw,np.float32); n=240
    return 20*np.log10(np.sqrt((x[:len(x)//n*n].reshape(-1,n)**2).mean(1))+1e-9)
def build(job, clip, ext, picks, render):
    src=f"projects/{job}/conformed/{clip}{ext}"; e=env(src); room=np.percentile(e,5); thr=room+12
    ws=json.load(open(f"projects/{job}/transcript/words.json"))["clips"][0]["words"]
    def loud(t0,t1): i0,i1=int(t0/0.005),int(t1/0.005)+1; return float(e[max(0,i0):i1].max())
    P=[]; SP=-45.0                                   # speech threshold (speech peaks −22…−30 dB)
    def onset(t):                                     # measured acoustic onset near a word start
        i=int((t-0.30)/0.005); j=int((t+0.10)/0.005); seg=e[i:j]
        k=np.argmax(seg>SP) if (seg>SP).any() else int(0.3/0.005); return (i+k)*0.005
    def offset(t):
        i=int((t-0.10)/0.005); j=int((t+0.35)/0.005); seg=e[i:j]
        above=np.where(seg>SP)[0]; return (i+(above[-1]+1 if len(above) else 20))*0.005
    for pid,w0,w1,pre,post,text in picks:
        a=next(w for w in ws if abs(w["start"]-w0)<0.02); b=next(w for w in ws if abs(w["end"]-w1)<0.02)
        on=onset(a["start"]); off=offset(b["end"])
        tin=np.floor((on-pre)*FPS)/FPS; tout=np.ceil((off+post)*FPS)/FPS
        li=loud(tin-0.01,tin+0.01); lo=loud(tout-0.01,tout+0.01)
        ok = li<SP-5 and lo<SP-5
        P.append({"id":pid,"clip":clip,"in":round(float(tin),4),"out":round(float(tout),4),"text":text})
        print(f"{pid:4s} {tin:7.3f}→{tout:7.3f} ({tout-tin:5.2f}s) speech {on:6.3f}–{off:6.3f} (whisper {a['start']:.2f}–{b['end']:.2f})  edges {li:5.1f}/{lo:5.1f} dB {'✓' if ok else '⚠'}  {text[:40]}")
    for p in P:                                       # measured overrides (see NOTES.md)
        o=OVR.get((job,p["id"]),{}); p.update(o)
        if o: print(f"  override {p['id']}: {o}")
    V=sys.argv[2] if len(sys.argv)>2 else "A"; name="pieces.json"
    if V=="addressB":                                 # 5641 only: keep "where you're located" via a splice in
        assert job.endswith("5641")                   # connected speech (30.835 s energy dip), 30 ms crossfade
        c=next(p for p in P if p["id"]=="c"); c.update({"in":30.8333,"xfade_in_max":0.015,
            "text":"where you're located, and more importantly, what are you building or what is it that you want to build?"})
        next(p for p in P if p["id"]=="b")["xfade_out_max"]=0.015
        name="pieces.addressB.json"
    if V=="B":                                        # deliberate ~5 % punch-in at the joins where hands pop in/out
        for pid in PUNCH[job]: next(p for p in P if p["id"]==pid)["punch"]=0.05
        name="pieces.B.json"
    tot=sum(round((p['out']-p['in'])*FPS) for p in P)
    print(f"{job}: {len(P)} pieces, {tot} frames = {tot/FPS:.2f}s")
    out={"render":render,"pieces":P}
    if V=="B": out={"variant":"B",**out}
    json.dump(out,open(f"projects/{job}/v2/{name}","w"),indent=2); print("→",name)
R=dict(source_dir="conformed", source_ext=".mov", fps="30", out_w=1920, out_h=1080, framing="lock", base_zoom=1.08, pulse=0.03, pulse_rate=0.015,
       center_tol=0.02, xfade_speech_db=20, voice_limiter=True, black=0.03, contrast=1.08, pivot=0.48, shoulder=0.90, saturation=1.0, warm=1.5, shadow_neutral=0.7, grain=0.0)   # grain OFF, final (Skool re-encodes; grain becomes compression noise)
J=sys.argv[1]
if J=="5641":
    build("brent-unsearchable-5641","IMG_5641",".mov",[
     ("a",6.68,14.29,0.10,0.55,"Hey, welcome to Unsearchable. You found it. It's not searchable, but you still found it. What I want you to do next is the following."),
     ("b",24.86,27.76,0.10,0.55,"Introduce yourself in the comments below. Put your name,"),
     ("c",32.10,36.08,0.03,0.40,"and more importantly, what are you building or what is it that you want to build?"),
     ("d",40.82,45.06,0.10,0.55,"And most importantly, one thing that you're stuck on right now."),
     ("e",53.57,62.04,0.10,0.55,"Your action? Post that introduction in the comments. Then I want you to check out the freebies I've got for you. I'm giving them away. They're amazing."),
     ("f",66.16,68.24,0.10,0.10,"It's just above in the Founder Perks section."),
     ("g",70.63,75.32,0.10,0.55,"They're free programs, hundreds of thousands of dollars worth of free stuff. Go check it out right now.")],
     {**R,"base_zoom":1.105,"pulse":0.025,"max_move":0.052,"headroom":"max","face_x":0.36,"eye_line":0.284,"edge_objects":{"IMG_5641":{"box":[0,160],"mode":"exclude"}}})
else:
    build("brent-unsearchable-5648","IMG_5648",".mov",[
     ("a",2.83,4.86,0.10,0.55,"Day two, learn from my mistakes first."),
     ("b",15.24,16.98,0.10,0.55,"Open the Built the Hard Way course."),
     ("c",21.32,23.44,0.10,0.55,"And read my club strategy story."),
     ("d",28.53,32.91,0.10,0.55,"It's how I slept on the beach for several days just to land one, one client."),
     ("e",35.85,41.13,0.10,0.85,"And then built that company up to $12 million in sales and 24 staff members. Then I sold it."),
     ("f",43.41,48.37,0.10,0.55,"But not before I lost $500,000 and one of my best friends in the process."),
     ("g",51.55,53.37,0.10,0.85,"All because I did it on a handshake."),
     ("h",57.00,59.26,0.10,0.55,"But like I said, then I sold it all."),
     ("i",62.78,70.56,0.10,0.55,"Every single expensive, very expensive lesson is in there for you. I've already paid the price, so you don't have to. That's Unsearchable."),
     ("j",89.32,99.41,0.10,0.50,"Here's your action. Comment on the welcome post and post the one thing, the one lesson that hit you the hardest. And why.")],
     {**R,"face_x":0.43,"eye_line":0.305})
