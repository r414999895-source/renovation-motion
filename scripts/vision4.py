"""Private CPU inference runtime. No network or media mutation."""
import sys,os,json,argparse
from pathlib import Path
from render_cache import binary,digest,probe,HIDE
BASE=Path.home()/'.codex'
MODELS=Path(os.getenv('RENOVATION_VISION',BASE/'renovation-vision-v44'))
sys.path.extend(map(str,[BASE/'renovation-cv-v43',BASE/'renovation-asr-v42/packages',MODELS/'mp']))
import numpy as np
import cv2
cv2.setNumThreads(2)

def load(path):
    return json.loads(Path(path).read_text('utf-8-sig'))
def save(out,data):
    with Path(out).open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
def checked(name,sha):
    p=MODELS/name
    if digest(p)!=sha:raise ValueError('模型校验失败 '+name)
    return str(p)

