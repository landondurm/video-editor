import sys,subprocess,numpy as np,cv2
# usage: uv run --with numpy --with opencv-python-headless python3 workflows/gridframe.py <screen.mp4> out.jpg t1 t2 ... (screen seconds) → 2-column sheet of 1280x720 frames with a 50px grid
src=sys.argv[1]; out=sys.argv[2]; ts=[float(x) for x in sys.argv[3:]]
tiles=[]
for t in ts:
    b=subprocess.run(["ffmpeg","-v","error","-ss",f"{t}","-i",src,"-frames:v","1","-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True).stdout
    im=np.frombuffer(b,np.uint8).reshape(720,1280,3).copy()
    for x in range(0,1280,50):
        cv2.line(im,(x,0),(x,719),(0,0,255) if x%100==0 else (255,160,160),1)
        if x%100==0: cv2.putText(im,str(x),(x+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1)
    for y in range(0,720,50):
        cv2.line(im,(0,y),(1279,y),(0,0,255) if y%100==0 else (255,160,160),1)
        if y%100==0: cv2.putText(im,str(y),(2,y-2),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,0,255),1)
    cv2.putText(im,f"scr {t:.2f}",(1100,712),cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,0,255),2)
    tiles.append(im)
cv2.imwrite(out,np.vstack(tiles),[cv2.IMWRITE_JPEG_QUALITY,85])
