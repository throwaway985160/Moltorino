import os

from conan import ConanFile
from conan.tools.cmake import CMake, CMakeToolchain, cmake_layout
from conan.tools.files import copy, get


class LibwebmConan(ConanFile):
    name = "libwebm"
    version = "1.0.0.32"
    description = "Library for muxing and demuxing WebM media container files"
    license = "BSD-3-Clause"
    homepage = "https://chromium.googlesource.com/webm/libwebm/"

    settings = "os", "arch", "compiler", "build_type"

    options = {
        "shared": [True, False],
        "fPIC": [True, False],
        "with_pes_ts": [True, False],
        "with_new_parser_api": [True, False],
    }
    default_options = {
        "shared": False,
        "fPIC": True,
        "with_pes_ts": True,
        "with_new_parser_api": False,
    }

    def config_options(self):
        if self.settings.os == "Windows":
            del self.options.fPIC

    def configure(self):
        if self.options.shared:
            self.options.rm_safe("fPIC")

    def layout(self):
        cmake_layout(self, src_folder="src")

    def source(self):
        get(self,
            url="https://github.com/webmproject/libwebm/archive/refs/tags/libwebm-1.0.0.32.tar.gz",
            sha256="7fd5e085bda9f8031cf2ad2a1e52d9b7b29cba9c0b96ad2ce794ce89e4249eb8",
            strip_root=True)
        self._make_has_tag_public()

    def _make_has_tag_public(self):
        # MSVC rejects the nested ChildParser accessing the private HasTag
        # template; GCC/Clang accept it. Making the trait public is harmless.
        header = os.path.join(self.source_folder, "webm_parser", "src",
                              "master_value_parser.h")
        with open(header, "r", encoding="utf-8", newline="") as handle:
            text = handle.read()

        helper = "  // Helper struct that will be std::true_type if Tag is in Tags, or"
        child = ("  template <typename Base, typename F, typename... Tags>\n"
                 "  class ChildParser : public Base {")

        if " public:\n" + helper not in text:
            text = text.replace(helper, " public:\n" + helper, 1)
        if " private:\n" + child not in text:
            text = text.replace(child, " private:\n" + child, 1)

        with open(header, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def generate(self):
        tc = CMakeToolchain(self)
        tc.variables["ENABLE_WEBMTS"] = self.options.with_pes_ts
        tc.variables["ENABLE_WEBM_PARSER"] = self.options.with_new_parser_api
        tc.variables["ENABLE_WEBMINFO"] = False
        tc.variables["ENABLE_SAMPLE_PROGRAMS"] = False
        tc.generate()

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        cmake = CMake(self)
        cmake.install()
        copy(self, "LICENSE.TXT", src=self.source_folder,
             dst=os.path.join(self.package_folder, "licenses"))

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "webm")
        self.cpp_info.set_property("cmake_target_name", "webm::webm")
        self.cpp_info.set_property("pkg_config_name", "webm")
        self.cpp_info.libs = ["webm"]
        self.cpp_info.includedirs.append("include/webm")

        if self.settings.os in ["Linux", "FreeBSD", "Android"]:
            self.cpp_info.system_libs.append("m")
