cmake_minimum_required(VERSION 3.16)

project(tiny_webserver
    VERSION 1.0.0
    DESCRIPTION "Tiny HTTP Webserver - MISRA C analysis demonstration"
    LANGUAGES C
)

set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

set(SOURCES
    ${CMAKE_SOURCE_DIR}/src/main.c
    ${CMAKE_SOURCE_DIR}/src/http_server.c
    ${CMAKE_SOURCE_DIR}/src/http_parser.c
    ${CMAKE_SOURCE_DIR}/src/router.c
    ${CMAKE_SOURCE_DIR}/src/logger.c
)

add_executable(tiny_webserver ${SOURCES})
target_include_directories(tiny_webserver PRIVATE ${CMAKE_SOURCE_DIR}/include)

if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(tiny_webserver PRIVATE
        -Wall
        -Wextra
        -Wpedantic
        -Wshadow
        -Wconversion
        -Wsign-conversion
        -fstack-protector-strong
    )
endif()

set_target_properties(tiny_webserver PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY ${CMAKE_BINARY_DIR}
)

install(TARGETS tiny_webserver DESTINATION bin)

find_program(CPPCHECK cppcheck)
if(CPPCHECK)
    find_package(Python3 COMPONENTS Interpreter REQUIRED)

    add_custom_target(misra_check
        COMMAND ${Python3_EXECUTABLE}
            ${CMAKE_SOURCE_DIR}/scripts/run_misra_check.py
            --cppcheck ${CPPCHECK}
            --source ${CMAKE_SOURCE_DIR}/src
            --include ${CMAKE_SOURCE_DIR}/include
            --xml-output ${CMAKE_BINARY_DIR}/cppcheck_output.xml
            --text-output ${CMAKE_BINARY_DIR}/misra_report.txt
        COMMENT "Running cppcheck with the MISRA C:2012 addon"
        VERBATIM
    )
    message(STATUS "cppcheck found: build target 'misra_check' is available")
else()
    message(WARNING "cppcheck not found - install it to enable the 'misra_check' target")
endif()
