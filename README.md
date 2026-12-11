# sharpemu-modules

Open-source replacements for PS5 system modules, built for use with SharpEmu.

These modules are for homebrew built with the
[ps5-payload-sdk](https://github.com/ps5-payload-dev/sdk), which imports these
libraries from the firmware. Retail games ship their own `libc.prx` and do not
use them.

## libSceLibcInternal.prx

`libSceLibcInternal.prx` provides the C runtime that programs built with the
[ps5-payload-sdk](https://github.com/ps5-payload-dev/sdk) import from the
`libSceLibcInternal` library. Those programs use the SDK's FreeBSD 11.4
headers, so the module is built from FreeBSD 11.4 sources with the same ABI:

| Part | Source |
| --- | --- |
| stdio, stdlib, string, locale, time, gen | FreeBSD 11.4 `lib/libc`, `contrib/tzcode` |
| floating-point conversion | FreeBSD 11.4 `contrib/gdtoa` |
| math (double, float, 80-bit long double, complex) | FreeBSD 11.4 `lib/msun` |
| 128-bit integer and float builtins, emulated TLS | compiler-rt from FreeBSD 11.4 |
| malloc family | dlmalloc 2.8.6 |
| C++ ABI, exceptions, unwinding | `libc++abi.a`, `libunwind.a`, `libc++.a` from the SDK (LLVM 18) |

Every symbol that the module defines and that also appears in the SDK's
`libSceLibcInternal` stub list is exported under its NID. The module also
exports a few POSIX functions that homebrew imports from libkernel or
`libScePosixForWebKit`, because SharpEmu matches imports by NID: the `dl*`
family, `getcontext`/`setcontext`/`swapcontext`, `gethostbyname`, `isatty`,
`tcgetattr`/`tcsetattr`, `pause`, `signal`, `sleep` and
`pthread_mutex_timedlock`. The build writes
the module, `exports.txt` and `report.json` to `build/modules/libSceLibcInternal/`.

### What is not included

- **Sony's C++ standard library.** It uses Dinkumware internals such as
  `std::locale::_Init` and `std::cout`. Retail games ship their own
  `libc.prx` for this; this module does not replace it.
- **Process creation.** `posix_spawn` and `posix_spawnp` return `ENOSYS`;
  the file-action functions work.
- **`_init_env`.** It is left to the host, because what it does on hardware
  has not been established.

### Known differences

- `malloc` and the mspace allocator return 32-byte aligned memory, the
  platform's default `new` alignment.
- The `sceLibcMspace*` allocator runs on dlmalloc mspaces. A space never grows
  past the capacity given to `sceLibcMspaceCreate`.
- `syslog` writes `ident: message` lines to standard error.
- `gethostbyname` resolves through `sceNetResolverStartNtoa`. Under SharpEmu
  that resolves numeric IPv4 addresses only.
- `pause` never returns, because SharpEmu delivers no asynchronous signals.
  `pthread_mutex_timedlock` retries every millisecond until its deadline.

- `setlocale` accepts `C.UTF-8` and `C.utf8`: the C character classes with
  UTF-8 encoding. Other locales need locale files and fail. `wchar_t` is
  16 bits wide, so characters above U+FFFF do not fit in one `wchar_t`.

- `getcwd` and `realpath` import `__getcwd`, `readlink` and `fstatat` from
  libkernel. The SDK lists these three only in its `libkernel_sys` stub.

- `__fpclassifyd`, `__fpclassifyf` and `__fpclassifyl` return Sony's
  classification values: zero 0, infinite 1, NaN 2, normal -1,
  subnormal -2. FreeBSD code inside the module keeps FreeBSD's values.
- The unwinder is built for a single image. `_Unwind_Backtrace` stops at
  the first frame outside this module.
- Thread cancellation does not run the stdio cleanup handlers. They run
  only when the stdio call returns normally.

## Using it with SharpEmu

1. Extract `libSceLibcInternal.zip` from the latest "SharpEmu Modules" release and
   copy `libSceLibcInternal.prx` into the game's `sce_module` folder.
2. SharpEmu prefers the module's exports over its own HLE implementation when
   the main image needs `libSceLibcInternal` but not `libc`, which is how
   payload SDK homebrew links. Retail games, which need `libc`, are unaffected.

## Building

The CI workflow builds every module on each push. On the default branch it
publishes one "SharpEmu Modules" release with a zip per module; each zip holds
the `.prx`, `exports.txt` and `report.json`. To build locally:

```sh
python3 build.py --sdk /opt/ps5-payload-sdk --out build
```

`build.py` fetches the FreeBSD 11.4 sources it needs with a sparse clone.
To use an existing checkout, pass `--freebsd PATH`. It looks for
`clang-18`/`clang`, `ld.lld-18`/`ld.lld`, `llvm-ar-18`/`llvm-ar` and
`llvm-nm-18`/`llvm-nm`; to use other tools, pass `--cc`, `--ld`, `--ar`
and `--nm`.

`tools/prx.py` turns the linked shared object into a PS5 module (ELF type
`0xFE18`):

- It renames exports and imports to `NID#library#module` form.
- It writes the PS5 module, export library and import library tags.
- It accepts only `R_X86_64_64`, `GLOB_DAT`, `JUMP_SLOT` and `RELATIVE`
  relocations.

## License

This repository is licensed under the GNU General Public License,
version 3 or later; see `COPYING`. Components keep their own licenses:

- FreeBSD sources: BSD licenses; tzcode is public domain.
- compiler-rt and LLVM runtimes: Apache-2.0 WITH LLVM-exception.
- dlmalloc: MIT-0.
