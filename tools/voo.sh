# bash tools/voo.sh [ids] : voo automático de cada aeronave, resumo legível
LOG=1 ONLY=$1 timeout 290 node --test --test-reporter=tap tools/fleet.test.mjs 2>&1 | grep -E "^# +[a-z]|^not ok|^ok|error:|^# (tests|pass|fail)" | cut -c1-230
