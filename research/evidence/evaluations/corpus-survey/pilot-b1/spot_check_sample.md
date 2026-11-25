# Corpus Survey Spot-Check Sample

- Total corpus sites inspected: `734`
- Ghidra non-clean sites (`DECOMPILER_FAILED` / `PARTIAL_PDB`): `510`
- Sampled sites in this sheet: `20` (limit `20`)

## 1. `coremark` / `rv32imac_gcc_O2` @ `0x8000112c`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- **DWARF**: `get_seed_32` at `/mnt/d/BT/Project_3/.local/corpus/coremark/core_util.c:46`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
     41: extern volatile ee_s32 seed5_volatile;
     42: ee_s32
     43: get_seed_32(int i)
     44: {
     45:     ee_s32 retval;
>    46:     switch (i)
     47:     {
     48:         case 1:
     49:             retval = seed1_volatile;
     50:             break;
     51:         case 2:
```

## 2. `coremark` / `rv32imac_gcc_Os` @ `0x80000a3a`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `core_state_transition` at `/mnt/d/BT/Project_3/.local/corpus/coremark/core_state.c:230`
- **Source construct**: `switch`
- **Ghidra status**: `PARTIAL_PDB` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=8`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=FINITE_UNDER_MODEL`, `reason=None`, `targets=['0x80000a3c']`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=True`

```c
    225:         if (NEXT_SYMBOL == ',') /* end of this input */
    226:         {
    227:             str++;
    228:             break;
    229:         }
>   230:         switch (state)
    231:         {
    232:             case CORE_START:
    233:                 if (ee_isdigit(NEXT_SYMBOL))
    234:                 {
    235:                     state = CORE_INT;
```

## 3. `coremark` / `rv32imac_gcc_Os` @ `0x80000c54`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- **DWARF**: `get_seed_32` at `/mnt/d/BT/Project_3/.local/corpus/coremark/core_util.c:46`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
     41: extern volatile ee_s32 seed5_volatile;
     42: ee_s32
     43: get_seed_32(int i)
     44: {
     45:     ee_s32 retval;
>    46:     switch (i)
     47:     {
     48:         case 1:
     49:             retval = seed1_volatile;
     50:             break;
     51:         case 2:
```

## 4. `coremark` / `rv32imac_gcc_O2_pic` @ `0x80000ed4`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- **DWARF**: `get_seed_32` at `/mnt/d/BT/Project_3/.local/corpus/coremark/core_util.c:46`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
     41: extern volatile ee_s32 seed5_volatile;
     42: ee_s32
     43: get_seed_32(int i)
     44: {
     45:     ee_s32 retval;
>    46:     switch (i)
     47:     {
     48:         case 1:
     49:             retval = seed1_volatile;
     50:             break;
     51:         case 2:
```

## 5. `coremark` / `rv32imac_clang_O2_pic` @ `0x80001016`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `core_state_transition` at `/mnt/d/BT/Project_3/.local/corpus/coremark/core_state.c:230`
- **Source construct**: `switch`
- **Ghidra status**: `PARTIAL_PDB` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=8`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=REFUSED`, `reason=UNSAFE_MEMORY_LOAD`, `targets=[]`, `pic_rodata_merged_refusal=True`, `folded_partial_slice=False`

```c
    225:         if (NEXT_SYMBOL == ',') /* end of this input */
    226:         {
    227:             str++;
    228:             break;
    229:         }
>   230:         switch (state)
    231:         {
    232:             case CORE_START:
    233:                 if (ee_isdigit(NEXT_SYMBOL))
    234:                 {
    235:                     state = CORE_INT;
```

## 6. `embench-iot/picojpeg` / `rv32imac_gcc_Os` @ `0x80001350`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- **DWARF**: `transformBlockReduce` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2223`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2218: 	break;
   2219:       }
   2220:     case PJPG_YH2V2:
   2221:       {
   2222: 	// MCU size: 16x16, 6 blocks per MCU
>  2223: 	switch (mcuBlock)
   2224: 	  {
   2225: 	  case 0:
   2226: 	    {
   2227: 	      gMCUBufR[0] = c;
   2228: 	      gMCUBufG[0] = c;
```

## 7. `embench-iot/picojpeg` / `rv32imac_gcc_Os` @ `0x80001bd6`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- **DWARF**: `transformBlock` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2034`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2029: 	break;
   2030:       }
   2031:     case PJPG_YH2V2:
   2032:       {
   2033: 	// MCU size: 16x16, 6 blocks per MCU
>  2034: 	switch (mcuBlock)
   2035: 	  {
   2036: 	  case 0:
   2037: 	    {
   2038: 	      copyY (0);
   2039: 	      break;
```

## 8. `embench-iot/picojpeg` / `rv32imac_clang_O2` @ `0x800003b8`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2086`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, False)` -> **`1`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=REFUSED`, `reason=UNSUPPORTED_INDIRECT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2081: transformBlockReduce (uint8 mcuBlock)
   2082: {
   2083:   uint8 c = clamp (PJPG_DESCALE (gCoeffBuf[0]) + 128);
   2084:   int16 cbG, cbB, crR, crG;
   2085: 
>  2086:   switch (gScanType)
   2087:     {
   2088:     case PJPG_GRAYSCALE:
   2089:       {
   2090: 	// MCU size: 1, 1 block per MCU
   2091: 	gMCUBufR[0] = c;
```

## 9. `embench-iot/picojpeg` / `rv32imac_clang_O2` @ `0x8000059a`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2223`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, False)` -> **`1`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2218: 	break;
   2219:       }
   2220:     case PJPG_YH2V2:
   2221:       {
   2222: 	// MCU size: 16x16, 6 blocks per MCU
>  2223: 	switch (mcuBlock)
   2224: 	  {
   2225: 	  case 0:
   2226: 	    {
   2227: 	      gMCUBufR[0] = c;
   2228: 	      gMCUBufG[0] = c;
```

## 10. `embench-iot/picojpeg` / `rv32imac_clang_O2` @ `0x80000a16`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:1937`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, False)` -> **`1`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=REFUSED`, `reason=UNSUPPORTED_INDIRECT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   1932: transformBlock (uint8 mcuBlock)
   1933: {
   1934:   idctRows ();
   1935:   idctCols ();
   1936: 
>  1937:   switch (gScanType)
   1938:     {
   1939:     case PJPG_GRAYSCALE:
   1940:       {
   1941: 	// MCU size: 1, 1 block per MCU
   1942: 	copyY (0);
```

## 11. `embench-iot/picojpeg` / `rv32imac_clang_O2` @ `0x80000a6e`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2034`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, False)` -> **`1`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2029: 	break;
   2030:       }
   2031:     case PJPG_YH2V2:
   2032:       {
   2033: 	// MCU size: 16x16, 6 blocks per MCU
>  2034: 	switch (mcuBlock)
   2035: 	  {
   2036: 	  case 0:
   2037: 	    {
   2038: 	      copyY (0);
   2039: 	      break;
```

## 12. `embench-iot/picojpeg` / `rv32imac_clang_O2` @ `0x80003420`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `processMarkers` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:885`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, False)` -> **`1`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=REFUSED`, `reason=RV32_ALIGNMENT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    880: 
    881:       do
    882: 	{
    883: 	  c = (uint8) getBits1 (8);
    884: 
>   885: 	}
    886:       while (c == 0xFF);
    887: 
    888:     }
    889:   while (c == 0);
    890: 
```

## 13. `embench-iot/picojpeg` / `rv32imac_clang_Os` @ `0x8000026a`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2086`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, False)` -> **`1`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=REFUSED`, `reason=UNSUPPORTED_INDIRECT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2081: transformBlockReduce (uint8 mcuBlock)
   2082: {
   2083:   uint8 c = clamp (PJPG_DESCALE (gCoeffBuf[0]) + 128);
   2084:   int16 cbG, cbB, crR, crG;
   2085: 
>  2086:   switch (gScanType)
   2087:     {
   2088:     case PJPG_GRAYSCALE:
   2089:       {
   2090: 	// MCU size: 1, 1 block per MCU
   2091: 	gMCUBufR[0] = c;
```

## 14. `embench-iot/picojpeg` / `rv32imac_clang_Os` @ `0x8000036a`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2223`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, False)` -> **`1`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2218: 	break;
   2219:       }
   2220:     case PJPG_YH2V2:
   2221:       {
   2222: 	// MCU size: 16x16, 6 blocks per MCU
>  2223: 	switch (mcuBlock)
   2224: 	  {
   2225: 	  case 0:
   2226: 	    {
   2227: 	      gMCUBufR[0] = c;
   2228: 	      gMCUBufG[0] = c;
```

## 15. `embench-iot/picojpeg` / `rv32imac_clang_Os` @ `0x800007e8`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:1937`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, False)` -> **`1`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=REFUSED`, `reason=UNSUPPORTED_INDIRECT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   1932: transformBlock (uint8 mcuBlock)
   1933: {
   1934:   idctRows ();
   1935:   idctCols ();
   1936: 
>  1937:   switch (gScanType)
   1938:     {
   1939:     case PJPG_GRAYSCALE:
   1940:       {
   1941: 	// MCU size: 1, 1 block per MCU
   1942: 	copyY (0);
```

## 16. `embench-iot/picojpeg` / `rv32imac_clang_Os` @ `0x8000082e`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2034`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, False)` -> **`1`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2029: 	break;
   2030:       }
   2031:     case PJPG_YH2V2:
   2032:       {
   2033: 	// MCU size: 16x16, 6 blocks per MCU
>  2034: 	switch (mcuBlock)
   2035: 	  {
   2036: 	  case 0:
   2037: 	    {
   2038: 	      copyY (0);
   2039: 	      break;
```

## 17. `embench-iot/picojpeg` / `rv32imac_clang_O2_pic` @ `0x800003c0`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2086`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=REFUSED`, `reason=UNSUPPORTED_INDIRECT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2081: transformBlockReduce (uint8 mcuBlock)
   2082: {
   2083:   uint8 c = clamp (PJPG_DESCALE (gCoeffBuf[0]) + 128);
   2084:   int16 cbG, cbB, crR, crG;
   2085: 
>  2086:   switch (gScanType)
   2087:     {
   2088:     case PJPG_GRAYSCALE:
   2089:       {
   2090: 	// MCU size: 1, 1 block per MCU
   2091: 	gMCUBufR[0] = c;
```

## 18. `embench-iot/picojpeg` / `rv32imac_clang_O2_pic` @ `0x80000592`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2223`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2218: 	break;
   2219:       }
   2220:     case PJPG_YH2V2:
   2221:       {
   2222: 	// MCU size: 16x16, 6 blocks per MCU
>  2223: 	switch (mcuBlock)
   2224: 	  {
   2225: 	  case 0:
   2226: 	    {
   2227: 	      gMCUBufR[0] = c;
   2228: 	      gMCUBufG[0] = c;
```

## 19. `embench-iot/picojpeg` / `rv32imac_clang_O2_pic` @ `0x80000a10`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:1937`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=REFUSED`, `reason=UNSUPPORTED_INDIRECT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   1932: transformBlock (uint8 mcuBlock)
   1933: {
   1934:   idctRows ();
   1935:   idctCols ();
   1936: 
>  1937:   switch (gScanType)
   1938:     {
   1939:     case PJPG_GRAYSCALE:
   1940:       {
   1941: 	// MCU size: 1, 1 block per MCU
   1942: 	copyY (0);
```

## 20. `embench-iot/picojpeg` / `rv32imac_clang_O2_pic` @ `0x80000a6a`

- **Mnemonic / Direct `auipc+jr`**: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- **DWARF**: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2034`
- **Source construct**: `switch`
- **Ghidra status**: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- **Taxonomy `(C1, C2, C3)`**: `(True, True, True)` -> **`0`** (`graph_source=raw_pcode`)
- **`finite_set`**: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   2029: 	break;
   2030:       }
   2031:     case PJPG_YH2V2:
   2032:       {
   2033: 	// MCU size: 16x16, 6 blocks per MCU
>  2034: 	switch (mcuBlock)
   2035: 	  {
   2036: 	  case 0:
   2037: 	    {
   2038: 	      copyY (0);
   2039: 	      break;
```
