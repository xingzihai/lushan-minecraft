package org.lushan.quarters;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import net.minecraft.*;

/** Stable unsigned byte identifiers. Zero is reserved for air. All faces are
 * down, up, north, south, west, east, in vanilla direction order. */
public final class Material {
    public static final int CUBE=0, SLAB=1, CROSS=2, WATER=3, CARPET=4, MODEL=5, CUSTOM=MODEL;
    private static final String[] labels=new String[256], props=new String[256];
    private static final String[][] tex=new String[256][], overlays=new String[256][6];
    private static final int[][] tints=new int[256][6];
    private static final int[] light=new int[256], layer=new int[256], height=new int[256],
        kind=new int[256], axis=new int[256];
    private static final boolean[] direct=new boolean[256], hasItem=new boolean[256];
    private static final class_2680[] states=new class_2680[256];
    private static final double[][][] colliders=new double[256][][], outlines=new double[256][][];
    private static final Map<class_2248,Integer> placement=new IdentityHashMap<>(), convert=new IdentityHashMap<>();
    private static final Map<class_2248,byte[]> patterns=new IdentityHashMap<>();
    private static final Map<class_2680,Integer> exact=new IdentityHashMap<>();

    private static BufferedReader input(String file) {
        return new BufferedReader(new InputStreamReader(Objects.requireNonNull(
            Material.class.getResourceAsStream("/"+file),file), StandardCharsets.UTF_8));
    }
    private static double[][] boxes(String value) {
        if(value.equals("-"))return new double[0][];
        String[] list=value.split(";");
        double[][] result=new double[list.length][6];
        for(int i=0;i<list.length;i++) {
            String[] coords=list[i].split(",");
            if(coords.length!=6)throw new IllegalArgumentException(value);
            for(int j=0;j<6;j++)result[i][j]=Double.parseDouble(coords[j]);
            for(int j=0;j<3;j++)if(!(result[i][j]<result[i][j+3]))throw new IllegalArgumentException(value);
        }
        return result;
    }
    static {
        labels[0]="air"; props[0]="";
        colliders[0]=outlines[0]=new double[0][];
        Arrays.fill(tints[0],-1);
        try(var r=input("quarter-materials.tsv")) {
            for(String s;(s=r.readLine())!=null;) {
                String[] a=s.split("\t",-1);
                int id=Integer.parseInt(a[0]);
                if(id<1 || id>=256 || labels[id]!=null || a.length!=19)
                    throw new IllegalArgumentException("Invalid material "+id);
                labels[id]=a[1]; height[id]=Integer.parseInt(a[2]); layer[id]=Integer.parseInt(a[3]);
                light[id]=Integer.parseInt(a[4]); direct[id]=a[5].equals("1");
                tex[id]=Arrays.copyOfRange(a,6,12);
                kind[id]=Integer.parseInt(a[12]);
                props[id]=a[13];
                for(String prop:props[id].split(",")) {
                    if(prop.equals("axis=x"))axis[id]=1;
                    if(prop.equals("axis=z"))axis[id]=2;
                }
                String[] tint=a[14].split(","), overlay=a[15].split(",");
                if(tint.length!=6 || overlay.length!=6)throw new IllegalArgumentException("Invalid faces "+id);
                for(int f=0;f<6;f++) {
                    tints[id][f]=Integer.parseInt(tint[f]);
                    if(!overlay[f].equals("-"))overlays[id][f]=overlay[f];
                }
                colliders[id]=boxes(a[16]); outlines[id]=boxes(a[17]);
                hasItem[id]=a[18].equals("minecraft:"+a[1]) && !a[1].equals("bedrock");
            }
        } catch(IOException e) {throw new UncheckedIOException(e);}
    }
    @SuppressWarnings({"unchecked","rawtypes"})
    private static class_2680 resolve(class_2248 block,String attributes) {
        class_2680 state=block.method_9564();
        if(!attributes.isEmpty())for(String pair:attributes.split(",")) {
            String[] part=pair.split("=",2);
            class_2769 property=Objects.requireNonNull(block.method_9595().method_11663(part[0]),pair);
            Comparable value=(Comparable)property.method_11900(part[1]).orElseThrow();
            state=(class_2680)state.method_11657(property,value);
        }
        return state;
    }
    /** Call after vanilla bootstrap, from a single initialization thread. */
    public static void bindStates() {
        for(int id=0;id<labels.length;id++)if(valid(id)) {
            var block=class_7923.field_41175.method_17966(class_2960.method_60654("minecraft:"+labels[id])).orElseThrow();
            class_2680 state=resolve(block,props[id]);
            states[id]=state;
            exact.put(state,id);
            if(hasItem[id]) {
                if(height[id]==1 || (state==block.method_9564() && height[id]!=3))placement.put(block,id);
                else placement.putIfAbsent(block,id);
            }
            if(direct[id])convert.put(block,id);
        }
    }
    public static void bind() {
        bindStates();
        try(var p=input("quarter-patterns.tsv")) {
            for(String s;(s=p.readLine())!=null;) {
                var a=s.split("\t"); byte[] v=Base64.getDecoder().decode(a[1]);
                if(v.length!=64)throw new IllegalArgumentException("Invalid pattern "+a[0]);
                for(byte b:v)if(!valid(b&255))throw new IllegalArgumentException("Invalid palette "+a[0]);
                var block=class_7923.field_41175.method_17966(class_2960.method_60654("lushan_quarters:"+a[0])).orElseThrow();
                patterns.put(block,v);
            }
        } catch(IOException e) {throw new UncheckedIOException(e);}
    }
    public static boolean valid(int id){return id>=0&&id<256&&labels[id]!=null;}
    /** Legacy fast path. 1=lower slab, 2=full cube, 3=upper slab.
     * Height zero delegates to boxes/outline and never implies a solid cube. */
    public static int height(int id){return height[id];}
    public static int light(int id){return light[id];}
    public static int layer(int id){return layer[id];}
    public static String texture(int id,int face){return tex[id][face];}
    public static String label(int id){return labels[id];}
    public static String properties(int id){return props[id];}
    public static int kind(int id){return kind[id];}
    public static boolean special(int id){return kind[id]>=CROSS;}
    public static int axis(int id){return axis[id];} // default/y=0, x=1, z=2
    /** -1=untinted. When an overlay exists this tint applies ONLY to the overlay. */
    public static int tint(int id,int face){return tints[id][face];}
    public static int faceTint(int id,int face){return tint(id,face);}
    public static String overlay(int id,int face){return overlays[id][face];}
    public static class_2680 state(int id){return states[id];}
    /** Exact state lookup for decoding. Unlike source(), this grants no editing privileges. */
    public static int exact(class_2680 state){return exact.getOrDefault(state,-1);}
    /** Read-only vanilla bounds in block units. Some wall collision shapes extend to y=1.5. */
    public static double[][] boxes(int id){return colliders[id];}
    public static double[][] outline(int id){return outlines[id];}
    public static int source(class_2680 state){return convert.getOrDefault(state.method_26204(),-1);}
    public static int fromItem(class_1799 stack) {
        return stack.method_7909() instanceof class_1747 item ? placement.getOrDefault(item.method_7711(),-1):-1;
    }
    /** The returned static pattern is shared. Callers must not modify it. */
    public static byte[] pattern(class_2680 state){return patterns.get(state.method_26204());}
}
