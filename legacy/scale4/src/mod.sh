set -e
libs=$(find ../data/libraries -name '*.jar'|paste -sd :)
java tools/Compile.java -proc:none -cp "tools/server-dev.jar:tools/mixin.jar:$libs" -d build/mod src/lu/Terrain.java src/lu/Routes.java src/lu/Live.java src/lu/mixin/FlatMixin.java
cp gen/lushan4.bin.gz src/fabric.mod.json src/lushan4.mixins.json build/mod/
(cd build/mod && zip -qr ../../out/Lushan4-Terrain-1.21.4.jar lu fabric.mod.json lushan4.mixins.json lushan4.bin.gz)
