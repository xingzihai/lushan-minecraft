package org.lushan.quarters;

import java.io.IOException;
import java.nio.file.Path;
import java.util.Arrays;

public final class QuarterTest {
    static void check(boolean ok) {
        if (!ok) throw new AssertionError();
    }

    public static void main(String[] args) throws Exception {
        byte[] grid = new byte[64];
        for (int i = 0; i < 64; i++) {
            grid[i] = (byte) i;
            check(GridOps.index(GridOps.x(i), GridOps.y(i), GridOps.z(i)) == i);
        }
        check(GridOps.pick(.25, 1) == 0 && GridOps.pick(.25, -1) == 1);
        check(GridOps.pick(0, 1) == 0 && GridOps.pick(1, -1) == 3);
        check(GridOps.offset(0, -1, -1, -1) == 63 && GridOps.offset(63, 1, 1, 1) == 0);
        check(Arrays.equals(grid, GridOps.rotated(GridOps.rotated(grid, true), false)));
        byte[] turned = grid;
        for (int i = 0; i < 4; i++) turned = GridOps.rotated(turned, false);
        check(Arrays.equals(turned, grid));
        byte[] original = new byte[64];
        byte[] one = GridOps.changed(original, 1, 14, false, -1);
        byte[] floor = GridOps.changed(one, 0, 7, false, 48);
        check(GridOps.empty(original) && !GridOps.empty(one));
        check(one[0] == 0 && floor[1] == 14 && floor[15] == 7 && floor[16] == 0);
        byte[] paint = GridOps.changed(floor, 0, 5, true, -1);
        check(paint[1] == 14 && paint[15] == 5 && floor[15] == 7);

        try (ColdReader reader = new ColdReader(Path.of(args[0]))) {
            check(reader.count() == 1 && reader.contains(-1, -1) && !reader.contains(0, 0));
            var chunk = reader.load(-1, -1);
            check(Arrays.equals(grid, chunk.get(-1, 1000, -1)));
            check(chunk.get(15, 1000, -1) == null && chunk.get(-1, 999, -1) == null);
            chunk.get(-1, 1000, -1)[0] = 42;
            check(chunk.get(-1, 1000, -1)[0] == 0);
        }
        try (ColdReader bad = new ColdReader(Path.of(args[1]))) {
            bad.load(-1, -1);
            throw new AssertionError("A truncated chunk was accepted");
        } catch (IOException expected) {
            // Corrupt fixture must fail closed.
        }
        System.out.println("Grid edits and LUSHQ001 fixtures passed.");
    }
}
