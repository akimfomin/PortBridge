"""Run narrow upstream tests on the source-only A/B pair."""
import json, os, pathlib, re, subprocess, sys

root=pathlib.Path(sys.argv[1]).resolve()
filters=("shadow::","host::card_steps::tests","descriptor::host::tests")
all_results=[]
for variant in ("baseline","candidate"):
    env={k:v for k,v in os.environ.items() if not k.startswith("VICTORY_")}
    env.update(CARGO_TARGET_DIR=str(root/"new-target"),VICTORY_HOME=str(root/"state"/variant),
               VICTORY_BUILD_NAME="portbridge-synthetic",VICTORY_D3D12_WARP="1")
    for selected in filters:
        args=[os.environ.get("PBFORK_CARGO","cargo"),"test","--offline","--locked","-j","2","-p","victory-gpu","--lib","--features","diagnostics",
              selected,"--","--test-threads=1","--nocapture"]
        p=subprocess.run(args,cwd=root/variant,env=env,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=400)
        s=p.stdout+"\n"+p.stderr
        (root/f"diagnostics-{variant}-{selected.replace(':','-')}.log").write_text(s,encoding="utf-8")
        summary=[l.strip() for l in s.splitlines() if l.strip().startswith(("test result:", "error", "SKIP"))]
        row={"variant":variant,"filter":selected,"exit":p.returncode,"summary":summary,
             "test_results":[l.strip() for l in s.splitlines() if l.startswith("test ") and " ... " in l]}
        print(variant,selected,p.returncode,summary,flush=True)
        all_results.append(row)
        (root/"test-receipt-diagnostics.json").write_text(json.dumps(all_results,indent=2)+"\n",encoding="utf-8")
        if not any(re.search(r"test result:.* [1-9]\d* passed",l) for l in summary):
            break

