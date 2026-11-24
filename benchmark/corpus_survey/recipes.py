"""Per-repository C build recipes for the RV32 corpus survey."""
from pathlib import Path

from .builder import BuildRecipe

_BATCH2_REPOS = {
    "zlib",
    "picohttpparser",
    "lua_switch",
    "lua_jumptable",
    "freertos_kernel",
    "mbedtls",
    "mongoose",
}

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


def get_recipes(repo_id: str, corpus_root: Path) -> list[BuildRecipe]:
    """Return BuildRecipe list for repo_id; Batch-2 repos raise NotImplementedError until M4."""
    if repo_id == "embench-iot":
        return _embench_recipes(corpus_root)
    if repo_id == "coremark":
        return _coremark_recipes(corpus_root)
    if repo_id == "coremqtt":
        return _coremqtt_recipes(corpus_root)
    if repo_id in _BATCH2_REPOS:
        raise NotImplementedError(f"Recipe for Batch-2 repo {repo_id!r} is not implemented yet")
    raise ValueError(f"Unknown repo_id: {repo_id!r}")
