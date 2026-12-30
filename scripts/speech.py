"""Offline analysis only. No edit, export, network or draft operations."""
import shutil
import re
import os
from pathlib import Path
import time
import numpy as np

SR = 16000

def decode(path):
    import subprocess
    if not Path(path).is_file():
        raise FileNotFoundError(path)
    ff=os.environ.get('RENOVATION_FFMPEG') or shutil.which('ffmpeg')
    if not ff:
        apps=Path.home()/'AppData/Local/JianyingPro/Apps'
        ini=apps/'Configure.ini'
        ver=re.search(r'(?m)^current_version=([0-9.]+)\s*$',ini.read_text('utf8',errors='replace')) if ini.is_file() else None
        if not ver or not (apps/ver[1]/'ffmpeg.exe').is_file():
            raise FileNotFoundError("请设置 RENOVATION_FFMPEG")
        ff=str(apps/ver[1]/'ffmpeg.exe')
    raw=subprocess.check_output([ff,'-nostdin','-v','error','-i',str(Path(path).resolve()),
        '-map','0:a:0','-ar','16000','-ac','1','-f','s16le','-'],creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    audio=np.frombuffer(raw,'<i2').astype('float32')/32768
    if not audio.size:
        raise ValueError("No audio")
    return audio

def regions(audio,silence=160,pad=110):
    from faster_whisper.vad import get_speech_timestamps
    spans = get_speech_timestamps(audio, min_silence_duration_ms=silence,
                                  speech_pad_ms=pad, max_speech_duration_s=18)
    return [(s["start"], s["end"]) for s in spans]

def engine(kind, root, threads=4):
    root = Path(root)
    if kind == 'para':
        import sherpa_onnx
        model = sherpa_onnx.OfflineRecognizer.from_paraformer(
            paraformer=str(root/'model.int8.onnx'), tokens=str(root/'tokens.txt'),
            num_threads=threads, provider='cpu')
        def recognize(x):
            stream = model.create_stream()
            stream.accept_waveform(SR,x)
            model.decode_stream(stream)
            r = stream.result
            return r.text.strip(), []
    elif kind == 'fw':
        from faster_whisper import WhisperModel
        if not (root/'tokenizer.json').is_file():
            raise ValueError('Missing local tokenizer')
        model = WhisperModel(str(root), device='cpu', compute_type='int8',
                             cpu_threads=threads, local_files_only=True)
        def recognize(x):
            parts, _ = model.transcribe(x, language='zh', beam_size=1, temperature=0,
                        word_timestamps=True, condition_on_previous_text=False, vad_filter=False)
            parts = list(parts)
            words = [[w.start,w.end,w.word,w.probability] for s in parts for w in (s.words or [])]
            return ''.join(p.text for p in parts).strip(), words
    else:
        raise ValueError('Unknown engine')
    return recognize

def transcribe(audio,recognize,spans=None,silence=160,pad=110):
    started=time.perf_counter()
    if spans is None:spans=regions(audio,silence,pad)
    vad_elapsed=time.perf_counter()-started
    results=[]
    for i,(a,b) in enumerate(spans):
        if not 0<=a<b<=len(audio):raise ValueError('分析区间超出音轨')
        text,words=recognize(audio[a:b])
        results.append(dict(id=i+1,start=a/SR,end=b/SR,text=text,
            words=[[round(a/SR+x,4),round(a/SR+y,4),t,round(p,4)] for x,y,t,p in words]))
    return dict(seconds=len(audio)/SR,vadSeconds=vad_elapsed,
                analyzeSeconds=time.perf_counter()-started,segments=results)
