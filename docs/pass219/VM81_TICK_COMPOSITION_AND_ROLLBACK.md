# Pass 219 VM81 admission and abort contract

Evidence branch codex/pass219-tick-atomicity-evidence-20261228 based on e9449134ed9dcabd74214d10f54654a12ae1f7cb. Verification only. No kernel change, release or deployment. The controller file also matched PR #914 at ab8537edbde300d08f625e5fe9d259c9c2f0428f.

## Pre-state binding

Let P be the immutable pre-state identity and version including the current receipt tip. Let Q identify the proposed operation, its semantic root, requested and minimum scope, complete planned effects, active authority and budgets. Bind the evaluation of Q to P and recheck both under the same serialization boundary used to publish. A stale version requires a fresh evaluation.

For each admitted tick require all actual effects to be covered by the evaluated plan and effective scope. Derive withinAuthority from that coverage and the native membrane checks. Derive semanticsMatch by comparison to the independently authorized semantic root. Require a positive step budget. Changing only a provenance label must leave these decisions invariant. A matching label alone cannot establish any of these predicates.

Observed in hhs_runtime/hhs_pass219_vm81_admission_bridge_v1.py lines 91–138, the decision and scope precede source construction. The source is a plain string carrying the trace identity. In hhs_runtime/hhs_authority_gate_v1.py lines 98–177 the label supplies metadata and diagnostics, with no role in the acceptance expression. Thus label substitution alone cannot change this gate's Boolean outcome for fixed inputs. It can change ledger provenance. The inspected call supplies no separate P, Q or I067 predicates. The returned identity comparisons establish packet consistency only. End-to-end binding remains OPEN.

## Abort invariant

For each rejected candidate, with no concurrent unrelated writer, require

    (state, tensor, receipt, history, replay, audit cache, ledger) after
      = (state, tensor, receipt, history, replay, audit cache, ledger) before
    emitted candidate events = []
    external candidate effects = []

A typed rejection may return to the caller. No rejected candidate may become visible even temporarily. With concurrent writers compare against the history with this attempt removed. Success must publish exactly once under the same pre-state binding. Stage mutations privately through both audits and packet validation. Coordinate durable publication with state recovery and delay notifications until publication succeeds. Restoring memory cannot retract a callback.

## Observations

hhs_python/runtime/hhs_runtime_controller.py calls _step_uncommitted, which mutates native state, appends history and emits the step event. _commit_receipt_unlocked mutates the native receipt, audits, appends the ledger, updates caches and emits the receipt event. authorized_tick then audits the earlier runtime export against that receipt. The bridge validates the return after these effects.

| Case | Gate calls | Step | Native receipt changed | History / replay / audit | Ledger entries | Events | Verdict |
|---|---:|---:|---|---|---:|---|---|
| Denied candidate | 0 | 0 | no | 0/0/0 | 0 | none | PASS |
| Accepted candidate | 2 | 1 | yes | 1/1/1 | 1 | step, receipt | PASS |
| First audit rejected | 1 | 1 | yes | 1/0/0 | 0 | step | FAIL |
| Second audit rejected | 2 | 1 | yes | 1/1/1 | 1 | step, receipt | FAIL |
| Initial tensor transport = 1 | 1 | 1 | yes | 1/0/0 | 0 | step | FAIL |

The two targeted faults supply entropy_delta=1 on a private copy of the selected audit input. The flux case uses the unchanged gate. Each case starts a fresh controller with a temporary ledger. Forced ledger reload verified all five ledgers, including the rejected second audit. That rejection tests fault handling, not spontaneous divergence of both audits. No claim of external device actuation, process-crash recovery, or failure of the full exact ABI follows.

## Reproduction

In a clean checkout build with `make c-abi`, then run `PYTHONPATH=. python tools/pass219/verify_vm81_tick_atomicity.py`. Exit 1 records unmet obligations. Run separately from live controllers. The test patches controller module bindings inside its process.

Local evidence used an isolated source subset with the repository ctypes bridge, controller, ethical evaluation, gate and ledger. Only the C definitions through line 725 of hhs_runtime/c/hhs_runtime_abi.c were built, excluding the additive exact extension. In a disposable empty build directory the command was

    head -n 725 hhs_runtime/c/hhs_runtime_abi.c | gcc -x c - -std=c11 -Ihhs_runtime/c -shared -fPIC -lm -o hhs_runtime/builds/libhhs_runtime.so

Two runs of the standalone probe returned exit 1 with identical JSON. Full build, CI, Lean refinement, all effect channels, concurrent visibility, recovery and packet rejection after publication remain unverified. The existing pytest suite was not run because pytest was unavailable. The verifier checks observable failures and cannot certify general atomicity by itself.
