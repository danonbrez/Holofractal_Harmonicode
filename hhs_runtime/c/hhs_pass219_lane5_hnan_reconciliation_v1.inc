#include "../include/hhs_pass219_lane5_hnan_reconciliation_v1.h"

#include <string.h>

HHSExactStatus hhs_exact_pass219_hnan_reconcile_v1(
    const HHSExactPass219HNANClaimV1 *claims,
    size_t claim_count,
    uint32_t applicability_mask,
    HHSExactPass219HNANReconciliationV1 *out
) {
    HHSExactPass219HNANReconciliationV1 result;
    HHSExactStatus status;
    size_t i;

    if (out == NULL)
        return HHS_EXACT_STATUS_INVALID_ARGUMENT;
    memset(out, 0, sizeof(*out));
    if (claims == NULL || claim_count == 0U ||
        claim_count > HHS_EXACT_PASS219_HNAN_GLOBAL_RULE_COUNT ||
        (applicability_mask >> claim_count) != 0U)
        return HHS_EXACT_STATUS_INVALID_ARGUMENT;

    memset(&result, 0, sizeof(result));
    result.struct_size = (uint32_t)sizeof(result);
    result.version = HHS_EXACT_PASS219_HNAN_RECONCILIATION_V1;
    result.applicability_mask = applicability_mask;
    result.evaluation = HHS_EXACT_HNAN_NO_APPLICABLE_CONSTRAINT_EVALUATION;

    /* Preserve the original first-stop receipt, including its prefix mask.
     * Only the separate component scan visits positions after that stop. */
    status = hhs_exact_pass219_hnan_resolve_set(
        claims, claim_count, &result.ordered_receipt);
    if (status != HHS_EXACT_STATUS_OK)
        return status;

    for (i = 0; i < claim_count; ++i) {
        status = hhs_exact_pass219_hnan_resolve(&claims[i], &result.resolutions[i]);
        if (status != HHS_EXACT_STATUS_OK)
            return status;
        switch (result.resolutions[i].decision) {
        case HHS_EXACT_HNAN_DECISION_VERIFIED:
            result.values[i] = 1;
            break;
        case HHS_EXACT_HNAN_DECISION_UNRESOLVED:
            result.values[i] = 0;
            break;
        case HHS_EXACT_HNAN_DECISION_REJECTED:
            result.values[i] = -1;
            break;
        default:
            return HHS_EXACT_STATUS_INVARIANT_FAILURE;
        }
        if ((applicability_mask & (UINT32_C(1) << i)) == 0U)
            continue;
        if (result.evaluation != HHS_EXACT_HNAN_EVALUATED ||
            result.values[i] < result.minimum)
            result.minimum = result.values[i];
        result.evaluation = HHS_EXACT_HNAN_EVALUATED;
    }
    *out = result;
    return HHS_EXACT_STATUS_OK;
}
