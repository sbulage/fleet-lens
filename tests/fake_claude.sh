#!/bin/sh
# Stand-in for the claude CLI in browser tests: echoes what it was given.
echo "FAKE ANALYSIS cwd=$(pwd)"; echo "args: $*"; echo "stdin bytes: $(wc -c)"
