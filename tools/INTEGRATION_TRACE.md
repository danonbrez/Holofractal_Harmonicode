# File and caller reconciliation for PR 914

Use the exact push artifact named integration-trace-<SHA>. Reproduce from the
checkout with Python 3.12 in a clean virtual environment.

```sh
python -m pip install -r tools/integration-requirements.txt
python -m unittest discover -s tools/integration_tests -p test_hhs_integration_trace.py
python -P tools/hhs_integration_trace.py /tmp/hhs-trace
```

Local runs leave hosted status unknown unless supplied with --status using
the workflow's path-keyed JSON format. All rows are observations for
contracts/architecture/HHS_UNIFIED_HASH216_DEPENDENCY_GRAPH_AMENDED_CONTRACT_V1.json.
No new authority, canonical admission or gate decision is created.

## Repeat for every tracked path and every change

1. Compare summary.head to the requested revision. Reconcile files.jsonl IDs
   with git ls-tree -r HEAD. Resolve errors and partial parses first. Inventory
   includes documents, links, data, generated outputs and unsupported languages.
   Identify a consumer, generating command or documented retention purpose for each.
   An empty incoming list triggers inspection. Never delete on this evidence.
2. Follow dependencies.jsonl from consumer to provider, retaining line and type.
   Only carry indexed edges whose endpoints still match both Git objects.
   Index coverage can lag. Rebuild the existing Hash216 index for changed paths
   before adjudicating absence. Check configuration, build links and data flow
   independently. A document mention cannot establish execution.
3. Join symbols.jsonl by id to calls.jsonl caller and candidate. Walk predecessor
   to root, then inspect the recorded call sites and triggers.jsonl
   [owner, kind, line]. Start with no_unique_caller, no_root_path and ambiguous
   matches. Resolve imports, scopes, overloads, indirect calls, decorators, event
   callbacks, FFI and dynamic dispatch against concrete registration or linker
   evidence. Unique spelling alone can be wrong across languages. Recursive
   groups need an external entry. Test roots do not establish service reachability.
4. Check automation.jsonl against the intended branch, event, filters, job
   conditions and expected cadence. Registry state is repository-wide. Recent
   samples cover only the latest 100 repository runs. A null sample is unknown.
   Require an applicable run ID, revision, actual job outcome and output.
   For host units inspect enablement, logs and last/next activation on the
   intended host. Keep retired infrastructure separate. Never activate every
   discovered schedule or expose private functions just to remove warnings.
5. Repair missing bindings in dependency order, starting with existing providers.
   Test each permitted trigger through ingress, computation, expected output,
   replay and rejection controls. Preserve the established VM81, Hash72,
   Hash216 order and Lane 5 responsibilities. Record path, blob, symbol,
   caller chain, trigger, build, test, observed result and unresolved evidence
   in the existing checkpoint process. Compare old and new artifacts by path
   and symbol, reviewing moved lines and removed edges. Carry forward unresolved
   items until independently verified on the intended revision.

A green scan means evidence was generated. It cannot certify zero orphans,
full native linkage, complete language coverage or live execution.

## One scoped candidate graph

The workflow builds graph.jsonl from the same scan, the existing Pass 190 ABI
slice, the tracked dependency index and Lane 5 hydration projection. Use the
workflow's Genesis and composition steps to reproduce it. The first line binds
the commit, tree, contract, original index epoch and native Pass 219 geometry.
The last line commits to the ordered record list. Between them each node has a
Pass 191 identity and a scoped Hash216 over its payload and outgoing relations.
Each relation preserves order, target key, target identity and evidence. Resolve
a target by matching scope, key and identity. This two-stage construction handles
cycles without recursion. Unresolved calls remain evidence on their owner.
File and indexed records preserve separate epochs connected by blob comparison.

Sorted keys are paginated for storage over the 5,184 native addresses. Resolve
(page, address) only within this snapshot. Placement confers no execution rights
and does not choose an operation. Changes in membership can shift addresses.
Use the key for cross-version comparison. Never promote an indexed relation,
a spelling match or this graph root to VM81 admission or deployment approval.
This is input to the unified contract, not a conformant release receipt.
