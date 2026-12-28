# HHS Repository Index

This file is the curated navigation map for the Holofractal Harmonicode (HHS) repository. It points to canonical implementation surfaces, formal contracts, pass documentation, validation entry points, deployment assets, and user-facing applications without duplicating the repository's large pass-by-pass evidence archive.

> **Authority note:** this index is navigational. Canonical authority remains with the applicable contracts, exact runtime implementation, validation evidence, receipt lineage, and the current authoritative `main` state.

## Start here

| Path | Purpose |
|---|---|
| [`README.md`](README.md) | System overview, current authoritative state, startup, and major acceptance surfaces |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Ownership boundaries, canonical paths, layering, and anti-drift rules |
| [`RUNTIME_FLOW.md`](RUNTIME_FLOW.md) | End-to-end execution, admission, receipt, replay, API, worker, and visual flow |
| [`GLOSSARY.md`](GLOSSARY.md) | Stable definitions for principal HHS terms |
| [`AGENTS.md`](AGENTS.md) | Repository navigation, implementation, validation, and agent execution rules |
| [`CHANGELOG.md`](CHANGELOG.md) | Repository-level change history |
| [`docs/README.md`](docs/README.md) | Documentation entry point |

## Full Hash216 file and dependency graph

The repository-wide generated deep index is [REPOSITORY_HASH216_DEPENDENCY_TREE.md](REPOSITORY_HASH216_DEPENDENCY_TREE.md). It binds the Pass 214 complete Git-tree census, Pass 173 dependency observations, Pass 191 three-Hash72 Hash216 identities, and Lane 5 repository capability topology into a reproducible read-only file/dependency graph.

Generation, authority checks, evidence upload, and refresh are defined by [.github/workflows/repository-hash216-dependency-index.yml](.github/workflows/repository-hash216-dependency-index.yml).

### First-class Lane 5 hydration knowledge graph

The file/dependency index is also hydrated into [artifacts/repository_index/LANE5_HASH216_HYDRATION_KNOWLEDGE_GRAPH.json](artifacts/repository_index/LANE5_HASH216_HYDRATION_KNOWLEDGE_GRAPH.json), which promotes discovered system capabilities and constructors into first-class, domain-separated Hash216 knowledge objects while retaining their exact repository-file bindings.

The callable database surface is [hhs_backend/runtime/hhs_pass219_lane5_repository_hydration_knowledge_graph_1_69.py](hhs_backend/runtime/hhs_pass219_lane5_repository_hydration_knowledge_graph_1_69.py). It hydrates the file graph, dependencies, capabilities, constructors, typed knowledge relations, and all 216 Hash216 character positions into restartable SQLite WAL/FULL storage. The generated [database receipt](artifacts/repository_index/LANE5_HASH216_HYDRATION_DATABASE_RECEIPT.json) proves the current projection can be reconstructed into that database without making the generated SQLite file itself source authority.

This Lane 5 map remains candidate-only: discovery and hydration do not mint canonical VM81/Hash72/Hash216 state or automatically promote composition/superedge authority.

## Canonical execution stack

### Runtime authority

- [`hhs_runtime/`](hhs_runtime/) — canonical runtime substrate, VM81 execution/admission surfaces, Hash72/Hash216 integration, native code, pass runtimes, and testing.
  - [`hhs_runtime/core/`](hhs_runtime/core/) — core runtime components.
  - [`hhs_runtime/core_sandbox/`](hhs_runtime/core_sandbox/) — governed compatibility and sandbox authority surfaces.
  - [`hhs_runtime/c/`](hhs_runtime/c/) — C runtime sources.
  - [`hhs_runtime/cpp/`](hhs_runtime/cpp/) — C++ runtime and ABI surfaces.
  - [`hhs_runtime/native/`](hhs_runtime/native/) — native execution components.
  - [`hhs_runtime/include/`](hhs_runtime/include/) — native headers.
  - [`hhs_runtime/acceleration/`](hhs_runtime/acceleration/) — acceleration-specific runtime work.
  - [`hhs_runtime/testing/`](hhs_runtime/testing/) — runtime-focused validation support.
  - [`hhs_runtime/pass218/`](hhs_runtime/pass218/), [`pass219/`](hhs_runtime/pass219/), and [`pass220/`](hhs_runtime/pass220/) — recent pass-scoped runtime implementations.

### Python control and API layers

- [`hhs_python/runtime/`](hhs_python/runtime/) — Python runtime controller and native bridge surfaces.
- [`hhs_backend/`](hhs_backend/) — backend servers, orchestration, assistant/runtime services, APIs, and visual projection.
  - [`hhs_backend/api/`](hhs_backend/api/) — HTTP/API routes.
  - [`hhs_backend/runtime/`](hhs_backend/runtime/) — backend runtime services.
  - [`hhs_backend/websocket/`](hhs_backend/websocket/) — WebSocket transport.
  - [`hhs_backend/visual_server.py`](hhs_backend/visual_server.py) — integrated visual-development server entry point.

### Graph and persistence

- [`hhs_graph/`](hhs_graph/) — receipt and multimodal graph topology.
- [`hhs_storage/`](hhs_storage/) — durable state and persistence primitives.

## Formal contracts and specifications

- [`contracts/`](contracts/) — machine- and human-readable authority contracts.
  - [`contracts/authority/`](contracts/authority/) — authority-specific contracts.
  - Pass-scoped contracts are organized as `contracts/passNNN/`; current repository surfaces include [`pass219/`](contracts/pass219/), [`pass220/`](contracts/pass220/), and [`pass221/`](contracts/pass221/).
- [`docs/HARMONICODE_SPEC_v1.md`](docs/HARMONICODE_SPEC_v1.md) — Harmonicode language/system specification.
- [`docs/HARMONICODE_IR_v1.md`](docs/HARMONICODE_IR_v1.md) — Harmonicode IR.
- [`docs/HHS_KERNEL_INVARIANT_REGISTRY_V1.md`](docs/HHS_KERNEL_INVARIANT_REGISTRY_V1.md) — kernel invariant registry.
- [`docs/HHS_ACCEPTANCE_GATE.md`](docs/HHS_ACCEPTANCE_GATE.md) — acceptance-gate documentation.
- [`docs/HASH72_FORMAL_THEOREM_v1.md`](docs/HASH72_FORMAL_THEOREM_v1.md) — Hash72 formal theorem surface.
- [`docs/HARMONICODE_AXIOM_AND_PROJECTION_REGISTRY.md`](docs/HARMONICODE_AXIOM_AND_PROJECTION_REGISTRY.md) — axiom and projection registry.
- [`docs/HARMONICODE_FORMAL_EVALUATION_PROTOCOL.md`](docs/HARMONICODE_FORMAL_EVALUATION_PROTOCOL.md) — formal evaluation protocol.

## Documentation library

| Directory | Contents |
|---|---|
| [`docs/architecture/`](docs/architecture/) | Architecture and cross-layer design contracts |
| [`docs/deployment/`](docs/deployment/) | Deployment and production operations |
| [`docs/manuals/`](docs/manuals/) | Operational and optimization manuals |
| [`docs/operations/`](docs/operations/) | Operational procedures and records |
| [`docs/research/`](docs/research/) | Research material |
| [`docs/tutorials/`](docs/tutorials/) | Tutorials and learning material |
| [`docs/whitepapers/`](docs/whitepapers/) | White papers and extended manuscripts |
| [`docs/SPECS/`](docs/SPECS/) | Additional specifications |

Pass-specific documentation is organized primarily under `docs/passNNN/`. The current documentation tree extends through [`docs/pass221/`](docs/pass221/), while older pass material may also remain at the repository root for lineage compatibility.

## Native implementation projects

The [`native_projects/`](native_projects/) tree contains pass-scoped native implementations, contracts, validation harnesses, deployment assets, and restartable delivery records.

### Language, compiler, and exact-runtime foundations

- [`native_projects/hhs_harmonicode_language/`](native_projects/hhs_harmonicode_language/)
- [`native_projects/hhs_harmonicode_interpreter/`](native_projects/hhs_harmonicode_interpreter/)
- [`native_projects/hhs_compiler_artifact_pipeline/`](native_projects/hhs_compiler_artifact_pipeline/)
- [`native_projects/hhs_exact_recursive_symbolic_runtime/`](native_projects/hhs_exact_recursive_symbolic_runtime/)
- [`native_projects/hhs_pass159_harmonicode_toolchain/`](native_projects/hhs_pass159_harmonicode_toolchain/)
- [`native_projects/hhs_pass160_validated_transition_runtime/`](native_projects/hhs_pass160_validated_transition_runtime/)

### VM81, hydration, composition, and operation fabrics

- [`native_projects/hhs_pass175_virtual_instruction_processor/`](native_projects/hhs_pass175_virtual_instruction_processor/)
- [`native_projects/hhs_pass175_vm5184_g243/`](native_projects/hhs_pass175_vm5184_g243/)
- [`native_projects/hhs_pass183_probability_hydration/`](native_projects/hhs_pass183_probability_hydration/)
- [`native_projects/hhs_pass186_x64_vm81_q144/`](native_projects/hhs_pass186_x64_vm81_q144/)
- [`native_projects/hhs_pass187_bott_hydration/`](native_projects/hhs_pass187_bott_hydration/)
- [`native_projects/hhs_pass187_composition_fabric/`](native_projects/hhs_pass187_composition_fabric/)
- [`native_projects/hhs_pass188_bott_runtime/`](native_projects/hhs_pass188_bott_runtime/)
- [`native_projects/hhs_pass189_hqlh_runtime/`](native_projects/hhs_pass189_hqlh_runtime/)
- [`native_projects/hhs_pass190_operation_fabric/`](native_projects/hhs_pass190_operation_fabric/)
- [`native_projects/hhs_pass191_dyadic_quartic_phase_lattice/`](native_projects/hhs_pass191_dyadic_quartic_phase_lattice/)

### Recent Pass 219–220 native surfaces

- [`native_projects/hhs_pass219_discrete_transport_conservation/`](native_projects/hhs_pass219_discrete_transport_conservation/)
- [`native_projects/hhs_pass219_ethical_scope_membrane/`](native_projects/hhs_pass219_ethical_scope_membrane/)
- [`native_projects/hhs_pass219_rml13_route_binding/`](native_projects/hhs_pass219_rml13_route_binding/)
- [`native_projects/hhs_pass219_rml14_route_bound_receipt/`](native_projects/hhs_pass219_rml14_route_bound_receipt/)
- [`native_projects/hhs_pass219_rml15_route_reverse_replay/`](native_projects/hhs_pass219_rml15_route_reverse_replay/)
- [`native_projects/hhs_pass220_gfx1_native_render_commands/`](native_projects/hhs_pass220_gfx1_native_render_commands/)

## Visual environment and applications

- [`hhs_gui/`](hhs_gui/) — primary GUI and visual runtime surface.
  - [`hhs_gui/rendering/`](hhs_gui/rendering/) — rendering layer.
  - [`hhs_gui/runtime/`](hhs_gui/runtime/) — GUI runtime integration.
  - [`hhs_gui/runtime_apps/`](hhs_gui/runtime_apps/) — runtime applications.
  - [`hhs_gui/runtime_os/`](hhs_gui/runtime_os/) — runtime-OS visual surfaces.
  - [`hhs_gui/spatial_environment/`](hhs_gui/spatial_environment/) — spatial environment.
- [`applications/`](applications/) — user-facing application packages:
  - [`applications/holofractal_harmonizer/`](applications/holofractal_harmonizer/)
  - [`applications/pass174_visual_ide/`](applications/pass174_visual_ide/)
  - [`applications/probability_hydration_studio/`](applications/probability_hydration_studio/)
  - [`applications/storybook_reel_studio/`](applications/storybook_reel_studio/)

## Validation and CI entry points

Repository-level baseline validation:

```bash
python hhs_runtime_smoke_tests_v1.py
python hhs_regression_suite_v1.py
python hhs_v1_bundle_runner.py
```

Pass-specific validation belongs with the implementation it validates. Example:

```bash
make -C native_projects/hhs_pass190_operation_fabric validate
```

CI configuration and automation live under [`.github/`](.github/).

## Deployment and operations

- [`docs/deployment/`](docs/deployment/) — deployment documentation.
- [`docs/deployment/DIGITALOCEAN_INSTALLATION_OPERATIONS_MAINTENANCE.md`](docs/deployment/DIGITALOCEAN_INSTALLATION_OPERATIONS_MAINTENANCE.md) — DigitalOcean installation, operation, backup, restore, rollback, security, and maintenance.
- [`docs/operations/`](docs/operations/) — operational procedures and state records.
- Root `start.sh` remains the integrated local startup entry point described by the README.

## Pass and artifact naming conventions

The repository intentionally preserves historical evidence. Use the pass number as the primary join key across layers:

| Pattern | Meaning |
|---|---|
| `CHANGELOG_PASS_NNN.md` | Pass-specific history and delivery notes |
| `*_PASS_NNN.md`, `*_PASS_NNN.json` | Pass evidence, reports, witnesses, registries, and snapshots |
| `contracts/passNNN/` | Normative pass contracts |
| `docs/passNNN/` | Pass documentation and formalization |
| `hhs_runtime/passNNN/` | Pass-scoped runtime implementation |
| `native_projects/hhs_passNNN_*/` | Native pass implementation/project nucleus |

Some older passes use suffixes such as `_1`, `_2`, or historical naming variants. Preserve those names as lineage rather than renaming them solely for cosmetic consistency.

## Canonical path policy

- Prefer structured package paths for new canonical implementation.
- Treat root-level compatibility modules and historical pass artifacts as lineage/compatibility surfaces unless the applicable contract explicitly makes them authoritative.
- Do not bypass VM81 admission, Hash72 receipt lineage, Hash216 identity/topology, exact arithmetic, ordered-product semantics, or replay requirements merely to simplify integration.
- When a new long-lived subsystem becomes canonical, add its stable entry point to this index.
- Do not turn this file into an exhaustive generated manifest; keep it focused on durable navigation and use pass naming conventions to locate detailed evidence.

## Fast repository lookup

Examples:

```bash
# Find all tracked files associated with a pass.
git ls-files | grep -i 'pass219'

# Find canonical and compatibility references to a subsystem.
git grep -n 'Hash216'

# List native pass projects.
find native_projects -maxdepth 1 -type d -name 'hhs_pass*' | sort

# List pass documentation.
find docs -maxdepth 1 -type d -name 'pass*' | sort
```

For current system state and startup instructions, return to [`README.md`](README.md).

## Expanded HARMONICODE course and mathematical-corpus source

- [Uploaded expanded course, Modules 0–190 with restored M139/M140](docs/course/HARMONICODE_Algebra_Course_Expanded_0_190.md) — additive user-supplied mathematical text, retaining original ordered equations and module-specific proof-status boundaries.
- [Expanded module/provenance index](contracts/pass220/HARMONICODE_COURSE_EXPANSION_INDEX_V1.json) — 191 indexed module headings, source blob, reconstructed M15–M26, no missing slots.
- [Expansion fail-closed validator](tests/pass220/test_harmonicode_course_expansion_index_v1.py) — source and numbering integrity without VM81/Hash72/Hash216 mutation.
- [Course/proof-corpus crosswalk](docs/course/PROOF_CORPUS_OPENAI_CROSSWALK.md) — inherited 0–123 registry and additive new-source boundary.

The older 0–123 course file and existing crosswalk remain preserved as a previously pinned source. New content does not constitute an automatic proof promotion or native runtime receipt.

## Course restoration: M139–M140 and new M190 (2026-11-11)

The restored expanded course contains exactly **191 unique module headings, M000–M190 in order**. Modules 139 and 140 occur between M138 and M141 with their original typed expressions and HNAN0 guards. The previous 0–189 edition remains as a historical additive source. The expansion index is repinned to the 0–190 edition; the frozen 0–123 course and its V1 source identity remain unchanged.

- **M139:** `u⁷² = 1` is the declared exact base-clock wrap. The ordered `L₁R₁` and guarded denominator `det(XY)+1` are preserved, but no numerical trace, cross-shell coupling, or scale-invariance proof is inferred without the necessary operands and witness.
- **M140:** `R_boundaryᵀR_boundary = I₂` applies on the certified orthogonal branch. Nonzero residual norm is preserved by the rotor; sink routing requires its own address, alignment, route, and return-lineage certificate. HNAN0 quarantine is not itself a verified annihilation.
- **M190:** the supplied exact scalar polynomial consensus, Bézout certificate, resultant, and shared reciprocal branches are recorded with their claimed executed scope; this does **not** certify complete native ordered equivalence or canonical runtime admission.

The read-only corpus CI validator checks these three module-presence and boundary markers, the complete numbering, pinned source blob, and absence of unauthorized proof promotion.

### HARMONICODE course module native service ports

The M000–M190 module selector is exposed by `hhs_exact_pass220_course_module_execute_route` in [the additive native C ABI](hhs_runtime/include/hhs_pass220_course_module_vm81_route_v1.h). Its implementation executes a caller-supplied VM81 opcode program through the existing C VM81 candidate executor, then forwards the resulting exact 81×64-bit frame through `hhs_exact_pass219_rna_vm5184_route` to the existing Pass 219 C++ cell wall. [GNUmakefile](GNUmakefile) links the exported entrypoint into the native runtime. The [native smoke test](tests/pass220/test_pass220_course_module_native_port_v1.py) checks all 191 selectors in the linked ABI.

Module selection and prelowered opcode execution are not the same as generating each module's opcode program. Source-equation lowering for M000–M190 remains to be implemented through the existing C/Pass159 ingress pipeline, preserving the course's ordered expressions and existing VM81 egress.

## Unified Hash216 graph · Pass 190 registration inventory

The [read-only compiler](tools/hhs_unified_hash216_pass190_v1.py) implements the registration slice of the [amended contract](contracts/architecture/HHS_UNIFIED_HASH216_DEPENDENCY_GRAPH_AMENDED_CONTRACT_V1.json). It reads four pinned Git blobs without importing registry code. COMPLETE applies only to the base and Iteration 6–7 registrations. All 42 nodes remain unverified. The 21 pure registrations still require runtime eligibility checks. The other 21 remain outside the worker path. No graph authority, native address or receipt is issued.

Use Python 3.11+ with jsonschema 4 from the repository root. Select a full reviewed commit and capture stdout only on success. Keep generated output outside tracked source.

```bash
commit=$(git --no-replace-objects rev-parse HEAD)
python tools/hhs_unified_hash216_pass190_v1.py "$commit"
python tools/hhs_unified_hash216_pass190_v1.py "$commit" --check /path/to/inventory.json
python -m unittest discover -s tests -p 'test_hhs_unified_hash216_pass190_v1.py' -v
```

Registry or contract blob changes require explicit source review and reconciliation before updating the pins and census. Preserve operation order, identities and dispositions. Full repository discovery, graph composition and native acceptance remain separate.

### Pass 190 native ABI projection

Add `--native-abi` to both the compile and check commands above to include the [C header](native_projects/hhs_pass190_operation_fabric/native/include/hhs_pass190_abi.h), implementation, generated descriptor table and [ABI manifest](native_projects/hhs_pass190_operation_fabric/native/generated/HHS_NATIVE_ABI_MANIFEST_V1.json). This profile preserves the 42 registration nodes, all 14 public declarations in header order, ten native operation bindings in zero-based slot order and four independent support functions. The one-based dependency order is for interface parity only. It makes no runtime dispatch or authority claim. COMPLETE covers only the pinned Pass 190 inventories. Other C/C++ surfaces remain outside this profile.

### Native source and export discovery

The [repository scanner](tools/hhs_unified_native_discovery_v1.py) extends the Pass 190 profile. See the [read-only CI job](.github/workflows/hhs-native-inventory.yml) for pinned parser versions. From the root run `python -m tools.hhs_unified_native_discovery_v1 FULL_COMMIT --summary`. Omit --summary to obtain the discovery document. Use --elf with a local built runtime for optional nm observations and --check FILE to compare an independent rebuild.

Resolve each candidate key through the SHA-256 of the exact Git path bytes, blob ID and byte offsets. Signature spans are half-open. Ordered declarations remain distinct. PARSED describes syntax only. PARTIAL retains gaps including aliases and macro definitions. The scan uses extension-based C/C++ grammars without preprocessing. Conditional code, template instantiations, assembly, generated exports, indirect aliases and mangled names require additional reconciliation. Export matches are name-only and never establish source provenance, typed parity or canonical authority.
