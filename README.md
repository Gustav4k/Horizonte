<div align="center">

# Horizon

**Simulador de voo no planeta real, para Windows, grátis, em português e inglês.**

[Read this in English](README.en.md)

![Voo sobre o Rio de Janeiro](docs/img/voo.webp)

[![Testes](https://github.com/Gustav4k/Horizonte/actions/workflows/ci.yml/badge.svg)](https://github.com/Gustav4k/Horizonte/actions/workflows/ci.yml)
[![Versão](https://img.shields.io/github/v/release/Gustav4k/Horizonte?label=vers%C3%A3o)](https://github.com/Gustav4k/Horizonte/releases/latest)

[**Baixar a 2.0.5**](https://github.com/Gustav4k/Horizonte/releases/tag/v2.0.5) (1,70 GB) · [**Baixar a versão leve**](https://github.com/Gustav4k/Horizonte/releases/tag/v1.2.0) (148 MB) · [Página do jogo](https://gustav4k.github.io/Horizonte/)

</div>

Escolha uma de 36 aeronaves, do 14-Bis ao SR-71, e voe para qualquer lugar da Terra. O relevo e as imagens de satélite são reais, e o jogo ensina a decolar em dois minutos.

## Qual versão baixar

| | **2.0.5 · atual** | **1.2.0 · leve** |
|---|---|---|
| Feita em | Unreal Engine 5.8 | three.js e Electron |
| Download | 1,70 GB | 148 MB |
| Para quem | tem placa de vídeo dedicada | quer experimentar rápido ou tem um PC mais simples |
| Idiomas | português e inglês | português |
| Situação | recebe as novidades | recebe só correções |
| Código | [`unreal/`](unreal) | `src/`, `app/` e `main.cjs` |

Dá para ter as duas instaladas, em pastas separadas. Só quando você aceita a atualização para a 2.0.0 **dentro da leve** é que uma entra no lugar da outra.

O instalador não tem assinatura digital, então o Windows pode mostrar "O Windows protegeu o computador". Clique em **Mais informações** e em **Executar assim mesmo**, só se você baixou daqui.

## O que tem

- **36 aeronaves:** aviões pequenos, planadores, jatos comerciais, caças, helicópteros e naves do cinema, com pintura, carga e motor ajustáveis
- **O planeta inteiro:** relevo e satélite reais, aeroportos do mundo todo e monumentos em 3D
- **Aeroportos com traçado real** na 2.0.0, como Guarulhos, Galeão, Santos Dumont e JFK
- **Cockpit** com instrumentos que funcionam e câmeras externas
- **Dia, noite e tempo:** fuso de cada lugar, lua, nuvens, chuva, neve e tempestade com raios
- **Copiloto e piloto automático** que fazem a viagem toda, do táxi ao pouso, se você quiser
- **Português e inglês** desde a 2.0.4: menus, avisos, instrumentos, etiquetas da cabine e voz. Troque na aba **Idioma** do menu
- **Desafios:** pouso no Santos Dumont, anéis pelo Rio, Mach 10 no Darkstar, os 220 metros do 14-Bis
- **Teclado ou controle:** Xbox nas duas versões; PlayStation e Nintendo com botões próprios na leve

| | |
|---|---|
| ![Cataratas do Iguaçu](docs/img/iguacu.jpg) | ![Aeroporto do Galeão](docs/img/galeao.jpg) |
| ![Cockpit do F-22 chegando ao Rio](docs/img/cockpit.jpg) | ![Estrondo sônico](docs/img/estrondo.jpg) |

As imagens são da 2.0.0, tiradas do próprio jogo.

## Primeiro voo

Abra **Desafios > Primeiro voo**. O jogo mostra na tela cada tecla, na hora de usar. Para ir direto:

| Tecla | O que faz |
|---|---|
| **R** / **F** | mais e menos potência |
| **S** / **W** | nariz sobe e desce |
| **A** / **D** | inclina para os lados |
| **Q** / **E** | leme e direção no chão |
| **C** | troca a câmera |
| **V** | o copiloto assume |
| **Esc** | menu, com todos os comandos |

## Requisitos

Windows 10 ou 11 de 64 bits.

| | 2.0.0 | Leve |
|---|---|---|
| Placa de vídeo | dedicada, com DirectX 12 e 8 GB (a única testada) | com WebGL 2 |
| Espaço em disco | cerca de 2 GB para instalar, mais o download | cerca de 400 MB, mais até 2 GB de mapas guardados |
| Internet | para o relevo e as imagens fora do Rio | para o relevo e as imagens |

**Desempenho medido** num Ryzen 5 5600XT com Radeon RX 7600 de 8 GB e 16 GB de memória, a 1920 × 1080: a 2.0.0 ficou entre 74 e 131 quadros por segundo, conforme o lugar e o tempo. A leve, na qualidade Médio, ficou acima de 120. Não testamos outras placas; se testar na sua, [conte como foi](https://github.com/Gustav4k/Horizonte/issues/new/choose).

**Sem internet**, o jogo usa o que já foi baixado, e os lugares novos ficam com bem menos detalhe. A leve avisa na tela quando isso acontece e tem um botão para tentar de novo na pausa.

## Rodar a partir do código

Versão leve, com [Node.js](https://nodejs.org) 22 ou mais novo:

```powershell
npm ci
```
```powershell
npm start
```

| Comando | O que faz |
|---|---|
| `npm test` | testes de física, rotas, frota, som, fusos e relevo |
| `npm run fumaca` | abre o jogo de verdade, no mudo, voa e derruba a internet para ver se ele se recupera |
| `npm run dist` | gera o instalador em `release/` |

O three.js vai empacotado no jogo, em versão fixa: nada de código é baixado durante o uso. A versão Unreal tem instruções próprias em [`unreal/README.md`](unreal/README.md).

## O que os testes automáticos cobrem

A cada envio à `main` e em cada pull request, o GitHub testa **só a versão leve**: roda os testes, abre o jogo sem placa de vídeo, voa e monta o aplicativo. O selo "Testes" fala dela.

A versão Unreal **não** é compilada nem testada lá, porque precisa do motor inteiro e de arquivos que não estão no repositório. Ela é testada no PC do autor antes de cada versão.

## Segurança

[SECURITY.md](SECURITY.md) explica como avisar em particular sobre uma falha, como o jogo se atualiza e como conferir o SHA-256 do que você baixou.

## Participar

[Conte um problema ou dê uma ideia](https://github.com/Gustav4k/Horizonte/issues/new/choose). O que mudou em cada versão está no [CHANGELOG](CHANGELOG.md), e o que ainda é plano, no [roteiro](alvo/PLANO.md).

## Licença

**Todos os direitos reservados.** Jogar é grátis e o código está aberto para leitura, mas copiar, modificar ou redistribuir exige autorização: veja [LICENSE](LICENSE). Mapas, dados e bibliotecas de terceiros seguem as próprias licenças, listadas em [CREDITOS.md](CREDITOS.md).

Projeto de fã, sem vínculo com fabricantes, estúdios, a Epic Games ou a Microsoft.
