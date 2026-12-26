#include "hhs_pass220_course_ers_composition_v1.h"
#include <string.h>

/* Exact M005 List expression, not its projected integer output. */
static const char ers_source[] = "List(\n  List((x*y), x+y, (y*x)),\n  List((x*y)-(z*w), x+y-z-w+(x*y)+(y*x)-(z*w)-(w*z), (w*z)-(y*x)),\n  List((w*z), z+w, (z*w))\n)";
_Static_assert(sizeof(ers_source) == HHS_COURSE_ERS_SOURCE_BYTES + 1U, "source width");

/* Source-specialized ordered term lowering, preserving each occurrence. */
static const HHSCourseERSTermV1 ers_terms[HHS_COURSE_ERS_TERMS] = {
    {HHS_COURSE_ERS_XY,1},
    {HHS_COURSE_ERS_X,1},{HHS_COURSE_ERS_Y,1},
    {HHS_COURSE_ERS_YX,1},
    {HHS_COURSE_ERS_XY,1},{HHS_COURSE_ERS_ZW,-1},
    {HHS_COURSE_ERS_X,1},{HHS_COURSE_ERS_Y,1},{HHS_COURSE_ERS_Z,-1},{HHS_COURSE_ERS_W,-1},
    {HHS_COURSE_ERS_XY,1},{HHS_COURSE_ERS_YX,1},{HHS_COURSE_ERS_ZW,-1},{HHS_COURSE_ERS_WZ,-1},
    {HHS_COURSE_ERS_WZ,1},{HHS_COURSE_ERS_YX,-1},
    {HHS_COURSE_ERS_WZ,1},
    {HHS_COURSE_ERS_Z,1},{HHS_COURSE_ERS_W,1},
    {HHS_COURSE_ERS_ZW,1}
};
static const uint8_t ers_offsets[HHS_COURSE_ERS_CELLS + 1U] = {0,1,3,4,6,14,16,17,19,20};

static int add_term(int8_t coeff[3], HHSCourseERSTermV1 term,
                    const HHSExactPass219HHCQSymbolicCarrierV1 *carrier) {
    uint8_t symbol;
    switch (term.role) {
    case HHS_COURSE_ERS_X: coeff[0] += term.sign; return 1;
    case HHS_COURSE_ERS_Y:
        if (!carrier->y_opposes_x) return 0;
        coeff[0] -= term.sign; return 1;
    case HHS_COURSE_ERS_Z: coeff[1] += term.sign; return 1;
    case HHS_COURSE_ERS_W:
        if (!carrier->w_opposes_z) return 0;
        coeff[1] -= term.sign; return 1;
    case HHS_COURSE_ERS_XY: symbol = carrier->xy_symbol; break;
    case HHS_COURSE_ERS_YX: symbol = carrier->yx_symbol; break;
    case HHS_COURSE_ERS_ZW: symbol = carrier->zw_symbol; break;
    case HHS_COURSE_ERS_WZ: symbol = carrier->wz_symbol; break;
    default: return 0;
    }
    /* Only the inherited typed ordered-product symbols project to units. */
    if (symbol == HHS_EXACT_PASS219_HHCQ_PHASE_SYMBOL_I4)
        coeff[2] += term.sign;
    else if (symbol == HHS_EXACT_PASS219_HHCQ_PHASE_SYMBOL_I2)
        coeff[2] -= term.sign;
    else
        return 0;
    return 1;
}

HHSExactStatus hhs_exact_pass220_course_ers_compose(
    const char *source, size_t source_length,
    const HHSExactPass219HHCQStructuralPhaseLiftV1 *lift,
    HHSCourseERSCompositionV1 *out) {
    HHSCourseERSCompositionV1 candidate;
    HHSExactStatus status;
    unsigned cell, k;
    if (out == NULL) return HHS_EXACT_STATUS_INVALID_ARGUMENT;
    memset(out, 0, sizeof(*out));
    if (source == NULL || lift == NULL) return HHS_EXACT_STATUS_INVALID_ARGUMENT;
    if (source_length != HHS_COURSE_ERS_SOURCE_BYTES ||
        memcmp(source, ers_source, HHS_COURSE_ERS_SOURCE_BYTES) != 0)
        return HHS_EXACT_STATUS_INVARIANT_FAILURE;
    status = hhs_exact_pass219_hhcq_structural_phase_lift_validate(lift);
    if (status != HHS_EXACT_STATUS_OK) return status;
    memset(&candidate, 0, sizeof(candidate));
    candidate.struct_size = (uint32_t)sizeof(candidate);
    candidate.version = HHS_COURSE_ERS_VERSION;
    memcpy(&candidate.lift, lift, sizeof(*lift));
    memcpy(candidate.source, source, source_length);
    memcpy(candidate.terms, ers_terms, sizeof(ers_terms));
    memcpy(candidate.cell_offset, ers_offsets, sizeof(ers_offsets));
    for (cell = 0; cell < HHS_COURSE_ERS_CELLS; ++cell) {
        for (k = candidate.cell_offset[cell]; k < candidate.cell_offset[cell + 1U]; ++k)
            if (!add_term(candidate.coefficients[cell], candidate.terms[k], &candidate.lift.carrier))
                return HHS_EXACT_STATUS_INVARIANT_FAILURE;
        if (candidate.coefficients[cell][0] == 0 && candidate.coefficients[cell][1] == 0) {
            candidate.normalized_valid[cell] = 1U;
            candidate.normalized[cell] = candidate.coefficients[cell][2];
        }
    }
    candidate.candidate_only = 1U;
    memcpy(out, &candidate, sizeof(candidate));
    return HHS_EXACT_STATUS_OK;
}
