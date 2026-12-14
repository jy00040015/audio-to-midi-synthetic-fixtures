#!/usr/bin/env python3
"""Generate deterministic, synthetic WAV/MIDI pairs for transcription QA."""
from __future__ import annotations
import csv
import json
import math
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "fixtures"
SAMPLES = [
    {"id":"single-a4", "sr":44100, "wave":"sine", "notes":[(69,0.0,1.0)], "description":"Single sustained A4; pitch and onset baseline."},
    {"id":"chromatic-c4-c5", "sr":44100, "wave":"sine", "notes":[(n,i*0.35,0.28) for i,n in enumerate(range(60,73))], "description":"Ascending chromatic octave; semitone tracking."},
    {"id":"major-triad", "sr":44100, "wave":"sine", "notes":[(60,0.0,1.4),(64,0.0,1.4),(67,0.0,1.4)], "description":"Simultaneous C major triad; basic polyphony."},
    {"id":"two-notes-with-rest", "sr":44100, "wave":"sine", "notes":[(60,0.0,0.45),(64,0.95,0.45)], "description":"Two notes separated by silence; rest and timing."},
    {"id":"short-long-short", "sr":48000, "wave":"sine", "notes":[(60,0.0,0.16),(62,0.3,0.62),(64,1.05,0.16)], "description":"Contrasting note lengths; duration estimation."},
    {"id":"low-high-register", "sr":48000, "wave":"sine", "notes":[(36,0.0,0.7),(84,0.9,0.7)], "description":"C2 and C6; register coverage."},
    {"id":"repeated-articulation", "sr":44100, "wave":"sine", "notes":[(69,0.0,0.18),(69,0.28,0.18),(69,0.56,0.18),(69,0.84,0.18)], "description":"Repeated same pitch with gaps; note re-articulation."},
    {"id":"harmonic-rich-e4", "sr":44100, "wave":"harmonics", "notes":[(64,0.0,1.0)], "description":"E4 fundamental with harmonics; timbre robustness."},
    {"id":"overlapping-interval", "sr":48000, "wave":"sine", "notes":[(60,0.0,1.1),(67,0.35,0.9)], "description":"Overlapping C4 and G4; polyphonic onset and offset."},
    {"id":"silence-only", "sr":44100, "wave":"silence", "notes":[], "description":"Digital silence; false-positive control."},
    {"id":"scale-with-gaps", "sr":48000, "wave":"sine", "notes":[(60,0.0,0.25),(62,0.42,0.25),(64,0.84,0.25),(65,1.26,0.25),(67,1.68,0.25)], "description":"C major fragment with regular rests; pitch and onset tracking."},
    {"id":"detuned-a4", "sr":44100, "wave":"sine-detuned", "detune_cents":20, "notes":[(69,0.0,1.0)], "description":"A4 shifted upward by 20 cents; pitch tolerance sensitivity."},
]

def vlq(n: int) -> bytes:
    n = max(0, int(n)); buf = [n & 0x7f]; n >>= 7
    while n:
        buf.insert(0, (n & 0x7f) | 0x80); n >>= 7
    return bytes(buf)

def midi_bytes(notes: list[tuple[int,float,float]]) -> bytes:
    # 480 ticks/quarter at 120 BPM => 960 ticks/second.
    events = [(0, 0, b'\xff\x51\x03\x07\xa1\x20')]
    for pitch, start, duration in notes:
        on, off = round(start*960), round((start+duration)*960)
        events.append((on, 2, bytes((0x90, pitch, 96))))
        events.append((off, 1, bytes((0x80, pitch, 0))))
    events.sort(key=lambda x:(x[0],x[1]))
    track=bytearray(); prev=0
    for tick, _, data in events:
        track += vlq(tick-prev) + data; prev=tick
    track += b'\x00\xff\x2f\x00'
    return b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(track))+track

def render(samples: list[float], path: Path, sr: int) -> None:
    peak=max((abs(x) for x in samples),default=0.0)
    scale=0.85/peak if peak>0.85 else 1.0
    pcm=bytearray()
    for x in samples:
        v=max(-1.0,min(1.0,x*scale)); pcm += struct.pack('<h',round(v*32767))
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm)

OUT.mkdir(exist_ok=True)
manifest=[]
for case in SAMPLES:
    sr=case['sr']; notes=case['notes']
    duration=max([1.2]+[s+d for _,s,d in notes])+0.2
    count=round(duration*sr); samples=[0.0]*count
    for pitch,start,length in notes:
        midi_hz=440.0*2**((pitch-69)/12)
        if case['wave']=='sine-detuned': midi_hz*=2**(case['detune_cents']/1200)
        begin=round(start*sr); end=min(count,round((start+length)*sr)); n=end-begin
        attack=max(1,round(0.008*sr)); release=max(1,round(0.025*sr))
        for i in range(n):
            env=min(1.0,i/attack,(n-i)/release)
            t=i/sr
            if case['wave']=='silence': sample=0.0
            elif case['wave']=='harmonics': sample=sum(math.sin(2*math.pi*midi_hz*k*t)/k for k in (1,2,3,4)) / sum(1/k for k in (1,2,3,4))
            else: sample=math.sin(2*math.pi*midi_hz*t)
            samples[begin+i] += 0.22*env*sample
    wav=OUT/(case['id']+'.wav'); mid=OUT/(case['id']+'.mid')
    render(samples,wav,sr); mid.write_bytes(midi_bytes(notes))
    manifest.append({"id":case['id'],"audio_file":"fixtures/"+wav.name,"midi_file":"fixtures/"+mid.name,"sample_rate_hz":sr,"channels":1,"encoding":"PCM 16-bit little-endian","synthesis":case['wave'],"duration_seconds":round(duration,3),"note_events":json.dumps([{"midi_note":p,"start_seconds":s,"duration_seconds":d} for p,s,d in notes],separators=(',',':')),"description":case['description']})
with (ROOT/'manifest.csv').open('w',newline='',encoding='utf-8') as f:
    writer=csv.DictWriter(f,fieldnames=list(manifest[0])); writer.writeheader(); writer.writerows(manifest)
print(f"Generated {len(manifest)} WAV/MIDI pairs in {OUT}")
