#!/bin/bash
# measure.sh <label> <command...>  -> stats/<label>.json (wall time, peak memory used on the runner, average CPU)
label=$1; shift; mkdir -p "$GITHUB_WORKSPACE/stats"; s="$GITHUB_WORKSPACE/stats/$label"
( while :; do awk '/MemTotal/{t=$2}/MemAvailable/{a=$2}END{print int((t-a)/1024)}' /proc/meminfo >> "$s.mem"; sleep 5; done ) & mon=$!
cpu() { awk '/^cpu /{print $2+$3+$4+$7+$8+$9, $2+$3+$4+$5+$6+$7+$8+$9}' /proc/stat; }
read b0 t0 <<< "$(cpu)"; start=$(date +%s)
"$@"; rc=$?
end=$(date +%s); read b1 t1 <<< "$(cpu)"; kill $mon
printf '{"label":"%s","seconds":%d,"peakMemMB":%d,"avgCpuPct":%d,"cores":%d,"exit":%d}\n' "$label" $((end-start)) "$(sort -n "$s.mem" | tail -1)" $((100*(b1-b0)/(t1-t0))) "$(nproc)" $rc | tee "$s.json"
exit $rc
