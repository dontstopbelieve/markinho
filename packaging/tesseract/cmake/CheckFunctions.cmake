# Markinho — só para a montagem estática do Tesseract (Linux e macOS); o código do Tesseract não é alterado.
# O Tesseract procura este arquivo primeiro (CMAKE_MODULE_PATH passado pela montagem) e nós carregamos o dele.
# Duas coisas mudam, nada no programa:
# 1. As bibliotecas de imagem são procuradas aqui, para a Leptonica estática encontrar os nomes que ela usa.
# 2. A conferência "a Leptonica lê TIFF?" (um programinha compilado à parte) não funciona com tudo estático:
#    a nossa Leptonica é montada com a libtiff do vcpkg, então a resposta é sim.
include("${CMAKE_SOURCE_DIR}/cmake/CheckFunctions.cmake")
foreach(_dep ZLIB PNG JPEG TIFF GIF)
  find_package(${_dep} QUIET)
endforeach()
find_package(OpenJPEG CONFIG QUIET)
find_package(WebP CONFIG QUIET)
function(check_leptonica_tiff_support)
  set(LEPT_TIFF_RESULT 0 PARENT_SCOPE)
  set(LEPT_TIFF_COMPILE_SUCCESS TRUE PARENT_SCOPE)
endfunction()
