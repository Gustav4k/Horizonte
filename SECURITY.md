# Segurança

## Como avisar sobre um problema

Use o canal privado: **[relatar uma vulnerabilidade](https://github.com/Gustav4k/Horizonte/security/advisories/new)**. Só quem cuida do projeto lê. Não abra uma issue pública para isso.

Conte a versão do jogo, o que acontece e como repetir. O projeto é feito por uma pessoa: não há prazo garantido de resposta nem recompensa.

Recebem correção a versão 2.x mais recente e a 1.2.x (leve).

## Como o jogo se atualiza

As duas versões leem o arquivo [`latest.yml`](https://github.com/Gustav4k/Horizonte/releases/latest/download/latest.yml) da release mais recente, por HTTPS. Ele traz o número da versão, o nome, o tamanho e o **SHA-512** do instalador.

| | Baixa sozinho? | Confere antes de instalar |
|---|---|---|
| 2.0.1 em diante | não, só quando você pede no menu | tamanho e SHA-512; se algo não bate, apaga o arquivo e não instala |
| **2.0.0** | não, só quando você pede no menu | **só o tamanho** |
| 1.x (leve) | correções da 1.x sim; a 2.x só quando você pede (a partir da 1.2.0) | SHA-512, pela biblioteca electron-updater |

Quem está na 2.0.0 pode atualizar baixando o instalador pela página de releases e conferindo o SHA-256, como abaixo.

## O que o jogo acessa na internet

- `github.com`: versão nova e instalador
- `s3.amazonaws.com`: relevo
- `tiles.maps.eox.at`: imagens de satélite

Os servidores de mapa recebem os pedidos dos pedaços do mapa por onde você voa e, como em qualquer acesso, o seu IP. O jogo não tem conta, anúncio nem telemetria própria.

## Conferir o que você baixou

Cada release mostra o SHA-256 do instalador. No PowerShell, na pasta do arquivo:

```powershell
Get-FileHash .\Horizonte-Instalador-*.exe
```

O resultado precisa ser igual ao da página da release.

## Limites conhecidos

- **O instalador não tem assinatura digital.** O Windows mostra "editor desconhecido", e nada além do endereço de download prova quem o publicou.
- O SHA-512 fica na mesma release que o instalador. Ele pega arquivo corrompido ou trocado no caminho, mas **não protege se a conta do GitHub for invadida**. Só uma assinatura digital resolveria isso.
- O jogo instala só para o seu usuário e não pede administrador, salvo para o componente Visual C++ da Microsoft, se faltar.
