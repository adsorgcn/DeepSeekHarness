#!/bin/sh
# deepseekharness.market: fetch DeepSeekHarness main, build the site from that commit, check it, then switch
# /srv/dsm/current to it in one rename and reload Caddy. A failed step leaves the running site as it was.
#   /opt/dsm/sync.sh            build only when main moved
#   /opt/dsm/sync.sh --force    rebuild the current commit
#   /opt/dsm/sync.sh --rollback point current at the previous release
set -eu
REPO=https://github.com/adsorgcn/DeepSeekHarness.git
SRC=/opt/dsm/src
BASE=/srv/dsm
REL=$BASE/releases
KEEP=3
exec 9>/run/dsm-sync.lock
flock -n 9 || { echo "another sync is running"; exit 0; }
mkdir -p "$REL"

swap() { # $1 = release directory
	ln -sfn "$1" "$BASE/current.new"
	mv -T "$BASE/current.new" "$BASE/current"
	if ! systemctl reload caddy; then
		echo "caddy reload failed on $1"
		[ -n "${PREV:-}" ] && ln -sfn "$PREV" "$BASE/current.new" && mv -T "$BASE/current.new" "$BASE/current" && systemctl reload caddy
		exit 1
	fi
}

PREV=$(readlink -e "$BASE/current" 2>/dev/null || true)
if [ "${1:-}" = "--rollback" ]; then
	BACK=$(ls -1dt "$REL"/*/ 2>/dev/null | sed 's#/$##' | grep -vx "$PREV" | while read -r d; do [ -f "$d/BUILT" ] && echo "$d" && break; done)
	[ -n "$BACK" ] || { echo "no earlier release"; exit 1; }
	swap "$BACK"; echo "rolled back to $BACK"; exit 0
fi

if [ ! -d "$SRC/.git" ]; then git clone --quiet --depth 1 --branch main "$REPO" "$SRC"; fi
git -C "$SRC" fetch --quiet --depth 1 origin main
SHA=$(git -C "$SRC" rev-parse FETCH_HEAD)
if [ "${1:-}" != "--force" ] && [ -f "$PREV/BUILT" ] && [ "$(cat "$PREV/COMMIT" 2>/dev/null)" = "$SHA" ]; then exit 0; fi
git -C "$SRC" reset --quiet --hard FETCH_HEAD

NAME=$(echo "$SHA" | cut -c1-12)-$(date -u +%Y%m%d%H%M%S)
TMP=$REL/.tmp-$NAME
rm -rf "$REL"/.tmp-*; mkdir -p "$TMP"
node "$SRC/deepseekharness-market/build.mjs" "$SRC" "$TMP/site" "$TMP/headers.caddy"
sed "s#/srv/dsm/current#$REL/$NAME#g" "$SRC/deepseekharness-market/deploy/Caddyfile" > "$TMP/Caddyfile"
echo "$SHA" > "$TMP/COMMIT"

# The pages must exist and the machine files must be there before anyone sees them.
for f in index.html market/index.html agents/index.html install.md llms.txt .well-known/mcp/server-card.json _build.json; do
	[ -s "$TMP/site/$f" ] || { echo "missing $f in $SHA"; exit 1; }
done
N=$(find "$TMP/site" -type f | wc -l)
[ "$N" -ge 80 ] || { echo "only $N files in $SHA"; exit 1; }

mv "$TMP" "$REL/$NAME"
caddy validate --adapter caddyfile --config "$REL/$NAME/Caddyfile" >/dev/null 2>&1 || { echo "Caddyfile of $SHA does not validate"; rm -rf "$REL/$NAME"; exit 1; }
touch "$REL/$NAME/BUILT"
swap "$REL/$NAME"
echo "live: $NAME ($N files)"

# Keep the newest releases; never the live one or the one before it.
ls -1dt "$REL"/*/ | sed 's#/$##' | tail -n +$((KEEP + 1)) | while read -r d; do
	[ "$d" = "$REL/$NAME" ] || [ "$d" = "$PREV" ] || rm -rf "$d"
done
