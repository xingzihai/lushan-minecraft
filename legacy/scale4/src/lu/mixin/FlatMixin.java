package lu.mixin;
import lu.Live;
import net.minecraft.*;
import java.util.concurrent.CompletableFuture;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
@Mixin(value=class_2897.class,remap=false)
public abstract class FlatMixin {
 @Inject(method="method_12088",at=@At("HEAD"),cancellable=true,remap=false)
 private void lushan4$build(class_6748 blender, class_7138 noise, class_5138 structures, class_2791 chunk, CallbackInfoReturnable<CompletableFuture<class_2791>> out){
  var layers=((class_2897)(Object)this).method_28545().method_14312();
  if(!Live.matches(layers,chunk))return;
  Live.populate(chunk,layers.get(2).method_26204()==class_2246.field_10441);
  out.setReturnValue(CompletableFuture.completedFuture(chunk));
 }
}
