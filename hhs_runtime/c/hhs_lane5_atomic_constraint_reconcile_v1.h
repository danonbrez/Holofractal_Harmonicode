#ifndef HHS_LANE5_ATOMIC_CONSTRAINT_RECONCILE_V1_H
#define HHS_LANE5_ATOMIC_CONSTRAINT_RECONCILE_V1_H

/* Pure native Lane 5 computation over independently supplied exact witnesses.
 * Does not evaluate the ethical laws, grant authority, mint Hash72/Hash216,
 * persist state, or bypass the existing Pass 219 E01-E18 membrane.
 */
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct hhs_lane5_atomic_witness_v1 {
    uint8_t present;
    int8_t phase;                /* FAIL=-1, UNRESOLVED=0, PASS=+1 */
    int64_t residual_numerator;  /* exact signed rational */
    uint64_t residual_denominator; /* exact positive rational */
    const char *witness_ref;     /* non-empty external witness identity */
} hhs_lane5_atomic_witness_v1;

typedef struct hhs_lane5_atomic_fold_v1 {
    int8_t phase; /* computed classification, not VM81 admission */
    uint8_t complete;
    uint8_t exact_agreement;
    uint8_t all_residuals_zero;
    uint64_t missing_mask;
    uint64_t discrepancy_mask;
} hhs_lane5_atomic_fold_v1;

/* Witnesses are indexed by declared modality order (0..63); missing, invalid
 * or inconsistent required witnesses cannot result in PASS. Functions use
 * only integer arithmetic; no product of denominators, no float, no hash mint.
 * Returns 0 only for invalid API arguments; 1 for a populated observation.
 */
int hhs_lane5_atomic_constraint_fold_v1(
    const hhs_lane5_atomic_witness_v1 *witnesses,
    uint32_t modality_count,
    uint64_t required_mask,
    hhs_lane5_atomic_fold_v1 *out
);

#ifdef __cplusplus
}
#endif
#endif
