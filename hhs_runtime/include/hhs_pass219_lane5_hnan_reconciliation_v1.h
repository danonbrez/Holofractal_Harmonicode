#ifndef HHS_PASS219_LANE5_HNAN_RECONCILIATION_V1_H
#define HHS_PASS219_LANE5_HNAN_RECONCILIATION_V1_H

#include "hhs_pass219_lane5_hnan_global_constraint_1_63.h"

#ifdef __cplusplus
extern "C" {
#endif

#define HHS_EXACT_PASS219_HNAN_RECONCILIATION_V1 UINT32_C(1)

typedef enum HHSExactPass219HNANEvaluationV1 {
    HHS_EXACT_HNAN_EVALUATION_INVALID = 0,
    HHS_EXACT_HNAN_NO_APPLICABLE_CONSTRAINT_EVALUATION = 1,
    HHS_EXACT_HNAN_EVALUATED = 2
} HHSExactPass219HNANEvaluationV1;

typedef struct HHSExactPass219HNANReconciliationV1 {
    uint32_t struct_size;
    uint32_t version;
    uint32_t applicability_mask; /* Bit i refers to submitted position i, never rule_id. */
    uint32_t evaluation;
    int8_t minimum; /* Defined only for HHS_EXACT_HNAN_EVALUATED. */
    int8_t values[HHS_EXACT_PASS219_HNAN_GLOBAL_RULE_COUNT];
    HHSExactPass219HNANResolutionV1 resolutions[HHS_EXACT_PASS219_HNAN_GLOBAL_RULE_COUNT];
    HHSExactPass219HNANGlobalReceiptV1 ordered_receipt;
} HHSExactPass219HNANReconciliationV1;

/* Resolve all 1..15 claims in order, including inapplicable positions. Preserve
 * the unfiltered 1.63 receipt. A zero mask has no minimum. No result authorizes
 * admission or changes mandatory preflight. Errors invalidate the entire output.
 * Supply distinct input and output storage. */
HHS_EXACT_API HHSExactStatus hhs_exact_pass219_hnan_reconcile_v1(
    const HHSExactPass219HNANClaimV1 *claims,
    size_t claim_count,
    uint32_t applicability_mask,
    HHSExactPass219HNANReconciliationV1 *out
);

#ifdef __cplusplus
}
#endif
#endif
