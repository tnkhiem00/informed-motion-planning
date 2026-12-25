include(FetchContent)
option(VAMP_CC_PROFILE "Measure VAMP FK+CC calls" OFF)
if(NOT CMAKE_SYSTEM_PROCESSOR STREQUAL "x86_64")
  message(FATAL_ERROR "BUILD_BONUS currently supports x86_64 only; VAMP XORShift uses AVX2")
endif()

# Keep the optional extension independent of the core build.
set(VAMP_BUILD_PYTHON_BINDINGS OFF CACHE BOOL "" FORCE)
set(VAMP_BUILD_CPP_DEMO OFF CACHE BOOL "" FORCE)
set(VAMP_BUILD_OMPL_DEMO OFF CACHE BOOL "" FORCE)
set(VAMP_INSTALL_CPP_LIBRARY OFF CACHE BOOL "" FORCE)
set(VAMP_LTO OFF CACHE BOOL "" FORCE)
set(VAMP_FORCE_COLORED_OUTPUT OFF CACHE BOOL "" FORCE)
set(VAMP_ARCH "-march=x86-64-v3" CACHE STRING "VAMP CPU target")

FetchContent_Declare(vamp
  GIT_REPOSITORY https://github.com/KavrakiLab/vamp.git
  GIT_TAG 8fd768f9974a185a8aa2b4f370e595a8c3ca13cf
  GIT_SHALLOW FALSE
  PATCH_COMMAND ${CMAKE_COMMAND}
    "-DSOURCE_DIR=<SOURCE_DIR>"
    "-DPATCH_FILE=${CMAKE_CURRENT_SOURCE_DIR}/patches/0001-profile-fkcc.patch"
    -P ${CMAKE_CURRENT_SOURCE_DIR}/cmake/apply_vamp_patch.cmake)
FetchContent_MakeAvailable(vamp)
target_include_directories(vamp_cpp INTERFACE $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>)

add_executable(imp_bonus_bench launcher.cpp bench_main.cpp)
target_link_libraries(imp_bonus_bench PRIVATE vamp::vamp)
target_include_directories(imp_bonus_bench PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)
if(VAMP_CC_PROFILE)
  target_compile_definitions(imp_bonus_bench PRIVATE VAMP_CC_PROFILE=1)
endif()
separate_arguments(VAMP_ARCH_FLAGS NATIVE_COMMAND "${VAMP_ARCH}")
# Keep launcher on the baseline ISA. Do not inherit VAMP_FAST_ARGS: the harness
# needs strict infinity checks to distinguish an unsolved FCIT path.
set_source_files_properties(bench_main.cpp PROPERTIES COMPILE_OPTIONS "${VAMP_ARCH_FLAGS};-Wno-ignored-attributes")

add_executable(imp_check_panda_problem check_problem.cpp)
target_link_libraries(imp_check_panda_problem PRIVATE vamp::vamp)
target_compile_options(imp_check_panda_problem PRIVATE ${VAMP_ARCH_FLAGS} -Wno-ignored-attributes)

if(IMP_BUILD_TESTS)
  find_package(Python3 COMPONENTS Interpreter QUIET)
  if(Python3_Interpreter_FOUND)
    add_test(NAME as19_bench_output
      COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/check_bench.py
              $<TARGET_FILE:imp_bonus_bench>)
    add_test(NAME as19_overhead
      COMMAND ${Python3_EXECUTABLE} -m unittest discover
              -s ${CMAKE_CURRENT_SOURCE_DIR}/tests -p test_as19_overhead.py)
  endif()
endif()
