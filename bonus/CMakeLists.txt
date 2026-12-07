include(FetchContent)
option(VAMP_CC_PROFILE "Measure VAMP FK+CC calls" OFF)

# Keep the optional extension independent of the core build.
set(VAMP_BUILD_PYTHON_BINDINGS OFF CACHE BOOL "" FORCE)
set(VAMP_BUILD_CPP_DEMO OFF CACHE BOOL "" FORCE)
set(VAMP_BUILD_OMPL_DEMO OFF CACHE BOOL "" FORCE)
set(VAMP_INSTALL_CPP_LIBRARY OFF CACHE BOOL "" FORCE)
set(VAMP_LTO OFF CACHE BOOL "" FORCE)
set(VAMP_FORCE_COLORED_OUTPUT OFF CACHE BOOL "" FORCE)
if(CMAKE_SYSTEM_PROCESSOR STREQUAL "x86_64")
  set(VAMP_ARCH "-march=x86-64-v3" CACHE STRING "VAMP CPU target")
endif()

FetchContent_Declare(vamp
  GIT_REPOSITORY https://github.com/KavrakiLab/vamp.git
  GIT_TAG 8fd768f9974a185a8aa2b4f370e595a8c3ca13cf
  GIT_SHALLOW FALSE
  PATCH_COMMAND git apply ${CMAKE_CURRENT_SOURCE_DIR}/patches/0001-profile-fkcc.patch)
FetchContent_MakeAvailable(vamp)

add_executable(imp_bonus_bench launcher.cpp bench_main.cpp)
target_link_libraries(imp_bonus_bench PRIVATE vamp::vamp)
target_include_directories(imp_bonus_bench PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/include)
if(VAMP_CC_PROFILE)
  target_compile_definitions(imp_bonus_bench PRIVATE VAMP_CC_PROFILE=1)
endif()
if(CMAKE_SYSTEM_PROCESSOR STREQUAL "x86_64")
  set_source_files_properties(bench_main.cpp PROPERTIES COMPILE_OPTIONS "-march=x86-64-v3;-Wno-ignored-attributes")
endif()
