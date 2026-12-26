#include "hhs_lane5_cognitive_commuting_v1.h"

#include <stddef.h>
#include <stdint.h>
#include <string.h>

int hhs_lane5_cognitive_commuting_v1(
    const uint16_t *successor_a,
    const uint16_t *successor_b,
    const uint16_t *candidate_mapping,
    uint32_t state_count,
    hhs_lane5_cognitive_commute_observation_v1 *out
) {
    if (successor_a == NULL || successor_b == NULL ||
        candidate_mapping == NULL || out == NULL || state_count == 0 ||
        state_count > HHS_LANE5_COGNITIVE_MAX_STATES_V1) {
        return 0;
    }
    memset(out, 0, sizeof(*out));
    out->first_mismatch_index = UINT32_MAX;
    uint8_t seen[HHS_LANE5_COGNITIVE_MAX_STATES_V1] = {0};
    for (uint32_t i = 0; i < state_count; ++i) {
        const uint16_t target = candidate_mapping[i];
        if ((uint32_t)target >= state_count) {
            ++out->unmapped_count;
        } else if (seen[target] != 0u) {
            ++out->duplicate_image_count;
        } else {
            seen[target] = 1u;
        }
        if ((uint32_t)successor_a[i] >= state_count ||
            (uint32_t)successor_b[i] >= state_count) {
            ++out->invalid_transition_count;
        }
    }
    out->total_mapping = out->unmapped_count == 0u ? 1u : 0u;
    out->bijective = (out->total_mapping != 0u &&
                      out->duplicate_image_count == 0u) ? 1u : 0u;
    out->transition_commutes = (out->total_mapping != 0u &&
                                out->invalid_transition_count == 0u) ? 1u : 0u;

    for (uint32_t i = 0; i < state_count; ++i) {
        if ((uint32_t)candidate_mapping[i] >= state_count ||
            (uint32_t)successor_a[i] >= state_count ||
            (uint32_t)successor_b[candidate_mapping[i]] >= state_count ||
            (uint32_t)candidate_mapping[successor_a[i]] >= state_count) {
            out->transition_commutes = 0u;
            if (out->first_mismatch_index == UINT32_MAX)
                out->first_mismatch_index = i;
            continue;
        }
        const uint16_t lhs = candidate_mapping[successor_a[i]];
        const uint16_t rhs = successor_b[candidate_mapping[i]];
        if (lhs != rhs) {
            ++out->transition_mismatch_count;
            out->transition_commutes = 0u;
            if (out->first_mismatch_index == UINT32_MAX)
                out->first_mismatch_index = i;
        }
    }
    if (out->invalid_transition_count != 0u ||
        out->unmapped_count != 0u) {
        out->transition_commutes = 0u;
        if (out->first_mismatch_index == UINT32_MAX)
            out->first_mismatch_index = 0u;
    }
    out->structural_isomorphism = (
        out->total_mapping != 0u &&
        out->bijective != 0u &&
        out->transition_commutes != 0u
    ) ? 1u : 0u;
    return 1;
}
