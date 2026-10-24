// Ghidra headless baseline evidence; does not add references or overrides.
//@category Research
import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.pcode.*;
import ghidra.program.model.symbol.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import com.google.gson.GsonBuilder;

public class DumpRecovery extends GhidraScript {
 IdentityHashMap<Varnode,Integer> ids=new IdentityHashMap<>();
 ArrayList<Map<String,Object>> nodes=new ArrayList<>();
 int node(Varnode vn) {
  if(ids.containsKey(vn))return ids.get(vn);
  int id=ids.size();ids.put(vn,id);
  Map<String,Object> n=new LinkedHashMap<>();nodes.add(n);
  n.put("id",id);n.put("size",vn.getSize());n.put("storage",vn.toString());
  if(vn.isConstant())n.put("constant",Long.toUnsignedString(vn.getOffset()));
  else if(vn.getDef()==null)n.put("opcode","INPUT");
  else {
   PcodeOp d=vn.getDef();n.put("opcode",d.getMnemonic());n.put("at",d.getSeqnum().toString());
   ArrayList<Integer> inputs=new ArrayList<>();
   for(Varnode input:d.getInputs())inputs.add(node(input));
   n.put("inputs",inputs);
  }
  return id;
 }
 public void run() throws Exception {
  String out=getScriptArgs()[0];
  try(PrintWriter w=new PrintWriter(new File(out,currentProgram.getName()+".dump.txt"),StandardCharsets.UTF_8)) {
   w.println("PROGRAM "+currentProgram.getName()+" LANGUAGE "+currentProgram.getLanguageID());
   for(Instruction ins:currentProgram.getListing().getInstructions(true)) {
    w.println("INS "+ins.getAddress()+" "+ins+" FLOW="+ins.getFlowType()+" DESTS="+Arrays.toString(ins.getFlows()));
    for(Reference ref:ins.getReferencesFrom()) w.println("REF "+ref.getFromAddress()+" -> "+ref.getToAddress()+" "+ref.getReferenceType()+" "+ref.getSource());
    for(PcodeOp op:ins.getPcode()) w.println("RAW "+ins.getAddress()+" "+op);
   }
   DecompInterface decomp=new DecompInterface();decomp.openProgram(currentProgram);
   for(Function f:currentProgram.getFunctionManager().getFunctions(true)) {
    w.println("FUNCTION "+f.getName()+" "+f.getBody());
    DecompileResults res=decomp.decompileFunction(f,60,monitor);
    w.println("DECOMPILE "+res.decompileCompleted()+" ERROR "+res.getErrorMessage());
    if(res.getDecompiledFunction()!=null)w.println(res.getDecompiledFunction().getC());
    HighFunction hf=res.getHighFunction();
    if(hf!=null) {
     Iterator<PcodeOpAST> ops=hf.getPcodeOps();
     while(ops.hasNext()){
      PcodeOpAST op=ops.next();w.println("HIGH "+op.getSeqnum()+" "+op);
      if(op.getOpcode()==PcodeOp.BRANCHIND || op.getOpcode()==PcodeOp.CALLIND) {
       Instruction origin=getInstructionAt(op.getSeqnum().getTarget());boolean wasBranch=false;
       if(origin!=null)for(PcodeOp raw:origin.getPcode())if(raw.getOpcode()==PcodeOp.BRANCHIND)wasBranch=true;
       if(wasBranch && (getScriptArgs().length < 2 || op.getSeqnum().getTarget().getOffset() == Long.decode(getScriptArgs()[1]))) {
        ids.clear();nodes.clear();int root=node(op.getInput(0));
        Map<String,Object> graph=new LinkedHashMap<>();graph.put("program",currentProgram.getName());graph.put("site",op.getSeqnum().getTarget().toString());graph.put("highOpcode",op.getMnemonic());graph.put("root",root);graph.put("nodes",nodes);
        try(PrintWriter j=new PrintWriter(new File(out,currentProgram.getName()+".target.json"),StandardCharsets.UTF_8)){j.println(new GsonBuilder().setPrettyPrinting().create().toJson(graph));}
       }
      }
     }
     for(JumpTable jt:hf.getJumpTables())w.println("JUMPTABLE "+jt.getSwitchAddress()+" "+Arrays.toString(jt.getCases()));
    }
   }
   decomp.dispose();
  }
 }
}
