import sys, json
from faster_whisper import WhisperModel
src, out = sys.argv[1], sys.argv[2]
m = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4)
import wave, numpy as np
wf=wave.open(src); audio=np.frombuffer(wf.readframes(wf.getnframes()),dtype=np.int16).astype(np.float32)/32768.0
segs, info = m.transcribe(audio, word_timestamps=True, vad_filter=True, beam_size=1)
res=[]
with open(out.replace(".json",".txt"),"w") as tf:
  for s in segs:
    res.append({"start":s.start,"end":s.end,"text":s.text.strip(),"words":[{"s":w.start,"e":w.end,"w":w.word} for w in s.words]})
    tf.write(f"{int(s.start//60)}:{s.start%60:04.1f} {s.text.strip()}\n"); tf.flush()
json.dump(res, open(out,"w"))
