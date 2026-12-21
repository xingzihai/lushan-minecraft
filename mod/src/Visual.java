package org.lushan.quarters;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.blockrenderlayer.v1.BlockRenderLayerMap;
import net.minecraft.class_1921;
public final class Visual implements ClientModInitializer {
    @Override public void onInitializeClient() {
        DynamicView.register();
        QuarterOutline.register();
        Quarters.renderLayers.forEach((block, layer) ->
            BlockRenderLayerMap.INSTANCE.putBlock(block,
                layer.equals("cutout") ? class_1921.method_23581() : class_1921.method_23583()));
    }
}
