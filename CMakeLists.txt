cmake_minimum_required(VERSION 3.16)
project(informed_motion_planning LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

option(IMP_BUILD_TESTS "Build GoogleTest unit tests" ON)
option(IMP_USE_SYSTEM_GTEST "Use installed GoogleTest instead of FetchContent (offline builds)" OFF)
option(BUILD_BONUS "Build Part II (bonus/)" OFF)

# ---------------------------------------------------------------------------
# Dependencies
# ---------------------------------------------------------------------------
find_package(Eigen3 3.3 REQUIRED NO_MODULE)
find_package(ompl CONFIG REQUIRED)

# ---------------------------------------------------------------------------
# Core library: header-only, templated on dimension D (include/imp/)
# ---------------------------------------------------------------------------
add_library(imp INTERFACE)
target_include_directories(imp INTERFACE ${PROJECT_SOURCE_DIR}/include)
target_link_libraries(imp INTERFACE Eigen3::Eigen)
target_compile_features(imp INTERFACE cxx_std_17)
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
  target_compile_options(imp INTERFACE -Wall -Wextra -Wpedantic)
endif()

add_library(imp_ompl_adapters INTERFACE)
target_include_directories(imp_ompl_adapters INTERFACE ${PROJECT_SOURCE_DIR}/src)
target_include_directories(imp_ompl_adapters SYSTEM INTERFACE ${OMPL_INCLUDE_DIRS})
target_link_libraries(imp_ompl_adapters INTERFACE imp ${OMPL_LIBRARIES})

# ---------------------------------------------------------------------------
# Executables (src/) — each owner adds their own target below.
# ---------------------------------------------------------------------------
add_executable(imp_optimal src/optimal_main.cpp)
target_link_libraries(imp_optimal PRIVATE imp)

add_executable(imp_bench src/bench_main.cpp)
add_library(imp_ompl_rrtconnect STATIC src/ompl_rrtconnect.cpp)
target_link_libraries(imp_ompl_rrtconnect PRIVATE imp_ompl_adapters)
target_link_libraries(imp_bench PRIVATE imp imp_ompl_rrtconnect)

# ---------------------------------------------------------------------------
# Tests: every tests/test_*.cpp becomes its own test executable automatically.
# ---------------------------------------------------------------------------
if(IMP_BUILD_TESTS)
  enable_testing()
  add_subdirectory(tests)
endif()

# ---------------------------------------------------------------------------
# Part II — never included from Part I.
# ---------------------------------------------------------------------------
if(BUILD_BONUS)
  if(NOT EXISTS ${PROJECT_SOURCE_DIR}/bonus/CMakeLists.txt)
    message(FATAL_ERROR "BUILD_BONUS=ON but bonus/CMakeLists.txt does not exist yet")
  endif()
  add_subdirectory(bonus)
endif()
