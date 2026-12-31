"""Dicionário do jogo em inglês -> Content/Dados/ingles.json. Uso: python Ferramentas/ingles.py
Chave: a frase que o jogo escreve. # é qualquer número, * é um trecho traduzido à parte (as marcas ficam na mesma ordem nos dois lados).
Frases separadas por três espaços ou mais são traduzidas uma a uma. Confere o que sobrou sem tradução no código e nos dados."""
import glob, json, os, re, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

T = r'''
Cabine|Cockpit
Atrás|Chase
Asa|Wing
Passagem|Flyby
Órbita|Orbit
Torre|Tower
Original|Original
Branco|White
Grafite|Graphite
Vermelho|Red
Azul|Blue
Verde|Green
Amarelo|Yellow
Laranja|Orange
Branca|White
Amarela|Yellow
Vermelha|Red
Calmo|Calm
Brisa|Breeze
Forte|Strong
Vendaval|Gale
Aviação geral|General aviation
Planadores|Gliders
Executivos e transporte|Business and transport
Linha aérea|Airliners
Militares|Military
Helicópteros|Helicopters
Ficção|Fiction
Segure R para subir; solte e ele fica parado no ar|Hold R to climb; let go and it hovers in place
R liga o guincho; puxe com S aos # kt|R starts the winch; pull up with S at # kt
R acelera; puxe com S aos # kt|R opens the throttle; pull up with S at # kt
Chegue devagar e segure F para descer|Come in slowly and hold F to descend
Siga a guia, puxe de leve com S perto do chão e freie com Espaço|Follow the guide, ease back with S near the ground and brake with Space
Pouso completo. Tab volta ao hangar|Landing complete. Tab returns to the hangar
*: # pés por minuto|*: # feet per minute
Pouso suave|Smooth landing
Bom pouso|Good landing
Pouso duro|Hard landing
alto, desça|high, descend
baixo, suba|low, climb
na rampa|on glide path
pista à direita|runway to the right
pista à esquerda|runway to the left
Cabo solto, bom voo|Cable released, enjoy the flight
Freando até ficar parado no ar|Slowing down to a hover
Esta aeronave não paira|This aircraft cannot hover
Pairando: R sobe, F desce|Hovering: R climbs, F descends
Voo à frente|Forward flight
Direcional →|D-pad →
Direcional ←|D-pad ←
Direcional ↑|D-pad ↑
Direcional ↓|D-pad ↓
View + Direcional ↑|View + D-pad ↑
Copiloto voa e pousa|Copilot flies and lands
Piloto automático|Autopilot
Trem de pouso|Landing gear
O trem desta aeronave é fixo|This aircraft has fixed gear
Trem travado: a aeronave está no chão|Gear locked: the aircraft is on the ground
Baixando o trem|Gear coming down
Recolhendo o trem|Gear coming up
Baixar os flaps|Extend flaps
Recolher os flaps|Retract flaps
Freio aerodinâmico|Speedbrake
Freio aerodinâmico aberto|Speedbrake open
Freio aerodinâmico fechado|Speedbrake closed
Freio de estacionamento|Parking brake
Freio de estacionamento puxado|Parking brake set
Freio solto|Brake released
Pairar|Hover
Ligar e cortar o motor|Start and cut the engine
Motor ligado|Engine running
Motor cortado|Engine cut
Acelerar o tempo|Speed up time
Tempo #× mais rápido longe do chão|Time runs #× faster away from the ground
Tempo real|Real time
Trocar de câmera|Change camera
Olhar à frente|Look ahead
Mapa grande|Large map
Fumaça colorida|Colored smoke
Fumaça ligada|Smoke on
Fumaça desligada|Smoke off
Luzes do avião|Aircraft lights
Luzes acesas|Lights on
Luzes apagadas|Lights off
Faróis|Landing lights
Faróis ligados: acendem à noite e com o trem baixado|Landing lights armed: they come on at night with the gear down
Faróis desligados|Landing lights off
Esconder o painel|Hide the display
Foto|Photo
Foto em Imagens/Horizonte|Photo saved in Pictures/Horizonte
no menu|in menu
no hangar|in hangar
Trocar os efeitos visuais|Change the visual style
Força do vento|Wind strength
Vento: *|Wind: *
Visual: *|Visual style: *
Câmera: *|Camera: *
Trocar de aeronave|Change aircraft
Voltar ao hangar|Back to the hangar
Recomeçar|Restart
Esta aeronave não tem flaps|This aircraft has no flaps
Flaps|Flaps
Flaps #%|Flaps #%
Destino apagado|Destination cleared
Destino: *|Destination: *
Escolha um destino no mapa (M) ou no menu|Choose a destination on the map (M) or in the menu
Rota: *|Route: *
Rumo fixo|Fixed heading
ESTOL|STALL
TREM|GEAR
SUBA|PULL UP
VELOCIDADE|SPEED
Suba! Suba!|Pull up! Pull up!
Velocidade|Speed
quinhentos|five hundred
cem|one hundred
cinquenta|fifty
quarenta|forty
trinta|thirty
vinte|twenty
dez|ten
Mach 1: barreira do som rompida|Mach 1: sound barrier broken
Abaixo de Mach 1|Below Mach 1
Minimizar|Minimize
Maximizar ou restaurar|Maximize or restore
Fechar|Close
Versão # pronta: instale pelo menu (Esc)|Version # ready: install it from the menu (Esc)
Versão # disponível: baixe pelo menu (Esc)|Version # available: download it from the menu (Esc)
Baixe o trem com G|Lower the gear with G
Aurora boreal no céu|Northern lights in the sky
Aurora austral no céu|Southern lights in the sky
Voo|Flight
Clima e hora|Weather and time
Gráficos|Graphics
Comandos|Controls
Opções|Options
Aeronave|Aircraft
Desafios|Challenges
Idioma|Language
Não|No
Sim|Yes
Nenhum|None
Continuar|Continue
Voar|Fly
Assumir o comando|Take the controls
Passar ao copiloto|Hand over to the copilot
Começar|Start
Na pista|On the runway
Na final|On final approach
No ar|In the air
Aeroporto de partida|Departure airport
Destino|Destination
Belezas naturais|Natural wonders
Escolher|Choose
Voar até lá|Fly there
Baixar versão # (# GB)|Download version # (# GB)
Instalar # e reiniciar|Install # and restart
Conferindo #|Checking #
Baixando #: #%|Downloading #: #%
Sair do jogo|Quit game
Tempo|Weather
Hora do dia|Time of day
Vento|Wind
Qualidade gráfica|Graphics quality
Baixa|Low
Média|Medium
Alta|High
Ultra|Ultra
Pacote de efeitos visuais|Visual style
Nitidez|Sharpness
Suave|Soft
Normal|Normal
Limite de quadros|Frame limit
Livre|Unlimited
Janela|Window
Tela cheia|Full screen
Mostrar quadros por segundo|Show frames per second
Mostrar|Show
Teclado e mouse|Keyboard and mouse
Controle|Controller
Unidades|Units
Aviação (kt, ft)|Aviation (kt, ft)
Métricas (km/h, m)|Metric (km/h, m)
Câmera|Camera
Câmera de trás|Chase camera
Acompanha a inclinação|Follows the bank
Nivelada|Level
Volume|Volume
Mudo|Mute
Baixo|Low
Médio|Medium
Alto|High
Máximo|Maximum
Avisos falados|Spoken callouts
Vibração do controle|Controller vibration
Inverter o nariz (W sobe)|Invert pitch (W climbs)
Mostrar o painel de voo|Show the flight display
Pintura|Paint
Acabamento|Finish
De fábrica|Factory
Brilhante|Gloss
Acetinado|Satin
Fosco|Matte
Metálico|Metallic
Cromado|Chrome
Combustível|Fuel
Carga|Payload
Vazia|Empty
Metade|Half
Cheia|Full
Força do motor|Engine power
Cor da fumaça|Smoke color
Cruzeiro|Cruise
Teto|Ceiling
Envergadura|Wingspan
Comprimento|Length
Peso|Weight
Sai do chão|Takeoff
na vertical|vertical
# de #|# of #
antes: *|previous: *
depois: *|next: *
Setas|Arrows
trocar|change
Enter|Enter
decolar|take off
pousar|land
Espaço|Space
já voando|start in the air
visual|style
Mouse|Mouse
girar|rotate
menu|menu
Direcional|D-pad
Analógico direito|Right stick
Start|Start
Coletivo|Collective
Potência|Throttle
cortada|cut
pós-combustor|afterburner
Trem|Gear
fixo|fixed
baixado|down
recolhido|up
em curso|moving
Força G|G-force
Reverso|Reverse
aberto|open
Freio|Brake
aerodinâmico|speedbrake
travado|parked
ligado|on
tempo #×|time #×
Mapa|Map
Clique num aeroporto para marcar o destino|Click an airport to set the destination
Analógico direito move.  View fecha.|Right stick moves.  View closes.
Arraste para mover.  Roda aproxima.  M fecha.|Drag to move.  Wheel zooms.  M closes.
Menu|Menu
Voo em pausa|Flight paused
Analógico esq.|Left stick
Nariz e inclinação|Pitch and bank
Analógico dir.|Right stick
Olhar em volta|Look around
Mais e menos potência|Throttle up and down
Leme e direção no chão|Rudder and ground steering
Freios|Brakes
Abrir o menu|Open the menu
Nariz desce e sobe|Nose down and up
Inclinar para os lados|Bank left and right
# a #|# to #
Câmera direta|Pick a camera
Roda|Wheel
Aproximar|Zoom
Com o piloto automático ligado: direcional ↑ ↓ muda a altitude, LB e RB o rumo, LT e RT a velocidade.|With the autopilot on: D-pad ↑ ↓ changes altitude, LB and RB heading, LT and RT speed.
X segue até o destino e L3 pousa. Mover o analógico com força devolve o comando a você.|X flies to the destination and L3 lands. A firm push on the stick gives you back control.
Com o piloto automático ligado: as setas mudam altitude e rumo, R e F a velocidade.|With the autopilot on: the arrows change altitude and heading, R and F the speed.
Segurar W, A, S ou D devolve o comando a você. No mapa: arraste, use a roda e clique no destino.|Holding W, A, S or D gives you back control. On the map: drag, use the wheel and click a destination.
No helicóptero: W inclina e acelera, soltar mantém a altura, R sobe, F desce e H para no ar.|In helicopters: W tilts and speeds up, letting go holds altitude, R climbs, F descends, H hovers.
Imagens: Sentinel-2 cloudless, por EOX IT Services GmbH (dados Copernicus Sentinel modificados).|Imagery: Sentinel-2 cloudless, by EOX IT Services GmbH (modified Copernicus Sentinel data).
Relevo: Terrain Tiles na AWS. Ruas, prédios e monumentos: © colaboradores do OpenStreetMap (ODbL).|Terrain: Terrain Tiles on AWS. Streets, buildings and landmarks: © OpenStreetMap contributors (ODbL).
Vegetação: biomas do RESOLVE Ecoregions 2017 (CC BY 4.0), ecoregions.world.|Vegetation: biomes from RESOLVE Ecoregions 2017 (CC BY 4.0), ecoregions.world.
Feito com a Unreal Engine.|Made with Unreal Engine.
Peso # kg|Weight # kg
Estol # kt|Stall # kt
Decola com # kt|Takes off at # kt
Primeira vez? Comece pelo Primeiro voo: em dois minutos você decola.|First time here? Start with First flight: you will be airborne in two minutes.
LB e RB trocam de aba.  Direcional escolhe.  A confirma.  B volta ao voo.|LB and RB switch tabs.  D-pad selects.  A confirms.  B returns to the flight.
Q e E trocam de aba.  Setas ou mouse escolhem.  Enter confirma.  Esc volta.|Q and E switch tabs.  Arrows or mouse select.  Enter confirms.  Esc goes back.
ROTOR|ROTOR
GIRO|RPM
COLETIVO|COLLECTIVE
POTÊNCIA|THROTTLE
Comb.|Fuel
sem limite|unlimited
Freio aerod.|Speedbrake
Mach|Mach
Casco|Skin
Piloto|Pilot
automático|autopilot
copiloto|copilot
NÓS|KNOTS
ALTITUDE|ALTITUDE
CURVA|BANK
SUBIDA|CLIMB
FORÇA G|G-FORCE
FREIO AER.|SPEEDBRAKE
ROTAÇÃO|RPM
COMBUSTÍVEL|FUEL
# quadros por segundo|# frames per second
Carregando o terreno...|Loading terrain...
Você bateu. Recomeçando...|You crashed. Restarting...
O piloto automático só liga no ar|The autopilot only works in the air
Piloto automático ligado: setas mudam rumo e altitude|Autopilot on: arrows change heading and altitude
Você está no comando|You have control
Nenhuma pista por perto serve para esta aeronave|No runway nearby is long enough for this aircraft
O copiloto assume: *|Copilot has control: *
Sem altura para chegar à pista|Not enough height to reach the runway
Arremetendo|Going around
Copiloto decolando: *|Copilot taking off: *
Copiloto a caminho: *|Copilot en route: *
Copiloto na final: *|Copilot on final: *
Copiloto freando: *|Copilot braking: *
Piloto automático: rota #°, *|Autopilot: route #°, *
Piloto automático: rumo #°, *|Autopilot: heading #°, *
rumo #°|heading #°
Primeiro voo|First flight
Cessna 172, Rio de Janeiro|Cessna 172, Rio de Janeiro
O jogo ensina a decolar, curvar e nivelar sobre a Baía de Guanabara.|The game teaches you to take off, turn and level out over Guanabara Bay.
Ponte aérea|City shuttle
A320neo, Santos Dumont|A320neo, Santos Dumont
Pista de 1.300 metros com água nas duas pontas. Pouse suave e freie logo.|A 1,300-meter runway with water at both ends. Touch down gently and brake early.
Anéis do Rio|Rings of Rio
Extra 300, Copacabana e Cristo|Extra 300, Copacabana and Christ statue
Nove anéis do Pão de Açúcar ao Corcovado. O relógio não para.|Nine rings from Sugarloaf to Corcovado. The clock never stops.
Mach 10|Mach 10
Darkstar, 24 km de altura|Darkstar, 24 km up
Você já está a Mach 2,5. Suba aos poucos até 33 km e passe de Mach 10.|You start at Mach 2.5. Climb gradually to 33 km and go past Mach 10.
Vale de Paro|Paro Valley
King Air 350, Butão|King Air 350, Bhutan
Pista a 2.245 metros de altitude, entre montanhas de 5 mil.|A runway 2,245 meters above sea level, between 5,000-meter peaks.
Vento da Madeira|Madeira winds
Embraer E195-E2, Funchal|Embraer E195-E2, Funchal
Vento forte de través numa pista à beira do mar.|A strong crosswind on a runway by the sea.
Só com o sol|Sun power only
Planador ASK 21, São José dos Campos|ASK 21 glider, São José dos Campos
Sem motor. Ache as térmicas, gire dentro delas e ganhe 600 metros.|No engine. Find the thermals, circle inside them and gain 600 meters.
Pouso de precisão|Precision landing
H125 Esquilo, Lagoa|H125 Écureuil, Rio's lagoon
Leve o helicóptero até o anel no chão e toque dentro dele, quase parado.|Fly the helicopter to the ring on the ground and touch down inside it, almost at a standstill.
Os 220 metros|The 220 meters
14-Bis, Paris|14-Bis, Paris
Repita o voo de Santos Dumont de 1906: 220 metros sem tocar o chão.|Repeat Santos Dumont's 1906 flight: 220 meters without touching the ground.
Este desafio não está disponível|This challenge is not available
(Backspace repete, Esc abre o menu)|(Backspace retries, Esc opens the menu)
# de # estrelas|# of # stars
Não foi desta vez|Not this time
Segure R até a potência chegar a 100%|Hold R until the throttle reaches 100%
Alinhe com Q e E. Passe de 55 nós|Stay lined up with Q and E. Go past 55 knots
Puxe S de leve até sair do chão|Pull S gently until you lift off
Suba até 300 metros|Climb to 300 meters
Incline com D e vire 90° à direita|Bank with D and turn 90° to the right
Nivele as asas com A e solte: o avião segue reto sozinho|Level the wings with A and let go: the plane flies straight on its own
Aperte C para trocar de câmera|Press C to change the camera
Aperte V e veja o copiloto pousar para você|Press V and watch the copilot land for you
Aula completa|Lesson complete
Pouse e pare na pista de *, a # km|Land and stop on the runway at *, # km away
Toque a # pés por minuto, a # m do eixo|Touchdown at # feet per minute, # m off the centerline
O toque foi fora da pista|You touched down off the runway
Circuito em *|Course finished in *
Anel # de #|Ring # of #
Mach # de #|Mach # of #
acelere nivelado|fly level and accelerate
suba|climb
desça um pouco|descend a little
nivele|level off
Mach 10 em *|Mach 10 in *
Ganho # de # m|Gained # of # m
Ganho -# de # m|Gained -# of # m
ar # m/s|air # m/s
ar -# m/s|air -# m/s
na térmica: gire aqui|in the thermal: circle here
térmica a # m, *|thermal in # m, *
à frente|ahead
à direita|to the right
à esquerda|to the left
600 metros ganhos em *|600 meters gained in *
Você voltou ao chão antes dos 600 metros|You were back on the ground before gaining 600 meters
Alvo a # m|Target in # m
# m de altura|# m above ground
Desça devagar com F, dentro do anel|Descend slowly with F, inside the ring
Tocou a # m do centro|Touched down # m from the center
Fora do anel por # m: decole com R e tente de novo|Missed the ring by # m: lift off with R and try again
No ar há # de # m|Airborne for # of # m
Segure R, espere 37 km/h e puxe S de leve|Hold R, wait for 37 km/h and pull S gently
Recorde de 12 de novembro de 1906 repetido|You matched the record of November 12, 1906
Você bateu|You crashed
Natural|Natural
Cinema|Cinema
Vívido|Vivid
Névoa dourada|Golden haze
Tempestade|Storm
Noite neon|Neon night
Luar|Moonlight
Desenho|Cartoon
Do visual|From the style
Agora|Now
Amanhecer|Dawn
Manhã|Morning
Tarde|Afternoon
Pôr do sol|Sunset
Crepúsculo|Dusk
Noite|Night
Madrugada|Late night
Céu limpo|Clear sky
Poucas nuvens|Few clouds
Nublado|Overcast
Chuva|Rain
Nevoeiro|Fog
'''
# fichas das aeronaves: era e descrição
T += r'''
Brasil, 2003|Brazil, 2003
Turboélice de ataque da Embraer, o avião da Esquadrilha da Fumaça.|Embraer's light attack turboprop, flown by Brazil's Smoke Squadron.
Europa, 2015|Europe, 2015
O cavalo de batalha da ponte aérea.|The workhorse of short-haul travel.
Europa, 2007|Europe, 2007
Dois andares, 575 toneladas: o maior avião de passageiros do mundo.|Two decks, 575 tonnes: the largest passenger aircraft in the world.
Alemanha, 2020|Germany, 2020
Competição de 18 metros, planeio de 53:1. Finíssimo e rápido.|18-meter competition class, 53:1 glide ratio. Slender and fast.
Alemanha, 1979|Germany, 1979
O planador-escola do mundo. Guincho, térmicas e silêncio: 34 m à frente para cada metro perdido.|The world's training glider. Winch, thermals and silence: 34 m forward for every meter lost.
França/Itália, 2010|France/Italy, 2010
O turboélice que liga o interior do Brasil. Pista curta é com ele.|The turboprop that links Brazil's small towns. Short runways are its thing.
EUA, 2011|USA, 2011
A Rainha dos Céus, na última e maior versão.|The Queen of the Skies, in her last and largest version.
EUA, 2003|USA, 2003
Os maiores motores já postos em um avião comercial da sua época.|The largest engines fitted to any airliner of its time.
EUA, 2013|USA, 2013
Compósito, asas que arqueiam e 14 mil quilômetros de alcance.|Composite body, wings that flex and a range of 14,000 kilometers.
Batman|Batman
A nave do Cavaleiro das Trevas: a silhueta do morcego contra a Lua.|The Dark Knight's aircraft: the shape of a bat against the Moon.
Paris, 1906|Paris, 1906
Santos Dumont, Campo de Bagatelle. Voa a 40 km/h, com a "cauda" na frente. Sem vento, por favor.|Santos Dumont, Bagatelle field. Flies at 40 km/h with its "tail" in front. No wind, please.
EUA, 1996|USA, 1996
Cargueiro militar de quatro turboélices. Pousa em terra batida.|Military freighter with four turboprops. Lands on dirt strips.
EUA, 1956|USA, 1956
O avião mais produzido da história. Dócil, lento e perdoa erros: comece por ele.|The most produced aircraft in history. Docile, slow and forgiving: start here.
EUA, 1962|USA, 1962
Dois rotores em tandem que giram um contra o outro: sem rotor de cauda e muita força.|Two tandem rotors turning against each other: no tail rotor and plenty of power.
França/Reino Unido, 1976|France/United Kingdom, 1976
Mach 2 a 18 mil metros. O nariz baixa para pousar.|Mach 2 at 18,000 meters. The nose droops for landing.
EUA, 1938|USA, 1938
Lona, tubos e 65 cavalos. Bequilha na cauda: use os pedais no pouso.|Fabric, tubes and 65 horsepower. It is a taildragger: use the pedals on landing.
Top Gun: Maverick|Top Gun: Maverick
O hipersônico do filme. Turbinas até Mach 3, scramjet até Mach 10. Feche a altitude em 110 mil pés e empurre.|The hypersonic jet from the movie. Turbines to Mach 3, scramjet to Mach 10. Hold 110,000 feet and push.
Brasil, 2019|Brazil, 2019
O "Lucro" de São José dos Campos: silencioso e econômico.|The "Profit Hunter" from São José dos Campos: quiet and economical.
Alemanha, 1988|Germany, 1988
Acrobacia pura: 10 G para cima ou para baixo e 400 graus por segundo de rolagem.|Pure aerobatics: 10 G up or down and a roll rate of 400 degrees per second.
EUA, 1974|USA, 1974
Asas que varrem sozinhas com a velocidade. O clássico do primeiro "Top Gun".|Wings that sweep by themselves with speed. The classic from the first "Top Gun".
EUA, 1978|USA, 1978
Instável por projeto, voa por computador e puxa 9 G sustentados.|Unstable by design, flown by computer and able to pull a sustained 9 G.
EUA, 1999|USA, 1999
O caça de porta-aviões de "Maverick". Trem feito para pancada.|The carrier fighter from "Maverick". Landing gear built to take a beating.
EUA, 2005|USA, 2005
Furtivo, empuxo vetorado e supercruzeiro: rápido até sem pós-combustor.|Stealth, vectored thrust and supercruise: fast even without the afterburner.
Star Wars|Star Wars
O cargueiro de Han Solo. Faz o percurso de Kessel em menos de 12 parsecs; aqui, atravessa o Atlântico.|Han Solo's freighter. It made the Kessel Run in less than 12 parsecs; here it crosses the Atlantic.
Quarteto Fantástico|Fantastic Four
O carro voador de Reed Richards: quatro lugares, nenhum combustível, paira onde quiser.|Reed Richards' flying car: four seats, no fuel, hovers anywhere.
Suécia/Brasil, 2020|Sweden/Brazil, 2020
O caça novo da FAB: delta com canards, decola em 500 m de rodovia.|The Brazilian Air Force's new fighter: a delta with canards that takes off from 500 m of highway.
Airbus H125 Esquilo|Airbus H125 Écureuil
França, 1977|France, 1977
O helicóptero da polícia, do resgate e da TV no Brasil. Já pousou no topo do Everest.|The helicopter of police, rescue and TV crews in Brazil. It has landed on top of Everest.
EUA, 1990|USA, 1990
Bimotor executivo robusto: sobe rápido e pousa em pistas de fazenda.|A rugged business twin: climbs fast and lands on farm strips.
Águia de Fogo (Airwolf)|Airwolf
Série de TV, 1984|TV series, 1984
O helicóptero supersônico da TV. Aperte o turbo e ele passa de 550 km/h.|TV's supersonic helicopter. Hit the turbo and it tops 550 km/h.
EUA, 1944|USA, 1944
Motor Merlin, alumínio polido e muito torque na decolagem.|Merlin engine, polished aluminum and plenty of torque on takeoff.
Brasil, 2009|Brazil, 2009
O jato leve mais vendido do mundo, feito em Gavião Peixoto.|The world's best-selling light jet, designed in Brazil by Embraer.
Os Vingadores|The Avengers
Transporte da S.H.I.E.L.D.: decola na vertical, voa supersônico.|S.H.I.E.L.D. transport: takes off vertically, flies supersonic.
EUA, 1992|USA, 1992
Helicóptero leve a pistão, ótimo para aprender a pairar.|A light piston helicopter, great for learning to hover.
EUA, 1966|USA, 1966
Mach 3,3 na borda do espaço. Nenhum míssil jamais o alcançou.|Mach 3.3 at the edge of space. No missile ever caught it.
EUA, 1979|USA, 1979
Helicóptero de transporte tático, o H-60L da FAB na Amazônia.|A tactical transport helicopter, flown in the Amazon by the Brazilian Air Force as the H-60L.
O caça da Aliança Rebelde. Repulsores para pairar e asas que abrem em X (tecla G sem trem no ar).|The Rebel Alliance fighter. Repulsors to hover and wings that open into an X (press G in the air).
'''
# belezas naturais que mudam de nome
T += r'''
Cataratas do Iguaçu|Iguazu Falls
Encontro das Águas, Manaus|Meeting of Waters, Manaus
Rio Amazonas, Óbidos|Amazon River, Óbidos
Atol das Rocas|Rocas Atoll
Cânion Itaimbezinho|Itaimbezinho Canyon
Monte Roraima|Mount Roraima
Salto Ángel|Angel Falls
Cachoeira Kaieteur|Kaieteur Falls
Aconcágua|Aconcagua
Monte Fitz Roy|Mount Fitz Roy
Geleira Perito Moreno|Perito Moreno Glacier
Grande Buraco Azul, Belize|Great Blue Hole, Belize
Cataratas do Niágara|Niagara Falls
Vulcões do Havaí|Hawaii Volcanoes
Vatnajökull, Islândia|Vatnajökull, Iceland
Vesúvio|Vesuvius
Cataratas Vitória|Victoria Falls
Montanha da Mesa|Table Mountain
Dunas de Sossusvlei|Sossusvlei Dunes
Olho do Saara|Eye of the Sahara
Monte Fuji|Mount Fuji
Baía de Ha Long|Ha Long Bay
Capadócia|Cappadocia
Grande Barreira de Coral|Great Barrier Reef
Aoraki, Monte Cook|Aoraki / Mount Cook
Aurora boreal, Tromsø|Northern lights, Tromsø
Aurora boreal, Islândia|Northern lights, Iceland
Aurora austral, Antártida|Southern lights, Antarctica
'''
CIDADES = {'Cidade do México': 'Mexico City', 'Nova York': 'New York', 'São Francisco': 'San Francisco', 'Lisboa': 'Lisbon', 'Madri': 'Madrid', 'Londres': 'London', 'Zurique': 'Zurich', 'Roma': 'Rome',
           'Atenas': 'Athens', 'Istambul': 'Istanbul', 'Cidade do Cabo': 'Cape Town', 'Katmandu': 'Kathmandu', 'Bangcoc': 'Bangkok', 'Singapura': 'Singapore', 'Xangai': 'Shanghai', 'Tóquio': 'Tokyo'}

pares = [tuple(l.split('|')) for l in T.split('\n') if l]
aero = json.load(open('Content/Dados/mapa/aeroportos.json', encoding='utf8'))['lista']
for a in aero:
    if a[1] in CIDADES:
        for fim in ('', ' #'): pares.append((f'{a[1]} {a[0]}{fim}', f'{CIDADES[a[1]]} {a[0]}{fim}'))

ruim = [p for p in pares if len(p) != 2 or re.findall('[#*]', p[0]) != re.findall('[#*]', p[1])]
chaves = [p[0] for p in pares]; ruim += [k for k in set(chaves) if chaves.count(k) > 1]
norm = lambda s: re.sub(r'\d+(?:[.,]\d+)*', '#', s)
tem = {norm(k) for k in chaves}
# tudo o que os dados mostram tem de estar no dicionário; nomes próprios passam se não tiverem cara de português
for f in glob.glob('Dados/aeronaves/*.json'):
    j = json.load(open(f, encoding='utf8')); ruim += [j[k] for k in ('era', 'desc') if norm(j[k]) not in tem]
sobra = [x[0] for x in json.load(open('Content/Dados/mapa/belezas.json', encoding='utf8'))['lugares'] if x[0] not in tem]
print('belezas com o mesmo nome:', '; '.join(sobra))
if ruim: sys.exit(f'RUIM: {ruim}')
json.dump(pares, open('Content/Dados/ingles.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
print(len(pares), 'frases')
