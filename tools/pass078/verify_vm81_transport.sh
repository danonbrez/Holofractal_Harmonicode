#!/usr/bin/env bash
# Independent regression evidence only. Pass 078 remains the admission authority.
set -euo pipefail
export GIT_NO_REPLACE_OBJECTS=1
cd "$(git rev-parse --show-toplevel)"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
kernel=hhs_runtime/HARMONICODE_VM_RUNTIME.c
prior=0f28b179a9eadd8afb133a0c880c1d14b45e1317
carrier=tests/hhs_vm81_carrier.c
g3=tests/pass220/test_hhs_pass220_g3_ouroboros_vm81_native_v1.c
git merge-base --is-ancestor "$prior" HEAD
git show "$prior:$kernel" > "$tmp/prior.c"
check_blob() {
    test "$(git hash-object "$1")" = "$2"
}
check_blob "$tmp/prior.c" 92afd8d0e26119b6db6420740c05db25a37d389a
check_blob "$kernel" 9a3fa1f25fb17d5c75eedee81eecbac4f6ca905a
check_blob "$carrier" 880a2fd9b0d98457c1ff8b4a968ba5b9f85b6333
check_blob "$g3" 53a354b4072f04dd5587124c16a5b89438df3783
test "$(wc -c < "$kernel")" -eq 76686
echo "1c89bd8a084bb26e9de3afd62e781c478a41d5f307286cef343be2d24c9bab77  $kernel" | sha256sum -c -
flags=(-std=c11 -O2 -Wall -Wextra -Werror -pedantic)
gcc "${flags[@]}" "$carrier" -lm -o "$tmp/carrier"
"$tmp/carrier"
gcc "${flags[@]}" "$g3" -lm -o "$tmp/g3"
"$tmp/g3"
gcc -std=c11 -O2 "$tmp/prior.c" -lm -o "$tmp/prior"
gcc "${flags[@]}" "$kernel" -lm -o "$tmp/current"
for seed in 0 1 17 71 5184; do
    for version in prior current; do
        "$tmp/$version" --loshu --seed "$seed" --trace > "$tmp/$version.log"
        test "$(grep -c '^RECEIPT:' "$tmp/$version.log")" -eq 14
    done
    cmp "$tmp/prior.log" "$tmp/current.log"
    echo "seed=$seed receipts=14 trace=identical"
done
