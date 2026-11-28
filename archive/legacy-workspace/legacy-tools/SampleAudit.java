import java.nio.file.*;
import java.util.*;
import org.hello.riscvdisassembler.adapters.input.elf.*;
import org.hello.riscvdisassembler.core.binary.model.*;
import org.hello.riscvdisassembler.core.decode.*;
import org.hello.riscvdisassembler.core.discover.*;
import org.hello.riscvdisassembler.core.resolve.*;
public class SampleAudit {
  public static void main(String[] args) throws Exception {
    for(String sample: List.of("jump_table_simple","jump_table_equiv_class","jump_table_exceed_threshold")) {
      var elf = new ElfLoader().load(Path.of("resources/samples",sample,sample+".elf"));
      var image = new ElfBinaryImageAdapter().adapt(elf);
      var program = new SectionSymbolResolver().resolve(image);
      var result = new CodeDiscoveryEngine(new Rv32iDecoder()).discover(program,DiscoveryMode.RECURSIVE);
      for(var i:result.instructions()) if(i.mnemonic().equals("jalr")) {
        System.out.println("SAMPLE "+sample+" site=0x"+Long.toHexString(i.address())+" raw=0x"+Integer.toHexString(i.rawInstruction())+" operands="+i.operands()+" type="+i.controlFlowType()+" edges="+result.edges().stream().filter(e->e.from()==i.address()).map(ControlFlowEdge::to).toList());
      }
    }
  }
}
