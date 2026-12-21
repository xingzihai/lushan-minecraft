package org.lushan.quarters;

import java.nio.file.*;
import java.io.*;
import java.util.*;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.*;

/**
 * Static terrain data is immutable for the lifetime of an isolated instance.
 * A hot chunk per caller avoids synchronized lookups for adjacent block faces.
 * Cache only packed records. Edits use normal synchronized sculpt block entities.
 */
public final class Cold {
    private Cold() {}
    private static final class_2758 LIGHT = class_2758.method_11867("light", 0, 15);
    public static class_2248 BLOCK;
    private static ColdReader source;
    private static final ThreadLocal<ColdReader.Block> current = new ThreadLocal<>();
    private static final long LIMIT = 80L << 20;
    private static final Map<Long,ColdReader.Block> cache = new LinkedHashMap<>(512, .75f, true);
    private static long bytes;
    private static final Set<Long> warned = new HashSet<>();

    public static void register() throws IOException {
        var file=FabricLoader.getInstance().getConfigDir().resolve("lushan/terrain.lq");
        if (Files.isRegularFile(file)) {
            source=new ColdReader(file);
            System.out.println("[Cunjing] Indexed "+source.count()+" terrain chunks in "+file);
        }
        var id=class_2960.method_60655("lushan_quarters","terrain");
        var key=class_5321.method_29179(class_7924.field_41254,id);
        var settings=class_4970.class_2251.method_9637().method_63500(key)
            .method_9632(1.25F).method_22488().method_9624()
            .method_50012(class_3619.field_15972)
            .method_9631(state -> state.method_11654(LIGHT));
        BLOCK=class_2378.method_39197(class_7923.field_41175,key,new Terrain(settings));
    }
    public static boolean is(class_2680 state) {
        return state!=null && state.method_26204()==BLOCK;
    }
    static class_2680 state(int light) {
        return BLOCK.method_9564().method_11657(LIGHT,light);
    }
    private static ColdReader.Block load(int x,int z) {
        var b=current.get();
        if (b!=null && b.cx==x && b.cz==z) return b;
        long k=((long)x<<32)|(z&0xffff_ffffL);
        synchronized(cache) {
            b=cache.get(k);
            if(b==null && warned.contains(k))return null;
        }
        if (b==null) {
            try {
                if (source==null) throw new FileNotFoundException("config/lushan/terrain.lq");
                b=source.load(x,z);
            } catch(IOException err) {
                synchronized(cache) {
                    if (warned.size()<1024 && warned.add(k) && warned.size()<=5)
                        System.err.println("[Cunjing] Protected unreadable terrain "+x+" "+z+" "+err);
                }
                return null;
            }
            synchronized(cache) {
                var prior=cache.putIfAbsent(k,b);
                if(prior==null)bytes+=b.byteSize();
                else b=prior;
                var it=cache.values().iterator();
                while((bytes>LIMIT || cache.size()>1024) && it.hasNext()) {
                    bytes-=it.next().byteSize();
                    it.remove();
                }
            }
        }
        current.set(b);
        return b;
    }
    /** Never returns a writable view of the backing store. */
    public static byte[] read(class_2338 pos) {
        int x=pos.method_10263(),z=pos.method_10260();
        var b=load(x>>4,z>>4);
        return b==null?null:b.get(x,pos.method_10264(),z);
    }
    static boolean matches(class_2338 pos,byte[] data) {
        return source!=null && source.contains(pos.method_10263()>>4,pos.method_10260()>>4)
            && Arrays.equals(read(pos),data);
    }
    private static final class Terrain extends class_2248 {
        Terrain(class_4970.class_2251 settings) {
            super(settings);
            method_9590(method_9564().method_11657(LIGHT,0));
        }
        @Override protected void method_9515(class_2689.class_2690<class_2248,class_2680> builder) {
            builder.method_11667(LIGHT);
        }
        @Override protected class_265 method_9530(class_2680 s, class_1922 w, class_2338 p, class_3726 c) {
            byte[] v=read(p);
            return v==null?class_259.method_1077():Sculpture.outline(v);
        }
        @Override protected class_265 method_9549(class_2680 s, class_1922 w, class_2338 p, class_3726 c) {
            byte[] v=read(p);
            return v==null?class_259.method_1077():Sculpture.collision(v);
        }
    }
}
