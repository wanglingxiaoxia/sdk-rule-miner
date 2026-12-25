import java.nio.file.*;
import java.util.*;
import org.jetbrains.kotlin.psi.*;
import org.jetbrains.kotlin.lexer.KtTokens;
import org.jetbrains.kotlin.cli.jvm.compiler.*;
import org.jetbrains.kotlin.config.CompilerConfiguration;
import org.jetbrains.kotlin.com.intellij.openapi.util.Disposer;
import org.jetbrains.kotlin.com.intellij.psi.*;
import org.jetbrains.kotlin.com.intellij.psi.util.PsiTreeUtil;

// Read Kotlin syntax only. Never load a target build script, plugin or application class.
public class GuardScan {
    static String clean(String s) {return s.replaceAll("[\\t\\r\\n]", " ");}
    static String compact(PsiElement e) {
        if (e instanceof PsiWhiteSpace || e instanceof PsiComment) return "";
        if (e.getFirstChild()==null) return clean(e.getText());
        var x=new StringBuilder();
        for(var t=e.getFirstChild();t!=null;t=t.getNextSibling())x.append(compact(t));
        return x.toString();
    }
    static String guard(KtExpression e) {
        if (e instanceof KtIfExpression k && k.getCondition()!=null && k.getElse()==null) {
            var body=k.getThen();
            if(body instanceof KtBlockExpression block && block.getStatements().size()==1)
                body=block.getStatements().get(0);
            if(body instanceof KtReturnExpression || body instanceof KtThrowExpression)
                return "if("+compact(k.getCondition())+") "+clean(body.getText()).strip();
        }
        if (e instanceof KtCallExpression c && c.getCalleeExpression()!=null) {
            String name=c.getCalleeExpression().getText();
            if(Set.of("require","check","checkNotNull","requireNotNull").contains(name)
               && !c.getValueArguments().isEmpty()){
                var arg=c.getValueArguments().get(0).getArgumentExpression();
                if(arg!=null)return name+"("+compact(arg)+")";
            }
        }
        return null;
    }
    static boolean hidden(KtModifierListOwner d) {
        return d.hasModifier(KtTokens.PRIVATE_KEYWORD)||d.hasModifier(KtTokens.INTERNAL_KEYWORD)
            ||d.hasModifier(KtTokens.PROTECTED_KEYWORD);
    }
    static void visit(KtFile file,List<KtDeclaration> ds,String scope) {
        for(var item:ds){
            if(hidden(item))continue;
            if(item instanceof KtClassOrObject c){
                visit(file,c.getDeclarations(),(scope.isEmpty() ? "" : scope + ".") + Objects.toString(c.getName(),"Companion"));
            } else if(item instanceof KtNamedFunction f && f.getBodyExpression()!=null){
                var expr=f.getBodyExpression();
                var statements=expr instanceof KtBlockExpression b?b.getStatements():List.of(expr);
                int line=file.getViewProvider().getDocument().getLineNumber(f.getTextOffset())+1;
                var row=new StringBuilder(clean(scope.isEmpty() ? "<top-level>" : scope)+"\t"+clean(f.getName())+"\t"+line);
                for(var st:statements){
                    String rule=guard(st);
                    if(rule==null)break;
                    row.append("\t").append(rule);
                }
                System.out.println(row);
            }
        }
    }
    public static void main(String[] args)throws Exception {
        var disposable=Disposer.newDisposable();
        try{
            var env=KotlinCoreEnvironment.createForProduction(disposable,new CompilerConfiguration(),EnvironmentConfigFiles.JVM_CONFIG_FILES);
            var factory=new KtPsiFactory(env.getProject(),false);
            for(String a:args){
                Path p=Path.of(a);
                var file=factory.createFile(p.getFileName().toString(),Files.readString(p));
                if(PsiTreeUtil.findChildOfType(file,PsiErrorElement.class)!=null)
                    throw new IllegalArgumentException("Kotlin parse error: "+a);
                System.out.println("@file\t"+a);
                visit(file,file.getDeclarations(),file.getPackageFqName().asString());
            }
        }finally{Disposer.dispose(disposable);}
    }
}
