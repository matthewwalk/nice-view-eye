if(CONFIG_ZMK_DISPLAY AND CONFIG_NICE_VIEW_WIDGET_STATUS)
  zephyr_library_include_directories(${CMAKE_SOURCE_DIR}/include)
  # Both split roles compile all widgets and all generated data. The layout of
  # each role (generated/layout.c) uses only some of them, and the linker
  # removes the others.
  file(GLOB nice_view_eye_sources CONFIGURE_DEPENDS
    ${CMAKE_CURRENT_LIST_DIR}/widgets/*.c
    ${CMAKE_CURRENT_LIST_DIR}/generated/*.c
  )
  zephyr_library_sources(custom_status_screen.c ${nice_view_eye_sources})
endif()
