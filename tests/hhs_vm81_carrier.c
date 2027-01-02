/* Exercise the private standalone kernel without exporting a second entry point. */
#include <assert.h>
#define main vm81_cli_main
#include "../hhs_runtime/HARMONICODE_VM_RUNTIME.c"
#undef main

static VM81 vm;

int main(void) {
    assert(init_hash72());
    vm81_init(&vm, 17, SEED_LOSHU);
    for (unsigned i = 0; i < GRID_SIZE; ++i)
        vm.cells[i] = UINT64_MAX - i;
    uint8_t before[VM81_FRAME_BYTES], after[VM81_FRAME_BYTES];
    char initial[HASH_LEN + 1], transported[HASH_LEN + 1];
    vm81_serialize_frame_le(&vm, before);
    project_hash72(&vm, initial);
    propagate_phase_transport(&vm, 71, 70, 255);
    vm81_serialize_frame_le(&vm, after);
    assert(memcmp(before, after, sizeof before) == 0);
    project_hash72(&vm, transported);
    assert(strcmp(initial, transported) != 0);
    sweep81(&vm);
    close81(&vm);
    vm81_serialize_frame_le(&vm, after);
    assert(memcmp(before, after, sizeof before) == 0);
    vm81_deserialize_frame_le(&vm, before);
    project_hash72(&vm, transported);
    assert(strcmp(initial, transported) == 0);

    uint64_t result;
    hhs_vm_native_add(&vm, UINT64_MAX, 1, &result);
    assert(result == 0);
    hhs_vm_native_add(&vm, UINT64_C(1) << 63, 9, &result);
    assert(result == (UINT64_C(1) << 63) + 9);
    assert(vm.cells[80] == UINT64_MAX - 80);
    vm.pc = 0;
    vm.program_len = 2;
    vm.program[0] = instruction_make(OP_SUB, 2, 1, 2, 0, 0);
    vm.program[1] = instruction_make(OP_STORE, 2, 0, 80, 0, 0);
    vm81_step(&vm);
    assert(vm.cells[2] == UINT64_C(1) << 63);
    vm81_step(&vm);
    assert(vm.cells[80] == vm.cells[2]);

    vm81_init(&vm, 0, SEED_LOSHU);
    vm.cells[80] = vm.cells[15] = vm.cells[14] = vm.cells[13] = 1;
    vm.cells[79] = vm.cells[78] = 0;
    vm.program_len = 1;
    vm.program[0] = instruction_make(OP_GATE_CLOSURE, 80, 79, 78, 0xef, 0x1d);
    vm81_step(&vm);
    assert(vm.last_receipt.witness & W_GATE_CLOSURE_PASS);

    vm81_init(&vm, 0, SEED_LOSHU);
    vm.cells[0] = vm.cells[1] = vm.cells[2] = 1;
    vm.program_len = 1;
    vm.program[0] = instruction_make(OP_GATE_IDENTITY, 0, 1, 2, 0, 0);
    vm81_step(&vm);
    assert(vm.last_receipt.witness & W_IDENTITY_DEGENERATE);
    assert(!(vm.last_receipt.witness & W_GATE_IDENTITY_PASS));
    // Recorded from PR #914 at 0f28b179, --loshu --seed 0 --trace.
    static const char *const receipts[] = {
        "SEVsPrbseqHqhg7JZDglW1oHaHJsH2tn3oqBfTrCd-2C(Et8juZsFl!y8f6hahXa7ql0zKH<",
        "Iwix<KwWCwUqeieiCa-!cuUgUkg2csWUS6CU4U26Y-MeCTlNnVNai*IcOYS<U(uYUYWE!cuQ",
        "<Xu3kyXiVP9BEOHcT+KV*dG4v!>W78FKWdM>sbewEyXpVbprUGXohJs3erowvIbKb01WizUb",
        "1(x7Vz-m-TgyHSHft!V<!jQ9A36)kcNC+gP?xih>5z-r-fwsrer2JQDmkxyxANkTUAF/jzXd",
        "TUc*Mw7D63wJW1WDHg?ebA/sVjibErYGWctPf8<dow7D6zMFGxGlX!RKxOLOV/w24PQSasB<",
        "DKaVFt-mQPetvMDtLmbsnF4J<nsnOD>2P5hD?!(7ht-fQbutLETA+4/+JTW+<>Gj!LJ)jBF5",
        "JmLdn1TAfZD*x<*YYxM5byWVDYlvOHLHtODH5Kv4?1cld3-BIfyBW6<Kn(ppAl8diGHiR(Lg",
        "0jF7z3KNvQRgp6fj+p2HQhC!0f3svsnXIZsawHpIb3wprMbEvQbAHZYpS)-V(zz8IAWs<5Af",
        "dC*y(CGRdA34f!9mZ7WtE7u2<dVchgdsasYtJ-M8GCsn9w>FlI5wFHIjGVSP-xh7DqP*yI<K",
        "tY9Tj)R!jIN1k5iB2d(DHcBh7q+krjiRzRdJZc/B))DAfE7OqPeHSNQtJ-ZY1KnhNtUhX>l*",
        "UlBfTz/5qRY?qdsR7k3OLiJxjv!tCnoh?hE0gJl5vzPFmNiWwXoTXUZEN<>!dPusYx-RnxMl",
        "aR>Pr2lrRafsZOScwLs58R6*PUlS>UTZyQ-mG5RM327-N6Ji)oObcbe?avuoJ4RSj(llW<!I",
        "-D+Np)DQ-lwL6>!zgob-+C>OxE2BODIBnFT6m+LO1)paWh-DQby><Y>-/gl8rYyEw9GnLV+v",
        "-D+Np)DQ-lwL6>!zgob-+C>OxE2BODIBnFT6m+LO1)paWh-DQby><Y>-/gl8rYyEw9GnLV+v",
    };
    vm81_init(&vm, 0, SEED_LOSHU);
    load_demo(&vm);
    for (size_t i = 0; i < sizeof receipts / sizeof receipts[0]; ++i) {
        vm81_step(&vm);
        assert(strcmp(vm.last_receipt.receipt_h72, receipts[i]) == 0);
    }
    HHS_VM_Frame frame;
    hhs_frame_init(&frame);
    assert(hhs_execute_ir(&vm, &DEMO_PROGRAM, &frame));
    assert(frame.registers[2] == 12 && frame.registers[3] == 41 &&
           frame.registers[4] == 40);
    return 0;
}
