# Pass 219 Lane 5 ordered HNAN reconciliation

This change extends the shared native ABI on main `8ee5dd22fcac29f99d70346c5e3b6b01842672eb`. The integration reference is PR #914 at `05354b6633df6a157cca9415f35fe31ff0947cc4`, including [UCI-R3](https://github.com/danonbrez/Holofractal_Harmonicode/blob/05354b6633df6a157cca9415f35fe31ff0947cc4/contracts/pass219/HHS_LANE5_CONSTRAINT_BOUNDED_UNDERSTANDING_INHERITANCE_CONTRACT_V1.json#L147-L164). The original HNAN 1.63 source, mandatory rule table and signed preflight remain unchanged.

## Calling the shared runtime

Include `hhs_pass219_lane5_hnan_reconciliation_v1.h` and call `hhs_exact_pass219_hnan_reconcile_v1(claims, count, applicability_mask, &result)`. The header and implementation are in `hhs_runtime/include/hhs_pass219_lane5_hnan_reconciliation_v1.h` and `hhs_runtime/c/hhs_pass219_lane5_hnan_reconciliation_v1.c`.

- Use the 1.63 range of 1 through 15 claims. Position zero is the low bit. Preserve input order, including duplicate rules. The caller supplies contextual applicability separately. It cannot remove any mandatory preflight rule.
- Check API status first. An invalid claim, including one after a stop or at an excluded position, invalidates the output. An invalid count, null pointer or mask outside the vector is an API error.
- The original unfiltered receipt retains its prefix, reasons, request count and first stop. Every input also has a resolution and a trinary value in the same position. Verified maps to +1, unresolved to 0 and rejected to −1.
- Read the minimum only when evaluation equals `HHS_EXACT_HNAN_EVALUATED`. An all-zero applicability mask produces `HHS_EXACT_HNAN_NO_APPLICABLE_CONSTRAINT_EVALUATION`. No outcome grants admission, persistence or receipt authority.

| Ordered claims | Applicable positions | Original decision | Values | Minimum |
|---|---|---|---|---|
| Unknown rule, forbidden commutation | Both | Unresolved | 0, −1 | −1 |
| Forbidden commutation, unknown rule | Both | Rejected | −1, 0 | −1 |
| Unknown rule, forbidden commutation | First | Unresolved | 0, −1 | 0 |
| Unknown rule, forbidden commutation | Neither | Unresolved | 0, −1 | Undefined |

The GNUmakefile links the reconciliation object into libhhs_runtime alongside the inherited resolver. The standalone exact ABI translation unit and aggregate header retain their original bytes. Link callers against the shared runtime.

## Module 4 source custody

The pinned corpus uses the 13-module course. The same path now contains the expanded course. The Module 4 binding checks the expanded file and its ordered gates, then replays the original corpus with the exact archived Git blob `2744e9ecf1f260ff9a5a02870320698ee2d7dcaf` from the existing source freeze. The candidate evidence identifies the archive and the successor separately. The original manifest and course files remain untouched. This replay is scoped to the inherited Module 4 check. It does not migrate the general whitepaper corpus.

## Reproduction

Run from the repository root with a C11 compiler, C++17, OpenSSL and pytest.

```sh
make -f GNUmakefile c-kernel
cc -std=c11 -O2 -Wall -Wextra -Werror -Ihhs_runtime/include \
  tests/pass219/test_pass219_lane5_hnan_global_constraint_1_63.c \
  -Lhhs_runtime/builds -lhhs_runtime -lcrypto -o /tmp/test_hnan_reconciliation
LD_LIBRARY_PATH="$PWD/hhs_runtime/builds" /tmp/test_hnan_reconciliation
python3 -m pytest -q \
  tests/pass219/test_pass219_lane5_hnan_global_constraint_1_63.py \
  tests/pass219/test_pass219_hnan_4x4_recursive_gate_v1.py \
  tests/pass219/test_pass219_lane5_genesis_orientation_u9_qe_bridge.py \
  tests/pass220/test_pass220_recursive_hnan_native_rule_preflight_v1.py \
  tests/pass220/test_pass220_hnan_all_branch_native_trace_v1.py \
  tests/pass220/test_pass220_course_m4_inherited_hnan_phase_binding_v1.py
```

Local validation on the main-based candidate passed the native regression and all 39 focused Python tests. The C test compares all 1,092 words of lengths one through six under all 55,986 masks. With all positions applicable, 423 ordered receipts stop at unresolved before a later rejection. It also checks the 15-claim boundary and malformed input. No QSD code runs here. The wider PR #914 release gates, joint witnesses and deployment remain separate.
