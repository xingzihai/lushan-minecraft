package org.lushan.quarters;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Map;
import net.fabricmc.fabric.api.blockview.v2.FabricBlockView;
import net.fabricmc.fabric.api.blockview.v2.RenderDataBlockEntity;
import net.fabricmc.fabric.api.object.builder.v1.block.entity.FabricBlockEntityTypeBuilder;
import net.minecraft.*;

/**
 * One dynamic block, independent of the number of material arrangements.
 * Each edit publishes a new, immutable-by-convention 64-byte render snapshot.
 * No block entity tickers, active area scanner, or per-frame model uploads.
 */
public final class Sculpture {
    private Sculpture() {}
    private static final String NS = "lushan_quarters";
    private static final int VERSION = 1;
    private static final class_2758 LIGHT = class_2758.method_11867("light", 0, 15);
    public static class_2248 BLOCK;
    public static class_2591<Tiles> TYPE;

    public static void register() {
        var id = class_2960.method_60655(NS, "sculpt");
        var key = class_5321.method_29179(class_7924.field_41254, id);
        var settings = class_4970.class_2251.method_9637().method_63500(key)
            .method_9632(1.25F).method_22488().method_9624()
            .method_50012(class_3619.field_15972)
            .method_9631(state -> state.method_11654(LIGHT));
        BLOCK = class_2378.method_39197(class_7923.field_41175, key, new SculptBlock(settings));
        TYPE = class_2378.method_10230(class_7923.field_41181, id,
            FabricBlockEntityTypeBuilder.create(Tiles::new, BLOCK).build());
    }

    // Each bit represents the lower or upper eighth-metre slice of one quarter-cell.
    private record Occupancy(long lower, long upper) {}
    private static final int CAPACITY = 1024;
    private static final Map<Occupancy, class_265> SHAPES =
        new LinkedHashMap<>(128, .75f, true) {
            @Override protected boolean removeEldestEntry(Map.Entry<Occupancy,class_265> e) {
                return size() > CAPACITY;
            }
        };
    public static int shapeCacheSize() { synchronized (SHAPES) { return SHAPES.size(); } }

    private static final class Grid extends class_245 {
        private static final double[] H = {0,.25,.5,.75,1};
        private static final double[] V = {0,.125,.25,.375,.5,.625,.75,.875,1};
        Grid(class_244 bitmap) { super(bitmap,H,V,H); }
    }

    private static class_265 shape(long a, long b) {
        if ((a | b) == 0) return class_259.method_1073();
        if ((a & b) == -1L) return class_259.method_1077();
        var key = new Occupancy(a,b);
        synchronized (SHAPES) {
            var s = SHAPES.get(key);
            if (s != null) return s;
        }
        var grid = new class_244(4,8,4);
        for (long bits = a | b; bits != 0; bits &= bits-1) {
            int i = Long.numberOfTrailingZeros(bits), x = i & 3, z = i >> 2 & 3, y = (i >> 4) * 2;
            if ((a & 1L << i) != 0) grid.method_1049(x,y,z);
            if ((b & 1L << i) != 0) grid.method_1049(x,y+1,z);
        }
        var result = new Grid(grid);
        synchronized (SHAPES) { SHAPES.put(key,result); }
        return result;
    }

    private record Snapshot(byte[] cells, int light, class_265 hit, class_265 outline) {}

    // Collision reads on cold positions use an immutable view, while edits pass
    // a private mutable array. Never retain the caller's buffer as a cache key.
    private static final class DetailedKey {
        final byte[] cells;
        final boolean selection;
        final int hash;
        DetailedKey(byte[] cells,boolean selection) {
            this.cells=cells; this.selection=selection;
            hash=31*Arrays.hashCode(cells)+(selection?1:0);
        }
        @Override public int hashCode(){ return hash; }
        @Override public boolean equals(Object o) {
            return o instanceof DetailedKey k && hash==k.hash && selection==k.selection
                && Arrays.equals(cells,k.cells);
        }
    }
    private static final LinkedHashMap<DetailedKey,class_265> DETAILS=new LinkedHashMap<>(128,.75f,true);

    private static final class DetailGrid extends class_245 {
        DetailGrid(class_244 grid,double[][] axes) { super(grid,axes[0],axes[1],axes[2]); }
    }

    /**
     * Compress each dimension separately so that a moss carpet, a pane or a chain
     * does not force all 64 cells to use a dense sub-voxel bitmap. Preserve the
     * vanilla collision of walls above the cell; selection boxes remain shorter.
     */
    private static class_265 detailed(byte[] cells,boolean selection,long low,long high,long special) {
        var key=new DetailedKey(cells,selection);
        synchronized (DETAILS) {
            var existing=DETAILS.get(key);
            if (existing!=null) return existing;
        }
        var boxes=new ArrayList<double[]>();
        if ((low|high)!=0)
            shape(low,high).method_1089((x,y,z,r,s,t)->boxes.add(new double[]{x,y,z,r,s,t}));
        for (long bits=special;bits!=0;bits &= bits-1) {
            int i=Long.numberOfTrailingZeros(bits), id=cells[i]&255;
            int x=i&3,y=i>>4,z=i>>2&3;
            for (double[] b:selection?Material.outline(id):Material.boxes(id)) {
                boxes.add(new double[]{(x+b[0])*.25,(y+b[1])*.25,(z+b[2])*.25,
                                        (x+b[3])*.25,(y+b[4])*.25,(z+b[5])*.25});
            }
        }
        double[][] axes=new double[3][];
        for (int a=0;a<3;++a) {
            double[] edges=new double[boxes.size()*2];
            int count=0;
            for (double[] box:boxes) {
                edges[count++]=box[a]; edges[count++]=box[a+3];
            }
            Arrays.sort(edges);
            int n=0;
            for (double d:edges) if (n==0 || d!=edges[n-1]) edges[n++]=d;
            axes[a]=Arrays.copyOf(edges,n);
        }
        var grid=new class_244(axes[0].length-1,axes[1].length-1,axes[2].length-1);
        int[] p=new int[6];
        for (double[] box:boxes) {
            for (int a=0;a<6;++a) p[a]=Arrays.binarySearch(axes[a%3],box[a]);
            for (int y=p[1];y<p[4];++y)
                for (int x=p[0];x<p[3];++x)
                    for (int z=p[2];z<p[5];++z) grid.method_1049(x,y,z);
        }
        var result=new DetailGrid(grid,axes);
        synchronized (DETAILS) {
            DETAILS.put(new DetailedKey(cells.clone(),selection),result);
            if (DETAILS.size()>256) DETAILS.pollFirstEntry();
        }
        return result;
    }

    private static class_265 form(byte[] cells,boolean selection) {
        if (cells==null || cells.length!=64) throw new IllegalArgumentException("Bad quarter-cell count");
        long low=0,high=0,special=0;
        for (int i=0;i<64;++i) {
            int id=cells[i]&255;
            if (id==0) continue;
            if (!Material.valid(id)) throw new IllegalArgumentException("Invalid quarter material "+id);
            long bit=1L<<i;
            if (Material.kind(id)>=Material.CROSS) {
                if ((selection?Material.outline(id):Material.boxes(id)).length!=0) special|=bit;
                // Water has no physical box. Keep an edit target even for a water-only tile.
                else if (selection) {low|=bit; high|=bit;}
                continue;
            }
            switch(Material.height(id)) {
                case 0 -> {if (selection) {low|=bit;high|=bit;}}
                case 1 -> low|=bit;
                case 2 -> {low|=bit;high|=bit;}
                case 3 -> high|=bit;
                default -> throw new IllegalArgumentException("Invalid quarter height "+id);
            }
        }
        return special==0 ? shape(low,high) : detailed(cells,selection,low,high,special);
    }

    private static Snapshot build(byte[] input) {
        if (input==null || input.length!=64) return null;
        byte[] cells=input.clone();
        int light=0;
        boolean different=false;
        for (byte cell:cells) {
            int id=cell&255;
            if (id==0) continue;
            if (!Material.valid(id)) return null;
            int e=Material.light(id);
            if (e<0 || e>15 || Material.height(id)<0 || Material.height(id)>3) return null;
            light=Math.max(light,e);
            different|=Material.kind(id)>=Material.CROSS || Material.height(id)==0;
        }
        var hit=collision(cells);
        return new Snapshot(cells,light,hit,different?outline(cells):hit);
    }

    public static class_265 collision(byte[] cells) { return form(cells,false); }
    public static class_265 outline(byte[] cells) { return form(cells,true); }

    /** Return a safe copy to the editor. A corrupt or unavailable tile cannot be edited. */
    public static byte[] read(class_1922 world, class_2338 pos) {
        if (world.method_8320(pos).method_26204() != BLOCK) return null;
        if (!(world.method_8321(pos) instanceof Tiles t) || t.quarantine != null) return null;
        return t.snapshot.cells.clone();
    }

    /** Renderer callback. Arrays are shared immutable snapshots; never write into them. */
    public static byte[] renderData(class_1922 world, class_2338 pos) {
        if (world instanceof FabricBlockView view)
            return view.getBlockEntityRenderData(pos) instanceof byte[] a && a.length==64 ? a : null;
        return world.method_8321(pos) instanceof Tiles t ? t.snapshot.cells : null;
    }

    /** Server-thread only. The editing tool separately verifies user rights and player clearance. */
    public static boolean write(class_1937 world, class_2338 pos, byte[] cells) {
        if (world.field_9236 || world.method_31606(pos) || !world.method_22340(pos)
                || !world.method_8621().method_11952(pos)) return false;
        Snapshot next = build(cells);
        if (next == null) return false;
        class_2680 old = world.method_8320(pos);
        boolean existing = old.method_26204() == BLOCK;
        if (existing) {
            if (!(world.method_8321(pos) instanceof Tiles t) || t.quarantine != null) return false;
            if (Arrays.equals(t.snapshot.cells,next.cells) && old.method_11654(LIGHT)==next.light
                    && !next.outline.method_1110()) return true;
        } else if (!old.method_26215()) {
            if (old.method_31709() || !old.method_26227().method_15769()) return false;
            if (!Cold.is(old) && Material.pattern(old) == null && Material.source(old) <= 0) return false;
        }
        if (next.outline.method_1110()) {
            return old.method_26215() || world.method_8652(pos, class_2246.field_10124.method_9564(), 3);
        }
        if (existing && Cold.matches(pos,cells))
            return world.method_8652(pos,Cold.state(next.light),3);
        var state = BLOCK.method_9564().method_11657(LIGHT,next.light);
        if (old != state && !world.method_8652(pos,state,3)) return false;
        if (!(world.method_8321(pos) instanceof Tiles t) || t.quarantine != null) {
            if (!existing && world.method_8320(pos) == state) world.method_8652(pos,old,3);
            return false;
        }
        t.snapshot = next;
        t.method_5431();
        // Also issue a change when only the contents (and not the light state) changed.
        world.method_8413(pos,old,state,3);
        return true;
    }

    static final class SculptBlock extends class_2248 implements class_2343 {
        SculptBlock(class_4970.class_2251 settings) {
            super(settings);
            method_9590(method_9564().method_11657(LIGHT,0));
        }
        @Override protected void method_9515(class_2689.class_2690<class_2248,class_2680> builder) {
            builder.method_11667(LIGHT);
        }
        @Override public class_2586 method_10123(class_2338 p, class_2680 s) {
            return new Tiles(p,s);
        }
        @Override protected class_265 method_9530(class_2680 s, class_1922 w, class_2338 p, class_3726 c) {
            return w.method_8321(p) instanceof Tiles t ? t.snapshot.outline : class_259.method_1077();
        }
        @Override protected class_265 method_9549(class_2680 s, class_1922 w, class_2338 p, class_3726 c) {
            return w.method_8321(p) instanceof Tiles t ? t.snapshot.hit : class_259.method_1077();
        }
    }

    public static final class Tiles extends class_2586 implements RenderDataBlockEntity {
        private static final Snapshot EMPTY = build(new byte[64]);
        private volatile Snapshot snapshot = EMPTY;
        private class_2487 quarantine;

        public Tiles(class_2338 pos, class_2680 state) { super(TYPE,pos,state); }
        @Override public Object getRenderData() { return snapshot.cells; }

        @Override protected void method_11014(class_2487 tag,class_7225.class_7874 registries) {
            super.method_11014(tag,registries);
            Snapshot next = tag.method_10573("v",3) && tag.method_10550("v")==VERSION &&
                tag.method_10573("cells",7) ? build(tag.method_10547("cells")) : null;
            if (next == null) {
                // Never turn a malformed or newer disk format into a silently empty saved tile.
                if (snapshot == EMPTY && (field_11863 == null || !field_11863.field_9236)) quarantine = tag.method_10553();
                return;
            }
            quarantine = null;
            boolean changed = !Arrays.equals(snapshot.cells,next.cells);
            snapshot = next;
            if (changed && field_11863 != null && field_11863.field_9236) {
                var s = method_11010();
                field_11863.method_8413(field_11867,s,s,3);
            }
        }

        @Override protected void method_11007(class_2487 tag,class_7225.class_7874 registries) {
            super.method_11007(tag,registries);
            if (quarantine != null) { tag.method_10543(quarantine); return; }
            tag.method_10569("v",VERSION);
            tag.method_10570("cells",snapshot.cells.clone());
        }
        @Override public class_2596<class_2602> method_38235() {
            return class_2622.method_38585(this);
        }
        @Override public class_2487 method_16887(class_7225.class_7874 registries) {
            return quarantine == null ? method_58692(registries) : new class_2487();
        }
    }
}
