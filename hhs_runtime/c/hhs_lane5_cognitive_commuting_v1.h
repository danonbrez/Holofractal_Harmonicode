#ifndef HHS_LANE5_COGNITIVE_COMMUTING_V1_H
#define HHS_LANE5_COGNITIVE_COMMUTING_V1_H

/* Pure candidate structural relation (one deterministic successor per state).
 * The map is not a VM81 route, ethical verdict, source authorization,
 * Hash72/Hash216 identity, or runtime mutation path.
 */
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define HHS_LANE5_COGNITIVE_MAX_STATES_V1 5184u
typedef struct hhs_lane5_cognitive_commute_observation_v1 {
    uint8_t total_mapping;
    uint8_t bijective;
    uint8_t transition_commutes;
    uint8_t structural_isomorphism; /* transition relation alone */
    uint32_t unmapped_count;
    uint32_t invalid_transition_count;
    uint32_t duplicate_image_count;
    uint32_t transition_mismatch_count;
    uint32_t first_mismatch_index; /* UINT32_MAX when none */
} hhs_lane5_cognitive_commute_observation_v1;

/* The arrays are in explicit state order. All indices are 0..state_count-1.
 * Invalid candidate data yields an observation with no isomorphism claim.
 * Returns 0 only for invalid API pointers or size, never for a discrepancy.
 */
int hhs_lane5_cognitive_commuting_v1(
    const uint16_t *successor_a,
    const uint16_t *successor_b,
    const uint16_t *candidate_mapping,
    uint32_t state_count,
    hhs_lane5_cognitive_commute_observation_v1 *out
);

#ifdef __cplusplus
}
#endif
#endif
