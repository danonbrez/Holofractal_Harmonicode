#ifndef HHS_PASS220_COURSE_ERS_COMPOSITION_V1_H
#define HHS_PASS220_COURSE_ERS_COMPOSITION_V1_H

#include "hhs_pass219_hhcq_structural_phase_lift_1_33.h"
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define HHS_COURSE_ERS_SOURCE_BYTES 127U
#define HHS_COURSE_ERS_CELLS 9U
#define HHS_COURSE_ERS_TERMS 20U
#define HHS_COURSE_ERS_VERSION UINT32_C(0x00010000)

/* Ordered role identity is distinct from its phase symbol or projection. */
typedef enum HHSCourseERSRoleV1 {
    HHS_COURSE_ERS_X = 0, HHS_COURSE_ERS_Y, HHS_COURSE_ERS_Z, HHS_COURSE_ERS_W,
    HHS_COURSE_ERS_XY, HHS_COURSE_ERS_YX, HHS_COURSE_ERS_ZW, HHS_COURSE_ERS_WZ
} HHSCourseERSRoleV1;

typedef struct HHSCourseERSTermV1 {
    uint8_t role;
    int8_t sign;
} HHSCourseERSTermV1;

/* The original terms and hydrated structural carrier survive normalization.
 * Coefficients are in the formal additive basis (x,z,unit) under the inherited
 * reciprocal-opposition and ordered-product relations. No scalar semantics
 * are assigned to x or z. This is a local candidate, not a VM81 admission. */
typedef struct HHSCourseERSCompositionV1 {
    uint32_t struct_size;
    uint32_t version;
    HHSExactPass219HHCQStructuralPhaseLiftV1 lift;
    char source[HHS_COURSE_ERS_SOURCE_BYTES + 1U];
    HHSCourseERSTermV1 terms[HHS_COURSE_ERS_TERMS];
    uint8_t cell_offset[HHS_COURSE_ERS_CELLS + 1U];
    int8_t coefficients[HHS_COURSE_ERS_CELLS][3];
    int8_t normalized[HHS_COURSE_ERS_CELLS];
    uint8_t normalized_valid[HHS_COURSE_ERS_CELLS];
    uint8_t candidate_only;
} HHSCourseERSCompositionV1;

/* Source-specialized M005 tensor composition; not a general source compiler.
 * The caller supplies exact tensor bytes and a native structural lift.
 * Reuse the inherited native lift validation; preserve source and all ordered
 * term occurrences. No persistence or canonical state transition occurs. */
HHS_EXACT_API HHSExactStatus hhs_exact_pass220_course_ers_compose(
    const char *source, size_t source_length,
    const HHSExactPass219HHCQStructuralPhaseLiftV1 *lift,
    HHSCourseERSCompositionV1 *out);

#ifdef __cplusplus
}
#endif

#endif
