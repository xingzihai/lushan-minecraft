package org.lushan.quarters;

import net.fabricmc.fabric.api.client.rendering.v1.WorldRenderEvents;
import net.minecraft.*;

/** Draw a camera-relative, depth-tested preview. The server still validates placement. */
public final class QuarterOutline {
    private QuarterOutline() { }
    public static void register() {
        // A world pass (independent of the HUD and the full-block outline toggle).
        WorldRenderEvents.AFTER_ENTITIES.register(ctx -> {
            class_310 mc=class_310.method_1551();
            if (mc.field_1724==null || !(mc.field_1765 instanceof class_3965 hit)
                    || hit.method_17783()!=class_239.class_240.field_1332
                    || ctx.matrixStack()==null || ctx.consumers()==null) return;
            class_238 bounds=Editor.focus(mc.field_1724,ctx.world(),hit);
            if (bounds==null) return;
            class_243 eye=ctx.camera().method_19326();
            bounds=bounds.method_1014(.002).method_989(-eye.field_1352,-eye.field_1351,-eye.field_1350);
            int rgb=Editor.color(mc.field_1724);
            class_9974.method_62295(ctx.matrixStack(),ctx.consumers().getBuffer(class_1921.method_23594()),
                bounds, (rgb>>>16 & 255)/255f,(rgb>>>8 & 255)/255f,(rgb&255)/255f,1f);
        });
        // Don't draw the large default wireframe over the individual selected cell.
        WorldRenderEvents.BEFORE_BLOCK_OUTLINE.register((ctx,hit) -> {
            var player=class_310.method_1551().field_1724;
            return player==null || !(hit instanceof class_3965 h) ||
                hit.method_17783()!=class_239.class_240.field_1332 || Editor.focus(player,ctx.world(),h)==null;
        });
    }
}
