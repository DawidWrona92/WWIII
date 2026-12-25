#!/usr/bin/env bash
# Kuźnia Ruchu: wszystkie kontrole naraz (około minuty). Użycie: GODOT=/sciezka/godot godot/tools/sprawdz_ruch.sh
# Kod wyjścia 1, gdy którykolwiek ruch jest błędny albo gorszy niż zapisany w godot/wzory/miary_*.json.
cd "$(dirname "$0")/../.." || exit 2
G=${GODOT:-godot}; OUT=$(mktemp -d); bad=0; jobs=()
start() { "$G" --headless --path . --fixed-fps 30 -s "godot/tests/$2.gd" -- "$3" > "$OUT/$1" 2>&1 & jobs+=($!); }
finish() { for j in "${jobs[@]}"; do wait "$j" || bad=1; done; jobs=(); }
start 1-zolnierz-us pose_audit model=us_rifle
start 2-zolnierz-vdv pose_audit model=vdv_rifle
start 3-klipy-modeli crew_pose_audit 'klipy=*'
finish
for gun in us_art vdv_d30 vdv_zu; do start "4-obsluga-$gun" crew_pose_audit "gun=$gun"; done
finish
for f in "$OUT"/*; do echo "== ${f##*/}"; grep "ŹLE\|GORZEJ\|NOWY\|BEZ WZORU\|SCRIPT ERROR\|_audit:\|klipy:" "$f"; done
rm -r "$OUT"
[ $bad = 0 ] && echo "RUCH: OK" || echo "RUCH: BŁĘDY"
exit $bad
