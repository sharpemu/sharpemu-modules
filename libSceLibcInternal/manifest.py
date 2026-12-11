# SPDX-License-Identifier: GPL-3.0-or-later

from dataclasses import dataclass, field
from pathlib import Path

FREEBSD_TAG = "release/11.4.0"
FREEBSD_PATHS = [
    "lib/libc",
    "lib/msun",
    "contrib/gdtoa",
    "contrib/tzcode/stdtime",
    "contrib/llvm-project/compiler-rt/lib/builtins",
]

MODULE = "libSceLibcInternal"
LIBRARY = "libSceLibcInternal"
EXPORT_STUB = "libSceLibcInternal.so"
IMPORTS = [
    ("libkernel", "libkernel", "libkernel.so"),
    ("libkernel", "libkernel", "libkernel_sys.so"),
    ("libSceNet", "libSceNet", "libSceNet.so"),
]
SDK_ARCHIVES = ["libc++abi.a", "libunwind.a", "libc++.a"]
INIT_SYMBOL = "_init"
LINKER_SCRIPTS = ["libSceLibcInternal/unwind.ld"]
PATCHES = ["libSceLibcInternal/patches/c-utf8-locale.patch"]

COMMON_FLAGS = [
    "-target", "x86_64-sie-ps5",
    "-fPIC", "-fno-plt", "-fno-stack-protector", "-femulated-tls",
    "-fvisibility-nodllstorageclass=default",
    "-ffunction-sections", "-fdata-sections",
    "-nobuiltininc",
    "-O2",
    "-w",
]

EXPORT_EXCLUDE = []

EXTRA_EXPORTS = [
    "dlclose", "dlerror", "dlopen", "dlsym",
    "getcontext", "setcontext", "swapcontext",
    "gethostbyname", "isatty", "tcgetattr", "tcsetattr",
    "pause", "signal", "sleep",
    "pthread_mutex_timedlock",
]

FREEBSD_FLAGS = [
    "-D__fpclassifyd=__libc_fpclassifyd",
    "-D__fpclassifyf=__libc_fpclassifyf",
    "-D__fpclassifyl=__libc_fpclassifyl",
]


@dataclass
class Component:
    name: str
    sources: list
    includes: list = field(default_factory=list)
    flags: list = field(default_factory=list)
    whole: bool = False


def _files(directory, names):
    return [directory / name for name in names]


def _find(directories, name):
    for directory in directories:
        if (directory / name).is_file():
            return directory / name
    raise FileNotFoundError(name)


def components(root, freebsd, sysroot):
    libc = freebsd / "lib" / "libc"
    msun = freebsd / "lib" / "msun"
    gdtoa = freebsd / "contrib" / "gdtoa"
    tzcode = freebsd / "contrib" / "tzcode" / "stdtime"
    builtins = freebsd / "contrib" / "llvm-project" / "compiler-rt" / "lib" / "builtins"
    shim = root / "libSceLibcInternal" / "shim"

    libc_includes = [
        shim / "include",
        libc / "include",
        libc / "amd64",
        libc / "locale",
        msun / "x86",
        msun / "src",
        gdtoa,
    ]

    stdio = [
        "_flock_stub.c", "asprintf.c", "clrerr.c", "dprintf.c", "fclose.c", "fcloseall.c", "fdopen.c",
        "feof.c", "ferror.c", "fflush.c", "fgetc.c", "fgetln.c", "fgetpos.c", "fgets.c", "fgetwc.c",
        "fgetwln.c", "fgetws.c", "fileno.c", "findfp.c", "flags.c", "fmemopen.c", "fopen.c",
        "fopencookie.c", "fprintf.c", "fpurge.c", "fputc.c", "fputs.c", "fputwc.c", "fputws.c", "fread.c",
        "freopen.c", "fscanf.c", "fseek.c", "fsetpos.c", "ftell.c", "funopen.c", "fvwrite.c", "fwalk.c",
        "fwide.c", "fwprintf.c", "fwscanf.c", "fwrite.c", "getc.c", "getchar.c", "getdelim.c", "getline.c",
        "gets.c", "gets_s.c", "getw.c", "getwc.c", "getwchar.c", "makebuf.c", "open_memstream.c",
        "open_wmemstream.c", "perror.c", "printf.c", "printf-pos.c", "putc.c", "putchar.c", "puts.c",
        "putw.c", "putwc.c", "putwchar.c", "refill.c", "remove.c", "rewind.c", "rget.c", "scanf.c",
        "setbuf.c", "setbuffer.c", "setvbuf.c", "snprintf.c", "sprintf.c", "sscanf.c", "stdio.c",
        "swprintf.c", "swscanf.c", "ungetc.c", "ungetwc.c", "vasprintf.c", "vdprintf.c", "vfprintf.c",
        "vfscanf.c", "vfwprintf.c", "vfwscanf.c", "vprintf.c", "vscanf.c", "vsnprintf.c", "vsprintf.c",
        "vsscanf.c", "vswprintf.c", "vswscanf.c", "vwprintf.c", "vwscanf.c", "wbuf.c", "wprintf.c",
        "wscanf.c", "wsetup.c",
    ]

    string_c = [
        "ffs.c", "ffsl.c", "ffsll.c", "fls.c", "flsl.c", "flsll.c", "memccpy.c",
        "memchr.c", "memrchr.c", "memmem.c", "memset_s.c", "stpncpy.c", "strcasecmp.c",
        "strcasestr.c", "strchr.c", "strchrnul.c", "strcoll.c", "strcpy.c", "strcspn.c", "strdup.c",
        "strerror.c", "strlcat.c", "strlcpy.c", "strlen.c", "strmode.c", "strncat.c", "strncmp.c",
        "strncpy.c", "strndup.c", "strnlen.c", "strnstr.c", "strpbrk.c", "strrchr.c", "strsep.c",
        "strsignal.c", "strspn.c", "strstr.c", "strtok.c", "strxfrm.c", "swab.c", "timingsafe_bcmp.c",
        "timingsafe_memcmp.c", "wcpcpy.c", "wcpncpy.c", "wcscasecmp.c", "wcscat.c", "wcschr.c", "wcscmp.c",
        "wcscoll.c", "wcscpy.c", "wcscspn.c", "wcsdup.c", "wcslcat.c", "wcslcpy.c", "wcslen.c",
        "wcsncasecmp.c", "wcsncat.c", "wcsncmp.c", "wcsncpy.c", "wcsnlen.c", "wcspbrk.c", "wcsrchr.c",
        "wcsspn.c", "wcsstr.c", "wcstok.c", "wcswidth.c", "wcsxfrm.c", "wmemchr.c", "wmemcmp.c",
        "wmemcpy.c", "wmemmove.c", "wmemset.c",
    ]
    string_asm = ["bcmp.S", "bcopy.S", "bzero.S", "memcmp.S", "memcpy.S", "memmove.S", "memset.S", "strcat.S",
                  "strcmp.S", "stpcpy.S"]

    stdlib = [
        "_Exit.c", "a64l.c", "abort.c", "abs.c", "atexit.c", "atof.c", "atoi.c", "atol.c", "atoll.c",
        "bsearch.c", "exit.c", "getenv.c", "getopt.c",
        "getopt_long.c", "getsubopt.c", "hcreate.c", "hcreate_r.c", "hdestroy_r.c", "heapsort.c",
        "hsearch_r.c", "imaxabs.c", "imaxdiv.c", "insque.c", "l64a.c", "labs.c", "llabs.c",
        "lsearch.c", "merge.c", "qsort.c", "qsort_r.c", "quick_exit.c", "radixsort.c", "rand.c",
        "random.c", "reallocarray.c", "reallocf.c", "realpath.c", "remque.c", "set_constraint_handler_s.c",
        "strfmon.c", "strtoimax.c", "strtol.c", "strtold.c", "strtoll.c", "strtoq.c", "strtoul.c", "strtonum.c",
        "strtoull.c", "strtoumax.c", "strtouq.c", "tdelete.c", "tfind.c", "tsearch.c", "twalk.c",
    ]
    stdlib_asm = ["div.S", "ldiv.S", "lldiv.S"]

    locale = [
        "ascii.c", "big5.c", "btowc.c", "collate.c", "collcmp.c", "euc.c", "fix_grouping.c", "gb18030.c",
        "gb2312.c", "gbk.c", "ctype.c", "isctype.c", "iswctype.c", "ldpart.c", "lmessages.c", "lmonetary.c",
        "lnumeric.c", "localeconv.c", "mblen.c", "mbrlen.c", "mbrtowc.c", "mbsinit.c", "mbsnrtowcs.c",
        "mbsrtowcs.c", "mbtowc.c", "mbstowcs.c", "mskanji.c", "nextwctype.c", "nl_langinfo.c", "none.c",
        "rpmatch.c", "rune.c", "runetype.c", "setlocale.c", "setrunelocale.c", "table.c", "tolower.c",
        "toupper.c", "utf8.c", "wcrtomb.c", "wcsnrtombs.c", "wcsrtombs.c", "wcsftime.c", "wcstof.c",
        "wcstod.c", "wcstoimax.c", "wcstol.c", "wcstold.c", "wcstoll.c", "wcstombs.c", "wcstoul.c",
        "wcstoull.c", "wcstoumax.c", "wctob.c", "wctomb.c", "wctrans.c", "wctype.c", "wcwidth.c",
        "xlocale.c", "c16rtomb.c", "c32rtomb.c", "mbrtoc16.c", "mbrtoc32.c",
    ]

    gdtoa_glue = ["_hdtoa.c", "_hldtoa.c", "_ldtoa.c", "glue.c", "machdep_ldisx.c"]
    gdtoa_core = ["dmisc.c", "dtoa.c", "gdtoa.c", "gethex.c", "gmisc.c", "hd_init.c", "hexnan.c", "misc.c",
                  "smisc.c", "strtod.c", "strtodg.c", "strtof.c", "strtord.c", "strtorx.c", "sum.c", "ulp.c"]

    gen = ["alarm.c", "assert.c", "basename.c", "clock.c", "dirname.c", "err.c", "errlst.c", "frexp.c", "getcwd.c",
           "gethostname.c", "getprogname.c", "isatty.c", "isinf.c", "isnan.c", "ldexp.c", "modf.c", "siglist.c", "termios.c",
           "time.c", "utime.c", "_once_stub.c", "closedir.c", "opendir.c", "readdir.c", "telldir.c",
           "seekdir.c", "rewinddir.c", "scandir.c"]
    gen_asm = ["_setjmp.S", "setjmp.S", "fabs.S"]
    gen_amd64 = ["infinity.c", "flt_rounds.c", "makecontext.c"]

    msun_common = [
        "b_exp.c", "b_log.c", "b_tgamma.c",
        "e_acos.c", "e_acosf.c", "e_acosh.c", "e_acoshf.c", "e_asin.c", "e_asinf.c", "e_atan2.c", "e_atan2f.c",
        "e_atanh.c", "e_atanhf.c", "e_cosh.c", "e_coshf.c", "e_exp.c", "e_expf.c", "e_fmod.c", "e_fmodf.c",
        "e_gamma.c", "e_gamma_r.c", "e_gammaf.c", "e_gammaf_r.c", "e_hypot.c", "e_hypotf.c", "e_j0.c",
        "e_j0f.c", "e_j1.c", "e_j1f.c", "e_jn.c", "e_jnf.c", "e_lgamma.c", "e_lgamma_r.c", "e_lgammaf.c",
        "e_lgammaf_r.c", "e_log.c", "e_log10.c", "e_log10f.c", "e_log2.c", "e_log2f.c", "e_logf.c",
        "e_pow.c", "e_powf.c", "e_rem_pio2.c", "e_rem_pio2f.c", "e_remainder.c", "e_remainderf.c",
        "e_scalb.c", "e_scalbf.c", "e_sinh.c", "e_sinhf.c", "e_sqrt.c", "e_sqrtf.c", "fenv.c",
        "imprecise.c", "k_cos.c", "k_cosf.c", "k_exp.c", "k_expf.c", "k_rem_pio2.c", "k_sin.c", "k_sinf.c",
        "k_tan.c", "k_tanf.c", "s_asinh.c", "s_asinhf.c", "s_atan.c", "s_atanf.c", "s_carg.c", "s_cargf.c",
        "s_cargl.c", "s_cbrt.c", "s_cbrtf.c", "s_ceil.c", "s_ceilf.c", "s_clog.c", "s_clogf.c",
        "s_copysign.c", "s_copysignf.c", "s_cos.c", "s_cosf.c", "s_csqrt.c", "s_csqrtf.c", "s_erf.c",
        "s_erff.c", "s_exp2.c", "s_exp2f.c", "s_expm1.c", "s_expm1f.c", "s_fabsf.c", "s_fdim.c",
        "s_finite.c", "s_finitef.c", "s_floor.c", "s_floorf.c", "s_fma.c", "s_fmaf.c", "s_fmax.c",
        "s_fmaxf.c", "s_fmin.c", "s_fminf.c", "s_frexp.c", "s_frexpf.c", "s_ilogb.c", "s_ilogbf.c",
        "s_ilogbl.c", "s_isfinite.c", "s_isnan.c", "s_isnormal.c", "s_llrint.c", "s_llrintf.c",
        "s_llround.c", "s_llroundf.c", "s_llroundl.c", "s_log1p.c", "s_log1pf.c", "s_logb.c", "s_logbf.c",
        "s_lrint.c", "s_lrintf.c", "s_lround.c", "s_lroundf.c", "s_lroundl.c", "s_modff.c", "s_nan.c",
        "s_nearbyint.c", "s_nextafter.c", "s_nextafterf.c", "s_nexttowardf.c", "s_remquo.c", "s_remquof.c",
        "s_rint.c", "s_rintf.c", "s_round.c", "s_roundf.c", "s_scalbln.c", "s_scalbn.c", "s_scalbnf.c",
        "s_signbit.c", "s_signgam.c", "s_significand.c", "s_significandf.c", "s_sin.c", "s_sincos.c",
        "s_sincosf.c", "s_sinf.c", "s_tan.c", "s_tanf.c", "s_tanh.c", "s_tanhf.c", "s_tgammaf.c",
        "s_trunc.c", "s_truncf.c", "w_cabs.c", "w_cabsf.c", "w_drem.c", "w_dremf.c",
        "s_copysignl.c", "s_fabsl.c", "s_llrintl.c", "s_lrintl.c", "s_modfl.c",
        "catrigl.c", "e_acoshl.c", "e_acosl.c", "e_asinl.c", "e_atan2l.c", "e_atanhl.c", "e_coshl.c",
        "e_fmodl.c", "e_hypotl.c", "e_lgammal.c", "e_lgammal_r.c", "e_powl.c", "e_remainderl.c",
        "e_sinhl.c", "e_sqrtl.c", "invtrig.c", "k_cosl.c", "k_sinl.c", "k_tanl.c", "s_asinhl.c",
        "s_atanl.c", "s_cbrtl.c", "s_ceill.c", "s_clogl.c", "s_cosl.c", "s_cprojl.c", "s_csqrtl.c",
        "s_erfl.c", "s_exp2l.c", "s_expl.c", "s_floorl.c", "s_fmal.c", "s_fmaxl.c", "s_fminl.c",
        "s_frexpl.c", "s_logbl.c", "s_logl.c", "s_nanl.c", "s_nextafterl.c", "s_nexttoward.c",
        "s_remquol.c", "s_rintl.c", "s_roundl.c", "s_scalbnl.c", "s_sinl.c", "s_sincosl.c", "s_tanhl.c",
        "s_tanl.c", "s_truncl.c", "w_cabsl.c",
        "catrig.c", "catrigf.c", "s_ccosh.c", "s_ccoshf.c", "s_cexp.c", "s_cexpf.c", "s_cimag.c",
        "s_cimagf.c", "s_cimagl.c", "s_conj.c", "s_conjf.c", "s_conjl.c", "s_cpow.c", "s_cpowf.c",
        "s_cpowl.c", "s_cproj.c", "s_cprojf.c", "s_creal.c", "s_crealf.c", "s_creall.c", "s_csinh.c",
        "s_csinhf.c", "s_ctanh.c", "s_ctanhf.c",
    ]
    msun_arch = ["e_fmod.S", "e_fmodf.S", "e_fmodl.S", "e_remainder.S", "e_remainderf.S", "e_remainderl.S",
                 "e_sqrt.S", "e_sqrtf.S", "e_sqrtl.S", "s_llrint.S", "s_llrintf.S", "s_llrintl.S", "s_logbl.S",
                 "s_lrint.S", "s_lrintf.S", "s_lrintl.S", "s_remquo.S", "s_remquof.S", "s_remquol.S",
                 "s_rintl.S", "s_scalbn.S", "s_scalbnf.S", "s_scalbnl.S"]
    msun_path = [msun / "amd64", msun / "x86", msun / "ld80", msun / "bsdsrc", msun / "src"]
    replaced = {Path(name).stem for name in msun_arch}
    msun_sources = [_find(msun_path, name) for name in msun_common if Path(name).stem not in replaced]
    msun_sources += _files(msun / "amd64", msun_arch)

    builtins_sources = ["clzti2.c", "divti3.c", "modti3.c", "multi3.c", "udivti3.c", "umodti3.c", "udivmodti4.c",
                        "fixdfti.c", "fixsfti.c", "fixunsdfti.c", "fixunssfti.c", "fixxfti.c", "fixunsxfti.c",
                        "floattidf.c", "floattisf.c", "floattixf.c", "floatuntidf.c", "floatuntisf.c",
                        "floatuntixf.c", "emutls.c"]

    return [
        Component("shim", sorted(shim.glob("*.c")) + sorted(shim.glob("*.S")), libc_includes, whole=True),
        Component("stdio", _files(libc / "stdio", stdio), libc_includes, FREEBSD_FLAGS),
        Component("string", _files(libc / "string", string_c) + _files(libc / "amd64" / "string", string_asm),
                  libc_includes, ["-fno-builtin", *FREEBSD_FLAGS]),
        Component("stdlib", _files(libc / "stdlib", stdlib) + _files(libc / "amd64" / "stdlib", stdlib_asm),
                  libc_includes, FREEBSD_FLAGS),
        Component("locale", _files(libc / "locale", locale), libc_includes, FREEBSD_FLAGS),
        Component("gdtoa", _files(libc / "gdtoa", gdtoa_glue) + _files(gdtoa, gdtoa_core), libc_includes,
                  ["-fno-strict-aliasing", *FREEBSD_FLAGS]),
        Component("stdtime",
                  _files(tzcode, ["asctime.c", "difftime.c", "localtime.c"]) +
                  _files(libc / "stdtime", ["strftime.c", "strptime.c", "timelocal.c"]),
                  [tzcode, libc / "stdtime", *libc_includes], ["-fwrapv", *FREEBSD_FLAGS]),
        Component("gen", _files(libc / "gen", gen) + _files(libc / "amd64" / "gen", gen_asm + gen_amd64),
                  libc_includes, FREEBSD_FLAGS),
        Component("msun",
                  msun_sources,
                  [msun / "src", msun / "x86", msun / "ld80", msun / "amd64", msun / "bsdsrc", libc / "include",
                   libc / "amd64"], FREEBSD_FLAGS),
        Component("net", _files(libc / "net", ["getifaddrs.c"]), libc_includes, ["-DINET6", *FREEBSD_FLAGS]),
        Component("builtins", _files(builtins, builtins_sources), [builtins]),
        Component("dlmalloc", [root / "third_party" / "dlmalloc" / "malloc.c"], [],
                  ["-DUSE_LOCKS=1", "-DMSPACES=1", "-DHAVE_MORECORE=0", "-DNO_MALLINFO=1", "-DNO_MALLOC_STATS=1",
                   "-DMALLOC_ALIGNMENT=32", "-DDEFAULT_MMAP_THRESHOLD=0x40000"]),
    ]
