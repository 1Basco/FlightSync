from layouts import SIZES, MODES, geometry
"""Side-by-side FCPXML timelines, no media copies."""
from pathlib import Path
from functools import lru_cache
from fractions import Fraction
import re
import av
import json
import xml.etree.ElementTree as ET

add = ET.SubElement


def timecode(text, rate):
    """Seconds of the first frame from an embedded "HH:MM:SS:FF" timecode.

    Cameras such as GoPro store a time-of-day timecode. Resolve links FCPXML clips
    through it, so asset and clip start times must include it."""
    found = re.fullmatch(r"(\d+):(\d+):(\d+)([:;.,])(\d+)", (text or "").strip())
    if not found or not rate:
        return Fraction(0)
    h, m, s, separator, f = found.groups()
    h, m, s, f = map(int, (h, m, s, f))
    rate = Fraction(str(rate))
    nominal = round(rate)
    frames = ((h*60+m)*60+s)*nominal+f
    if separator in ";," and nominal in (30, 60):
        minutes = h*60+m
        frames -= nominal//15*(minutes-minutes//10)
    return frames/rate


@lru_cache(None)
def probe(path):
    with av.open(str(path)) as source:
        v=source.streams.video[0]
        duration = v.duration*v.time_base if v.duration else Fraction(source.duration,av.time_base)
        rate = v.average_rate or v.guessed_rate
        tags = [v.metadata.get("timecode"), *(s.metadata.get("timecode") for s in source.streams),
                source.metadata.get("timecode")]
        video=dict(width=v.width,height=v.height,duration=str(duration),
                   r_frame_rate=str(rate),
                   timecode=str(timecode(next((t for t in tags if t), None), rate)))
        audio=None
        if source.streams.audio:
            a=source.streams.audio[0]
            audio=dict(channels=a.channels,sample_rate=str(a.rate))
        return video,audio


def time(frames):
    return str(Fraction(frames,60))+"s"


def segments(first,last,skip,rate,fps=60,limit=None):
    """Yield continuous runs of normal-speed source frames on the 60 fps timeline.

    Timeline frame t should show the source at (skip+t)*rate sixtieths of a second.
    Each run starts on a source frame (fps may be 30, 29.97, 59.94...) and plays at
    normal speed; a new run starts once it is more than half a source frame off.
    Source frames stay within 0..limit-1, holding the first or last frame if needed."""
    fps = Fraction(fps)
    half = 30/fps
    while first < last:
        start = max(0,round((skip+first)*rate*fps/60))
        if limit is not None:
            start = min(start,limit-1)
        base = start*60/fps
        stop = last if limit is None else min(last,first+int(limit*60/fps-base))
        end = first+1
        while end < stop and abs(float(base+end-first)-(skip+end)*rate) <= half+1e-9:
            end += 1
        yield first,start,end-first
        first = end


def write(folder, jobs, name, mode, ratio, language="pt"):
    xml = ET.Element("fcpxml",version="1.9")
    resources = add(xml,"resources")
    w,h=SIZES[ratio]
    add(resources,"format",id="r1",width=str(w),height=str(h),frameDuration="1/60s")
    project = add(add(add(xml,"library"),"event",name="FlightSync"),"project",name=name)
    total = sum(job["frames"] for job in jobs)+60*(len(jobs)-1)
    seq = add(project,"sequence",format="r1",duration=time(total),tcStart="0s",
              tcFormat="NDF",audioLayout="stereo",audioRate="48k")
    spine = add(seq,"spine")
    refs = {}
    cursor = 0
    for index,job in enumerate(jobs):
        if index:
            add(spine,"gap",name="Interval" if language=="en" else "Intervalo",offset=time(cursor),start="0s",duration="1s")
            cursor += 60
        length = job["frames"]
        primary = []
        for lane,role in enumerate(("HD","DVR"),1):
            track = job["tracks"][role]
            rate = (track.get("fit") or {}).get("rate",1)
            skip, pos = track["skip"],0
            for path in track["files"]:
                video,audio = probe(path)
                fps = Fraction(video["r_frame_rate"])
                tc = Fraction(video.get("timecode","0"))
                seconds = Fraction(video["duration"])
                source_duration = str(seconds)+"s"
                available = int(float(seconds)*60/rate)
                if skip>=available:
                    skip -= available
                    continue
                if path not in refs:
                    fmt = f"r{len(refs)*2+2}"
                    refs[path] = f"r{len(refs)*2+3}"
                    add(resources,"format",id=fmt,width=str(video["width"]),height=str(video["height"]),
                        frameDuration=str(1/Fraction(video["r_frame_rate"]))+"s")
                    asset = add(resources,"asset",id=refs[path],name=Path(path).name,
                                start=str(tc)+"s",duration=source_duration,hasVideo="1",format=fmt)
                    if audio:
                        asset.attrib.update(hasAudio="1",audioSources="1",audioChannels=str(audio["channels"]),
                                            audioRate=audio["sample_rate"])
                    add(asset,"media-rep",kind="original-media",src=Path(path).as_uri())
                count = min(length-pos,available-skip)
                if count<=0:
                    break
                # Attach DVR clips to the action camera, without timeMap.
                # Represent clock drift as single-frame trims at normal speed.
                clips = []
                if lane == 1:
                    # Start on a source frame; the DVR absorbs the rounding (late = HD
                    # sixtieths shown ahead of the analysed position).
                    origin = round(Fraction(skip,60)*fps)/fps
                    late = float(origin*60-skip)
                    clip = add(spine,"asset-clip",ref=refs[path],name=Path(path).name,
                               offset=time(cursor+pos),start=str(tc+origin)+"s",duration=time(count))
                    primary.append((pos,pos+count,tc+origin,late,clip))
                    clips.append(clip)
                else:
                    for begin,end,origin,late,parent in primary:
                        first,last = max(begin,pos),min(end,pos+count)
                        frames = int(seconds*fps)
                        for at,source,nframes in segments(first,last,skip-pos+late,rate,fps,frames):
                            # Connected clip offsets are in the parent's source time.
                            offset = origin + Fraction(at-begin,60)
                            clips.append(add(parent,"asset-clip",ref=refs[path],name=Path(path).name,
                                             lane="1",offset=str(offset)+"s",start=str(tc+source/fps)+"s",
                                             duration=time(nframes)))
                for clip in clips:
                    placement = geometry(mode,ratio,lane,video)
                    if placement:
                        x,y,scale=placement
                        add(clip,"adjust-conform",type="fit")
                        add(clip,"adjust-transform",position=f"{x:.8f} {y:.8f}",
                            scale=f"{scale:.9f} {scale:.9f}")
                    if lane==2 and audio:
                        add(clip,"adjust-volume",amount="-96dB")
                pos += count
                skip = 0
                if pos==length:
                    break
            if pos<length-1:
                raise ValueError(f"{role}: missing {length-pos} frames" if language=="en" else f"{role}: faltam {length-pos} quadros")
        cursor += length
    ET.indent(xml)
    output = folder/(name+".fcpxml")
    output.write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n'+ET.tostring(xml,encoding="utf-8"))
    print(output)


def projects(folder,jobs,mode="PiP",ratio="1:1",camera="DVR",language="pt"):
    pairs = [dict(j) for j in jobs if "DVR" in j["tracks"]]
    for j in pairs:
        for role in ("HD","DVR"):
            t=j["tracks"][role]
            speed=(t.get("fit") or {}).get("rate",1)
            limit=sum(int(float(Fraction(probe(path)[0]["duration"]))*60/speed) for path in t["files"])
            if speed != 1:
                limit -= 1
            j["frames"]=min(j["frames"],limit-t["skip"])
    for layout in (MODES if mode=="Todos" else [mode]):
        label = "Side_by_Side" if language=="en" and layout=="Lado a lado" else MODES[layout]
        suffix=f"{label}_{ratio.replace(':','x')}_{camera}"
        write(folder,pairs,"FPV_"+suffix,layout,ratio,language)
        for j in pairs:
            (folder/j["folder"]).mkdir(exist_ok=True)
            write(folder/j["folder"],[j],j["folder"]+"_"+suffix,layout,ratio,language)
