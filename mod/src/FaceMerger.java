package org.lushan.quarters;

import java.util.Arrays;

/**
 * Compile one 4 x 4 x 4 input into rectangles aligned to the source grid.
 * Y is evaluated at twice the sampling rate to retain bottom and top slabs.
 * All incoming byte arrays are immutable snapshots. No world access or GL state.
 */
final class FaceMerger {
    private FaceMerger() { }
    // Axis order on the face is X,Z for +/-Y, X,Y for +/-Z, Z,Y for +/-X.
    // a,b are lower bounds, s,t are exclusive upper bounds.
    interface Sink {
        void rect(int material, int face, int plane, int a, int b, int s, int t);
    }
    static int depth(int face) { return face < 2 ? 8 : 4; }
    static int rows(int face) { return face < 2 ? 4 : 8; }

    private static int read(byte[] data, int face, int d, int u, int v) {
        int y = face < 2 ? d : v;
        int zx = face < 2 ? u+4*v : face < 4 ? u+4*d : d+4*u;
        int m = data[zx+16*(y>>1)] & 255;
        if (m == 0) return 0;
        int kind = Material.kind(m);
        if (kind == Material.WATER) return m;
        if (kind >= Material.CROSS) return 0; // use scaled vanilla quads instead
        int h = Material.height(m);
        return h == 2 || h == 1 && (y&1)==0 || h == 3 && (y&1)!=0 ? m : 0;
    }

    // Cull identical glass/leaf faces as well as faces touching opaque voxels.
    private static boolean hidden(int here, int there) {
        return there != 0 && (there == here || Material.layer(there)==0 ||
                Material.kind(here)==Material.WATER && Material.kind(there)==Material.WATER);
    }

    static int blocked(byte[] src, int face, byte[] neighbor) {
        if (neighbor == null || neighbor.length != 64) return 0;
        int edge = (face & 1) == 0 ? 0 : depth(face)-1;
        int far = depth(face)-1-edge;
        int blocked = 0;
        for (int v=0; v<rows(face); v++) for (int u=0; u<4; u++) {
            int m = read(src, face, edge, u, v);
            if (m != 0 && hidden(m, read(neighbor, face, far, u, v))) blocked |= 1 << (v*4+u);
        }
        return blocked;
    }

    static void emit(byte[] cells, int[] occlusion, Sink target) {
        // A single scratch plane is reused across both sides and every slice.
        int[] face = new int[32];
        for (int f=0; f<6; f++) {
            int h=rows(f), slabs=depth(f), delta=(f&1)==0?-1:1;
            for (int d=0; d<slabs; d++) {
                int behind=d+delta;
                boolean edge=behind<0 || behind>=slabs;
                int covered=occlusion[f];
                if (edge && covered == -1) continue;
                for (int row=0; row<h; row++) for (int col=0; col<4; col++) {
                    int at=4*row+col;
                    int m=read(cells,f,d,col,row);
                    if (m!=0 && (edge ? (covered & (1<<at)) != 0 :
                            hidden(m,read(cells,f,behind,col,row)))) m=0;
                    face[at]=m;
                }
                for (int y=0; y<h; y++) for (int x=0; x<4; x++) {
                    int m=face[y*4+x];
                    if (m==0) continue;
                    int end=x+1;
                    while (end<4 && face[y*4+end]==m) end++;
                    int top=y+1;
                    scan: while (top<h) {
                        for (int i=x; i<end; i++) if (face[top*4+i]!=m) break scan;
                        top++;
                    }
                    for (int j=y; j<top; j++) Arrays.fill(face,j*4+x,j*4+end,0);
                    target.rect(m,f,d+(f&1),x,y,end,top);
                }
            }
        }
    }
}
