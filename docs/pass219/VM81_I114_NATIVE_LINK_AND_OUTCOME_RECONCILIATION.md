# VM81 I114 native-link and outcome reconciliation

Status: repair evidence and reconciliation contract; verification only. This note does not create a VM81, admission, receipt, Hash72, Hash216, compensation, recovery, event-delivery, or deployment authority.

## Authority boundary

The governing runtime authorities on this branch remain:

- `docs/pass219/VM81_TICK_COMPOSITION_AND_ROLLBACK.md`
- `docs/pass219/VM81_TICK_RECOVERY_INVARIANT.md`
- the current controller, bridge, durable recovery, event-delivery, native, and Lean implementations on the prepared integration head

This note records evidence produced against two different source states and defines the remaining reconciliation obligations. It does not replace either governing document and does not promote a local result into current-head or hosted-CI evidence.

Source states must not be conflated:

| Identity | Commit | Permitted use |
| --- | --- | --- |
| Base implementation head | `e9449134ed9dcabd74214d10f54654a12ae1f7cb` | Source of the local I114 candidate and five-variant bridge experiment |
| Prepared integration head before this documentation commit | `66fddc0729c5e83dde22af922531c794b1467227` | Current PR #934 integration state and the only base for further reconciliation |

PR #934 was recorded as open, draft, and unmerged, with base `main` at `e9449134ed9dcabd74214d10f54654a12ae1f7cb`. An earlier read recorded 21 changed files, 15 commits, `mergeable_state=unstable`, and a pending combined status with `total_count=0`. Those observations are historical branch-state evidence, not successful exact-head verification after this documentation commit.

## Non-authority and non-loss invariants

1. Do not overlay the base-`e9449134` bridge on the prepared integration head. The newer controller stages a private candidate, validates durable publication and authority bindings, and then updates retained native handles; replacing that path with the older post-mutation observer would be a regression risk.
2. Preserve native rejection. No exception translation, receipt recovery, retry, or outcome label may convert a rejection into an authorized mutation.
3. Keep `COMPENSATED_FAILURE` available as a typed outcome without claiming compensation. The local experiment kept `compensation_claimed=false`; it did not implement or prove compensation.
4. Do not fabricate current-head execution, provider, backend, deployment, replay, receipt, proof, benchmark, or CI evidence.
5. Do not drop PQC, Hash72, Hash216, cell-wall, mathematical, recovery, or event surfaces to make a link or test pass.
6. Blocked, superseded, duplicate, security-risk, and obsolete candidates require an explicit disposition and evidence record; none is silently accepted or omitted by this note.
7. This commit changes documentation only. It does not authorize a merge to `main`, a deployment, a force-push, a frozen-authority rewrite, or a credential/permission bypass.

## I114 candidate change and corrected identities

Candidate workflow path:

`.github/workflows/pass219-rna-execution-composer-1-14.yml`

The locally validated candidate adds the inherited exact ABI support build and links the existing Hash216 and VM81 PQC cell-wall objects with the required C/C++ libraries. It adds pull-request trigger paths for the inherited C/C++ sources and helper, and invokes:

```sh
bash tools/pass219/build_exact_abi_link_support.sh \
  /tmp/pass219-rna-composer/link-support full
```

The additional native objects are:

- `/tmp/pass219-rna-composer/link-support/hhs_hash216.o`
- `/tmp/pass219-rna-composer/link-support/hhs_pass219_vm81_pqc_cell_wall.o`

The candidate retains the native surfaces and adds `crypto`, `stdc++`, `pthread`, and `m` as required by the respective C and C++ links.

The earlier implementation receipt mixed original and modified workflow identities. The corrected record is:

| Workflow identity | Bytes | SHA-256 | Git blob where recorded |
| --- | ---: | --- | --- |
| Original base file | 5609 | `071dbce122fdbf8adc70ef35fb940c42469d083dba9b1f4570f5e7d29d1edfe9` | `6e924b22e4b06b91e87f568805cdb7daf2ebb230` |
| Locally modified candidate | 7439 | `ae159c5c8e87cb352ad70a8db50340a6f5c1a81211988bf9e2241dbd82a94b79` | not committed by the failed workflow-write attempts |

The modified-candidate hash supersedes the incorrect receipt field that described the original file as though it were the modified one. This correction does not assert that the candidate has been applied to PR #934.

## Packaging corrections

The persisted combined patch contains exactly three Python/test changes:

1. `hhs_runtime/hhs_pass219_vm81_admission_bridge_v1.py`
2. `tests/test_hhs_pass218_219_r03_r04_vm81_bridge_v1.py`
3. `tests/test_hhs_pass219_vm81_execution_atomicity_v1.py`

The workflow change is separate, at `logs/native_workflow_wiring_only.diff` inside the evidence archive. The earlier description of a four-file combined patch was incorrect.

Persisted implementation artifacts:

| Artifact | Identity | Integrity record |
| --- | --- | --- |
| Native Workflow and VM81 Atomicity Implementation V1 report | `1a2c00c0-5782-8a5d-8000-1b5625301572` | Read back successfully |
| Three-file implementation patch | `1a2c00c3-7992-8b57-8000-1b562edf9fc0` | 19825 bytes; SHA-256 `2d341db5f3c53fd389d585ce027cc7914f9afa7311b6a1c304914d24e95445e3` |
| Implementation evidence archive | `1a2c00c2-0a82-8454-8000-1b56c03c71c3` | SHA-256 `3be35e0af57e360a7a65459c59c400e7f433294168327504598193d09b7f2b14` |
| Machine implementation receipt | recorded in the evidence package | SHA-256 `7c00c81d9a1a867630b072936a5c9f692c609dc1aa2f55d3534ea3b127ba639a`; workflow identity corrected above |

Both downloaded binary artifacts matched their recorded hashes byte-for-byte. Their existence and integrity are not current-head execution evidence.

## Local native validation boundary

The base-`e9449134` candidate was reconstructed from exact sources and locally revalidated after restoring the inherited native include tree and build context.

| Check | Local result |
| --- | --- |
| `test-c` | PASS |
| `test-cpp` | PASS |
| `test-113-c` | PASS |
| `test-113-cpp` | PASS |
| `test-112-c` | PASS |
| `test-112-cpp` | PASS |
| `test-111-c` | PASS |
| `test-110-c` | PASS |
| Inherited C-ABI build | PASS |
| Registration direct main | PASS |
| Candidate workflow YAML parse | PASS |

An earlier registration pytest invocation returned exit 5 because no tests were collected; this is recorded separately as `NO_TESTS_COLLECTED`, not as a passing suite or a failing registration implementation. Missing source context, missing inherited includes, missing OpenSSL/Hash72/Hash216/cell-wall symbols, and dependency preparation were setup or integration failures repaired before the recorded runs. They are not hidden or converted into test successes.

These are local candidate results only. Native object compilation and local linked execution do not prove hosted execution on PR #934 or on the head containing this note.

## Base-specific five-variant outcome experiment

The older local bridge added this outcome sum:

```python
class ExecutionOutcome(str, Enum):
    NO_MUTATION_REJECTION = "NO_MUTATION_REJECTION"
    COMMITTED_SUCCESS = "COMMITTED_SUCCESS"
    COMMITTED_VALIDATION_FAILURE = "COMMITTED_VALIDATION_FAILURE"
    COMPENSATED_FAILURE = "COMPENSATED_FAILURE"
    HOLD_UNRESOLVED = "HOLD_UNRESOLVED"
```

It observed pre/post state around the older `authorized_tick`, classified mutation and inherited receipt evidence, and exposed validation and actual-effect fields. Its local results were:

| Case | Observed outcome |
| --- | --- |
| Normal | `COMMITTED_SUCCESS` |
| F0: before runtime step | `NO_MUTATION_REJECTION` |
| F1: after step, before receipt | `HOLD_UNRESOLVED` |
| F2: after receipt, before audit | `HOLD_UNRESOLVED` |
| F3: after ledger append | `COMMITTED_VALIDATION_FAILURE` |
| F4: post-commit validation failure | `COMMITTED_VALIDATION_FAILURE` |

Local test evidence:

- new execution-atomicity suite: 7 passed;
- combined scoped regressions: 28 passed, 1 warning;
- warning: `PytestConfigWarning: Unknown config option asyncio_mode`, not a test failure.

The modified base-file identities were:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `hhs_runtime/hhs_pass219_vm81_admission_bridge_v1.py` | 11540 | `8f4bf5abdf3829ea3769733c1725d3e2aa35e0af580ffd8337f376ffadb508c0` |
| `tests/test_hhs_pass218_219_r03_r04_vm81_bridge_v1.py` | 10319 | `df3891590aa7e409bfd0c9fc0f602686ac6bf11efd3c9423456cd1c8855d8c0a` |
| `tests/test_hhs_pass219_vm81_execution_atomicity_v1.py` | 7610 | `feb2825804d3fb479046e3ef95c4863ec72d1593e7062e82e09b1164e72d31fb` |

This evidence belongs to base `e9449134`. Fake-controller passes do not prove real VM81 mutation, candidate-only hydration does not prove canonical mutation authority, and the five-variant observer does not supersede PR #934's private-candidate staging and recovery semantics.

## Repository-write diagnosis

General non-workflow commit capability is confirmed. The diagnostic commit was:

- branch: `repair/pass219-exact-abi-link-support-validation`
- commit: `97d741ec2e01886887ddef10b046af981771bca7`
- file: `tests/test_hhs_pass219_exact_abi_link_support_v1.py`
- blob: `5c2e0e40f0480f0f55e9c41e8b4c273fcbd50521`
- local result: 1 passed in 1.11s

Multiple attempts to update the I114 workflow failed through both available commit operations and on separate branches. Read-back showed no workflow commit. The visible frozen-layer registry does not list the I114 workflow, so a repository frozen-layer rejection is not established.

Current classification:

```text
GENERAL_COMMIT_CAPABILITY = CONFIRMED
WORKFLOW_WRITE = BLOCKED_IN_HARNESS_OR_CONNECTION_WORKFLOW_ROUTE
REPOSITORY_FROZEN_LAYER_REJECTION = NOT_ESTABLISHED
```

This classification deliberately does not choose between deliberate connection/harness policy and missing workflow-write permission without evidence. No alternate credential, permission bypass, or repeated identical write loop is authorized. The candidate workflow diff remains local evidence until a permitted workflow-write route exists.

## Required reconciliation and closure obligations

1. Apply the verified I114 candidate only through a permitted workflow-write route, then obtain successful hosted checks bound to the exact resulting head. Skipped, stale, failed, pending, or unbound jobs do not count.
2. Reconcile useful rejection and unresolved-hold evidence with the current controller, bridge, recovery, and event protocols. Do not replace the newer implementation with the base-specific observer.
3. Run current-head controller, bridge, recovery, event, native, and Lean checks. Record each command, source head, environment, result, and failure class independently.
4. Preserve no-mutation rejection, actual durable effects, receipt lineage, ambiguous-write holds, event ACK/deduplication evidence, and explicit non-loss records.
5. Keep `INTEGRATED_T1_R1_CLOSURE=OPEN`. Contract presence, a snapshot, or an earlier green head is not current exact-head verification.
6. The wider integrated-path obligations remain open: self-reference isolation and non-adoption; real delegation/continuation host effects and retry deduplication; revocation quiescence and stale-token resurrection negatives; egress sink/export/device and projection-identity negatives; and one composed `Accept_path` trajectory with T1 at every boundary and R1 at every transition.
7. Computational contraction remains separate and is not resumed by this document. No P=NP or P!=NP claim follows from this repair record.

The machine-readable companion is `contracts/pass219/VM81_I114_NATIVE_LINK_AND_OUTCOME_RECONCILIATION.v1.json`. If a narrative summary and the machine contract differ, the narrower evidence state and the existing governing runtime authorities control; neither file may be used to inflate local or historical evidence into integrated closure.
