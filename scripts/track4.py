"""Measure upright talking-head source intervals. No identity recognition."""
from vision4 import *
import subprocess as sp

class Tracker:
    def __init__(self,hands=True):
        model=checked('face_detection_yunet_2023mar.onnx','8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4')
        self.face=cv2.FaceDetectorYN.create(model,'',(360,640),.72,.3,500)
        self.hand=None
        if hands:
            import mediapipe as mp
            self.mp=mp
            v=mp.tasks.vision
            self.hand=v.HandLandmarker.create_from_options(v.HandLandmarkerOptions(
                base_options=mp.tasks.BaseOptions(model_asset_path=checked('hand.task','fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1')),num_hands=2))
    def measure(self,bgr):
        _,faces=self.face.detect(bgr)
        count=0 if faces is None else len(faces)
        r=dict(count=count,hands=[])
        if count==1:
            a=faces[0].astype(float)*3
            x,y,w,h=a[:4]
            r.update(box=[x,y,x+w,y+h],eyes=((a[4:6]+a[6:8])/2).tolist(),score=float(faces[0][-1]))
        if self.hand:
            img=self.mp.Image(image_format=self.mp.ImageFormat.SRGB,data=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
            for pts in self.hand.detect(img).hand_landmarks:
                p=np.array([[q.x*1080,q.y*1920] for q in pts])
                r['hands'].append(dict(box=[*p.min(0),*p.max(0)],tip=p[8].tolist()))
        return r
    def scan(self,path,startUs,frames,hz=5,observer=None):
        if startUs<0 or frames<=0 or hz not in (5,10,30):raise ValueError('需 30fps 时间线有效区间')
        path=Path(path).resolve()
        cmd=[binary('ffmpeg'),'-v','error','-nostdin','-ss',f'{startUs/1e6:.6f}','-i',str(path),
             '-an','-vf','fps=30,scale=360:640:force_original_aspect_ratio=increase,crop=360:640,setsar=1',
             '-frames:v',str(frames),'-pix_fmt','bgr24','-f','rawvideo','-']
        rows=[]
        with sp.Popen(cmd,stdout=sp.PIPE,creationflags=HIDE) as p:
            for f in range(frames):
                b=p.stdout.read(691200)
                if len(b)!=691200:raise ValueError('素材不足')
                if f%(30//hz) and f!=frames-1:continue
                im=np.frombuffer(b,np.uint8).reshape(640,360,3)
                r=self.measure(im)
                rows.append(dict(frame=f,us=startUs+round(f*1e6/30),**r))
                if observer:observer(f,im,rows[-1])
            if p.wait():raise ValueError('解码失败')
        return dict(path=str(path),startUs=startUs,frames=frames,hz=hz,handsEnabled=bool(self.hand),rows=rows)
    def close(self):
        if self.hand:self.hand.close()

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source')
    ap.add_argument('out')
    ap.add_argument('--start-us',type=int,default=0)
    ap.add_argument('--frames',type=int,required=True)
    ap.add_argument('--hz',type=int,default=5)
    ap.add_argument('--face-only',action='store_true')
    a=ap.parse_args()
    t=Tracker(not a.face_only)
    try:save(a.out,t.scan(a.source,a.start_us,a.frames,a.hz))
    finally:t.close()

