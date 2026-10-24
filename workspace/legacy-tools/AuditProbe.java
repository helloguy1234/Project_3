import java.util.*;
import org.hello.riscvdisassembler.core.binary.model.*;
import org.hello.riscvdisassembler.core.decode.*;
import org.hello.riscvdisassembler.core.decode.model.*;
import org.hello.riscvdisassembler.core.decode.model.ast.*;
import org.hello.riscvdisassembler.core.discover.*;
import org.hello.riscvdisassembler.core.discover.indirect.*;
import org.hello.riscvdisassembler.core.discover.indirect.domain.*;
import org.hello.riscvdisassembler.core.resolve.*;
import static org.hello.riscvdisassembler.core.decode.model.InstructionIr.ControlFlowType.*;

/** Executes actual legacy classes, freshly compiled; no reimplementation. */
public class AuditProbe {
  static AssignExpr assign(String r, Expression e) { return new AssignExpr(new RegisterExpr(r),e); }
  static InstructionIr ir(long a, String name, InstructionIr.ControlFlowType cf, Long target, AssignExpr ast) {
    return new InstructionIr(a,0,name,List.of(),"I",cf,target,".text",ast);
  }
  static void require(boolean p,String m) { if(!p) throw new AssertionError(m); }
  public static void main(String[] args) {
    var resolver = new IndirectBranchResolver();
    var a=ir(0x1000,"li",NORMAL,null,assign("t0",new ImmediateExpr(0x1040)));
    var b=ir(0x1004,"li",NORMAL,null,assign("t0",new ImmediateExpr(0x1050)));
    var jump=ir(0x1008,"jalr",UNCONDITIONAL_JUMP,null,assign("$target",new RegisterExpr("t0")));
    var edgeA=new ControlFlowEdge(a.address(),jump.address());
    var edgeB=new ControlFlowEdge(b.address(),jump.address());
    var cfgA=new DiscoveredProgram(null,List.of(a,b,jump),List.of(edgeA,edgeB),List.of(),DiscoveryMode.RECURSIVE);
    var cfgB=new DiscoveredProgram(null,List.of(a,b,jump),List.of(edgeB,edgeA),List.of(),DiscoveryMode.RECURSIVE);
    var gotA=resolver.buildState(jump,cfgA).get("t0");
    var gotB=resolver.buildState(jump,cfgB).get("t0");
    require(gotA.equals(new ImmediateExpr(0x1040)),"A first");
    require(gotB.equals(new ImmediateExpr(0x1050)),"B first");
    System.out.println("PREDECESSOR_ORDER first=A: "+gotA+"; first=B: "+gotB+"; expected target set {4160,4176}");
    var joined=State.join(new State().update("t0",new ImmediateExpr(0x1040)),new State().update("t0",new ImmediateExpr(0x1050))).get("t0");
    require(joined instanceof UnknownExpr,"join must produce Unknown");
    System.out.println("JOIN_DIRECT "+joined+" (separate API call; production does not call join)");

    var load=new MemoryLoadExpr(new BinaryOpExpr(Operator.ADD,new ImmediateExpr(0x2000),new BinaryOpExpr(Operator.SHIFT_LEFT,new RegisterExpr("a0"),new ImmediateExpr(2))),4);
    require(resolver.extractStructure(load).isPresent(),"absolute table pattern");
    var relative=new BinaryOpExpr(Operator.ADD,new ImmediateExpr(0x1000),load);
    require(resolver.extractStructure(relative).isEmpty(),"relative table unsupported");
    System.out.println("PATTERN absolute=true; relative CodeBase+LOAD=false");

    // Decoder recognizes ANDI but supplies no semantic assignment; buildState retains stale t0.
    int[] words={0x000022b7,0x0002f293,0x00028067}; // lui t0,2; andi t0,t0,0; jalr x0,t0,0
    byte[] semanticBytes=new byte[12];
    for(int j=0;j<3;j++) for(int k=0;k<4;k++) semanticBytes[4*j+k]=(byte)(words[j] >>> (8*k));
    var semanticSection=new BinarySection(1,".text",0x3000,0,12,true);
    var semanticImage=new BinaryImage(0x3000,semanticBytes,List.of(semanticSection),List.of());
    var semanticProgram=new SectionSymbolResolver().resolve(semanticImage);
    var actualDecoder=new Rv32iDecoder();
    var si0=actualDecoder.decodeAt(semanticProgram,semanticSection,0x3000);
    var si1=actualDecoder.decodeAt(semanticProgram,semanticSection,0x3004);
    var si2=actualDecoder.decodeAt(semanticProgram,semanticSection,0x3008);
    var semanticCfg=new DiscoveredProgram(semanticProgram,List.of(si0,si1,si2),List.of(new ControlFlowEdge(0x3000,0x3004),new ControlFlowEdge(0x3004,0x3008)),List.of(),DiscoveryMode.RECURSIVE);
    require(si1.mnemonic().equals("andi") && si1.semantic()==null,"ANDI missing semantic");
    var stale=resolver.buildState(si2,semanticCfg).get("t0");
    require(stale.equals(new ImmediateExpr(8192)),"stale value reproduced");
    System.out.println("MISSING_TRANSFER andi t0,t0,0 semantic=null; buildState t0="+stale+"; concrete t0=0");

    // Exact counterexample through the unchanged discovery engine. Both paths satisfy a0<2.
    var text=new BinarySection(1,".text",0x1000,0,0x100,true);
    var data=new BinarySection(2,".rodata",0x2000,0x100,0x20,false);
    byte[] bytes=new byte[0x120];
    int[] tableTargets={0x1040,0x1044,0x1050,0x1054};
    for(int j=0;j<4;j++) { int off=0x100+(j/2)*0x10+(j%2)*4; for(int k=0;k<4;k++) bytes[off+k]=(byte)(tableTargets[j] >>> (8*k)); }
    var image=new BinaryImage(0x1000,bytes,List.of(text,data),List.of());
    var program=new SectionSymbolResolver().resolve(image);
    Map<Long,InstructionIr> code=new HashMap<>();
    code.put(0x1000L,ir(0x1000,"bgeu",CONDITIONAL_BRANCH,0x1080L,assign("$cond",new BinaryOpExpr(Operator.GREATER_EQUAL_UNSIGNED,new RegisterExpr("a0"),new ImmediateExpr(2)))));
    code.put(0x1004L,ir(0x1004,"beq",CONDITIONAL_BRANCH,0x1014L,assign("$cond",new BinaryOpExpr(Operator.EQUAL,new RegisterExpr("a1"),new ImmediateExpr(0)))));
    code.put(0x1008L,ir(0x1008,"li",NORMAL,null,assign("t0",new ImmediateExpr(0x2000))));
    code.put(0x100cL,ir(0x100c,"jal",UNCONDITIONAL_JUMP,0x1018L,null));
    code.put(0x1014L,ir(0x1014,"li",NORMAL,null,assign("t0",new ImmediateExpr(0x2010))));
    code.put(0x1018L,ir(0x1018,"slli",NORMAL,null,assign("t1",new BinaryOpExpr(Operator.SHIFT_LEFT,new RegisterExpr("a0"),new ImmediateExpr(2)))));
    code.put(0x101cL,ir(0x101c,"add",NORMAL,null,assign("t0",new BinaryOpExpr(Operator.ADD,new RegisterExpr("t0"),new RegisterExpr("t1")))));
    code.put(0x1020L,ir(0x1020,"lw",NORMAL,null,assign("t2",new MemoryLoadExpr(new RegisterExpr("t0"),4))));
    code.put(0x1024L,ir(0x1024,"jalr",UNCONDITIONAL_JUMP,null,assign("$target",new RegisterExpr("t2"))));
    for(long target:new long[]{0x1040,0x1044,0x1050,0x1054,0x1080}) code.put(target,ir(target,"ecall",TERMINATOR,null,null));
    InstructionDecoder decoder=new InstructionDecoder() {
      public InstructionIr decodeAt(ResolvedProgram p,BinarySection s,long address) {
        var result=code.get(address); if(result==null) throw new AssertionError("unexpected address "+address); return result;
      }
    };
    var found=new CodeDiscoveryEngine(decoder).discover(program,DiscoveryMode.RECURSIVE);
    var actual=found.edges().stream().filter(e->e.from()==0x1024).map(ControlFlowEdge::to).sorted().toList();
    require(actual.equals(List.of(0x1040L,0x1044L)),"engine expected only first table; got "+actual);
    System.out.println("ENGINE_MERGED_TABLES truth=[4160,4164,4176,4180]; recovered="+actual+"; target recall=0.5");
    System.out.println("ALL_PROBES_PASS");
  }
}

