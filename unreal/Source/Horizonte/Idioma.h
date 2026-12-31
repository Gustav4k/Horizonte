#pragma once
#include "CoreMinimal.h"

/** O jogo escreve em português; no inglês cada frase é trocada na hora de desenhar, medir ou falar. Dicionário: Content/Dados/ingles.json (Ferramentas/ingles.py). */
namespace Idioma
{
	extern int32 Qual; // 0 português, 1 inglês
	FString T(const FString& S);
}
