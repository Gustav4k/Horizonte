#!/bin/bash
# paisagem.sh : regrava as plantas e a cena e fotografa a mata e a praia no vendaval -> Saved/mata, Saved/praia
cd "$(dirname "$0")/.."; [ "$1" = fotos ] || bash Ferramentas/ue.sh ${1:-malhas,materiais,cena} obj_Arv obj_Coq obj_Arb obj_Cap | grep -E "ERRO|rror|Trace|fim|Arvore|Coqueiro|Arbusto|Capim"
f() { EXTRA="-HzVento=${V:-24} -HzEm=$2 -HzFim=${FIM:-11} $E" bash Ferramentas/teste.sh -HzTeste r44; mkdir -p Saved/$1; cp Saved/Teste/f?.png Saved/$1/; }
f mata -5100/-1300/650/-60; f praia ${PRAIA:-2150/-850/45/-127}
