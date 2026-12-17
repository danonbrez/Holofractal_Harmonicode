#include "hhs_pass220_course_ers_composition_v1.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
    char source[HHS_COURSE_ERS_SOURCE_BYTES + 1U] = {0};
    char changed[sizeof(source)];
    FILE *file;
    FILE *witness = NULL;
    HHSExactPass219HydrationCoordinateV1 parent;
    HHSExactPass219HHCQStructuralPhaseLiftV1 lift, bad;
    HHSCourseERSCompositionV1 result, replay, zero;
    const int8_t expected[] = {1,0,-1,0,0,0,-1,0,1};
    const uint8_t offsets[] = {0,1,3,4,6,14,16,17,19,20};
    const uint8_t roles[] = {4,0,1,5,4,6,0,1,2,3,4,5,6,7,7,5,7,2,3,6};
    const int8_t signs[] = {1,1,1,1,1,-1,1,1,-1,-1,1,1,-1,-1,1,-1,1,1,1,1};
    unsigned origin, i;
    assert(argc == 2 || argc == 3);
    if (argc == 3) {
        witness = fopen(argv[2], "wb");
        assert(witness != NULL);
    }
    file = fopen(argv[1], "rb");
    assert(file != NULL);
    assert(fread(source, 1, HHS_COURSE_ERS_SOURCE_BYTES, file) == HHS_COURSE_ERS_SOURCE_BYTES);
    assert(fgetc(file) == EOF);
    assert(fclose(file) == 0);
    memset(&parent, 0, sizeof(parent));
    assert(hhs_exact_pass219_coordinate_from_pass189(7U,0,13U,42U,&parent) == HHS_EXACT_STATUS_OK);
    memset(&zero, 0, sizeof(zero));
    for (origin=0; origin<81U; ++origin) {
        assert(hhs_exact_pass219_hhcq_structural_phase_lift_from_coordinate(
            &parent,(uint8_t)origin,2U,3U,17U,&lift) == HHS_EXACT_STATUS_OK);
        assert(hhs_exact_pass220_course_ers_compose(source,HHS_COURSE_ERS_SOURCE_BYTES,&lift,&result) == HHS_EXACT_STATUS_OK);
        assert(result.struct_size == sizeof(result) && result.version == HHS_COURSE_ERS_VERSION);
        assert(result.candidate_only == 1U);
        assert(memcmp(&result.lift,&lift,sizeof(lift)) == 0);
        assert(memcmp(result.source,source,sizeof(source)) == 0);
        assert(memcmp(result.cell_offset,offsets,sizeof(offsets)) == 0);
        for (i=0; i<HHS_COURSE_ERS_TERMS; ++i) {
            assert(result.terms[i].role == roles[i] && result.terms[i].sign == signs[i]);
        }
        for (i=0; i<HHS_COURSE_ERS_CELLS; ++i) {
            assert(result.coefficients[i][0] == 0 && result.coefficients[i][1] == 0);
            assert(result.coefficients[i][2] == expected[i]);
            assert(result.normalized_valid[i] == 1U && result.normalized[i] == expected[i]);
        }
        assert(hhs_exact_pass220_course_ers_compose(source,HHS_COURSE_ERS_SOURCE_BYTES,&lift,&replay) == HHS_EXACT_STATUS_OK);
        assert(memcmp(&result,&replay,sizeof(result)) == 0);
        if (witness != NULL) {
            unsigned cell, k;
            for (cell=0; cell<HHS_COURSE_ERS_CELLS; ++cell) {
                for (k=result.cell_offset[cell]; k<result.cell_offset[cell+1U]; ++k) {
                    assert(fprintf(witness,"term %u %u %u %u %d\n",
                        origin,cell,k-result.cell_offset[cell],(unsigned)result.terms[k].role,
                        (int)result.terms[k].sign)>0);
                }
                assert(fprintf(witness,"cell %u %u %d %d %d %d %u\n",
                    origin,cell,(int)result.coefficients[cell][0],
                    (int)result.coefficients[cell][1],(int)result.coefficients[cell][2],
                    (int)result.normalized[cell],(unsigned)result.normalized_valid[cell])>0);
            }
        }
    }
    memcpy(changed,source,sizeof(source));
    changed[0] = 'X';
    assert(hhs_exact_pass220_course_ers_compose(changed,HHS_COURSE_ERS_SOURCE_BYTES,&lift,&result) != HHS_EXACT_STATUS_OK);
    assert(memcmp(&result,&zero,sizeof(result)) == 0);
    assert(hhs_exact_pass220_course_ers_compose(source,HHS_COURSE_ERS_SOURCE_BYTES-1U,&lift,&result) != HHS_EXACT_STATUS_OK);
    assert(memcmp(&result,&zero,sizeof(result)) == 0);
    memcpy(changed,source,sizeof(source));
    { char *xy = strstr(changed,"(x*y)"); assert(xy != NULL); xy[1]='y'; xy[3]='x'; }
    assert(hhs_exact_pass220_course_ers_compose(changed,HHS_COURSE_ERS_SOURCE_BYTES,&lift,&result) != HHS_EXACT_STATUS_OK);
    assert(memcmp(&result,&zero,sizeof(result)) == 0);
    bad=lift; bad.carrier.xy_symbol=HHS_EXACT_PASS219_HHCQ_PHASE_SYMBOL_I2;
    assert(hhs_exact_pass220_course_ers_compose(source,HHS_COURSE_ERS_SOURCE_BYTES,&bad,&result) != HHS_EXACT_STATUS_OK);
    assert(memcmp(&result,&zero,sizeof(result)) == 0);
    bad=lift; bad.phase_cell.outer[0].relation_role=HHS_EXACT_PASS219B_REL_W_OPPOSITION;
    assert(hhs_exact_pass220_course_ers_compose(source,HHS_COURSE_ERS_SOURCE_BYTES,&bad,&result) != HHS_EXACT_STATUS_OK);
    assert(memcmp(&result,&zero,sizeof(result)) == 0);
    bad=lift; bad.canonical_mutation_authority=1U;
    assert(hhs_exact_pass220_course_ers_compose(source,HHS_COURSE_ERS_SOURCE_BYTES,&bad,&result) != HHS_EXACT_STATUS_OK);
    assert(memcmp(&result,&zero,sizeof(result)) == 0);
    if (witness != NULL) assert(fclose(witness) == 0);
    puts("{\"phase_origins\":81,\"cells_per_origin\":9,\"terms_per_origin\":20,\"byte_exact_replays\":81,\"negative_fixtures\":6,\"candidate_only\":true}");
    return 0;
}
