#include "hhs_lane5_atomic_constraint_reconcile_v1.h"

#include <stddef.h>
#include <stdint.h>
#include <string.h>

/* Fraction equality without signed overflow or cross multiplication.
 * Convert INT64_MIN to an unsigned magnitude without negating INT64_MIN.
 */
static uint64_t magnitude(int64_t x) {
    return x < 0 ? (uint64_t)(-(x + 1)) + UINT64_C(1) : (uint64_t)x;
}
static uint64_t gcd_u64(uint64_t a, uint64_t b) {
    while (b != 0) {
        uint64_t t = a % b;
        a = b;
        b = t;
    }
    return a;
}
static int equal_rational(const hhs_lane5_atomic_witness_v1 *a,
                          const hhs_lane5_atomic_witness_v1 *b) {
    if (a->residual_numerator == 0 || b->residual_numerator == 0)
        return a->residual_numerator == 0 && b->residual_numerator == 0;
    if ((a->residual_numerator < 0) != (b->residual_numerator < 0))
        return 0;
    const uint64_t x = magnitude(a->residual_numerator);
    const uint64_t y = magnitude(b->residual_numerator);
    const uint64_t gx = gcd_u64(x, a->residual_denominator);
    const uint64_t gy = gcd_u64(y, b->residual_denominator);
    return x / gx == y / gy &&
           a->residual_denominator / gx == b->residual_denominator / gy;
}

int hhs_lane5_atomic_constraint_fold_v1(
    const hhs_lane5_atomic_witness_v1 *witnesses,
    uint32_t modality_count,
    uint64_t required_mask,
    hhs_lane5_atomic_fold_v1 *out
) {
    if (witnesses == NULL || out == NULL || modality_count == 0 ||
        modality_count > 64 || required_mask == 0)
        return 0;
    const uint64_t legal = modality_count == 64 ? UINT64_MAX :
                           (UINT64_C(1) << modality_count) - UINT64_C(1);
    if ((required_mask & ~legal) != 0)
        return 0;
    memset(out, 0, sizeof(*out));
    out->phase = 1;
    out->complete = 1;
    out->exact_agreement = 1;
    out->all_residuals_zero = 1;
    const hhs_lane5_atomic_witness_v1 *first = NULL;
    int any_failed = 0;
    for (uint32_t i = 0; i < modality_count; ++i) {
        const uint64_t bit = UINT64_C(1) << i;
        if ((required_mask & bit) == 0)
            continue;
        const hhs_lane5_atomic_witness_v1 *w = &witnesses[i];
        if (w->present != 1 || w->witness_ref == NULL ||
            w->witness_ref[0] == '\0' || w->residual_denominator == 0 ||
            (w->phase != -1 && w->phase != 0 && w->phase != 1)) {
            out->complete = 0;
            out->missing_mask |= bit;
            if (w->present == 1)
                out->discrepancy_mask |= bit;
            continue;
        }
        if (w->phase == -1)
            any_failed = 1;
        if (w->phase == 0 && out->phase > 0)
            out->phase = 0;
        if (w->residual_numerator != 0)
            out->all_residuals_zero = 0;
        if (first == NULL) {
            first = w;
        } else if (!equal_rational(first, w) || first->phase != w->phase) {
            out->exact_agreement = 0;
            out->discrepancy_mask |= bit;
        }
        if (w->phase == 1 && w->residual_numerator != 0) {
            out->exact_agreement = 0;
            out->discrepancy_mask |= bit;
        }
    }
    if (!out->complete)
        out->all_residuals_zero = 0;
    if (any_failed || (out->complete && !out->all_residuals_zero))
        out->phase = -1;
    else if (!out->complete || !out->exact_agreement ||
             out->discrepancy_mask != 0 || !out->all_residuals_zero)
        out->phase = 0;
    /* No success is derived from consensus alone: all required witnesses
     * must be present, exactly agree, and independently satisfy zero residual.
     * The caller still must use the inherited ethical membrane and VM81.
     */
    return 1;
}
