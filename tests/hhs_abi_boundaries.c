#include "../hhs_runtime/c/hhs_runtime_abi.h"
#include <assert.h>
#include <string.h>

int main(void) {
    HHSRuntimeState state;
    HHSReceipt receipt;
    assert(hhs_sizeof_receipt() == sizeof receipt);
    assert(hhs_sizeof_runtime_state() == sizeof state);
    hhs_runtime_init(&state);
    hhs_runtime_step(&state, NULL);
    hhs_runtime_step(&state, NULL);
    /* Storage test only. VM81 and ABI closure flags use different bit positions. */
    state.witness_flags = UINT64_C(0x80000000fff00000);
    state.flux.constraint_flux = -INT64_C(0x100000001);
    hhs_receipt_reset(&receipt);
    hhs_receipt_commit(&state, &receipt);
    assert(receipt.witness_flags == state.witness_flags);
    assert(receipt.entropy_delta == state.flux.constraint_flux);
    assert(memcmp(receipt.parent_receipt, state.prev_hash72, sizeof(HHSHash72)) == 0);
    assert(memcmp(receipt.current_receipt, state.receipt_hash72, sizeof(HHSHash72)) == 0);
    assert(receipt.current_receipt[72] == 0 && receipt.parent_receipt[72] == 0);

    /* Legacy vector scaling and SRCG tolerance are approximate compatibility
       surfaces. Neither establishes exact equality or VM81 admission. */
    HHSHash72 input = {0};
    float vector[HHS_HASH72_LEN];
    input[1] = 1;
    input[71] = (char)255;
    hhs_vectorize_hash72(input, vector);
    assert(vector[0] == 0 && vector[1] == 1.0f / 255.0f && vector[71] == 1);
    HHSSRCGState gate;
    hhs_srcg_init(&gate, 1.0005, 1, 0, 0);
    assert(gate.drift_threshold == 1.001 && hhs_srcg_validate(&gate));
    assert(hhs_srcg_step(&gate));
    gate.A = 0;
    assert(!hhs_srcg_step(&gate) && gate.rolled_back);
    return 0;
}
