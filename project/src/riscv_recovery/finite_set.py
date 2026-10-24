"""Feasibility probe on REAL exported Ghidra def-use graphs, without Ghidra writes.

Run after DumpRecovery.java. Unknowns, cycles and budget overflow refuse a result.
This is a small prototype, not a Ghidra extension or general soundness proof.
"""
import itertools


class Refuse(Exception):
    pass

def evaluate(graph, k=8, budget=200, max_depth=100):
    if k < 1 or budget < 1 or max_depth < 1:
        raise ValueError("k, budget and max_depth must be positive")
    nodes={n["id"]:n for n in graph["nodes"]}
    cache={};active=set();visits=0
    def visit(key,depth=0):
        nonlocal visits
        if key in active:raise Refuse("CYCLE")
        if key in cache:return cache[key]
        visits+=1
        if visits>budget or depth>max_depth:raise Refuse("BUDGET")
        n=nodes[key];width=n["size"]*8;mask=(1<<width)-1
        if "constant" in n:values={int(n["constant"]) & mask}
        else:
            op=n.get("opcode","INPUT")
            supported={"COPY","CAST","MULTIEQUAL","INT_ADD","INT_SUB","INT_MULT","INT_AND","INT_OR","INT_XOR","INT_LEFT","INT_RIGHT","INT_SRIGHT","INT_ZEXT","INT_SEXT","PTRADD","PTRSUB"}
            if op not in supported:raise Refuse("UNSUPPORTED_"+op)
            active.add(key)
            try:args=[visit(j,depth+1) for j in n.get("inputs",[])]
            finally:active.remove(key)
            if op in {"COPY","CAST","INT_ZEXT"}:values=set(args[0])
            elif op=="INT_SEXT":
                bits=nodes[n["inputs"][0]]["size"]*8
                values={v-(1<<bits) if v & (1<<(bits-1)) else v for v in args[0]}
            elif op=="MULTIEQUAL":values=set().union(*args)
            else:
                values=set()
                for item in itertools.product(*args):
                    a,b,*rest=item
                    if op in {"INT_ADD","PTRSUB"}:v=a+b
                    elif op=="PTRADD":v=a+b*rest[0]
                    elif op=="INT_SUB":v=a-b
                    elif op=="INT_MULT":v=a*b
                    elif op=="INT_AND":v=a&b
                    elif op=="INT_OR":v=a|b
                    elif op=="INT_XOR":v=a^b
                    elif op=="INT_LEFT":v=0 if b>=width else a<<b
                    elif op=="INT_RIGHT":v=0 if b>=width else a>>b
                    elif op=="INT_SRIGHT":
                        signed=a-(1<<width) if a & (1<<(width-1)) else a
                        v=signed >> min(b,width)
                    values.add(v&mask)
                    if len(values)>k:raise Refuse("SET_LIMIT")
            values={v & mask for v in values}
        if not values:raise Refuse("EMPTY_NO_REACHABILITY_PROOF")
        if len(values)>k:raise Refuse("SET_LIMIT")
        cache[key]=values
        return values
    try:
        result=visit(graph["root"])
        # The exported root is the lifted destination, including ISA transforms.
        # RV32I fixtures use IALIGN=32; never silently discard invalid candidates.
        if any(v%4 for v in result):raise Refuse("RV32I_ALIGNMENT")
        return {"status":"FINITE_UNDER_MODEL","targets":[hex(v) for v in sorted(result)],"visited":visits}
    except Refuse as exc:
        return {"status":"REFUSED","reason":str(exc),"targets":[],"visited":visits}

