set -eu
m=${MTR_JAR:?Supply the local MTR Fabric jar}
python3 line.py
src=inputs/scenic/Scenic.java
java -Xmx128m -XX:ActiveProcessorCount=1 -cp "$m" "$src" W1 | tee W1.log
