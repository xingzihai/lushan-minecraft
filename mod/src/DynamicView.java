package org.lushan.quarters;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.concurrent.atomic.AtomicReferenceArray;
import net.fabricmc.fabric.api.client.rendering.v1.ColorProviderRegistry;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.function.Predicate;
import java.util.function.Supplier;

import net.minecraft.*;
import net.fabricmc.fabric.api.client.model.loading.v1.ModelLoadingPlugin;
import net.fabricmc.fabric.api.renderer.v1.Renderer;
import net.fabricmc.fabric.api.renderer.v1.material.BlendMode;
import net.fabricmc.fabric.api.renderer.v1.material.RenderMaterial;
import net.fabricmc.fabric.api.renderer.v1.mesh.Mesh;
import net.fabricmc.fabric.api.renderer.v1.mesh.MutableMesh;
import net.fabricmc.fabric.api.renderer.v1.mesh.MutableQuadView;
import net.fabricmc.fabric.api.renderer.v1.mesh.QuadEmitter;
import net.fabricmc.fabric.api.renderer.v1.model.FabricBakedModel;
import net.fabricmc.fabric.api.util.TriState;

/** One baked block model per resource generation. No block entity renderer and no tick. */
public final class DynamicView {
    private DynamicView() { }
    private static final class_2960 MODEL_ID = class_2960.method_60655("lushan_quarters","sculpt");
    private static final class_2960 TERRAIN = class_2960.method_60655("lushan_quarters","terrain");
    private static final class_2350[] DIRECTION = {class_2350.field_11033, class_2350.field_11036,
        class_2350.field_11043, class_2350.field_11035, class_2350.field_11039, class_2350.field_11034};

    public static void register() {
        // Tint indices retain the original block and tint layer. Actual colors are resolved
        // at draw-buffer construction time. No position or biome goes in the mesh cache.
        ColorProviderRegistry.BLOCK.register((state,world,pos,encoded) -> {
            if (encoded < 0 || !Material.valid(encoded & 255) || (encoded & 255)==0) return -1;
            class_2680 source=Material.state(encoded & 255);
            if (source==null) return -1;
            return class_310.method_1551().method_1505().method_1697(source,world,pos,encoded >>> 8);
        },Sculpture.BLOCK, Cold.BLOCK);
        // Fabric re-initializes this plugin on resource reload; never retain stale atlas UVs.
        ModelLoadingPlugin.register(context -> {
            class Holder {
                private Model model;
                synchronized Model current(class_1087 base, class_7775 baker) {
                    if (model==null) model=new Model(base,baker.method_65732());
                    return model;
                }
            }
            Holder holder=new Holder();
            context.modifyBlockModelAfterBake().register((base,ctx) ->
                (MODEL_ID.equals(ctx.id().comp_2875()) || TERRAIN.equals(ctx.id().comp_2875())) ? holder.current(base,ctx.baker()) : base);
        });
    }

    /** No reference to positions, chunks, neighbor arrays or worlds is retained here. */
    private static final class Key {
        final byte[] cells;
        final int[] occlusion;
        final int hash;
        Key(byte[] cells, int[] occlusion) {
            this.cells=cells;
            this.occlusion=occlusion;
            hash=31*Arrays.hashCode(cells)+Arrays.hashCode(occlusion);
        }
        @Override public int hashCode(){return hash;}
        @Override public boolean equals(Object o){
            return o instanceof Key k && hash==k.hash && Arrays.equals(cells,k.cells)
                && Arrays.equals(occlusion,k.occlusion);
        }
    }

    /** Bounded by *both* mesh complexity and entry count. Mesh construction is outside locks. */
    private static final class Segment {
        final LinkedHashMap<Key,Mesh> items=new LinkedHashMap<>(128,0.75f,true);
        int faces;
        synchronized Mesh get(Key key) { return items.get(key); }
        synchronized Mesh put(Key key, Mesh value) {
            Mesh prev=items.putIfAbsent(key,value);
            if (prev!=null) return prev;
            faces+=value.size();
            while (faces>8192 || items.size()>256) faces-=items.pollFirstEntry().getValue().size();
            return value;
        }
    }

    static final class Model implements class_1087, FabricBakedModel {
        final Segment[] cache={new Segment(),new Segment(),new Segment(),new Segment()};
        final class_1058[] sprites=new class_1058[256*6];
        final RenderMaterial[] materials=new RenderMaterial[256];
        final class_1058[] overlays=new class_1058[256*6];
        final RenderMaterial cutout;
        final AtomicReferenceArray<List<class_777>> nativeQuads=new AtomicReferenceArray<>(256);
        final byte[] water=new byte[64];
        final class_1087 base;
        final Renderer renderer;
        Model(class_1087 base, class_10527 atlas) {
            this.base=base;
            renderer=Renderer.get();
            var finder=renderer.materialFinder();
            cutout=finder.clear().blendMode(BlendMode.CUTOUT_MIPPED).find();
            Arrays.fill(water,(byte)19);
            for (int m=1; m<256; m++) if (Material.valid(m)) {
                boolean lit=Material.light(m)>0;
                materials[m]=finder.clear().blendMode(switch(Material.layer(m)){
                    case 1->BlendMode.CUTOUT_MIPPED;
                    case 2->BlendMode.TRANSLUCENT;
                    default->BlendMode.SOLID;
                }).ambientOcclusion(lit?TriState.FALSE:TriState.DEFAULT).emissive(lit)
                  .disableDiffuse(lit).find();
                for (int f=0; f<6; f++) {
                    String overlay=Material.overlay(m,f);
                    if (overlay!=null)
                        overlays[m*6+f]=atlas.method_65741(new class_4730(class_1059.field_5275,class_2960.method_60654(overlay)));
                    var loc=class_2960.method_60654(Material.texture(m,f));
                    sprites[m*6+f]=atlas.method_65741(new class_4730(class_1059.field_5275,loc));
                }
            }
        }
        @Override public boolean isVanillaAdapter(){return false;}
        @Override public boolean method_4708(){return true;}
        @Override public boolean method_4712(){return base.method_4712();}
        @Override public boolean method_24304(){return base.method_24304();}
        @Override public class_1058 method_4711(){return base.method_4711();}
        @Override public class_809 method_4709(){return base.method_4709();}
        @Override public List<class_777> method_4707(class_2680 s,class_2350 f,class_5819 r){
            // Without the block's snapshot a full fallback cube would occlude paths.
            return List.of();
        }

        @Override public void emitBlockQuads(QuadEmitter out, class_1920 world, class_2680 state,
                class_2338 pos, Supplier<class_5819> random, Predicate<class_2350> culled) {
            byte[] cells=Cold.is(state) ? Cold.read(pos) : Sculpture.renderData(world,pos);
            if (cells==null || cells.length!=64) return;
            int[] mask=new int[6];
            for (int f=0; f<6; f++) {
                class_2350 dir=DIRECTION[f];
                if(culled.test(dir)){ mask[f]=-1; continue; }
                var neighbor=pos.method_10093(dir);
                var block=world.method_8320(neighbor);
                byte[] other;
                if (Cold.is(block)) other=Cold.read(neighbor);
                else if (block.method_27852(Sculpture.BLOCK)) other=Sculpture.renderData(world,neighbor);
                else if (block.method_27852(Material.state(19).method_26204())) other=water;
                else other=Material.pattern(block);
                mask[f]=FaceMerger.blocked(cells,f,other);
            }
            cached(cells,mask).outputTo(out);
        }
        Mesh cached(byte[] cells,int[] mask) {
            var key=new Key(cells,mask);
            Segment lane=cache[(key.hash ^ (key.hash>>>16)) & 3];
            Mesh mesh=lane.get(key);
            if (mesh==null) {
                MutableMesh scratch=renderer.mutableMesh();
                QuadEmitter e=scratch.emitter();
                FaceMerger.emit(cells,mask,(m,f,p,u,v,s,t)->{
                    int face=m*6+f;
                    int axis=Material.axis(m);
                    boolean rotate=(axis==1 && f<=3) || (axis==2 && f>=4);
                    int flags=MutableQuadView.BAKE_LOCK_UV | (rotate ? MutableQuadView.BAKE_ROTATE_90 : 0);
                    int tint=encode(m,Material.tint(m,f));
                    square(e,f,p,u,v,s,t);
                    if (overlays[face]!=null) flags=grassUV(e,f);
                    e.material(materials[m]).color(-1,-1,-1,-1).tintIndex(overlays[face]==null?tint:-1)
                      .spriteBake(sprites[face],flags).emit();
                    if (overlays[face]!=null) {
                        square(e,f,p,u,v,s,t);
                        grassUV(e,f);
                        e.material(cutout).color(-1,-1,-1,-1).tintIndex(tint)
                            .spriteBake(overlays[face],flags).emit();
                    }
                });
                for (int i=0;i<64;++i) {
                    int m=cells[i]&255;
                    if (m==0) continue;
                    int kind=Material.kind(m);
                    if (kind>=Material.CROSS && kind!=Material.WATER)
                        for (class_777 q:quads(m)) emitNative(e,q,m,i,materials[m]);
                }
                mesh=lane.put(key,scratch.immutableCopy());
            }
            return mesh;
        }

        static int encode(int id,int tint) { return tint<0 ? -1 : id | (tint<<8); }

        // Keep the grass border at the top of the exposed face even when the
        // surface is below the top quarter-cell of its enclosing block.
        static int grassUV(QuadEmitter e,int f) {
            float top=e.y(0);
            for (int j=1;j<4;j++) top=Math.max(top,e.y(j));
            for (int j=0;j<4;j++) {
                float u=switch(f) {case 2->1-e.x(j); case 3->e.x(j); case 4->e.z(j); default->1-e.z(j);};
                e.uv(j,u,top-e.y(j));
            }
            return MutableQuadView.BAKE_NORMALIZED;
        }

        // Use the current resource generation's baked geometry and UVs. A fixed
        // model seed keeps a shape immutable across neighbors and chunk rebuilds.
        List<class_777> quads(int id) {
            List<class_777> existing=nativeQuads.get(id);
            if (existing!=null) return existing;
            class_2680 state=Material.state(id);
            var model=class_310.method_1551().method_1541().method_3349(state);
            var random=class_5819.method_43049(42L);
            var quads=new ArrayList<class_777>();
            for (int f=0;f<=6;++f) {
                random.method_43052(42L);
                quads.addAll(model.method_4707(state,f==6?null:DIRECTION[f],random));
            }
            nativeQuads.compareAndSet(id,null,List.copyOf(quads));
            return nativeQuads.get(id);
        }

        static void emitNative(QuadEmitter e,class_777 q,int id,int cell,RenderMaterial material) {
            int x=cell&3, z=cell>>2&3, y=cell>>4;
            e.fromVanilla(q,material,null);
            for (int j=0;j<4;j++)
                e.pos(j,(x+e.x(j))*.25f,(y+e.y(j))*.25f,(z+e.z(j))*.25f);
            // The vanilla face direction refers to a quarter-cell. Applying block-level
            // culling here could discard internal faces that remain visible from the path.
            e.cullFace(null).nominalFace(q.method_3358()).tintIndex(encode(id,q.method_3359())).emit();
        }

        /** Convert local XYZ ranges to Fabric's face-local square UV projections. */
        static void square(QuadEmitter e,int f,int p,int u,int v,int s,int t){
            float depth=p/(float)FaceMerger.depth(f);
            float left=u*.25f,right=s*.25f,bottom=v/(float)FaceMerger.rows(f),top=t/(float)FaceMerger.rows(f);
            if (f==1){float temp=bottom;bottom=1-top;top=1-temp;}
            if (f==2||f==5){float temp=left;left=1-right;right=1-temp;}
            e.square(DIRECTION[f],left,bottom,right,top,(f&1)==1?1-depth:depth);
        }
    }
}
