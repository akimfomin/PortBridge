# VIctory-NVIDIA experimental fork intake · 29 November 2026

- Published upstream release `v2026.11.29.01` and upstream main both resolved to `829188e969ffd2907e5867c5d9aca29bd91cb1b6` when checked. [Release](https://github.com/trustno1-coder/VIctory-NVIDIA/releases/tag/v2026.11.29.01).
- [Ecosystem heads](ecosystem-heads.json) records direct Git refs for 16 repositories and recently updated public PR metadata where the endpoint returned it. Alpha is an identity candidate. Recent pulls and Git refs are independent snapshots. The Git ref is authoritative for exact comparison.
- [Source trials](source-trial-results.json) compare candidate patches against that baseline. Whole-source delta results include clean, conflicting, already present and deliberately skipped cases. [#1800 slices](pr1800-slices.json) are explicit-base three-way trials with each upstream commit's parent. All four conflicted. [#1800's independent report](https://github.com/trustno1-coder/VIctory-NVIDIA/pull/1800#issuecomment-7248329908) found a regression in heavy draw buckets despite a small process-commit reduction on the other stand.
- [Patched diagnostics](nvidia-829188e-diagnostics.patch) contains one conversion for the existing memory log and three explicit calls to the module-level timing predicate. The original diagnostic build failed with E0425 and E0618. Applied the identical patch to the baseline and #1561. [Patch application](diagnostics-application.json).
- [#1561 A/B synthetic receipt](test-receipt-diagnostics.json). Under the Windows GNU Rust 1.98.1 toolchain, using WARP, the baseline and source candidate each passed 162 selected tests with no failures and the same seven ignored tests. Both used the same diagnostics patch and an empty, invalid BCPack input. The original proprietary-excluded table was never materialized into either build tree or used as an input. [Preparation receipt](copy-receipt.json) · [Upstream asset license scope](https://github.com/trustno1-coder/VIctory-NVIDIA/blob/829188e969ffd2907e5867c5d9aca29bd91cb1b6/docs/asset-policy.md).
- [Native D3D12 depth checks](hardware-test-receipt.json) passed 2/2 on the release baseline plus the diagnostics patch: one copy-footprint test and the existing strict 257-slice depth test. That strict test was explicitly enabled with `--ignored` and rejects a skipped depth path. Hardware was RTX 4070 Ti SUPER driver 617.14 on Windows 11 build 28000. No title input, gameplay capture, VRAM comparison, or FPS estimate was involved.
- [Launcher parse check](launcher-check.json) verifies parameter names and syntax at the pinned version, without launching it. [Published preflight replay](preflight-nvidia.json) found the AnyXboxX #574 to KLBF #190 relationship at rank 2 and missed the other two selected links. This measures the operational lookup path on a small known sample.
- Earlier follow-through includes two explicit source changes responding to PortBridge. [AnyXboxX #577](https://github.com/LooperSalty/AnyXboxX/pull/577#issuecomment-7241416394) · [Vice-Tay #395](https://github.com/TaynanGT/Vice-Tay/pull/395#issuecomment-7242002221) · [independent Vice-Tay RTX 3060 run](https://github.com/TaynanGT/Vice-Tay/pull/395#issuecomment-7243627963). Independent repeats of the earlier pinned [PortBridge #163](https://github.com/akimfomin/PortBridge/issues/163) and [AMD #159](https://github.com/akimfomin/PortBridge/issues/159) remain open.

## Reproduce the code-only pair

Run from a new directory containing the two Python scripts and the metadata input. A current Git supporting partial fetch and a Python 3.11+ runtime are needed. Use an authorized source checkout. The baseline and donor here are fetched as Git objects with a blob filter. The preparation script fetches only the allowed source blobs for the working trees.

```powershell
git init --bare source-audit
git -C source-audit fetch --filter=blob:none --no-tags --no-recurse-submodules https://github.com/trustno1-coder/VIctory-NVIDIA.git 829188e969ffd2907e5867c5d9aca29bd91cb1b6:refs/audit/main c2ed6561ed02ce1382a7bc7b53f7e1b7b02f3985:refs/audit/pr1561
python prepare-synthetic-1561.py <new-local-output>
git -C <new-local-output>/baseline apply <absolute-path-to-diagnostics.patch>
git -C <new-local-output>/candidate apply <absolute-path-to-diagnostics.patch>
python run-synthetic-1561.py <new-local-output>
```

The output directories are new and outside the upstream working tree. Use a verified Rust 1.98.1 toolchain and populate the locked dependencies from crates.io first if they are missing. The Windows GNU execution used the checksum-pinned [GNU import and link tools](../decision-followthrough/anyxboxx-dsp/native-bindings/toolchain.json) and Rust LLD. The runner is offline and forces WARP for both copies. If a reused crate lacks a file that is present in its checksum-verified archive, retry with a fresh build cache. This recovered the Dxc module here.

The independent-read-only Git comparisons can be repeated with `python source-trials.py source-trial-input.json source-trial-results.json`. That path checks current refs and reports drift as a skip. Use the immutable source receipts for comparisons at the original date. Do not run the synthetic copy as a title build or release it as a substitute for one.

## Local patch handling

The upstream's author and project names remain attached to their patch links. The diagnostics patch is PortBridge’s small GPL-compatible proposal on the cited upstream. Keeping the mask, depth and sampler checks independent prevents a successful compile from validating rendering, cache correctness or speed by implication.

