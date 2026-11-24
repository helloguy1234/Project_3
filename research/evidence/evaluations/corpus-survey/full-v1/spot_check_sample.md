# Stratified Corpus Survey Spot-Check Sample

- Total corpus sites inspected: `9896`
- Intraprocedural Ghidra non-clean sites (`DECOMPILER_FAILED` / `PARTIAL_PDB`): `640`
- Stratified sample count: `30` (limit `30`, covering `9/9` repos)
- Repo distribution in sample: `{'coremark': 5, 'coremqtt': 3, 'embench-iot': 3, 'freertos_kernel': 4, 'lua_jumptable': 3, 'lua_switch': 3, 'mongoose': 3, 'picohttpparser': 3, 'zlib': 3}`

## 1. `coremark` / `rv32i_gcc_Os` @ `0x800011a4`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `core_state_transition` at `/mnt/d/BT/Project_3/.local/corpus/coremark/core_state.c:230`
- Source construct: `switch`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=8`)
- Taxonomy `(C1, C2, C3)`: `(True, True, True)` -> `0` (`graph_source=raw_pcode`)
- `finite_set`: `status=FINITE_UNDER_MODEL`, `reason=None`, `targets=['0x800011a8']`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=True`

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

## 2. `coremqtt` / `rv32imac_gcc_O2` @ `0x8000337a`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- DWARF: `MQTT_SkipNextProperty` at `/mnt/d/BT/Project_3/.local/corpus/coremqtt/source/core_mqtt_prop_deserializer.c:478`
- Source construct: `switch`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, True, True)` -> `0` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    473:         remainingPropLength = ( uint32_t ) ( pPropertyBuilder->currentIndex - *currentIndex - 1U );
    474: 
    475:         /* Skip the property ID byte */
    476:         pLocalIndex++;
    477: 
>   478:         switch( property )
    479:         {
    480:             /* Four-byte integer properties */
    481:             case MQTT_SESSION_EXPIRY_ID:
    482:             case MQTT_MAX_PACKET_SIZE_ID:
    483:             case MQTT_WILL_DELAY_ID:
```

## 3. `embench-iot/picojpeg` / `rv32i_clang_O2_pic` @ `0x800004f4`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- DWARF: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2086`
- Source construct: `switch`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, True, True)` -> `0` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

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

## 4. `freertos_kernel` / `rv32i_clang_O2` @ `0x80004be0`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `prvProcessReceivedCommands` at `/mnt/d/BT/Project_3/.local/corpus/freertos_kernel/timers.c:997`
- Source construct: `switch`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=4`)
- Taxonomy `(C1, C2, C3)`: `(True, False, True)` -> `2b` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    992:                      *  possibility of a higher priority task adding a message to the message
    993:                      *  queue with a time that is ahead of the timer daemon task (because it
    994:                      *  pre-empted the timer daemon task after the xTimeNow value was set). */
    995:                     xTimeNow = prvSampleTimeNow( &xTimerListsWereSwitched );
    996: 
>   997:                     switch( xMessage.xMessageID )
    998:                     {
    999:                         case tmrCOMMAND_START:
   1000:                         case tmrCOMMAND_START_FROM_ISR:
   1001:                         case tmrCOMMAND_RESET:
   1002:                         case tmrCOMMAND_RESET_FROM_ISR:
```

## 5. `lua_jumptable` / `rv32imac_gcc_O2` @ `0x80016b74`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `luaE_warning` at `/mnt/d/BT/Project_3/.local/corpus/lua/lstate.c:424`
- Source construct: `other`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, False, False)` -> `6b_other` (`graph_source=raw_pcode`)
- `finite_set`: `status=REFUSED`, `reason=UNSUPPORTED_INPUT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    419: 
    420: 
    421: void luaE_warning (lua_State *L, const char *msg, int tocont) {
    422:   lua_WarnFunction wf = G(L)->warnf;
    423:   if (wf != NULL)
>   424:     wf(G(L)->ud_warn, msg, tocont);
    425: }
    426: 
    427: 
    428: /*
    429: ** Generate a warning from an error message
```

## 6. `lua_switch` / `rv32imac_gcc_O2` @ `0x80016b74`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `luaE_warning` at `/mnt/d/BT/Project_3/.local/corpus/lua/lstate.c:424`
- Source construct: `other`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, False, False)` -> `6b_other` (`graph_source=raw_pcode`)
- `finite_set`: `status=REFUSED`, `reason=UNSUPPORTED_INPUT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    419: 
    420: 
    421: void luaE_warning (lua_State *L, const char *msg, int tocont) {
    422:   lua_WarnFunction wf = G(L)->warnf;
    423:   if (wf != NULL)
>   424:     wf(G(L)->ud_warn, msg, tocont);
    425: }
    426: 
    427: 
    428: /*
    429: ** Generate a warning from an error message
```

## 7. `mongoose` / `rv32imac_gcc_O2` @ `0x800083e6`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `mg_print_field` at `/mnt/d/BT/Project_3/.local/corpus/mongoose/mongoose.c:1477`
- Source construct: `other`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=6`)
- Taxonomy `(C1, C2, C3)`: `(True, True, True)` -> `0` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   1472: 
   1473: static size_t mg_print_field(mg_pfn_t fn, void *arg, va_list *ap) {
   1474:   struct mg_field *f = va_arg(*ap, struct mg_field *);
   1475:   size_t n = 0;
   1476:   n += mg_xprintf(fn, arg, "%m:", MG_ESC(f->name));
>  1477:   if (f->type == MG_VAL_BOOL) {
   1478:     n += mg_xprintf(fn, arg, "%s", *(bool *) f->value ? "true" : "false");
   1479:   } else if (f->type == MG_VAL_INT) {
   1480:     n += mg_xprintf(fn, arg, "%d", *(int *) f->value);
   1481:   } else if (f->type == MG_VAL_UINT64) {
   1482:     n += mg_xprintf(fn, arg, "%llu", (uint64_t) *(uint64_t *) f->value);
```

## 8. `picohttpparser` / `rv32imac_gcc_O2` @ `0x80000846`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- DWARF: `phr_decode_chunked` at `/mnt/d/BT/Project_3/.local/corpus/picohttpparser/picohttpparser.c:561`
- Source construct: `switch`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, False, True)` -> `2b` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    556:     ssize_t ret = -2; /* incomplete */
    557: 
    558:     decoder->_total_read += bufsz;
    559: 
    560:     while (1) {
>   561:         switch (decoder->_state) {
    562:         case CHUNKED_IN_CHUNK_SIZE:
    563:             for (;; ++src) {
    564:                 int v;
    565:                 if (src == bufsz)
    566:                     goto Exit;
```

## 9. `zlib` / `rv32imac_gcc_O2` @ `0x80003974`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `inflateBack` at `/mnt/d/BT/Project_3/.local/corpus/zlib/infback.c:227`
- Source construct: `switch`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=7`)
- Taxonomy `(C1, C2, C3)`: `(True, True, True)` -> `0` (`graph_source=raw_pcode`)
- `finite_set`: `status=REFUSED`, `reason=UNSUPPORTED_INDIRECT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    222:     put = state->window;
    223:     left = state->wsize;
    224: 
    225:     /* Inflate until end of block marked as last */
    226:     for (;;)
>   227:         switch (state->mode) {
    228:         case TYPE:
    229:             /* determine and dispatch block type */
    230:             if (state->last) {
    231:                 BYTEBITS();
    232:                 state->mode = DONE;
```

## 10. `coremark` / `rv32imac_gcc_Os` @ `0x80000a3a`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `core_state_transition` at `/mnt/d/BT/Project_3/.local/corpus/coremark/core_state.c:230`
- Source construct: `switch`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=8`)
- Taxonomy `(C1, C2, C3)`: `(True, True, True)` -> `0` (`graph_source=raw_pcode`)
- `finite_set`: `status=FINITE_UNDER_MODEL`, `reason=None`, `targets=['0x80000a3c']`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=True`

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

## 11. `coremark` / `rv32imac_clang_O2_pic` @ `0x80001016`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `core_state_transition` at `/mnt/d/BT/Project_3/.local/corpus/coremark/core_state.c:230`
- Source construct: `switch`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=8`)
- Taxonomy `(C1, C2, C3)`: `(True, True, True)` -> `0` (`graph_source=raw_pcode`)
- `finite_set`: `status=REFUSED`, `reason=UNSAFE_MEMORY_LOAD`, `targets=[]`, `pic_rodata_merged_refusal=True`, `folded_partial_slice=False`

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

## 12. `freertos_kernel` / `rv32imac_gcc_O2` @ `0x80003302`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `prvProcessExpiredTimer` at `/mnt/d/BT/Project_3/.local/corpus/freertos_kernel/timers.c:742`
- Source construct: `tail_call_fp`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, False, True)` -> `6b_tailcall` (`graph_source=raw_pcode`)
- `finite_set`: `status=REFUSED`, `reason=UNSAFE_MEMORY_LOAD`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    737:             pxTimer->ucStatus &= ( ( uint8_t ) ~tmrSTATUS_IS_ACTIVE );
    738:         }
    739: 
    740:         /* Call the timer callback. */
    741:         traceTIMER_EXPIRED( pxTimer );
>   742:         pxTimer->pxCallbackFunction( ( TimerHandle_t ) pxTimer );
    743:     }
    744: /*-----------------------------------------------------------*/
    745: 
    746:     static portTASK_FUNCTION( prvTimerTask, pvParameters )
    747:     {
```

## 13. `coremark` / `rv32imac_gcc_O2` @ `0x80000736`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=True`, `ghidra_disasm_missed=True`)
- DWARF: `core_list_init` at `/mnt/d/BT/Project_3/.local/corpus/coremark/core_list_join.c:306`
- Source construct: `other`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(False, False, False)` -> `7` (`graph_source=none`)
- `finite_set`: `status=SKIPPED`, `reason=DIRECT_AUIPC_JR`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    301:                                    | pat); /* make sure the mixed items end up
    302:                                               after the ones in sequence */
    303:         }
    304:         finder = finder->next;
    305:     }
>   306:     list = core_list_mergesort(list, cmp_idx, NULL);
    307: #if CORE_DEBUG
    308:     ee_printf("Initialized list:\n");
    309:     finder = list;
    310:     while (finder)
    311:     {
```

## 14. `coremqtt` / `rv32i_clang_O2` @ `0x80005b58`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `updateContextWithConnectProps` at `/mnt/d/BT/Project_3/.local/corpus/coremqtt/source/core_mqtt_serializer.c:3054`
- Source construct: `switch`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, False, True)` -> `2b` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   3049:             uint8_t propertyId = *pIndex;
   3050:             bool used = false;
   3051:             pIndex = &pIndex[ 1 ];
   3052:             propertyLength--;
   3053: 
>  3054:             switch( propertyId )
   3055:             {
   3056:                 case MQTT_SESSION_EXPIRY_ID:
   3057: 
   3058:                     /**
   3059:                      * This value shall get overwritten if the server sends a sessionExpiry
```

## 15. `embench-iot/picojpeg` / `rv32i_clang_O2` @ `0x80000740`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `pjpeg_decode_mcu` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/picojpeg/libpicojpeg.c:2223`
- Source construct: `switch`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, True, False)` -> `1` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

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

## 16. `freertos_kernel` / `rv32imac_gcc_O2` @ `0x80003a08`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=True`, `ghidra_disasm_missed=True`)
- DWARF: `xEventGroupClearBitsFromISR` at `/mnt/d/BT/Project_3/.local/corpus/freertos_kernel/event_groups.c:514`
- Source construct: `other`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(False, False, False)` -> `7` (`graph_source=none`)
- `finite_set`: `status=SKIPPED`, `reason=DIRECT_AUIPC_JR`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    509:             BaseType_t xReturn;
    510: 
    511:             traceENTER_xEventGroupClearBitsFromISR( xEventGroup, uxBitsToClear );
    512: 
    513:             traceEVENT_GROUP_CLEAR_BITS_FROM_ISR( xEventGroup, uxBitsToClear );
>   514:             xReturn = xTimerPendFunctionCallFromISR( &vEventGroupClearBitsCallback, ( void * ) xEventGroup, ( uint32_t ) uxBitsToClear, NULL );
    515: 
    516:             traceRETURN_xEventGroupClearBitsFromISR( xReturn );
    517: 
    518:             return xReturn;
    519:         }
```

## 17. `lua_jumptable` / `rv32i_clang_O2_pic` @ `0x800079e8`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `luaB_collectgarbage` at `/mnt/d/BT/Project_3/.local/corpus/lua/lbaselib.c:209`
- Source construct: `switch`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=7`)
- Taxonomy `(C1, C2, C3)`: `(True, True, True)` -> `0` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    204:     "param", NULL};
    205:   static const char optsnum[] = {LUA_GCSTOP, LUA_GCRESTART, LUA_GCCOLLECT,
    206:     LUA_GCCOUNT, LUA_GCSTEP, LUA_GCISRUNNING, LUA_GCGEN, LUA_GCINC,
    207:     LUA_GCPARAM};
    208:   int o = optsnum[luaL_checkoption(L, 1, "collect", opts)];
>   209:   switch (o) {
    210:     case LUA_GCCOUNT: {
    211:       int k = lua_gc(L, o);
    212:       int b = lua_gc(L, LUA_GCCOUNTB);
    213:       checkvalres(k);
    214:       lua_pushnumber(L, (lua_Number)k + ((lua_Number)b/1024));
```

## 18. `lua_switch` / `rv32i_clang_O2_pic` @ `0x800079e8`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `luaB_collectgarbage` at `/mnt/d/BT/Project_3/.local/corpus/lua/lbaselib.c:209`
- Source construct: `switch`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=7`)
- Taxonomy `(C1, C2, C3)`: `(True, True, True)` -> `0` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    204:     "param", NULL};
    205:   static const char optsnum[] = {LUA_GCSTOP, LUA_GCRESTART, LUA_GCCOLLECT,
    206:     LUA_GCCOUNT, LUA_GCSTEP, LUA_GCISRUNNING, LUA_GCGEN, LUA_GCINC,
    207:     LUA_GCPARAM};
    208:   int o = optsnum[luaL_checkoption(L, 1, "collect", opts)];
>   209:   switch (o) {
    210:     case LUA_GCCOUNT: {
    211:       int k = lua_gc(L, o);
    212:       int b = lua_gc(L, LUA_GCCOUNTB);
    213:       checkvalres(k);
    214:       lua_pushnumber(L, (lua_Number)k + ((lua_Number)b/1024));
```

## 19. `mongoose` / `rv32imac_gcc_O2` @ `0x8000deae`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `mg_stream_handler` at `/mnt/d/BT/Project_3/.local/corpus/mongoose/mongoose.c:5270`
- Source construct: `other`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=CALLIND`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, False, False)` -> `6b_other` (`graph_source=raw_pcode`)
- `finite_set`: `status=REFUSED`, `reason=UNSUPPORTED_INPUT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   5265:   (void) ev_data;
   5266:   if (ev == MG_EV_CLOSE || ev == MG_EV_ERROR) {
   5267:     if (!us->finished) {
   5268:       // Connection dropped mid-upload. Let cb clean up, e.g. call mg_ota_end()
   5269:       us->finished = true;  // MG_EV_ERROR is followed by MG_EV_CLOSE
>  5270:       fn(NULL, NULL, &us->user_data);
   5271:     }
   5272:   } else if (ev == MG_EV_READ && !c->is_draining && !us->finished) {
   5273:     if (!us->failed && c->recv.len > 0 && us->received < us->expected) {
   5274:       // Got some uploaded data. Feed by 512-byte aligned chunks, for OTA
   5275:       size_t left = us->expected - us->received, r = c->recv.len;
```

## 20. `picohttpparser` / `rv32i_clang_O2` @ `0x800009a8`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `phr_decode_chunked` at `/mnt/d/BT/Project_3/.local/corpus/picohttpparser/picohttpparser.c:561`
- Source construct: `switch`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, False, True)` -> `2b` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    556:     ssize_t ret = -2; /* incomplete */
    557: 
    558:     decoder->_total_read += bufsz;
    559: 
    560:     while (1) {
>   561:         switch (decoder->_state) {
    562:         case CHUNKED_IN_CHUNK_SIZE:
    563:             for (;; ++src) {
    564:                 int v;
    565:                 if (src == bufsz)
    566:                     goto Exit;
```

## 21. `zlib` / `rv32i_clang_O2` @ `0x800013e0`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- DWARF: `deflateEnd` at `/mnt/d/BT/Project_3/.local/corpus/zlib/deflate.c:543`
- Source construct: `other`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, True, False)` -> `1` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    538:     deflate_state *s;
    539:     if (strm == Z_NULL ||
    540:         strm->zalloc == (alloc_func)0 || strm->zfree == (free_func)0)
    541:         return 1;
    542:     s = strm->state;
>   543:     if (s == Z_NULL || s->strm != strm || (s->status != INIT_STATE &&
    544: #ifdef GZIP
    545:                                            s->status != GZIP_STATE &&
    546: #endif
    547:                                            s->status != EXTRA_STATE &&
    548:                                            s->status != NAME_STATE &&
```

## 22. `coremark` / `rv32imac_gcc_O2` @ `0x8000112c`

- Mnemonic / Direct `auipc+jr`: `c.jr` (`len=2`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- DWARF: `get_seed_32` at `/mnt/d/BT/Project_3/.local/corpus/coremark/core_util.c:46`
- Source construct: `switch`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, True, True)` -> `0` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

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

## 23. `coremqtt` / `rv32imac_gcc_O2` @ `0x80000cc2`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=True`, `ghidra_disasm_missed=True`)
- DWARF: `MQTT_InitStatefulQoS` at `/mnt/d/BT/Project_3/.local/corpus/coremqtt/source/core_mqtt.c:4296`
- Source construct: `other`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(False, False, False)` -> `7` (`graph_source=none`)
- `finite_set`: `status=SKIPPED`, `reason=DIRECT_AUIPC_JR`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
   4291:         pContext->outgoingPublishRecordMaxCountConfigured = outgoingPublishCount;
   4292:         pContext->outgoingPublishRecords = pOutgoingPublishRecords;
   4293: 
   4294:         if( ( pAckPropsBuf != NULL ) && ( ackPropsBufLength != 0U ) )
   4295:         {
>  4296:             status = MQTTPropertyBuilder_Init( &pContext->ackPropsBuffer, pAckPropsBuf, ackPropsBufLength );
   4297:         }
   4298:         else
   4299:         {
   4300:             pContext->ackPropsBuffer.pBuffer = NULL;
   4301:             pContext->ackPropsBuffer.bufferLength = 0;
```

## 24. `embench-iot/md5sum` / `rv32imac_gcc_O2` @ `0x80000312`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=True`, `ghidra_disasm_missed=False`)
- DWARF: `md5` at `/mnt/d/BT/Project_3/.local/corpus/embench-iot/src/md5sum/md5.c:177`
- Source construct: `other`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=1`)
- Taxonomy `(C1, C2, C3)`: `(False, False, False)` -> `7` (`graph_source=none`)
- `finite_set`: `status=SKIPPED`, `reason=DIRECT_AUIPC_JR`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    172:         h2 += c;
    173:         h3 += d;
    174:     }
    175: 
    176:     // cleanup
>   177:     free_beebs(msg);
    178: }
    179: 
    180: 
    181: 
    182: void
```

## 25. `freertos_kernel` / `rv32imac_gcc_O2` @ `0x80003bb8`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=True`, `ghidra_disasm_missed=True`)
- DWARF: `vEventGroupSetBitsCallback` at `/mnt/d/BT/Project_3/.local/corpus/freertos_kernel/event_groups.c:756`
- Source construct: `other`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(False, False, False)` -> `7` (`graph_source=none`)
- `finite_set`: `status=SKIPPED`, `reason=DIRECT_AUIPC_JR`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    751:         traceENTER_vEventGroupSetBitsCallback( pvEventGroup, ulBitsToSet );
    752: 
    753:         /* MISRA Ref 11.5.4 [Callback function parameter] */
    754:         /* More details at: https://github.com/FreeRTOS/FreeRTOS-Kernel/blob/main/MISRA.md#rule-115 */
    755:         /* coverity[misra_c_2012_rule_11_5_violation] */
>   756:         ( void ) xEventGroupSetBits( pvEventGroup, ( EventBits_t ) ulBitsToSet );
    757: 
    758:         traceRETURN_vEventGroupSetBitsCallback();
    759:     }
    760: /*-----------------------------------------------------------*/
    761: 
```

## 26. `lua_jumptable` / `rv32i_clang_O2` @ `0x800165a4`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `luaC_barrierback_` at `/mnt/d/BT/Project_3/.local/corpus/lua/lgc.c:164`
- Source construct: `switch`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=BRANCHIND`, `hf_targets=56`, `pdb_targets=56`)
- Taxonomy `(C1, C2, C3)`: `(True, True, False)` -> `1` (`graph_source=raw_pcode`)
- `finite_set`: `status=REFUSED`, `reason=UNSUPPORTED_INPUT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    159:   return cast(l_mem, res);
    160: }
    161: 
    162: 
    163: static GCObject **getgclist (GCObject *o) {
>   164:   switch (o->tt) {
    165:     case LUA_VTABLE: return &gco2t(o)->gclist;
    166:     case LUA_VLCL: return &gco2lcl(o)->gclist;
    167:     case LUA_VCCL: return &gco2ccl(o)->gclist;
    168:     case LUA_VTHREAD: return &gco2th(o)->gclist;
    169:     case LUA_VPROTO: return &gco2p(o)->gclist;
```

## 27. `lua_switch` / `rv32i_clang_O2` @ `0x800165a4`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `luaC_barrierback_` at `/mnt/d/BT/Project_3/.local/corpus/lua/lgc.c:164`
- Source construct: `switch`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=BRANCHIND`, `hf_targets=56`, `pdb_targets=56`)
- Taxonomy `(C1, C2, C3)`: `(True, True, False)` -> `1` (`graph_source=raw_pcode`)
- `finite_set`: `status=REFUSED`, `reason=UNSUPPORTED_INPUT`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    159:   return cast(l_mem, res);
    160: }
    161: 
    162: 
    163: static GCObject **getgclist (GCObject *o) {
>   164:   switch (o->tt) {
    165:     case LUA_VTABLE: return &gco2t(o)->gclist;
    166:     case LUA_VLCL: return &gco2lcl(o)->gclist;
    167:     case LUA_VCCL: return &gco2ccl(o)->gclist;
    168:     case LUA_VTHREAD: return &gco2th(o)->gclist;
    169:     case LUA_VPROTO: return &gco2p(o)->gclist;
```

## 28. `mongoose` / `rv32i_clang_O2` @ `0x80000f0c`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `mg_print_esc` at `/mnt/d/BT/Project_3/.local/corpus/mongoose/mongoose.c:15288`
- Source construct: `other`
- Ghidra status: `PARTIAL_PDB` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=8`)
- Taxonomy `(C1, C2, C3)`: `(True, True, False)` -> `1` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
  15283: }
  15284: 
  15285: static size_t qcpy(void (*out)(char, void *), void *ptr, char *buf,
  15286:                    size_t len) {
  15287:   size_t i = 0, extra = 0;
> 15288:   for (i = 0; i < len && buf[i] != '\0'; i++) {
  15289:     char c = mg_escape(buf[i]);
  15290:     if (c) {
  15291:       out('\\', ptr), out(c, ptr), extra++;
  15292:     } else {
  15293:       out(buf[i], ptr);
```

## 29. `picohttpparser` / `rv32i_clang_O2_pic` @ `0x800009ac`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=True`)
- DWARF: `phr_decode_chunked` at `/mnt/d/BT/Project_3/.local/corpus/picohttpparser/picohttpparser.c:561`
- Source construct: `switch`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=UNDISASSEMBLED`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, False, True)` -> `2b` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    556:     ssize_t ret = -2; /* incomplete */
    557: 
    558:     decoder->_total_read += bufsz;
    559: 
    560:     while (1) {
>   561:         switch (decoder->_state) {
    562:         case CHUNKED_IN_CHUNK_SIZE:
    563:             for (;; ++src) {
    564:                 int v;
    565:                 if (src == bufsz)
    566:                     goto Exit;
```

## 30. `zlib` / `rv32i_clang_O2` @ `0x800077a0`

- Mnemonic / Direct `auipc+jr`: `jr` (`len=4`, `is_direct_auipc_jr=False`, `ghidra_disasm_missed=False`)
- DWARF: `inflate` at `/mnt/d/BT/Project_3/.local/corpus/zlib/inflate.c:513`
- Source construct: `switch`
- Ghidra status: `DECOMPILER_FAILED` (`high_opcode=MISSING_HIGH`, `hf_targets=0`, `pdb_targets=0`)
- Taxonomy `(C1, C2, C3)`: `(True, False, True)` -> `2b` (`graph_source=raw_pcode`)
- `finite_set`: `status=SKIPPED`, `reason=GRAPH_TRUNCATED_OR_MISSING`, `targets=[]`, `pic_rodata_merged_refusal=False`, `folded_partial_slice=False`

```c
    508:     LOAD();
    509:     in = have;
    510:     out = left;
    511:     ret = Z_OK;
    512:     for (;;)
>   513:         switch (state->mode) {
    514:         case HEAD:
    515:             if (state->wrap == 0) {
    516:                 state->mode = TYPEDO;
    517:                 break;
    518:             }
```
