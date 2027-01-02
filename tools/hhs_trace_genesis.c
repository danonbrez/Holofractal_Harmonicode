/* Export the existing Genesis geometry without creating a VM transition. */
#include <stdio.h>
#include "../hhs_runtime/c/hhs_pass219_mandatory_genesis_scaling_1_22.inc"

int main(void) {
    HHSExactPass219GenesisDescriptorV1 d;
    if (hhs_exact_pass219_genesis_descriptor(&d) != HHS_EXACT_STATUS_OK ||
        hhs_exact_pass219_genesis_validate(&d) != HHS_EXACT_STATUS_OK ||
        d.address_count != 5184 || d.cell_count != 81) return 1;
    for (unsigned i = 0; i < d.address_count; ++i) {
        HHSExactPass219GenesisAddressV1 a, b;
        if (hhs_exact_pass219_genesis_address_decode(i, &a) != HHS_EXACT_STATUS_OK ||
            hhs_exact_pass219_genesis_address_encode(a.cell81, a.operation64, &b) != HHS_EXACT_STATUS_OK ||
            b.linear5184 != i || a.linear5184 != i || a.cell81 >= 81) return 2;
        HHSExactPass219GenesisCellV1 c = d.cells[a.cell81];
        printf("[%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d]\n",
               a.linear5184, a.cell81, a.operation64, a.phase_alpha8, a.phase_beta8,
               a.hash72_row, a.hash72_column, c.row9, c.column9, c.sudoku_symbol9,
               c.trit, c.lo_shu_value, c.phase_channel);
    }
    return ferror(stdout) ? 3 : 0;
}
