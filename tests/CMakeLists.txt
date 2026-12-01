if(IMP_USE_SYSTEM_GTEST)
  find_package(GTest REQUIRED)
else()
  include(FetchContent)
  if(POLICY CMP0135)
    cmake_policy(SET CMP0135 NEW)
  endif()
  FetchContent_Declare(
    googletest
    URL https://github.com/google/googletest/archive/refs/tags/v1.14.0.tar.gz
    URL_HASH SHA256=8ad598c73ad796e0d8280b082cebd82a630d73e73cd3c70057938a6501bba5d7
  )
  set(INSTALL_GTEST OFF CACHE BOOL "" FORCE)
  set(BUILD_GMOCK OFF CACHE BOOL "" FORCE)
  FetchContent_MakeAvailable(googletest)
endif()

include(GoogleTest)

# Adding a new tests/test_<module>.cpp needs no CMake change: the glob is
# re-evaluated on every build (CONFIGURE_DEPENDS).
file(GLOB IMP_TEST_SOURCES CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/test_*.cpp)

foreach(test_src IN LISTS IMP_TEST_SOURCES)
  get_filename_component(test_name ${test_src} NAME_WE)
  add_executable(${test_name} ${test_src})
  target_link_libraries(${test_name} PRIVATE imp GTest::gtest_main)
  # Tests read fixtures via IMP_TEST_DATA_DIR "/file.scene".
  target_compile_definitions(${test_name} PRIVATE
    IMP_TEST_DATA_DIR="${CMAKE_CURRENT_SOURCE_DIR}/data")
  gtest_discover_tests(${test_name}
    WORKING_DIRECTORY ${PROJECT_SOURCE_DIR}
    DISCOVERY_TIMEOUT 60)
endforeach()

target_link_libraries(test_ompl_adapters PRIVATE imp_ompl_adapters)
target_link_libraries(test_ompl_rrtconnect PRIVATE imp_ompl_adapters imp_ompl_rrtconnect)

# AS07: kiểm tra CLI với đường dẫn trùng file và khe hẹp hơn ε.
foreach(case IN ITEMS symlink hardlink same_path narrow_gap)
  add_test(NAME OptimalCli.${case}
    COMMAND ${CMAKE_COMMAND}
      -DOPTIMAL_EXE=$<TARGET_FILE:imp_optimal>
      -DTEST_DIR=${CMAKE_CURRENT_BINARY_DIR}/optimal-cli-${case}
      -DCASE=${case}
      -P ${CMAKE_CURRENT_SOURCE_DIR}/test_optimal_cli.cmake)
endforeach()

foreach(case IN ITEMS help required flags integers floats budgets planner_options scenes io ompl_exact ompl_blocked progress_csv same_goal)
  add_test(NAME BenchCli.${case}
    COMMAND ${CMAKE_COMMAND}
      -DBENCH_EXE=$<TARGET_FILE:imp_bench>
      -DDATA_DIR=${CMAKE_CURRENT_SOURCE_DIR}/data
      -DTEST_DIR=${CMAKE_CURRENT_BINARY_DIR}/bench-cli-${case}
      -DCASE=${case}
      -P ${CMAKE_CURRENT_SOURCE_DIR}/test_bench_cli.cmake)
endforeach()
