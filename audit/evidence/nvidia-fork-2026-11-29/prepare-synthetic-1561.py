"""Create licensed source-only snapshots for no-title synthetic tests."""
import hashlib, json, os
from pathlib import Path, PurePosixPath
import subprocess, sys

MAIN="829188e969ffd2907e5867c5d9aca29bd91cb1b6"
DONOR="c2ed6561ed02ce1382a7bc7b53f7e1b7b02f3985"
BARE=Path("source-audit").resolve()
BCC="crates/victory-formats/src/bcpack-tables.bin"
SCOPE=("Cargo.toml","Cargo.lock","rust-toolchain.toml","LICENSE","README.md",".cargo","crates","apps","xtask","tests")
EXT={".rs",".toml",".lock",".md",".pdbtxt",".wgsl",".hlsl",".c",".cpp",".h",".py",".ps1",".json",".txt",".ini",".ld",""}
def execute(env,*args,data=None):
    r=subprocess.run(["git","-C",str(BARE),*args],input=data,capture_output=True,env=env,timeout=200)
    if r.returncode:
        raise RuntimeError(" ".join(args[:2])+": "+r.stderr.decode(errors="replace")[-600:])
    return r.stdout
def eligible(path):
    name=PurePosixPath(path)
    return (name.suffix.lower() in EXT and not any(p in {"assets","game_data","generated"} for p in name.parts)
            and not any(p in path.casefold() for p in ("unlock","game-dump","extracted","tables.bin")))
def pack(parent,patch,variant):
    out=parent/variant
    out.mkdir()
    env={k:v for k,v in os.environ.items() if not k.startswith(("GIT_","SSH_"))}
    env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_ATTR_NOSYSTEM="1",GIT_TERMINAL_PROMPT="0",
               GIT_INDEX_FILE=str(parent/(variant+".index")), GIT_WORK_TREE=str(out))
    git=lambda *a,data=None:execute(env,*a,data=data)
    git("read-tree",MAIN)
    if patch:
        git("apply","--cached","--check","--whitespace=error-all",data=patch)
        git("apply","--cached","--whitespace=error-all",data=patch)
    tree=git("write-tree").decode().strip()
    staged=git("ls-tree","-rz",tree,"--",*SCOPE).split(b"\0")
    names=[]
    oids=[]
    skipped=[]
    for row in staged:
        if not row:
            continue
        info,path=row.decode().split("\t",1)
        if info.startswith("100") and eligible(path):
            names.append(path)
            oids.append(info.split()[-1])
        else:
            skipped.append(path)
    assert BCC in skipped and BCC not in names
    # Prefetch only allowlisted blob IDs to avoid one network round trip per file.
    inspect_env={**env,"GIT_NO_LAZY_FETCH":"1"}
    present=execute(inspect_env,"cat-file","--batch-check",data=("\n".join(oids)+"\n").encode())
    missing=[row.split()[0] for row in present.splitlines() if row.endswith(b" missing")]
    if missing:
        git("-c","fetch.negotiationAlgorithm=noop","fetch","--quiet","--no-filter","--no-tags","--no-recurse-submodules","--stdin",
            "https://github.com/trustno1-coder/VIctory-NVIDIA.git",data=b"\n".join(missing)+b"\n")
    git("checkout-index", "--prefix="+out.as_posix()+"/", "--stdin", "-z", data=("\0".join(names)+"\0").encode())
    # The real table is deliberately excluded, per the upstream's license statement.
    # include_bytes! needs a file for compilation. An empty synthetic table is
    # rejected by upstream parsing. Use only unrelated synthetic fixtures.
    (out/BCC).touch(exist_ok=False)
    return {"variant":variant,"upstream_trial_tree":tree,"licensed_files":len(names),"excluded_count":len(skipped),
            "restricted_BCPack_blob_downloaded_for_this_copy":False,
            "synthetic_BCPack_placeholder":{"bytes":0,"sha256":hashlib.sha256(b"").hexdigest()}}
if __name__=="__main__":
    parent=Path(sys.argv[1]).resolve()
    parent.mkdir()
    env={k:v for k,v in os.environ.items() if not k.startswith(("GIT_","SSH_"))}
    env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_ATTR_NOSYSTEM="1",GIT_TERMINAL_PROMPT="0")
    common=execute(env,"merge-base",MAIN,DONOR).decode().strip()
    sourcefiles=execute(env,"diff","--name-only",common,DONOR).decode().splitlines()
    if not sourcefiles or any(not eligible(p) or not p.startswith("crates/") for p in sourcefiles):
        raise SystemExit("Donor contains out-of-scope paths")
    patch=execute(env,"diff","--binary","--no-renames","--no-ext-diff",common,DONOR,"--",*sourcefiles)
    outcome={"base":MAIN,"donor":DONOR,"donor_base":common,"changed_files":sourcefiles,
             "patch_sha256":hashlib.sha256(patch).hexdigest(),"copies":[pack(parent,b"","baseline"),pack(parent,patch,"candidate")]}
    (parent/"copy-receipt.json").write_text(json.dumps(outcome,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(outcome,indent=2))

