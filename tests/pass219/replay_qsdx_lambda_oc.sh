#!/usr/bin/env bash
# From the repository root. Keep mutations out of the library and its build tree.
set -euo pipefail

proof=formal/lean/HHS/Pass219/LambdaOC.lean
audit=tests/pass219/qsdx_lambda_oc_kernel.lean
test "$(cat lean-toolchain)" = leanprover/lean4:v4.34.0
lake env lean --version | grep -F 'version 4.34.0,'
lake build HHS
lake env leanchecker HHS
lake env lean "$audit"

scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT

reject_mutation() {
    local name=$1 source=$2 edit=$3 expected=$4
    local file="$scratch/$name.lean" log="$scratch/$name.log"
    sed "$edit" "$source" > "$file"
    if cmp -s "$file" "$source" || lake env lean "$file" > "$log" 2>&1; then
        echo "Missing or accepted mutation: $name" >&2
        exit 1
    fi
    if ! grep -Fq "$expected" "$log"; then
        cat "$log" >&2
        exit 1
    fi
    echo "Rejected $name"
}

reject_mutation missingTranspose "$proof" 's/(false, j) => Y j i/(false, j) => Y i j/' \
    'Not a definitional equality'
reject_mutation wrongPhase "$proof" 's/-sign (phase o i) \* sign (s i)/sign (phase o i) * sign (s i)/' \
    'unsolved goals'
reject_mutation duplicate "$audit" 's/``exchange,/``injective,/' 'expected 24 distinct theorems'
reject_mutation definition "$audit" 's/``exchange,/``encode,/' 'expected theorem: HHS.Pass219.LambdaOC.encode'
reject_mutation unproved "$audit" '
    /^run_cmd do/i\
axiom HHS.Pass219.LambdaOC.unjustified : False\
theorem HHS.Pass219.LambdaOC.unchecked : False := HHS.Pass219.LambdaOC.unjustified
    s/``exchange,/``unchecked,/
' 'unexpected axiom HHS.Pass219.LambdaOC.unjustified'
