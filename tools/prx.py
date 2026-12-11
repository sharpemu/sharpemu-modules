# SPDX-License-Identifier: GPL-3.0-or-later

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nid import encode_id, nid

PAGE = 0x4000
EHDR_SIZE = 64
PHDR_SIZE = 56
SHDR_SIZE = 64
SYM_SIZE = 24
RELA_SIZE = 24
DYN_SIZE = 16

ET_DYN = 3
ET_SCE_DYNAMIC = 0xFE18
ELFOSABI_FREEBSD = 9
PS5_ABI_VERSION = 2

PT_LOAD = 1
PT_DYNAMIC = 2
PT_TLS = 7
PT_GNU_EH_FRAME = 0x6474E550
PF_R = 4

SHT_DYNSYM = 11
SHN_UNDEF = 0
STB_LOCAL = 0
STB_GLOBAL = 1
STB_WEAK = 2
STV_DEFAULT = 0

R_X86_64_64 = 1
R_X86_64_GLOB_DAT = 6
R_X86_64_JUMP_SLOT = 7
R_X86_64_RELATIVE = 8
SUPPORTED_RELOCATIONS = {R_X86_64_64, R_X86_64_GLOB_DAT, R_X86_64_JUMP_SLOT, R_X86_64_RELATIVE}

DT_NULL = 0
DT_NEEDED = 1
DT_PLTRELSZ = 2
DT_PLTGOT = 3
DT_HASH = 4
DT_STRTAB = 5
DT_SYMTAB = 6
DT_RELA = 7
DT_RELASZ = 8
DT_RELAENT = 9
DT_STRSZ = 10
DT_SYMENT = 11
DT_INIT = 12
DT_FINI = 13
DT_SONAME = 14
DT_PLTREL = 20
DT_DEBUG = 21
DT_TEXTREL = 22
DT_JMPREL = 23
DT_BIND_NOW = 24
DT_INIT_ARRAY = 25
DT_FINI_ARRAY = 26
DT_INIT_ARRAYSZ = 27
DT_FINI_ARRAYSZ = 28
DT_FLAGS = 30
DT_PREINIT_ARRAY = 32
DT_PREINIT_ARRAYSZ = 33
DT_RELACOUNT = 0x6FFFFFF9
DT_FLAGS_1 = 0x6FFFFFFB
DF_TEXTREL = 0x4
DF_BIND_NOW = 0x8

DT_SCE_MODULE_ATTR = 0x61000011
DT_SCE_EXPORT_LIB_ATTR = 0x61000017
DT_SCE_IMPORT_LIB_ATTR = 0x61000019
DT_SCE_HASHSZ = 0x6100003D
DT_SCE_SYMTABSZ = 0x6100003F
DT_SCE_ORIGINAL_FILENAME_1 = 0x61000041
DT_SCE_MODULE_INFO_1 = 0x61000043
DT_SCE_NEEDED_MODULE_1 = 0x61000045
DT_SCE_EXPORT_LIB_1 = 0x61000047
DT_SCE_IMPORT_LIB_1 = 0x61000049

MODULE_VERSION = (1, 1)
LIBRARY_VERSION = 1
EXPORT_LIB_ATTR = 1
IMPORT_LIB_ATTR = 9
EXPORT_LIBRARY_ID = 0


class ConversionError(Exception):
    pass


def align(value, alignment):
    return (value + alignment - 1) // alignment * alignment


class Elf:
    def __init__(self, data):
        self.data = data
        if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
            raise ConversionError("input is not a little-endian ELF64 image")
        (self.type, self.machine, _, self.entry, self.phoff, self.shoff, _, _, self.phentsize, self.phnum,
         self.shentsize, self.shnum, self.shstrndx) = struct.unpack_from("<HHIQQQIHHHHHH", data, 16)
        self.phdrs = [struct.unpack_from("<IIQQQQQQ", data, self.phoff + index * self.phentsize)
                      for index in range(self.phnum)]
        self.shdrs = [struct.unpack_from("<IIQQQQIIQQ", data, self.shoff + index * self.shentsize)
                      for index in range(self.shnum)] if self.shoff else []

    def loads(self):
        return [phdr for phdr in self.phdrs if phdr[0] == PT_LOAD]

    def read(self, vaddr, size):
        for p_type, _, offset, address, _, filesz, memsz, _ in self.phdrs:
            if p_type == PT_LOAD and address <= vaddr and vaddr + size <= address + memsz:
                start = vaddr - address
                chunk = self.data[offset + start:offset + min(filesz, start + size)]
                return chunk + bytes(size - len(chunk))
        raise ConversionError(f"0x{vaddr:x}+0x{size:x} is outside every PT_LOAD segment")

    def dynamic(self):
        headers = [phdr for phdr in self.phdrs if phdr[0] == PT_DYNAMIC]
        if len(headers) != 1:
            raise ConversionError("the input needs exactly one PT_DYNAMIC segment")
        _, _, offset, _, _, filesz, _, _ = headers[0]
        entries = []
        for position in range(offset, offset + filesz, DYN_SIZE):
            tag, value = struct.unpack_from("<qQ", self.data, position)
            if tag == DT_NULL:
                break
            entries.append((tag, value))
        return entries

    def dynamic_symbol_count(self):
        for shdr in self.shdrs:
            if shdr[1] == SHT_DYNSYM:
                return shdr[5] // SYM_SIZE
        raise ConversionError("the input has no .dynsym section header")


def defined_dynamic_names(path):
    stub = Elf(Path(path).read_bytes())
    names = set()
    for shdr in stub.shdrs:
        if shdr[1] != SHT_DYNSYM:
            continue
        strtab = stub.shdrs[shdr[6]]
        strings = stub.data[strtab[4]:strtab[4] + strtab[5]]
        for index in range(1, shdr[5] // SYM_SIZE):
            name_offset, info, _, shndx, _, _ = struct.unpack_from("<IBBHQQ", stub.data, shdr[4] + index * SYM_SIZE)
            if shndx != SHN_UNDEF and info >> 4 in (STB_GLOBAL, STB_WEAK):
                names.add(strings[name_offset:strings.index(b"\0", name_offset)].decode("ascii"))
    return names


def single(entries, tag, required=True):
    values = [value for entry_tag, value in entries if entry_tag == tag]
    if len(values) > 1:
        raise ConversionError(f"dynamic tag 0x{tag:x} appears {len(values)} times")
    if not values:
        if required:
            raise ConversionError(f"dynamic tag 0x{tag:x} is missing")
        return None
    return values[0]


def elf_hash(name):
    value = 0
    for byte in name:
        value = ((value << 4) + byte) & 0xFFFFFFFF
        high = value & 0xF0000000
        if high:
            value ^= high >> 24
        value &= ~high & 0xFFFFFFFF
    return value


def sysv_hash(names):
    count = len(names)
    buckets = [0] * count
    chains = [0] * count
    for index in range(1, count):
        bucket = elf_hash(names[index]) % count
        chains[index] = buckets[bucket]
        buckets[bucket] = index
    return struct.pack(f"<II{count}I{count}I", count, count, *buckets, *chains)


class StringTable:
    def __init__(self):
        self.data = bytearray(b"\0")
        self.offsets = {}

    def add(self, text):
        encoded = text.encode("ascii") if isinstance(text, str) else text
        if encoded not in self.offsets:
            self.offsets[encoded] = len(self.data)
            self.data += encoded + b"\0"
        return self.offsets[encoded]


def convert(source, module_name, export_library, exports, imports, original_filename):
    elf = Elf(source)
    if elf.type != ET_DYN or elf.machine != 62:
        raise ConversionError("the input must be an x86-64 shared object")
    if any(phdr[0] == PT_TLS for phdr in elf.phdrs):
        raise ConversionError("PT_TLS is not supported; build with emulated TLS")

    entries = elf.dynamic()
    if any(tag == DT_TEXTREL for tag, _ in entries) or (single(entries, DT_FLAGS, False) or 0) & DF_TEXTREL:
        raise ConversionError("text relocations are not allowed")
    if single(entries, DT_SYMENT) != SYM_SIZE or single(entries, DT_RELAENT, False) not in (None, RELA_SIZE):
        raise ConversionError("unexpected DT_SYMENT or DT_RELAENT")

    symtab_address = single(entries, DT_SYMTAB)
    strtab_address = single(entries, DT_STRTAB)
    strtab_size = single(entries, DT_STRSZ)
    symbol_count = elf.dynamic_symbol_count()
    old_strings = elf.read(strtab_address, strtab_size)
    old_symbols = elf.read(symtab_address, symbol_count * SYM_SIZE)

    relocation_tables = []
    rela = single(entries, DT_RELA, False)
    if rela is not None:
        relocation_tables.append((rela, single(entries, DT_RELASZ)))
    jmprel = single(entries, DT_JMPREL, False)
    if jmprel is not None:
        if single(entries, DT_PLTREL) != DT_RELA:
            raise ConversionError("DT_PLTREL must be DT_RELA")
        relocation_tables.append((jmprel, single(entries, DT_PLTRELSZ)))
    for address, size in relocation_tables:
        table = elf.read(address, size)
        for position in range(0, size, RELA_SIZE):
            _, info, _ = struct.unpack_from("<QQq", table, position)
            if info & 0xFFFFFFFF not in SUPPORTED_RELOCATIONS:
                raise ConversionError(f"unsupported relocation type {info & 0xFFFFFFFF}")

    import_modules = []
    import_owner = {}
    for module, library, names in imports:
        if module not in import_modules:
            import_modules.append(module)
        for name in names:
            import_owner.setdefault(name, (module, library))
    import_libraries = []
    for module, library, _ in imports:
        if (module, library) not in import_libraries:
            import_libraries.append((module, library))

    strings = StringTable()
    new_names = [""]
    symbols = bytearray(SYM_SIZE)
    missing = []
    exported = set()
    used_libraries = set()
    for index in range(1, symbol_count):
        name_offset, info, other, shndx, value, size = struct.unpack_from("<IBBHQQ", old_symbols, index * SYM_SIZE)
        name = old_strings[name_offset:old_strings.index(b"\0", name_offset)].decode("ascii")
        binding = info >> 4
        if shndx == SHN_UNDEF:
            owner = import_owner.get(name)
            if owner is None:
                missing.append(name)
                new_name = ""
            else:
                used_libraries.add(owner)
                library_id = 1 + import_libraries.index(owner)
                module_id = 1 + import_modules.index(owner[0])
                new_name = f"{nid(name)}#{encode_id(library_id)}#{encode_id(module_id)}"
        else:
            if binding == STB_LOCAL:
                new_name = ""
            elif name in exports:
                exported.add(name)
                new_name = f"{nid(name)}#{encode_id(EXPORT_LIBRARY_ID)}#{encode_id(0)}"
                info = (STB_GLOBAL << 4) | (info & 0xF)
                other = STV_DEFAULT
            else:
                raise ConversionError(f"{name} is a global definition that is not on the export list")
        new_names.append(new_name.encode("ascii"))
        symbols += struct.pack("<IBBHQQ", strings.add(new_name) if new_name else 0, info, other, shndx, value, size)

    if missing:
        raise ConversionError("unresolved imports: " + ", ".join(sorted(missing)))
    absent = sorted(set(exports) - exported)
    if absent:
        raise ConversionError("exports missing from the dynamic symbol table: " + ", ".join(absent))

    major, minor = MODULE_VERSION
    module_offset = strings.add(module_name)
    export_offset = strings.add(export_library)
    filename_offset = strings.add(original_filename)
    dynamic = []
    for module in import_modules:
        if any(owner[0] == module for owner in used_libraries):
            module_id = 1 + import_modules.index(module)
            dynamic.append((DT_NEEDED, strings.add(module + ".prx")))
            dynamic.append((DT_SCE_NEEDED_MODULE_1,
                            strings.add(module) | (minor << 32) | (major << 40) | (module_id << 48)))
    for owner in import_libraries:
        if owner in used_libraries:
            library_id = 1 + import_libraries.index(owner)
            dynamic.append((DT_SCE_IMPORT_LIB_1, strings.add(owner[1]) | (LIBRARY_VERSION << 32) | (library_id << 48)))
            dynamic.append((DT_SCE_IMPORT_LIB_ATTR, (library_id << 48) | IMPORT_LIB_ATTR))
    dynamic += [
        (DT_SCE_MODULE_INFO_1, module_offset | (minor << 32) | (major << 40)),
        (DT_SCE_MODULE_ATTR, 0),
        (DT_SCE_EXPORT_LIB_1, export_offset | (LIBRARY_VERSION << 32) | (EXPORT_LIBRARY_ID << 48)),
        (DT_SCE_EXPORT_LIB_ATTR, (EXPORT_LIBRARY_ID << 48) | EXPORT_LIB_ATTR),
        (DT_SCE_ORIGINAL_FILENAME_1, filename_offset),
    ]

    hash_table = sysv_hash(new_names)
    string_bytes = bytes(strings.data)
    base = align(max(address + memsz for p_type, _, _, address, _, _, memsz, _ in elf.phdrs if p_type == PT_LOAD), PAGE)
    hash_address = base
    symtab_new = align(hash_address + len(hash_table), 8)
    strtab_new = symtab_new + len(symbols)
    dynamic_address = align(strtab_new + len(string_bytes), 8)

    for tag in (DT_INIT, DT_FINI, DT_PLTGOT):
        value = single(entries, tag, False)
        if value is not None:
            dynamic.append((tag, value))
    if rela is not None:
        dynamic += [(DT_RELA, rela), (DT_RELASZ, single(entries, DT_RELASZ)), (DT_RELAENT, RELA_SIZE)]
    else:
        dynamic += [(DT_RELA, 0), (DT_RELASZ, 0), (DT_RELAENT, RELA_SIZE)]
    if jmprel is not None:
        dynamic += [(DT_JMPREL, jmprel), (DT_PLTRELSZ, single(entries, DT_PLTRELSZ)), (DT_PLTREL, DT_RELA)]
    else:
        dynamic += [(DT_JMPREL, 0), (DT_PLTRELSZ, 0), (DT_PLTREL, DT_RELA)]
    dynamic += [
        (DT_HASH, hash_address),
        (DT_SYMTAB, symtab_new),
        (DT_SYMENT, SYM_SIZE),
        (DT_STRTAB, strtab_new),
        (DT_STRSZ, len(string_bytes)),
        (DT_FLAGS, DF_BIND_NOW),
        (DT_SCE_SYMTABSZ, len(symbols)),
        (DT_SCE_HASHSZ, len(hash_table)),
        (DT_NULL, 0),
    ]
    dynamic_bytes = b"".join(struct.pack("<qQ", tag, value) for tag, value in dynamic)

    dynlib = bytearray(dynamic_address + len(dynamic_bytes) - base)
    dynlib[hash_address - base:hash_address - base + len(hash_table)] = hash_table
    dynlib[symtab_new - base:symtab_new - base + len(symbols)] = symbols
    dynlib[strtab_new - base:strtab_new - base + len(string_bytes)] = string_bytes
    dynlib[dynamic_address - base:] = dynamic_bytes

    segments = []
    for p_type, flags, offset, address, _, filesz, memsz, _ in elf.phdrs:
        if p_type == PT_LOAD:
            segments.append([flags, address, filesz, memsz, source[offset:offset + filesz], 0])
    segments.append([PF_R, base, len(dynlib), len(dynlib), bytes(dynlib), 0])
    eh_frames = [phdr for phdr in elf.phdrs if phdr[0] == PT_GNU_EH_FRAME]

    phnum = len(segments) + 1 + len(eh_frames)
    cursor = EHDR_SIZE + phnum * PHDR_SIZE
    for segment in segments:
        cursor = align(cursor, PAGE) + segment[1] % PAGE if cursor % PAGE != segment[1] % PAGE else cursor
        segment[5] = cursor
        cursor += segment[2]

    def file_offset(vaddr):
        for _, address, filesz, _, _, offset in segments:
            if address <= vaddr < address + filesz:
                return offset + vaddr - address
        raise ConversionError(f"0x{vaddr:x} has no file backing")

    image = bytearray(cursor)
    phdrs = bytearray()
    for flags, address, filesz, memsz, blob, offset in segments:
        image[offset:offset + filesz] = blob
        phdrs += struct.pack("<IIQQQQQQ", PT_LOAD, flags, offset, address, address, filesz, memsz, PAGE)
    phdrs += struct.pack("<IIQQQQQQ", PT_DYNAMIC, PF_R, file_offset(dynamic_address), dynamic_address,
                         dynamic_address, len(dynamic_bytes), len(dynamic_bytes), 8)
    for _, flags, _, address, _, filesz, memsz, alignment in eh_frames:
        phdrs += struct.pack("<IIQQQQQQ", PT_GNU_EH_FRAME, flags, file_offset(address), address, address,
                             filesz, memsz, alignment)

    ident = b"\x7fELF" + bytes([2, 1, 1, ELFOSABI_FREEBSD, PS5_ABI_VERSION]) + bytes(7)
    entry = single(entries, DT_INIT, False) or 0
    header = ident + struct.pack("<HHIQQQIHHHHHH", ET_SCE_DYNAMIC, 62, 1, entry, EHDR_SIZE, 0, 0,
                                 EHDR_SIZE, PHDR_SIZE, phnum, 0, 0, 0)
    image[:EHDR_SIZE] = header
    image[EHDR_SIZE:EHDR_SIZE + len(phdrs)] = phdrs
    return bytes(image), sorted(exported)


def verify(image, expected_exports):
    elf = Elf(image)
    if elf.type != ET_SCE_DYNAMIC or image[7] != ELFOSABI_FREEBSD or image[8] != PS5_ABI_VERSION:
        raise ConversionError("output header check failed")
    entries = elf.dynamic()
    symtab = single(entries, DT_SYMTAB)
    strtab = single(entries, DT_STRTAB)
    strings = elf.read(strtab, single(entries, DT_STRSZ))
    count = single(entries, DT_SCE_SYMTABSZ) // SYM_SIZE
    table = elf.read(symtab, count * SYM_SIZE)
    defined = set()
    for index in range(1, count):
        name_offset, _, _, shndx, value, _ = struct.unpack_from("<IBBHQQ", table, index * SYM_SIZE)
        if shndx != SHN_UNDEF and name_offset:
            name = strings[name_offset:strings.index(b"\0", name_offset)].decode("ascii")
            parts = name.split("#")
            if len(parts) != 3 or len(parts[0]) != 11 or value == 0:
                raise ConversionError(f"malformed export {name}")
            defined.add(parts[0])
    wanted = {nid(name) for name in expected_exports}
    if wanted - defined:
        raise ConversionError(f"{len(wanted - defined)} exports did not survive conversion")


def main():
    parser = argparse.ArgumentParser(description="Convert an x86-64 shared object into a PS5 module image.")
    parser.add_argument("input")
    parser.add_argument("output")
    parser.add_argument("--module", required=True)
    parser.add_argument("--library", required=True)
    parser.add_argument("--exports", required=True, help="file with one exported symbol name per line")
    parser.add_argument("--import", dest="imports", action="append", default=[], metavar="MODULE:LIBRARY:STUB",
                        help="a stub shared object whose defined symbols are imported from MODULE's LIBRARY")
    parser.add_argument("--original-filename")
    arguments = parser.parse_args()

    exports = {line.strip() for line in Path(arguments.exports).read_text().splitlines() if line.strip()}
    imports = []
    for spec in arguments.imports:
        module, library, stub = spec.split(":", 2)
        imports.append((module, library, defined_dynamic_names(stub)))
    try:
        image, exported = convert(Path(arguments.input).read_bytes(), arguments.module, arguments.library,
                                  exports, imports, arguments.original_filename or Path(arguments.output).name)
        verify(image, exported)
    except ConversionError as error:
        sys.exit(f"prx: {error}")
    Path(arguments.output).write_bytes(image)
    print(f"prx: wrote {arguments.output} with {len(exported)} exports")


if __name__ == "__main__":
    main()
