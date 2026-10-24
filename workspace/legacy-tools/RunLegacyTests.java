import java.io.PrintWriter;
import org.junit.platform.launcher.*;
import org.junit.platform.launcher.core.*;
import org.junit.platform.launcher.listeners.*;
import static org.junit.platform.engine.discovery.DiscoverySelectors.*;
public class RunLegacyTests {
  public static void main(String[] args) {
    var request=LauncherDiscoveryRequestBuilder.request().selectors(selectPackage("org.hello.riscvdisassembler")).build();
    var listener=new SummaryGeneratingListener();
    var launcher=LauncherFactory.create();
    launcher.registerTestExecutionListeners(listener);
    launcher.execute(request);
    listener.getSummary().printTo(new PrintWriter(System.out));
    listener.getSummary().printFailuresTo(new PrintWriter(System.out));
    var summary=listener.getSummary();
    if(summary.getTestsFoundCount()==0 || summary.getTestsSucceededCount()!=summary.getTestsFoundCount() || summary.getTotalFailureCount()>0) System.exit(1);
  }
}
