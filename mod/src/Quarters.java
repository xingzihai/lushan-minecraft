package org.lushan.quarters;

import net.fabricmc.api.ModInitializer;
import net.minecraft.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/**
 * Fabric 1.21.4 intermediary source. Catalog generated offline, never mutated in game.
 * Per-cell light, tint, growth, water physics and interaction are deliberately absent.
 */
public final class Quarters implements ModInitializer {
    static final String MOD="lushan_quarters";
    static final Map<class_2248, String> renderLayers = new LinkedHashMap<>();
    private static final Map<String, class_265> cache = new HashMap<>();
    private static class_265 shape(String encoded) {
        return cache.computeIfAbsent(encoded, list -> {
            var union = class_259.method_1073();
            if (!list.equals("-")) {
                for (String box : list.split(",")) {
                    // Each box stores XZY grid extents as XYZ coordinates. Y uses half cells.
                    if (box.length()!=6) throw new IllegalArgumentException(box);
                    union=class_259.method_1084(union, class_259.method_1081(
                        (box.charAt(0)-'0')/4.0, (box.charAt(1)-'0')/8.0, (box.charAt(2)-'0')/4.0,
                        (box.charAt(3)-'0')/4.0, (box.charAt(4)-'0')/8.0, (box.charAt(5)-'0')/4.0));
                }
            }
            return union;
        });
    }
    static final class TileBlock extends class_2248 {
        final class_265 outline, collision;
        TileBlock(class_4970.class_2251 options, class_265 outline, class_265 collision) {
            super(options);
            this.outline = outline;
            this.collision = collision;
        }
        @Override protected class_265 method_9530(class_2680 state, class_1922 world, class_2338 pos, class_3726 context) {
            return outline;
        }
        @Override protected class_265 method_9549(class_2680 state, class_1922 world, class_2338 pos, class_3726 context) {
            return collision;
        }
    }
    private static void register(String input) {
        String[] data = input.split(" ");
        if (data.length != 5) throw new IllegalArgumentException(input);
        var id = class_2960.method_60655(MOD, data[0]);
        var blockKey = class_5321.method_29179(class_7924.field_41254, id);
        var itemKey = class_5321.method_29179(class_7924.field_41197, id);
        int brightness = Integer.parseInt(data[2]);
        var options=class_4970.class_2251.method_9637().method_63500(blockKey)
            .method_9632(1.25F).method_9631(s -> brightness);
        if (!data[1].equals("solid") || !data[4].equals("000484")) options.method_22488();
        if (data[4].equals("-")) options.method_9634();
        var block = new TileBlock(options, shape(data[3]), shape(data[4]));
        class_2378.method_39197(class_7923.field_41175, blockKey, block);
        var props = new class_1792.class_1793().method_63686(itemKey).method_63685();
        class_2378.method_39197(class_7923.field_41178, itemKey, new class_1747(block, props));
        if (!data[1].equals("solid")) renderLayers.put(block, data[1]);
    }
    @Override public void onInitialize() {
        try (var stream = Objects.requireNonNull(Quarters.class.getResourceAsStream("/lushan_quarters.catalog"));
             var reader = new BufferedReader(new InputStreamReader(stream, StandardCharsets.US_ASCII))) {
            for (String line; (line=reader.readLine())!=null;) register(line);
            cache.clear();
            Material.bind(); Sculpture.register(); Cold.register(); Editor.register();
        } catch(IOException ex) { throw new UncheckedIOException(ex); }
    }
}
