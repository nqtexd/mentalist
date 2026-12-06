"""Emit proportional feature reward only after the original pytest suite passes."""
import json
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree

logs=Path("/logs/verifier")
logs.mkdir(parents=True,exist_ok=True)
def pytest(label,args):
    with (logs/f"{label}.log").open("w") as out:
        return subprocess.run([sys.executable,"-m","pytest","-q",*args], stdout=out, stderr=subprocess.STDOUT).returncode

regression=pytest("regression",["tests"])
ids=json.loads(Path("/tests/fail_to_pass.json").read_text())
xml=logs/"features.xml"
status=pytest("features",[*ids, f"--junitxml={xml}"])
passed=0
if status in (0,1) and xml.exists():
    expected={node.rsplit("::",1)[1] for node in ids}
    passed=len({case.get("name") for case in ElementTree.parse(xml).iter("testcase") if case.get("name") in expected and all(case.find(tag) is None for tag in ("failure","error","skipped"))})
reward=passed/len(ids) if regression==0 else 0.0
(logs/"reward.txt").write_text(str(reward))
print(f"Regression exit {regression}, features {passed}/{len(ids)}, reward {reward}")
