from pathlib import Path
import re
import struct

from .config import tool_path
from .models import BenchmarkError
from .process import invoke
from .toolchain import tool_command, backend


def compiler_command(executable, compiler, source, output, optimization='O0', extra_flags=(), linker_script=None):
    if compiler not in {'gcc', 'clang'}:
        raise BenchmarkError('INVALID_CONFIG', 'Compiler must be gcc or clang')
    if optimization not in {'O0', 'O1', 'O2', 'O3', 'Os', 'Og', 'Oz'}:
        raise BenchmarkError('INVALID_CONFIG', 'Invalid optimization')
    # Prevent an accidental output/response-file override. Other flags remain explicit run inputs.
    if any(flag == '-o' or flag.startswith(('-o', '@')) for flag in extra_flags):
        raise BenchmarkError('INVALID_CONFIG', 'Output overrides and response files are unsupported')
    command = [str(executable)]
    if compiler == 'clang':
        command += ['--target=riscv32-unknown-elf']
    # Driver-level -T suppresses GCC/picolibc's implicit board linker script.
    layout = ['-T', str(linker_script)] if linker_script else []
    return command + ['-march=rv32i', '-mabi=ilp32', '-' + optimization,
                      '-ffreestanding', '-nostdlib', '-fno-pic', '-fno-pie',
                      '-Wl,-e,_start', '-Wl,-Ttext=0x10000', '-Wl,--build-id=none',
                      *layout, *extra_flags, str(source), '-o', str(output)]


def validate_elf(path):
    data = Path(path).read_bytes()
    if len(data) < 52 or data[:7] != b'\x7fELF\x01\x01\x01':
        raise BenchmarkError('INVALID_ELF', 'Expected ELF32 little-endian v1')
    typ, machine, version = struct.unpack_from('<HHI', data, 16)
    flags = struct.unpack_from('<I', data, 36)[0]
    # Allow EF_RISCV_RVC = 0x0001 for compressed instructions while enforcing ET_EXEC and soft-float ABI
    if (typ, machine, version) != (2, 243, 1) or (flags & ~0x0001) != 0:
        raise BenchmarkError('INVALID_ELF', 'Expected RV32I/RV32C ET_EXEC with soft-float ABI, no compressed/other e_flags')
    phoff = struct.unpack_from('<I', data, 28)[0]
    size, count = struct.unpack_from('<HH', data, 42)
    if size != 32 or not count or phoff + size * count > len(data):
        raise BenchmarkError('INVALID_ELF', 'Malformed ELF program headers')
    executable = False
    for offset in range(phoff, phoff + size * count, size):
        kind, pos, _, _, filesz, memsz, permissions, _ = struct.unpack_from('<8I', data, offset)
        if kind == 1:
            if filesz > memsz or pos + filesz > len(data):
                raise BenchmarkError('INVALID_ELF', 'Invalid PT_LOAD file bounds')
            executable |= bool(permissions & 1 and filesz)
    if not executable:
        raise BenchmarkError('INVALID_ELF', 'No file-backed executable PT_LOAD')
    return data


def compile_source(config, case, run, compiler, optimization, extra_flags, timeout):
    executable = tool_path(config, compiler, required=True)
    if compiler == 'gcc':
        triple = invoke(tool_command(config, [executable, '-dumpmachine']), run, 'compiler-target', 15, 'MISSING_COMPILER').strip()
        if not triple.startswith('riscv'):
            raise BenchmarkError('MISSING_COMPILER', f'{executable} targets {triple}; select a RISC-V cross compiler')
    version = invoke(tool_command(config, [executable, '--version']), run, 'compiler-version', 15, 'MISSING_COMPILER')
    output = run / 'fixtures' / (case.id + '.elf')
    linker = run / 'implementation/benchmark/configs/rv32i.ld'
    command = compiler_command(executable, compiler, run / 'source' / case.data['source'], output, optimization, extra_flags, linker)
    flags = command[1:]
    command = tool_command(config, command)
    invoke(command, run, 'compile', timeout, 'COMPILE_FAILED')
    return output, {'executable': executable, 'version': version, 'flags': flags, 'backend': backend(config),
                    'distribution': config.get('toolchain', {}).get('distribution'),
                    'optimization': optimization, 'command': command}


def validate_disassembler(config, run):
    executable = tool_path(config, 'objdump', required=True)
    option = '--version' if 'llvm' in Path(executable).name.lower() else '-i'
    output = invoke(tool_command(config, [executable, option]), run, 'objdump-capabilities', 15, 'MISSING_TOOL')
    if 'riscv' not in output.lower():
        raise BenchmarkError('MISSING_TOOL', f'{executable} does not advertise RISC-V support; configure a RISC-V or LLVM objdump')
    return executable


def symbols(config, binary, run, timeout):
    readelf = tool_path(config, 'readelf', required=True)
    text = invoke(tool_command(config, [readelf, '-sW', str(binary)]), run, 'symbols', timeout, 'GROUND_TRUTH_INVALID')
    found = {}
    for line in text.splitlines():
        match = re.match(r'\s*\d+:\s+([0-9a-fA-F]+)\s+\d+\s+\S+\s+\S+\s+\S+\s+(\S+)\s+(\S+)', line)
        if match and match[2] != 'UND':
            name, address = match[3], int(match[1], 16)
            if name in found and found[name] != address:
                raise BenchmarkError('GROUND_TRUTH_INVALID', f'Ambiguous symbol: {name}')
            found[name] = address
    return found
