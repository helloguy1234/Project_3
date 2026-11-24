"""Per-repository C build recipes for the RV32 corpus survey."""
from pathlib import Path

from .builder import BuildRecipe, _repo_dir_name_for

_FREERTOS_CONFIG_H = """#ifndef FREERTOS_CONFIG_H
#define FREERTOS_CONFIG_H

#define configUSE_PREEMPTION                    1
#define configUSE_IDLE_HOOK                     0
#define configUSE_TICK_HOOK                     0
#define configCPU_CLOCK_HZ                      ((unsigned long)1000000)
#define configTICK_RATE_HZ                      1000
#define configMAX_PRIORITIES                    5
#define configMINIMAL_STACK_SIZE                128
#define configMAX_TASK_NAME_LEN                 16
#define configTICK_TYPE_WIDTH_IN_BITS           TICK_TYPE_WIDTH_32_BITS
#define configIDLE_SHOULD_YIELD                 1
#define configUSE_TASK_NOTIFICATIONS            1
#define configUSE_MUTEXES                       1
#define configUSE_RECURSIVE_MUTEXES             1
#define configUSE_COUNTING_SEMAPHORES           1
#define configQUEUE_REGISTRY_SIZE               8
#define configUSE_QUEUE_SETS                    1
#define configUSE_TIMERS                        1
#define configTIMER_TASK_PRIORITY               2
#define configTIMER_QUEUE_LENGTH                10
#define configTIMER_TASK_STACK_DEPTH            128
#define configSUPPORT_DYNAMIC_ALLOCATION        1
#define configSUPPORT_STATIC_ALLOCATION         0
#define configTOTAL_HEAP_SIZE                   ((size_t)(16 * 1024))
#define configISR_STACK_SIZE_WORDS              512
#define configMTIME_BASE_ADDRESS                0
#define configMTIMECMP_BASE_ADDRESS             0

#define INCLUDE_vTaskPrioritySet                1
#define INCLUDE_uxTaskPriorityGet               1
#define INCLUDE_vTaskDelete                     1
#define INCLUDE_vTaskSuspend                    1
#define INCLUDE_vTaskDelayUntil                 1
#define INCLUDE_vTaskDelay                      1
#define INCLUDE_xTaskGetSchedulerState          1
#define INCLUDE_xTaskGetCurrentTaskHandle       1
#define INCLUDE_xTimerPendFunctionCall          1
#define INCLUDE_xTaskAbortDelay                 1

#endif
"""

_FREERTOS_STUB_C = """__attribute__((weak)) void xPortStartFirstTask(void) {}
__attribute__((weak)) void *pxPortInitialiseStack(void *pxTopOfStack, void *pxCode, void *pvParameters) {
    (void)pxCode;
    (void)pvParameters;
    return pxTopOfStack;
}
__attribute__((weak)) void vApplicationMallocFailedHook(void) {}
__attribute__((weak)) void vApplicationStackOverflowHook(void *xTask, char *pcTaskName) {
    (void)xTask;
    (void)pcTaskName;
}
"""

_LUA_STUB_C = """__attribute__((weak)) int open(const char *path, int flags, ...) {
    (void)path;
    (void)flags;
    return -1;
}
__attribute__((weak)) int close(int fd) {
    (void)fd;
    return -1;
}
__attribute__((weak)) long read(int fd, void *buf, unsigned long count) {
    (void)fd;
    (void)buf;
    (void)count;
    return 0;
}
__attribute__((weak)) long write(int fd, const void *buf, unsigned long count) {
    (void)fd;
    (void)buf;
    (void)count;
    return (long)count;
}
__attribute__((weak)) long lseek(int fd, long offset, int whence) {
    (void)fd;
    (void)offset;
    (void)whence;
    return -1;
}
__attribute__((weak)) int gettimeofday(void *tv, void *tz) {
    (void)tv;
    (void)tz;
    return 0;
}
__attribute__((weak)) void *__tls_get_addr(void *ti) {
    static unsigned char tls_buf[64];
    (void)ti;
    return tls_buf;
}
"""

_MBEDTLS_CONFIG_H = """#ifndef MBEDTLS_CONFIG_H
#define MBEDTLS_CONFIG_H

#define MBEDTLS_NO_PLATFORM_ENTROPY
#define MBEDTLS_HAVE_ASM
#define MBEDTLS_PLATFORM_C
#define MBEDTLS_PLATFORM_MEMORY
#define MBEDTLS_AES_C
#define MBEDTLS_SHA256_C
#define MBEDTLS_CIPHER_C
#define MBEDTLS_MD_C
#define MBEDTLS_BIGNUM_C
#define MBEDTLS_RSA_C
#define MBEDTLS_PKCS1_V15
#define MBEDTLS_OID_C
#define MBEDTLS_ASN1_PARSE_C
#define MBEDTLS_ASN1_WRITE_C
#define MBEDTLS_PK_C
#define MBEDTLS_PK_PARSE_C
#define MBEDTLS_X509_USE_C
#define MBEDTLS_X509_CRT_PARSE_C
#define MBEDTLS_SSL_TLS_C
#define MBEDTLS_SSL_CLI_C
#define MBEDTLS_SSL_SRV_C
#define MBEDTLS_SSL_PROTO_TLS1_2

#endif
"""

_MONGOOSE_STUB_C = """__attribute__((weak)) int gettimeofday(void *tv, void *tz) {
    (void)tv;
    (void)tz;
    return 0;
}
__attribute__((weak)) void *__tls_get_addr(void *ti) {
    static unsigned char tls_buf[64];
    (void)ti;
    return tls_buf;
}
"""

_BOARDSUPPORT_H = """#ifndef BOARDSUPPORT_H
#define BOARDSUPPORT_H
#define CPU_MHZ 1
void initialise_board(void);
void start_trigger(void);
void stop_trigger(void);
#endif
"""

_EMBENCH_STUB_C = """void initialise_board(void) {}
void start_trigger(void) {}
void stop_trigger(void) {}
"""

_CORE_PORTME_H = """#ifndef CORE_PORTME_H
#define CORE_PORTME_H

#include <stddef.h>
#include <stdint.h>

#define HAS_FLOAT 0
#define HAS_TIME_H 0
#define USE_CLOCK 0
#define HAS_STDIO 0
#define HAS_PRINTF 0
#define SEED_METHOD SEED_VOLATILE
#define MAIN_HAS_NOARGC 1
#define MAIN_HAS_NORETURN 0
#define MEM_METHOD MEM_STATIC
#define MULTITHREAD 1
#define COMPILER_FLAGS ""
#define COMPILER_VERSION "rv32"
#define MEM_LOCATION "STATIC"
#define ITERATIONS 1

typedef int16_t ee_s16;
typedef uint16_t ee_u16;
typedef int32_t ee_s32;
typedef uint32_t ee_u32;
typedef uint8_t ee_u8;
typedef int8_t ee_s8;
typedef uintptr_t ee_ptr_int;
typedef size_t ee_size_t;

typedef ee_u32 CORE_TICKS;
typedef ee_u32 CORETIMETYPE;

typedef struct CORE_PORTABLE_S {
    ee_u8 portable_id;
} core_portable;

extern ee_u32 default_num_contexts;
extern volatile ee_s32 seed1_volatile;
extern volatile ee_s32 seed2_volatile;
extern volatile ee_s32 seed3_volatile;
extern volatile ee_s32 seed4_volatile;
extern volatile ee_s32 seed5_volatile;

#define ee_printf(...) ((void)0)
#define align_mem(x) (void *)(4 + (((ee_ptr_int)(x) - 1) & ~3))

void portable_init(core_portable *p, int *argc, char *argv[]);
void portable_fini(core_portable *p);

#endif
"""

_COREMARK_STUB_C = """#include "coremark.h"
ee_u32 default_num_contexts = 1;
volatile ee_s32 seed1_volatile = 0;
volatile ee_s32 seed2_volatile = 0;
volatile ee_s32 seed3_volatile = 0;
volatile ee_s32 seed4_volatile = 0;
volatile ee_s32 seed5_volatile = 1;
void portable_init(core_portable *p, int *argc, char *argv[]) {
    (void)argc;
    (void)argv;
    if (p) p->portable_id = 1;
}
void portable_fini(core_portable *p) {
    if (p) p->portable_id = 0;
}
void start_time(void) {}
void stop_time(void) {}
CORE_TICKS get_time(void) { return 0; }
secs_ret time_in_secs(CORE_TICKS ticks) { (void)ticks; return 0; }
"""


def _embench_recipes(corpus_root: Path) -> list[BuildRecipe]:
    repo_dir = Path(corpus_root) / "embench-iot"
    src_dir = repo_dir / "src"
    support_dir = repo_dir / "support"
    if not src_dir.is_dir():
        raise FileNotFoundError(f"embench-iot src directory not found: {src_dir}")

    beebsc_c = support_dir / "beebsc.c"
    support_files = [str(beebsc_c)] if beebsc_c.is_file() else []

    recipes: list[BuildRecipe] = []
    for bench_dir in sorted(p for p in src_dir.iterdir() if p.is_dir()):
        bench_c = sorted(
            str(p)
            for p in bench_dir.rglob("*.c")
            if not any(part.lower() in {"test", "tests"} for part in p.relative_to(bench_dir).parts[:-1])
        )
        if not bench_c:
            continue
        include_dirs = [str(bench_dir)]
        if support_dir.is_dir():
            include_dirs.append(str(support_dir))
        recipes.append(
            BuildRecipe(
                repo_id="embench-iot",
                c_files=[*bench_c, *support_files],
                include_dirs=include_dirs,
                defines=[
                    "GLOBAL_SCALE_FACTOR=1",
                    "WARMUP_HEAT=0",
                    "CPU_MHZ=1",
                    "HAVE_BOARDSUPPORT_H=1",
                ],
                extra_cflags=["-std=gnu11"],
                generated_headers={"boardsupport.h": _BOARDSUPPORT_H},
                extra_stub_c=_EMBENCH_STUB_C,
                recipe_id=f"embench-iot/{bench_dir.name}",
                sub_name=bench_dir.name,
            )
        )
    if not recipes:
        raise FileNotFoundError(f"No embench-iot benchmark C sources found under {src_dir}")
    return recipes


def _coremark_recipes(corpus_root: Path) -> list[BuildRecipe]:
    repo_dir = Path(corpus_root) / "coremark"
    core_names = ["core_list_join.c", "core_matrix.c", "core_state.c", "core_util.c"]
    c_files = [str(repo_dir / name) for name in core_names if (repo_dir / name).is_file()]
    if not c_files:
        raise FileNotFoundError(f"coremark core C sources not found under {repo_dir}")
    return [
        BuildRecipe(
            repo_id="coremark",
            c_files=c_files,
            include_dirs=[str(repo_dir)],
            defines=[],
            extra_cflags=[],
            generated_headers={"core_portme.h": _CORE_PORTME_H},
            extra_stub_c=_COREMARK_STUB_C,
            recipe_id="coremark",
        )
    ]


def _coremqtt_recipes(corpus_root: Path) -> list[BuildRecipe]:
    repo_dir = Path(corpus_root) / "coremqtt"
    source_dir = repo_dir / "source"
    if not source_dir.is_dir():
        raise FileNotFoundError(f"coremqtt source directory not found: {source_dir}")
    c_files = sorted(str(p) for p in source_dir.glob("*.c") if "test" not in p.name.lower())
    if not c_files:
        raise FileNotFoundError(f"No coremqtt C sources found under {source_dir}")
    return [
        BuildRecipe(
            repo_id="coremqtt",
            c_files=c_files,
            include_dirs=[str(source_dir / "include"), str(source_dir / "interface")],
            defines=["MQTT_DO_NOT_USE_CUSTOM_CONFIG"],
            extra_cflags=[],
            generated_headers={},
            extra_stub_c="",
            recipe_id="coremqtt",
        )
    ]


def _repo_dir(corpus_root: Path, repo_id: str) -> Path:
    return Path(corpus_root) / _repo_dir_name_for(repo_id)


def _zlib_recipes(corpus_root: Path) -> list[BuildRecipe]:
    repo_dir = _repo_dir(corpus_root, "zlib")
    if not repo_dir.is_dir():
        raise FileNotFoundError(f"zlib directory not found: {repo_dir}")
    c_files = sorted(
        str(p)
        for p in repo_dir.glob("*.c")
        if not p.name.startswith("gz")
        and p.name not in {"example.c", "minigzip.c"}
        and "test" not in p.name.lower()
    )
    if not c_files:
        raise FileNotFoundError(f"No zlib core C sources found under {repo_dir}")
    return [
        BuildRecipe(
            repo_id="zlib",
            c_files=c_files,
            include_dirs=[str(repo_dir)],
            defines=[],
            extra_cflags=["-std=gnu11"],
            generated_headers={},
            extra_stub_c="",
            recipe_id="zlib",
        )
    ]


def _picohttpparser_recipes(corpus_root: Path) -> list[BuildRecipe]:
    repo_dir = _repo_dir(corpus_root, "picohttpparser")
    src = repo_dir / "picohttpparser.c"
    if not src.is_file():
        raise FileNotFoundError(f"picohttpparser.c not found under {repo_dir}")
    return [
        BuildRecipe(
            repo_id="picohttpparser",
            c_files=[str(src)],
            include_dirs=[str(repo_dir)],
            defines=[],
            extra_cflags=["-std=gnu11"],
            generated_headers={},
            extra_stub_c="",
            recipe_id="picohttpparser",
        )
    ]


def _lua_recipes(repo_id: str, corpus_root: Path) -> list[BuildRecipe]:
    repo_dir = _repo_dir(corpus_root, repo_id)
    if not repo_dir.is_dir():
        raise FileNotFoundError(f"lua directory not found for {repo_id}: {repo_dir}")
    excluded = {
        "lua.c",
        "luac.c",
        "onelua.c",
        "ltests.c",
        "loslib.c",
        "liolib.c",
        "loadlib.c",
        "linit.c",
    }
    c_files = sorted(
        str(p)
        for p in repo_dir.glob("*.c")
        if p.name not in excluded and "test" not in p.name.lower()
    )
    if not c_files:
        raise FileNotFoundError(f"No lua C sources found under {repo_dir}")
    jt_flag = "0" if repo_id == "lua_switch" else "1"
    return [
        BuildRecipe(
            repo_id=repo_id,
            c_files=c_files,
            include_dirs=[str(repo_dir)],
            defines=[f"LUA_USE_JUMPTABLE={jt_flag}"],
            extra_cflags=["-std=gnu11"],
            generated_headers={},
            extra_stub_c=_LUA_STUB_C,
            recipe_id=repo_id,
        )
    ]


def _freertos_recipes(corpus_root: Path) -> list[BuildRecipe]:
    repo_dir = _repo_dir(corpus_root, "freertos_kernel")
    if not repo_dir.is_dir():
        raise FileNotFoundError(f"freertos_kernel directory not found: {repo_dir}")
    core_names = [
        "tasks.c",
        "queue.c",
        "list.c",
        "timers.c",
        "event_groups.c",
        "stream_buffer.c",
    ]
    c_files = [str(repo_dir / name) for name in core_names if (repo_dir / name).is_file()]
    if not c_files:
        raise FileNotFoundError(f"No freertos_kernel core C sources found under {repo_dir}")
    port_c = repo_dir / "portable" / "GCC" / "RISC-V" / "port.c"
    if port_c.is_file():
        c_files.append(str(port_c))
    heap_c = repo_dir / "portable" / "MemMang" / "heap_4.c"
    if heap_c.is_file():
        c_files.append(str(heap_c))

    inc_candidates = [
        repo_dir / "include",
        repo_dir / "portable" / "GCC" / "RISC-V",
        repo_dir / "portable" / "GCC" / "RISC-V" / "chip_specific_extensions" / "RV32I_CLINT_no_extensions",
    ]
    include_dirs = [str(d) for d in inc_candidates if d.is_dir()]
    if not include_dirs:
        raise FileNotFoundError(f"freertos_kernel include directory not found under {repo_dir}")

    return [
        BuildRecipe(
            repo_id="freertos_kernel",
            c_files=c_files,
            include_dirs=include_dirs,
            defines=[],
            extra_cflags=["-std=gnu11"],
            generated_headers={"FreeRTOSConfig.h": _FREERTOS_CONFIG_H},
            extra_stub_c=_FREERTOS_STUB_C,
            recipe_id="freertos_kernel",
            gcc_extra_cflags=["-misa-spec=2.2"],
        )
    ]


def _mbedtls_recipes(corpus_root: Path) -> list[BuildRecipe]:
    repo_dir = _repo_dir(corpus_root, "mbedtls")
    lib_dir = repo_dir / "library"
    if not lib_dir.is_dir():
        raise FileNotFoundError(f"mbedtls library directory not found: {lib_dir}")
    excluded = {"net_sockets.c", "timing.c", "fs_io.c", "mps_trace.c"}
    c_files = sorted(
        str(p)
        for p in lib_dir.glob("*.c")
        if p.name not in excluded and "test" not in p.name.lower()
    )
    if not c_files:
        raise FileNotFoundError(f"No mbedtls C sources found under {lib_dir}")
    include_dirs = [str(d) for d in (repo_dir / "include", lib_dir, repo_dir / "tf-psa-crypto" / "include") if d.is_dir()]
    return [
        BuildRecipe(
            repo_id="mbedtls",
            c_files=c_files,
            include_dirs=include_dirs or [str(repo_dir)],
            defines=[],
            extra_cflags=["-std=gnu11"],
            generated_headers={
                "mbedtls_config.h": _MBEDTLS_CONFIG_H,
                "mbedtls/mbedtls_config.h": _MBEDTLS_CONFIG_H,
            },
            extra_stub_c="",
            recipe_id="mbedtls",
        )
    ]


def _mongoose_recipes(corpus_root: Path) -> list[BuildRecipe]:
    repo_dir = _repo_dir(corpus_root, "mongoose")
    src = repo_dir / "mongoose.c"
    if not src.is_file():
        raise FileNotFoundError(f"mongoose.c not found under {repo_dir}")
    return [
        BuildRecipe(
            repo_id="mongoose",
            c_files=[str(src)],
            include_dirs=[str(repo_dir)],
            defines=["MG_ARCH=MG_ARCH_NEWLIB", "MG_ENABLE_TCPIP=1"],
            extra_cflags=["-std=gnu11", "-include", "stddef.h"],
            generated_headers={},
            extra_stub_c=_MONGOOSE_STUB_C,
            recipe_id="mongoose",
        )
    ]


def get_recipes(repo_id: str, corpus_root: Path) -> list[BuildRecipe]:
    """Return BuildRecipe list for repo_id across Batch 1, Batch 2, and approved fallback."""
    if repo_id == "embench-iot":
        return _embench_recipes(corpus_root)
    if repo_id == "coremark":
        return _coremark_recipes(corpus_root)
    if repo_id == "coremqtt":
        return _coremqtt_recipes(corpus_root)
    if repo_id == "zlib":
        return _zlib_recipes(corpus_root)
    if repo_id == "picohttpparser":
        return _picohttpparser_recipes(corpus_root)
    if repo_id in {"lua_switch", "lua_jumptable"}:
        return _lua_recipes(repo_id, corpus_root)
    if repo_id == "freertos_kernel":
        return _freertos_recipes(corpus_root)
    if repo_id == "mbedtls":
        return _mbedtls_recipes(corpus_root)
    if repo_id == "mongoose":
        return _mongoose_recipes(corpus_root)
    raise ValueError(f"Unknown repo_id: {repo_id!r}")
