#!/usr/bin/env python3
"""Check that the images participants were shown (as returned in the Prolific Task Builder export)
are byte-identical to the dataset files in the repository, trial by trial.
Reads private exports (git-ignored); writes only a summary without identifiers:
studies/deployed_dataset_check.json"""
import glob, hashlib, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
CASES = {  # study list -> (private export folder, dataset file)
 "symmetry stage 1 list 0": ("studies/rulioorganism_symmetry/private/list_00", "studies/rulioorganism_symmetry/trials/list_00/taskbuilder_dataset.json"),
 "symmetry stage 2 list 0": ("studies/rulioorganism_symmetry/stage2_upright/private/list_00", "studies/rulioorganism_symmetry/stage2_upright/trials/list_00/taskbuilder_dataset.json"),
 "symmetry stage 3 list 0": ("studies/rulioorganism_symmetry/stage3_mirror/private/list_00", "studies/rulioorganism_symmetry/stage3_mirror/trials/list_00/taskbuilder_dataset.json"),
 "symmetry stage 3 list 1": ("studies/rulioorganism_symmetry/stage3_mirror/private/list_01", "studies/rulioorganism_symmetry/stage3_mirror/trials/list_01/taskbuilder_dataset.json"),
 "symmetry stage 2 list 1": ("studies/rulioorganism_symmetry/stage2_upright/private/list_01", "studies/rulioorganism_symmetry/stage2_upright/trials/list_01/taskbuilder_dataset.json"),
}
for k in range(4):
    CASES[f"v4 pilot list {k}"] = (f"studies/rulioorganism_v4_pilot/private/list_0{k}", f"studies/rulioorganism_v4_pilot/trials/list_0{k}/taskbuilder_dataset.json")
    CASES[f"v3 matched list {k}"] = (f"studies/rulioorganism_2afc_v3/private/export_list_0{k}", f"studies/rulioorganism_2afc_v3/trials/list_0{k}/taskbuilder_dataset.json")
out = {}
for name, (exp, ds) in CASES.items():
    f = glob.glob(str(ROOT / exp / "*" / "responses-by-task.jsonl")) or glob.glob(str(ROOT / exp / "**" / "responses-by-task.jsonl"), recursive=True)
    if not f or not (ROOT / ds).exists(): out[name] = "missing export or dataset"; continue
    shown = {}
    for line in open(f[0]):
        t = json.loads(line)
        for dp in t["data_points"]:
            shown[dp["metadata"]["trial_id"]] = dp["content"]["data"]["Pair"]["value"]
    repo = {r["trial_id"]: r["Pair"] for r in json.load(open(ROOT / ds))}
    same = sum(shown.get(k) == v for k, v in repo.items())
    out[name] = {"trials_in_repo": len(repo), "trials_in_export": len(shown), "identical": same,
                 "dataset_sha256": hashlib.sha256((ROOT / ds).read_bytes()).hexdigest()}
json.dump(out, open(ROOT / "studies/deployed_dataset_check.json", "w"), indent=1)
print(json.dumps(out, indent=1))
