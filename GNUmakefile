# Root extension surface for HHS repository-level development entrypoints.
# The complete inherited Makefile remains authoritative and is included unchanged.
include Makefile

# Resolve 1.63 claims through the shared ABI without modifying the frozen
# implementation. Makefile reads ABI prerequisites before this overlay.
PASS219_HNAN_RECONCILE_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_lane5_hnan_reconciliation_v1.o
PASS169_RUNTIME_BINDING_SRCS += $(PASS219_HNAN_RECONCILE_OBJ)
$(ABI_LIB): $(PASS219_HNAN_RECONCILE_OBJ)

$(PASS219_HNAN_RECONCILE_OBJ): hhs_runtime/c/hhs_pass219_lane5_hnan_reconciliation_v1.c \
        hhs_runtime/include/hhs_pass219_lane5_hnan_reconciliation_v1.h \
        hhs_runtime/include/hhs_pass219_lane5_hnan_global_constraint_1_63.h \
        hhs_runtime/include/hhs_runtime_exact_abi_v1_1_base.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -Werror -pedantic -fPIC -c $< -o $@

# Pass 219 VM81 PQC firewall build overlay.  Keep the inherited Makefile
# byte-identical while linking the C++ RNA cell-wall bridge into the exact ABI.
CXX ?= c++
CXXFLAGS ?= -O2 -std=c++17 -Wall -Wextra -Werror -pedantic \
	-Ihhs_runtime/include -Ihhs_runtime/c \
	-Inative_projects/hhs_pass188_bott_runtime/include \
	-Inative_projects/hhs_pass189_hqlh_runtime/include
PASS219_PQC_CELL_WALL_SRC := hhs_runtime/cpp/hhs_pass219_vm81_pqc_cell_wall_1_30.cpp
PASS219_PQC_CELL_WALL_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_vm81_pqc_cell_wall_1_30.o
PASS219_RNA_VM5184_ABI_SRC := hhs_runtime/cpp/hhs_pass219_rna_vm5184_abi_1_33.cpp
PASS219_RNA_VM5184_ABI_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_rna_vm5184_abi_1_33.o
PASS220_COURSE_MODULE_ROUTE_SRC := hhs_runtime/cpp/hhs_pass220_course_module_vm81_route_v1.cpp
PASS220_COURSE_MODULE_ROUTE_OBJ := $(RUNTIME_BUILD_DIR)/pass220/hhs_pass220_course_module_vm81_route_v1.o
# Explicitly wire this additive native object as an ABI build prerequisite.
# The inherited Makefile was parsed before GNUmakefile assigns this variable.
$(ABI_LIB): $(PASS220_COURSE_MODULE_ROUTE_OBJ)
PASS219_NINE_LOOP_CELL_WALL_SRC := hhs_runtime/cpp/hhs_pass219_lane5_nine_loop_cell_wall_1_67.cpp
PASS219_NINE_LOOP_CELL_WALL_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_lane5_nine_loop_cell_wall_1_67.o
PASS219_NINE_LOOP_SOURCE_CELL_WALL_SRC := hhs_runtime/cpp/hhs_pass219_lane5_nine_loop_source_cell_wall_1_68.cpp
PASS219_NINE_LOOP_SOURCE_CELL_WALL_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_lane5_nine_loop_source_cell_wall_1_68.o
PASS219_NINE_LOOP_LARGE_CELL_WALL_SRC := hhs_runtime/cpp/hhs_pass219_lane5_nine_loop_large_artifact_cell_wall_1_69.cpp
PASS219_NINE_LOOP_LARGE_CELL_WALL_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_lane5_nine_loop_large_artifact_cell_wall_1_69.o
PASS219_NINE_LOOP_FEEDBACK_CELL_WALL_SRC := hhs_runtime/cpp/hhs_pass219_lane5_nine_loop_feedback_cell_wall_1_70.cpp
PASS219_NINE_LOOP_FEEDBACK_CELL_WALL_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_lane5_nine_loop_feedback_cell_wall_1_70.o
PASS219_NINE_LOOP_TRAINING_SPECIMEN_CELL_WALL_SRC := hhs_runtime/cpp/hhs_pass219_lane5_nine_loop_training_specimen_cell_wall_1_71.cpp
PASS219_NINE_LOOP_TRAINING_SPECIMEN_CELL_WALL_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_lane5_nine_loop_training_specimen_cell_wall_1_71.o
PASS219_NINE_LOOP_RELATION_DATASET_CELL_WALL_SRC := hhs_runtime/cpp/hhs_pass219_lane5_nine_loop_relation_dataset_cell_wall_1_72.cpp
PASS219_NINE_LOOP_RELATION_DATASET_CELL_WALL_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_lane5_nine_loop_relation_dataset_cell_wall_1_72.o
PASS219_NINE_LOOP_GENERALIZATION_CELL_WALL_SRC := hhs_runtime/cpp/hhs_pass219_lane5_nine_loop_generalization_cell_wall_1_73.cpp
PASS219_NINE_LOOP_GENERALIZATION_CELL_WALL_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_lane5_nine_loop_generalization_cell_wall_1_73.o
PASS219_NINE_LOOP_KNOWLEDGE_HYDRATION_CELL_WALL_SRC := hhs_runtime/cpp/hhs_pass219_lane5_nine_loop_knowledge_hydration_cell_wall_1_75.cpp
PASS219_NINE_LOOP_KNOWLEDGE_HYDRATION_CELL_WALL_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_lane5_nine_loop_knowledge_hydration_cell_wall_1_75.o
PASS220_PHASE_LOCK_SRC := hhs_runtime/cpp/hhs_pass220_rna_hash72_dna_qudit_phase_lock_1_0.cpp
PASS220_PHASE_LOCK_OBJ := $(RUNTIME_BUILD_DIR)/pass220/hhs_pass220_rna_hash72_dna_qudit_phase_lock_1_0.o
PASS220_G72_GEAR_SRC := hhs_runtime/cpp/hhs_pass220_g72_epsilon_lo_shu_gear_1_0.cpp
PASS220_G72_GEAR_OBJ := $(RUNTIME_BUILD_DIR)/pass220/hhs_pass220_g72_epsilon_lo_shu_gear_1_0.o
PASS219_VM81_AUTHORITY_EXPORT_MAP := hhs_runtime/c/hhs_pass219_vm81_authority_exports.map

# I086 additive native Lane5 candidate. Do not modify the protected Pass219 PQC
# translation unit; reuse the existing I028 RNA/Holo4/BIOS mediation code.
PASS220_I086_CONWAY_SRC := hhs_runtime/cpp/hhs_pass220_i086_lane5_conway_cell_wall_v1.cpp
PASS220_I086_CONWAY_OBJ := $(RUNTIME_BUILD_DIR)/pass220/hhs_pass220_i086_lane5_conway_cell_wall_v1.o
PASS220_I028_RNA_G3_BRIDGE_SRC := hhs_runtime/cpp/hhs_pass220_i028_lane5_rna_g3_bridge_v1.cpp
PASS220_I028_RNA_G3_BRIDGE_OBJ := $(RUNTIME_BUILD_DIR)/pass220/hhs_pass220_i028_lane5_rna_g3_bridge_v1.o
PASS219_VM81_ADAPTER_I028_SRC := hhs_runtime/c/hhs_pass219_exact_vm81_candidate_adapter_1_21_3.c
PASS219_VM81_ADAPTER_I028_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_pass219_exact_vm81_candidate_adapter_1_21_3.o


PASS169_RUNTIME_BINDING_SRCS += $(PASS219_PQC_CELL_WALL_OBJ) $(PASS219_RNA_VM5184_ABI_OBJ) $(PASS220_COURSE_MODULE_ROUTE_OBJ) $(PASS219_NINE_LOOP_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_SOURCE_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_LARGE_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_FEEDBACK_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_TRAINING_SPECIMEN_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_RELATION_DATASET_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_GENERALIZATION_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_KNOWLEDGE_HYDRATION_CELL_WALL_OBJ) $(PASS220_PHASE_LOCK_OBJ) $(PASS220_G72_GEAR_OBJ)
PASS169_RUNTIME_BINDING_SRCS += $(PASS220_I086_CONWAY_OBJ) $(PASS220_I028_RNA_G3_BRIDGE_OBJ) $(PASS219_VM81_ADAPTER_I028_OBJ)
# Additive pure Lane 5 multi-modality witness fold. This object carries no
# VM81 admission, Hash72 mint, Hash216 persistence, or scheduling authority.
PASS219_LANE5_ATOMIC_FOLD_SRC := hhs_runtime/c/hhs_lane5_atomic_constraint_reconcile_v1.c
PASS219_LANE5_ATOMIC_FOLD_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_lane5_atomic_constraint_reconcile_v1.o
PASS169_RUNTIME_BINDING_SRCS += $(PASS219_LANE5_ATOMIC_FOLD_OBJ)
# Read-only reflexive cognitive compiler: finite-state structural relations.
# No Hash72 mint, VM81 mutation, semantic authorization, or new scheduler.
PASS219_LANE5_COGNITIVE_SRC := hhs_runtime/c/hhs_lane5_cognitive_commuting_v1.c
PASS219_LANE5_COGNITIVE_OBJ := $(RUNTIME_BUILD_DIR)/pass219/hhs_lane5_cognitive_commuting_v1.o
PASS169_RUNTIME_BINDING_SRCS += $(PASS219_LANE5_COGNITIVE_OBJ)
$(ABI_LIB): $(PASS219_LANE5_COGNITIVE_OBJ)

$(PASS219_LANE5_COGNITIVE_OBJ): $(PASS219_LANE5_COGNITIVE_SRC) \
        hhs_runtime/c/hhs_lane5_cognitive_commuting_v1.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -Werror -pedantic -fPIC -c $< -o $@

# The inherited Makefile parses prerequisites before this overlay expansion.
$(ABI_LIB): $(PASS219_LANE5_ATOMIC_FOLD_OBJ)

$(PASS219_LANE5_ATOMIC_FOLD_OBJ): $(PASS219_LANE5_ATOMIC_FOLD_SRC) \
        hhs_runtime/c/hhs_lane5_atomic_constraint_reconcile_v1.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -Werror -pedantic -fPIC -c $< -o $@


LDFLAGS += -lstdc++ -pthread -Wl,--version-script=$(PASS219_VM81_AUTHORITY_EXPORT_MAP)

$(PASS219_PQC_CELL_WALL_OBJ): $(PASS219_PQC_CELL_WALL_SRC) \
		hhs_runtime/include/hhs_pass219_vm81_pqc_firewall_1_30.h \
		hhs_runtime/include/hhs_pass219_core_holographic_rna_cell_wall_1_24.hpp \
		hhs_runtime/include/hhs_pass219_orthogonal_glyph_membrane_1_21.hpp \
		native_projects/hhs_pass188_bott_runtime/include/hhs_pass188_bott_runtime.h \
		native_projects/hhs_pass189_hqlh_runtime/include/hhs_pass189_hqlh.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS219_PQC_CELL_WALL_SRC) -o $@

$(PASS220_COURSE_MODULE_ROUTE_OBJ): $(PASS220_COURSE_MODULE_ROUTE_SRC) hhs_runtime/include/hhs_pass220_course_module_vm81_route_v1.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS220_COURSE_MODULE_ROUTE_SRC) -o $@

$(PASS219_RNA_VM5184_ABI_OBJ): $(PASS219_RNA_VM5184_ABI_SRC) \
		hhs_runtime/include/hhs_pass219_rna_vm5184_abi_1_33.h \
		hhs_runtime/include/hhs_pass219_vm81_pqc_firewall_1_30.h \
		hhs_runtime/include/hhs_pass219_core_holographic_four_lane_1_24.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS219_RNA_VM5184_ABI_SRC) -o $@

$(PASS219_NINE_LOOP_CELL_WALL_OBJ): $(PASS219_NINE_LOOP_CELL_WALL_SRC) \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_cell_wall_1_67.hpp \
		hhs_runtime/include/hhs_pass219_global_conservation_polarity_1_66.h \
		hhs_runtime/include/hhs_pass219_monolithic_constraint_abi_1_20.h \
		hhs_runtime/include/hhs_hash216.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS219_NINE_LOOP_CELL_WALL_SRC) -o $@

$(PASS219_NINE_LOOP_SOURCE_CELL_WALL_OBJ): $(PASS219_NINE_LOOP_SOURCE_CELL_WALL_SRC) \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_source_cell_wall_1_68.hpp \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_cell_wall_1_67.hpp \
		hhs_runtime/include/hhs_hash216.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS219_NINE_LOOP_SOURCE_CELL_WALL_SRC) -o $@

$(PASS219_NINE_LOOP_LARGE_CELL_WALL_OBJ): $(PASS219_NINE_LOOP_LARGE_CELL_WALL_SRC) \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_large_artifact_cell_wall_1_69.hpp \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_source_cell_wall_1_68.hpp \
		hhs_runtime/include/hhs_hash216.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS219_NINE_LOOP_LARGE_CELL_WALL_SRC) -o $@

$(PASS219_NINE_LOOP_FEEDBACK_CELL_WALL_OBJ): $(PASS219_NINE_LOOP_FEEDBACK_CELL_WALL_SRC) \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_feedback_cell_wall_1_70.hpp \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_large_artifact_cell_wall_1_69.hpp \
		hhs_runtime/include/hhs_hash216.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS219_NINE_LOOP_FEEDBACK_CELL_WALL_SRC) -o $@

$(PASS219_NINE_LOOP_TRAINING_SPECIMEN_CELL_WALL_OBJ): $(PASS219_NINE_LOOP_TRAINING_SPECIMEN_CELL_WALL_SRC) \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_training_specimen_cell_wall_1_71.hpp \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_feedback_cell_wall_1_70.hpp \
		hhs_runtime/include/hhs_hash216.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS219_NINE_LOOP_TRAINING_SPECIMEN_CELL_WALL_SRC) -o $@

$(PASS219_NINE_LOOP_RELATION_DATASET_CELL_WALL_OBJ): $(PASS219_NINE_LOOP_RELATION_DATASET_CELL_WALL_SRC) \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_relation_dataset_cell_wall_1_72.hpp \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_training_specimen_cell_wall_1_71.hpp \
		hhs_runtime/include/hhs_hash216.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS219_NINE_LOOP_RELATION_DATASET_CELL_WALL_SRC) -o $@

$(PASS219_NINE_LOOP_GENERALIZATION_CELL_WALL_OBJ): $(PASS219_NINE_LOOP_GENERALIZATION_CELL_WALL_SRC) \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_generalization_cell_wall_1_73.hpp \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_relation_dataset_cell_wall_1_72.hpp \
		hhs_runtime/include/hhs_hash216.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS219_NINE_LOOP_GENERALIZATION_CELL_WALL_SRC) -o $@

$(PASS219_NINE_LOOP_KNOWLEDGE_HYDRATION_CELL_WALL_OBJ): $(PASS219_NINE_LOOP_KNOWLEDGE_HYDRATION_CELL_WALL_SRC) \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_knowledge_hydration_cell_wall_1_75.hpp \
		hhs_runtime/include/hhs_pass219_lane5_nine_loop_generalization_cell_wall_1_73.hpp \
		hhs_runtime/include/hhs_hash216.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS219_NINE_LOOP_KNOWLEDGE_HYDRATION_CELL_WALL_SRC) -o $@

$(PASS220_PHASE_LOCK_OBJ): $(PASS220_PHASE_LOCK_SRC) \
		hhs_runtime/include/hhs_pass220_rna_hash72_dna_qudit_phase_lock_1_0.h \
		hhs_runtime/include/hhs_pass219_rna_vm5184_abi_1_33.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS220_PHASE_LOCK_SRC) -o $@

$(PASS220_G72_GEAR_OBJ): $(PASS220_G72_GEAR_SRC) \
		hhs_runtime/include/hhs_pass220_g72_epsilon_lo_shu_gear_1_0.h \
		hhs_runtime/include/hhs_runtime_exact_abi_v1_1_base.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS220_G72_GEAR_SRC) -o $@

$(ABI_LIB): $(PASS219_PQC_CELL_WALL_OBJ) $(PASS219_RNA_VM5184_ABI_OBJ) $(PASS219_NINE_LOOP_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_SOURCE_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_LARGE_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_FEEDBACK_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_TRAINING_SPECIMEN_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_RELATION_DATASET_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_GENERALIZATION_CELL_WALL_OBJ) $(PASS219_NINE_LOOP_KNOWLEDGE_HYDRATION_CELL_WALL_OBJ) $(PASS220_PHASE_LOCK_OBJ) $(PASS220_G72_GEAR_OBJ) $(PASS220_I086_CONWAY_OBJ) $(PASS220_I028_RNA_G3_BRIDGE_OBJ) $(PASS219_VM81_ADAPTER_I028_OBJ) $(PASS219_VM81_AUTHORITY_EXPORT_MAP)


$(PASS220_I086_CONWAY_OBJ): $(PASS220_I086_CONWAY_SRC) \
		hhs_runtime/include/hhs_pass220_i086_lane5_conway_cell_wall_v1.h \
		hhs_runtime/include/hhs_pass220_i028_lane5_rna_g3_bridge_v1.h \
		hhs_runtime/include/hhs_pass219_core_holographic_rna_cell_wall_1_24.hpp | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS220_I086_CONWAY_SRC) -o $@

$(PASS220_I028_RNA_G3_BRIDGE_OBJ): $(PASS220_I028_RNA_G3_BRIDGE_SRC) \
		hhs_runtime/include/hhs_pass220_i028_lane5_rna_g3_bridge_v1.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CXX) $(CXXFLAGS) -fPIC -c $(PASS220_I028_RNA_G3_BRIDGE_SRC) -o $@

$(PASS219_VM81_ADAPTER_I028_OBJ): $(PASS219_VM81_ADAPTER_I028_SRC) \
		hhs_runtime/include/hhs_pass219_exact_vm81_candidate_adapter_1_21_3.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CC) -O2 -std=c11 -Wall -Wextra -Werror -pedantic -fPIC -Ihhs_runtime/include \
		-c $(PASS219_VM81_ADAPTER_I028_SRC) -o $@

.PHONY: test-gfcc test-gfcc-negative test-gfcc-replay verify-gfcc package-pass-152 verify-pass-152 setup start setup-start benchmark-ledger

test-gfcc:
	$(MAKE) -C native_projects/hhs_gfcc_pass152 test-gfcc

test-gfcc-negative:
	$(MAKE) -C native_projects/hhs_gfcc_pass152 test-gfcc-negative

test-gfcc-replay:
	$(MAKE) -C native_projects/hhs_gfcc_pass152 test-gfcc-replay

verify-gfcc:
	$(MAKE) -C native_projects/hhs_gfcc_pass152 verify-gfcc

package-pass-152:
	$(MAKE) pass152-full
	$(MAKE) -C native_projects/hhs_gfcc_pass152 verify-pass-152

setup:
	bash init.sh

start:
	bash start.sh

setup-start:
	bash init.sh --start

benchmark-ledger: c-kernel
	python3 tools/benchmark_hhs_ledger_append_v1.py --entries $${HHS_BENCHMARK_ENTRIES:-300}

# Additive source-specialized M005 local composition over inherited Lane5 lift.
PASS220_COURSE_ERS_SRC := hhs_runtime/c/hhs_pass220_course_ers_composition_v1.c
PASS220_COURSE_ERS_OBJ := $(RUNTIME_BUILD_DIR)/pass220/hhs_pass220_course_ers_composition_v1.o
PASS169_RUNTIME_BINDING_SRCS += $(PASS220_COURSE_ERS_OBJ)
$(ABI_LIB): $(PASS220_COURSE_ERS_OBJ)

$(PASS220_COURSE_ERS_OBJ): $(PASS220_COURSE_ERS_SRC) hhs_runtime/include/hhs_pass220_course_ers_composition_v1.h hhs_runtime/include/hhs_pass219_hhcq_structural_phase_lift_1_33.h | $(RUNTIME_BUILD_DIR)
	mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -std=c11 -Wall -Wextra -Werror -pedantic -fPIC -Ihhs_runtime/include -c $< -o $@
