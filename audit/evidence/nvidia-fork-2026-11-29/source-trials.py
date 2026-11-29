"""Trial public PR source deltas against one pinned NVIDIA destination."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

BASELINE="829188e969ffd2907e5867c5d9aca29bd91cb1b6"
DEST="trustno1-coder/VIctory-NVIDIA"
PRIORITIES={
 DEST:[1562,1794,1759,1800,1805,1570,1739,1791,1549,1015,1017,1018,1561,1887,1876,1771,1772],
 "TaynanGT/Vice-Tay":[381,388,392,394,399,395,428],
 "LooperSalty/AnyXboxX":[574,577,590,591],
}
ENV={k:v for k,v in os.environ.items() if not k.startswith(("GIT_","SSH_"))}
ENV.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_ATTR_NOSYSTEM="1",GIT_TERMINAL_PROMPT="0")
TEXT_EXT={".rs",".toml",".md",".lock",".ps1",".py",".cpp",".c",".h",".hlsl",".json",".txt",".ini"}
def git(*args,data=None):
    return subprocess.run(["git","-c","protocol.allow=never","-c","protocol.https.allow=always",*args],
                          cwd="source-audit",env=ENV,input=data,capture_output=True,timeout=120)
def string(proc):
    return proc.stdout.decode("utf-8","replace").strip()
def checked(*args):
    v=git(*args)
    if v.returncode:
        raise RuntimeError(args[0]+": "+v.stderr.decode("utf-8","replace")[-500:])
    return string(v)
def exact_scope(repo):
    return ["third_party/victory/crates","third_party/victory/scripts"] if repo=="LooperSalty/AnyXboxX" else ["crates","scripts","apps"]
def effective(repo):
    return ["-p3"] if repo=="LooperSalty/AnyXboxX" else []
def is_permitted(path):
    return Path(path).suffix.lower() in TEXT_EXT and not any(s in path.casefold() for s in ("asset","signature","unlock","dump","tables.bin"))
def main():
    meta=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    assert checked("rev-parse","refs/audit/main")==BASELINE
    named={}
    for k,v in meta.items():
        rows=v if isinstance(v,list) else (v,)
        for p in rows:
            if isinstance(p,dict) and all(x in p for x in ("number","head","base")):
                name=p.get("base",{}).get("repo",{}).get("full_name")
                if name:
                    named.setdefault((name.casefold(),p["number"]),p)
    allrows=[]
    patches={}
    for repo,numbers in PRIORITIES.items():
        network=f"https://github.com/{repo}.git"
        refs=[f"refs/pull/{n}/head" for n in numbers]
        current={b:a for a,b in (line.split() for line in checked("ls-remote","--refs",network,*refs).splitlines())}
        root=repo.split("/")[0].lower()
        pairs={n:current.get(f"refs/pull/{n}/head") for n in numbers}
        eligible={n:sha for n,sha in pairs.items() if sha}
        if eligible:
            checked("fetch","--quiet","--filter=blob:none","--no-tags","--no-recurse-submodules",network,
                    *[f"refs/pull/{n}/head:refs/audit/{root}/p{n}" for n in eligible])
        for n in numbers:
            row={"source":f"https://github.com/{repo}/pull/{n}","pr":n,"repo":repo}
            allrows.append(row)
            raw=named.get((repo.casefold(),n))
            if not raw or not pairs[n] or raw["head"]["sha"]!=pairs[n]:
                row.update(status="skip",reason="public metadata/head unavailable or moved")
                continue
            head=checked("rev-parse",f"refs/audit/{root}/p{n}")
            if head!=pairs[n]:
                row.update(status="skip",reason="head moved during fetch")
                continue
            base=raw["base"]["sha"]
            linked_merge=raw.get("merge_commit_sha") if raw["state"]=="closed" else None
            ancestor=git("merge-base","--is-ancestor",head,BASELINE).returncode==0
            merge_ancestor=(bool(linked_merge) and re.fullmatch("[0-9a-f]{40}",linked_merge)
                            and git("merge-base","--is-ancestor",linked_merge,BASELINE).returncode==0)
            row.update(head=head,reported_base=base,github_state=raw["state"],github_merged=raw.get("merged"),
                       merge_commit=linked_merge,head_in_destination=ancestor,merge_commit_in_destination=bool(merge_ancestor))
            if ancestor or (merge_ancestor and raw.get("merged") is not False):
                row["status"]="in-main"
                continue
            common=string(git("merge-base",base,head))
            if not re.fullmatch("[0-9a-f]{40}",common):
                row.update(status="skip",reason="no ancestry with the recorded source base")
                continue
            row["patch_base"]=common
            scope=exact_scope(repo)
            paths=[s for s in string(git("diff","--name-only",common,head,"--",*scope)).splitlines() if s]
            row["files"]=paths
            exact=[p for p in paths if is_permitted(p)]
            if not exact:
                row.update(status="skip",reason="no approved source paths")
                continue
            row["excluded_path_count"]=len(paths)-len(exact)
            patch=git("diff","--no-ext-diff","--no-renames","--binary",common,head,"--",*exact)
            if patch.returncode or not patch.stdout:
                row.update(status="skip",reason="source patch unavailable")
                continue
            checked("read-tree",BASELINE)
            args=effective(repo)
            applied=git("apply","--cached","--check",*args,data=patch.stdout)
            reverse=git("apply","--cached","--check","--reverse",*args,data=patch.stdout)
            if applied.returncode:
                if reverse.returncode==0:
                    row["status"]="source-patch-present"
                else:
                    row["status"]="context-conflict"
                    row["conflict_excerpt"]=[s for s in applied.stderr.decode(errors="replace").splitlines()
                        if s.startswith(("error: patch failed:","error:","warning:"))][:12]
            else:
                row["status"]="source-patch-clean"
                patches[repo,n]=(patch.stdout,args)
    pairs=[]
    for combo in [[(DEST,1800),(DEST,1562)],[(DEST,1800),(DEST,1015)],[(DEST,1800),(DEST,1018)],[(DEST,1570),(DEST,1739)],
                  [(DEST,1800),("TaynanGT/Vice-Tay",392)],[(DEST,1562),("LooperSalty/AnyXboxX",574)]]:
        for ordered in (combo,combo[::-1]):
            checked("read-tree",BASELINE)
            order=[{"repo":r,"pr":n} for r,n in ordered]
            pair=dict(order=order,steps=[])
            pairs.append(pair)
            for item in ordered:
                row=next(r for r in allrows if (r["repo"],r["pr"])==item)
                if row["status"] in {"in-main","source-patch-present"}:
                    pair["steps"].append("already-present")
                    continue
                if item not in patches:
                    pair["steps"].append("base-context-unready")
                    break
                data,args=patches[item]
                app=git("apply","--cached",*args,data=data)
                pair["steps"].append("applied" if app.returncode==0 else "stack-conflict")
                if app.returncode:
                    pair["first_conflict"]=app.stderr.decode(errors="replace").splitlines()[:5]
                    break
            if all(step in {"already-present","applied"} for step in pair["steps"]):
                pair["tree"]=checked("write-tree")
    out={"destination":DEST,"baseline":BASELINE,"source_trials":allrows,"stack_trials":pairs}
    Path(sys.argv[2]).write_text(json.dumps(out,indent=2)+"\n",encoding="utf-8")
    for r in allrows:
        print(r["repo"].split("/")[0],r["pr"],r["status"],",".join(r.get("conflict_excerpt",[])[:2]))
    for p in pairs:
        print([r["pr"] for r in p["order"]],p["steps"],p.get("tree",""))

if __name__=="__main__":
    main()

