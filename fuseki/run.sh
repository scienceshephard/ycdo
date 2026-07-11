#!/usr/bin/env bash
# Start the YCDO Fuseki endpoint with reasoning enabled.
# Uses fuseki-server if it is on the PATH, otherwise a standalone
# jena-fuseki-server jar (set FUSEKI_JAR, or drop the jar in
# ~/.local/share/fuseki/).
set -euo pipefail
cd "$(dirname "$0")/.."

if command -v fuseki-server >/dev/null 2>&1; then
  exec fuseki-server --config=fuseki/ycdo-config.ttl
fi

JAR="${FUSEKI_JAR:-$(ls -1 "$HOME"/.local/share/fuseki/jena-fuseki-server-*.jar 2>/dev/null | tail -1)}"
if [ -z "$JAR" ]; then
  echo "fuseki-server not found. Install Apache Jena Fuseki, or download the standalone jar:" >&2
  echo "  https://repo1.maven.org/maven2/org/apache/jena/jena-fuseki-server/" >&2
  echo "and set FUSEKI_JAR=/path/to/jena-fuseki-server-<version>.jar" >&2
  exit 1
fi
exec java -jar "$JAR" --config=fuseki/ycdo-config.ttl
