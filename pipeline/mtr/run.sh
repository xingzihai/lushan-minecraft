#!/bin/bash
set -eu
cd "$(dirname "$0")"
: "${MTR_JAR:?Set MTR_JAR to the local MTR-fabric-4.1.0-beta.2+1.21.4.jar}"
test -f "$MTR_JAR"
exec java -XX:TieredStopAtLevel=1 -XX:ActiveProcessorCount=1 -Xmx224M --class-path "$MTR_JAR" Stage.java "$@"
