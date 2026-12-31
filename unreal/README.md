# Horizonte na Unreal Engine 5.8

Código da versão 2.x: o jogo em C++ (`Source/`), a configuração (`Config/`) e os scripts que constroem o mundo (`Ferramentas/`).

**Este código sozinho não abre o jogo.** Os modelos, as texturas e os mapas somam cerca de 8 GB e não estão no GitHub. Por isso a versão 2.x não é compilada nos testes automáticos: eles cobrem a versão leve, na raiz.

| Arquivo | O que faz |
|---|---|
| `Source/Horizonte/Aviao.cpp` | aeronave, câmeras, cockpit, menu, HUD e testes |
| `Source/Horizonte/Piloto.cpp` | copiloto, piloto automático e desafios |
| `Source/Horizonte/Mundo.cpp` | planeta em pedaços, vegetação e colisão com o chão |
| `Source/Horizonte/Visuais.cpp`, `Som.cpp` | hora, clima, raios e som |
| `Source/Horizonte/Atualiza.h` | aviso e download de versão nova |
| `Source/Horizonte/Idioma.cpp` | tradução para o inglês; as frases ficam em `Ferramentas/ingles.py` |
| `Ferramentas/montar.py` | cria materiais e importa tudo no editor |
| `Ferramentas/teste.sh` | voa sozinho no mudo, tira fotos e mede quadros por segundo |
| `Ferramentas/empacota.sh` | gera o jogo e o instalador |

Os scripts esperam a Unreal 5.8 em `C:\Program Files\Epic Games\UE_5.8` e, no Windows, o Git Bash.

Licença e créditos: [LICENSE](../LICENSE) e [CREDITOS.md](../CREDITOS.md).
