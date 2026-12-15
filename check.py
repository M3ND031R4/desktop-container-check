"""Observe a named test process in Docker Desktop. Only designed for a clean CI VM."""
import base64
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time
import unicodedata

LABEL = "sample-check-318"
EXPECTED = b"sum=8\n"
HOME = Path.home()
def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def cmd(*args, raw=False, timeout=20):
    result = sp.run(args, stdout=sp.PIPE, stderr=sp.PIPE, timeout=timeout)
    if result.returncode:
        error = result.stderr.decode(errors="replace")
        if "permission denied" in error.lower():
            raise RuntimeError("access refused: " + args[0])
        raise RuntimeError(f"{args[0]} {args[1]} returned {result.returncode}")
    return result.stdout if raw else result.stdout.decode().strip()

def docker(*args, **opts):
    return cmd("docker", "--context", "desktop-linux", *args, **opts)

def report(label, obj):
    print(label, json.dumps(obj, sort_keys=True, ensure_ascii=True), flush=True)

def norm(x):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", x).lower())

def frame():
    from PIL import ImageGrab
    img = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    pic = img.resize((img.width * 2, img.height * 2))
    out = io.BytesIO()
    pic.save(out, format="PNG")
    data = sp.run(["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "11", "tsv"],
                  input=out.getvalue(), capture_output=True, timeout=18, check=True).stdout.decode()
    rows = []
    for r in csv.DictReader(io.StringIO(data), delimiter="\t", quoting=csv.QUOTE_NONE):
        if r.get("level") != "5" or not r.get("text") or not norm(r["text"]):
            continue
        x,y,w,h = (int(r[k]) // 2 for k in ("left","top","width","height"))
        rows.append((norm(r["text"]), x,y,x+w+1,y+h+1))
    return img, rows

def matching(rows, name):
    key = norm(name)
    hits = []
    for i, cell in enumerate(rows):
        text,x,y,r,b = cell
        if text == key:
            hits.append(cell)
            continue
        if not key.startswith(text):
            continue
        for piece in rows[i+1:i+6]:
            if abs(y-piece[2]) > 8 or not -3 <= piece[1]-r < 24:
                break
            text += piece[0]
            r = piece[3]
            b = max(b,piece[4])
            if text == key:
                hits.append((key,x,y,r,b))
                break
            if not key.startswith(text):
                break
    return hits

def has(rows, name):
    return bool(matching(rows, name))

def clip(img, box):
    # Only a positively recognized word is retained. No full screen leaves memory.
    _, x, y, r, b = box
    require(2 <= r-x <= 320 and 3 <= b-y <= 54, "unexpected word size")
    im = img.crop((x,y,r,b)).convert("L")
    data = io.BytesIO()
    im.save(data, format="PNG")
    return {"word":box[0], "bounds":box[1:], "png":base64.b64encode(data.getvalue()).decode("ascii")}

def click(rows, *choices):
    # No keystrokes. Only use an unambiguous visible word on the current desktop.
    for option in choices:
        hits = matching(rows,option)
        if len(hits) != 1:
            continue
        _,x,y,r,b = hits[0]
        cmd("xdotool","mousemove",str((x+r)//2),str((y+b)//2))
        cmd("xdotool","click","1")
        print("VISIBLE_CONTROL",norm(option),flush=True)
        time.sleep(2)
        return True
    return False

def signals(rows):
    words="docker desktop agreement subscription service accept decline finish recommended settings welcome continue skip account sign signin email personal work linux running engine containers images volumes builds extensions dashboard error failed kubernetes stopped starting running stop created exited search settings learning later close start confirm update virtual machine login resource unsupported terms try survey use quit apply restart".split()
    return sorted(set(x[0] for x in rows)&set(words))

DENIAL=re.compile(r"permission denied|access denied|\beacces\b|operation not permitted",re.I)
MARKS=("/dev/kvm","/dev/dri","/dev/net/tun","/dev/fuse","/sys/","/proc/","/var/lib/",
       "/etc/","/opt/","/tmp/","/home/","/run/user/","/run/docker.sock","/run/","/var/run/",
       "/usr/local/bin","/usr/bin/","docker.sock","desktop.sock","docker-desktop","engine",
       "logind","systemd","journal","session","bus","dconf","gsettings","kernel","sysctl","socket",
       "mount","namespace","vhost","vsock","keyring","keychain","credentials","iptables",
       "cache","tmp","config","pid","display","x11","xauthority","qemu","kvm","apparmor","sandbox",
       "gpu","electron","symlink","sudo","chown","chmod","audit","polkit","seccomp","crashpad",
       "proxy","desktop-linux","backend","gui","port","settings","machine","update","extension",
       "debug","warn","info","error","fatal","read","stat","listen","dial","open","connect",
       "write","mkdir","create","start","bind","fetch","check","file","memory","network","init",
       "probe","boot","external","host","devices","libvirt","vmnet","daemon","env","stop","dns")
def access_findings(source,data):
    results=[]
    for line in data.lower().splitlines():
        if DENIAL.search(line):
            results.append(dict(source=source,tags=[x for x in MARKS if x in line]))
    return results

def stop_on_denial(parts):
    cases=[r for source,data in parts for r in access_findings(source,data)]
    if cases:
        report("REFUSAL_CLASSES",cases[:12])
        raise RuntimeError("access refusal, check component and device")

def check_startup():
    # Expose only error categories, never general app logs or session details.
    p=HOME/"desktop.log"
    s=p.read_text(errors="replace")[-10000:].lower() if p.exists() else ""
    stop_on_denial([("launcher",s)])
    errors=[x for x in ("permission denied","access denied","no usable sandbox","sandbox is not running","fatal:","failed to launch","missing x server","could not connect to display","cannot open display","trace/breakpoint trap") if x in s]
    if errors:
        report("STARTUP_SIGNAL",errors)
        raise RuntimeError("interrupted by desktop startup error")

def inspect_session(i,img):
    def run(*a):
        return sp.run(a,capture_output=True,text=True,timeout=10).stdout.strip()
    status=run("systemctl","--user","is-active","docker-desktop")
    processes=run("ps","-u",str(os.getuid()),"-o","comm=")
    app=run("xdotool","search","--onlyvisible","--name","[Dd]ocker")
    log=run("journalctl","--user","-u","docker-desktop","-n","80","--no-pager").lower()
    parts=[("journal",log),("launcher",(HOME/"desktop.log").read_text(errors="replace")[-4096:].lower())]
    signals=["permission denied","access denied","missing","agreement","accept","starting","running","error","kvm","display","wayland","x11","library","socket","failed","sandbox","not found","dbus","segmentation fault","qemu","failed to start","xdg","service agreement","subscription","service manager","cannot connect","no space","not running","d-bus","systemd","daemon","systray","terminating","fatal","gui","uncaught","crash","renderer","gpu","memory","egl","license","missing x server","cannot open display","unix socket","user namespace","userns","not accepted","aborted","init process","refused","timeout","exited","locked","not supported"]
    appfiles=HOME/".docker/desktop/log/host"
    for file in appfiles.glob("*.log"):
        if re.search("desktop|frontend|backend|gui|electron",file.name,re.I):
            with file.open("rb") as fp:
                fp.seek(max(0,file.stat().st_size-18000))
                source=re.search("frontend|backend|gui|electron|desktop",file.name,re.I).group().lower()
                parts.append((source,fp.read().decode(errors="replace").lower()))
    log="\n".join(data for _,data in parts)
    sig=[w for w in signals if w in log]
    issues=[z for z in log.splitlines() if any(w in z for w in ("failed","fatal","error","cannot","exited","exception"))]
    hints=sorted(set(re.findall(r"\b(?:enoent|econnrefused|eperm|enospc|eacces|enoexec|econnreset|[a-z0-9_.-]+\.so\.?[\d.]*|0x[0-9a-f]{4,8}|[a-z]+error|xauthority|xdisplay|egl|dbus|systemd|libgtk|display|x11|qemu|glx|gpu|wayland|sandbox|zygote|renderer|gsettings|dconf|electron|crashpad|file|bus|memory|license|terms|subscription|xdg|unsupported|kvm|backend|gui|failed|shutdown|pipe|connect|connection|exited|startup|killed)\b"," ".join(issues))))
    report("OBSERVED_ERRORS",hints)
    report("SESSION_STATE",dict(frame=i,service=status,signals=sig,windows=len(app.splitlines()),
          pixels=img.getextrema(),mate="mate-session" in processes,marco="marco" in processes,
          electron="Docker Desktop" in processes,backend="com.docker" in processes,
          sock=(HOME/".docker/desktop/docker.sock").exists()))
    stop_on_denial(parts)
    require(not ({"permission denied","access denied"} & set(sig)), "access refusal")
    require(status!="failed","service failed")
    if i>=10 and status=="inactive" and not app:
        raise RuntimeError("Service inactive and window unavailable")

def ready():
    agreed=False
    did=set()
    last=None
    for i in range(40):
        check_startup()
        img,rows=frame()
        if i in (0,4,10,19,31,39): inspect_session(i,img)
        sig=signals(rows)
        if sig!=last:
            report("DESKTOP_VIEW",sig);last=sig
        if has(rows,"accept") and has(rows,"agreement") and has(rows,"docker") and has(rows,"subscription") and not agreed:
            require(os.environ.get("TEST_AGREEMENT")=="accepted", "manual consent absent")
            agreed=click([r for r in rows if r[2]>=img.height*0.48],"Accept")
            continue
        if not agreed:
            time.sleep(2)
            continue
        if (has(rows,"welcome") or has(rows,"sign") or has(rows,"account") or has(rows,"personal")) and "skip" not in did:
            if click(rows,"Skip for now","Continue without signing in","Skip"):
                did.add("skip")
                continue
        if has(rows,"finish") and has(rows,"recommended") and has(rows,"settings") and "finish" not in did:
            if click(rows,"Finish"):
                did.add("finish")
                continue
        if has(rows,"containers") and has(rows,"images"):
            if "containers" not in did:
                left=[r for r in rows if r[1]<img.width*0.32]
                if click(left,"Containers"):
                    did.add("containers")
                    continue
            if (HOME/".docker/desktop/docker.sock").exists():
                ver=sp.run(["docker","--context","desktop-linux","info","--format","{{.OperatingSystem}}|{{.ServerVersion}}"],
                           capture_output=True, text=True, timeout=45)
                if "permission denied" in ver.stderr.lower():
                    raise RuntimeError("desktop context permission denied")
                if not ver.returncode and ver.stdout.startswith("Docker Desktop|"):
                    return ver.stdout.strip()
        time.sleep(2)
    raise RuntimeError("no confirmed Desktop window with a Desktop engine")

def state(cid, image, status):
    x=json.loads(docker("container","inspect",cid))[0]
    require(x["Id"]==cid and x["Image"]==image and x["Name"]=="/"+LABEL,"identity")
    require(x["State"]["Status"]==status, "process state")
    require(x["HostConfig"]["NetworkMode"]=="none", "network")
    return x["State"]

def visible(cid,image,status):
    aliases={"created":["created"],"running":["running"],"exited":["exited","exited0","stopped"]}
    for i in range(12):
        img,rows=frame()
        if i in (0,4,11):
            report("DESKTOP_STATE",{"expected":status,"words":signals(rows),"name_found":has(rows,LABEL),
                                     "id_found":has(rows,cid[:12])})
        for name in matching(rows,LABEL):
            same=[c for c in rows if abs((c[2]+c[4])-(name[2]+name[4]))<=46]
            marker=next((c for c in same if c[0] in aliases[status]),None)
            if not marker or not has(rows,"containers"):
                continue
            current=state(cid,image,status)
            idbox=next((c for c in same if c[0]==cid[:12]),None)
            crops=[clip(img,name),clip(img,marker)]
            if idbox:
                crops.append(clip(img,idbox))
            report("DESKTOP_ROW",dict(status=status,name=LABEL,id=cid,image=image,
                   screen_sha256=sha(img.tobytes()),matches=crops,exit=current["ExitCode"]))
            return
        time.sleep(1)
    raise RuntimeError("container name and state not observed in one row: "+status)

def verify(data,original,cid,image,final):
    require(re.fullmatch(r"[0-9a-f]{64}",cid) and re.fullmatch(r"sha256:[0-9a-f]{64}",image),"identifiers")
    require(final["Status"]=="exited" and final["ExitCode"]==0 and not final["Running"],"exit")
    require(data==EXPECTED and original==EXPECTED, "output")
    return sha(data)

def test():
    cid="a"*64
    image="sha256:"+"b"*64
    state0={"Status":"exited","ExitCode":0,"Running":False}
    valid=[EXPECTED,EXPECTED,cid,image,state0]
    verify(*valid)
    invalid=[(0,b"sum=9\n"),(1,b"sum=8\r\n"),(2,cid[:12]),(3,cid),(4,dict(state0,ExitCode=1)),(4,dict(state0,Running=True))]
    for i,value in invalid:
        bad=valid.copy();bad[i]=value
        try: verify(*bad)
        except RuntimeError: continue
        raise AssertionError(i)
    require(matching([("sample",1,1,60,18),("check",65,1,100,18),("318",103,1,124,18)],LABEL),"words")
    require(not matching([("sample",1,1,60,18),("check318",65,80,100,98)],LABEL),"different rows")
    fields=access_findings("sample","warn cannot open /dev/kvm: permission denied\nprivate text")
    require(fields==[dict(source="sample",tags=["/dev/kvm","kvm","warn","open"])],"classification")
    require(not access_findings("sample","starting normally"),"no denial")
    report("COMPARATOR",dict(negative=len(invalid)+2,positive=3,expected=sha(EXPECTED)))

def main():
    test()
    engine=ready()
    print("ENGINE",engine,flush=True)
    require(not docker("ps","-aq"),"expected isolated context")
    image=docker("image","import","local.tar","sample-check:local",timeout=60)
    require(re.fullmatch(r"sha256:[0-9a-f]{64}",image),"import digest")
    cid=docker("create","--name",LABEL,"--network","none","--cap-drop","ALL",
               "--security-opt","no-new-privileges:true","--pull","never",image,"/probe")
    require(re.fullmatch(r"[0-9a-f]{64}",cid),"container id")
    visible(cid,image,"created")
    require(docker("start",cid)==cid,"start")
    visible(cid,image,"running")
    docker("exec",cid,"/probe","finish")
    require(docker("wait",cid)=="0","completion")
    visible(cid,image,"exited")
    final=state(cid,image,"exited")
    docker("cp",cid+":/result.txt","recovered.txt")
    data=Path("recovered.txt").read_bytes()
    logs=docker("logs",cid,raw=True)
    digest=verify(data,logs,cid,image,final)
    report("DESKTOP_RESULT",dict(id=cid,image=image,name=LABEL,state=final["Status"],exit=final["ExitCode"],
           output=data.decode(),stdout=logs.decode(),sha256=digest,engine=engine,context="desktop-linux",
           desktop=cmd("dpkg-query","-W","-f=${Version}","docker-desktop"),test_sha256=sha(Path(__file__).read_bytes())))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: test()
    else: main()
