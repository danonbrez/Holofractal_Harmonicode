import HHS
import Lean

/- Replay with lake env lean tests/pass219/qsdx_lambda_oc_kernel.lean
   Import the public HHS root so a missing integration edge fails this check. -/
open Lean HHS.Pass219.LambdaOC

run_cmd do
  let claims := [
    ``recover, ``injective, ``image_iff, ``exchange, ``encode_add, ``encode_scale,
    ``reconstruction, ``transport_sym, ``transport_skew, ``orthogonality,
    ``factorization, ``bracket_skew, ``ordered_products, ``ordered_coupling,
    ``distinct_orders, ``Signed.fourth_shift, ``Signed.direct_mirror,
    ``Signed.mirror_direct, ``Signed.fourth_nonzero, ``Signed.no_direct_skew,
    ``Signed.no_order_collapse, ``Signed.signed_coupling, ``Signed.full_space,
    ``Signed.outside_image]
  unless claims.length == 24 && claims.eraseDups.length == 24 do
    throwError "expected 24 distinct theorems"
  let env ← getEnv
  for claim in claims do
    unless (`HHS.Pass219.LambdaOC).isPrefixOf claim do
      throwError "wrong namespace: {claim}"
    unless (env.find? claim).any (fun info => info.isTheorem) do
      throwError "expected theorem: {claim}"
    let deps ← collectAxioms claim
    for dep in deps do
      unless dep == ``propext || dep == ``Quot.sound do
        throwError "unexpected axiom {dep} in {claim}"
    logInfo m!"{claim} {deps}"
  logInfo m!"Lambda_OC HHS theorem audit passed ({claims.length} claims)"
