import javax.tools.ToolProvider;
class Compiler {
    public static void main(String[] args) {
        System.exit(ToolProvider.getSystemJavaCompiler().run(null,null,null,args));
    }
}
