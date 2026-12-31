<div align="center">

# Horizonte

**A flight simulator on the real planet. Free, for Windows, in English and Portuguese.**

[Leia em português](README.md)

![Flight over Rio de Janeiro](docs/img/voo.webp)

[**Download 2.0.4**](https://github.com/Gustav4k/Horizonte/releases/tag/v2.0.4) (1.70 GB) · [**Download the light version**](https://github.com/Gustav4k/Horizonte/releases/tag/v1.2.0) (148 MB, in Portuguese) · [Game page](https://gustav4k.github.io/Horizonte/en/)

</div>

Pick one of 36 aircraft, from Santos-Dumont's 14-Bis to the SR-71, and fly anywhere on Earth. The terrain and satellite imagery are real, and the game teaches you to take off in two minutes.

## Which version to download

| | **2.0.4 · current** | **1.2.0 · light** |
|---|---|---|
| Built with | Unreal Engine 5.8 | three.js and Electron |
| Download | 1.70 GB | 148 MB |
| Best for | PCs with a dedicated graphics card | a quick try, or simpler PCs |
| Languages | English and Portuguese | Portuguese |
| Status | gets the new features | gets fixes only |
| Code | [`unreal/`](unreal) | `src/`, `app/` and `main.cjs` |

You can keep both installed, in separate folders. One replaces the other only if you accept the update to 2.x **inside the light version**.

The installer is not digitally signed, so Windows may show "Windows protected your PC". Click **More info** and then **Run anyway**, but only if you downloaded it from here.

## What's in it

- **36 aircraft:** light planes, gliders, airliners, fighters, helicopters and movie craft, with adjustable paint, payload and engine
- **The whole planet:** real terrain and satellite imagery, airports around the world and 3D landmarks
- **Airports with their real layouts**, such as Guarulhos, Galeão, Santos Dumont and JFK
- **Cockpits** with working instruments, plus outside cameras
- **Day, night and weather:** local time zones, the moon, auroras, clouds, rain, snow and thunderstorms
- **Copilot and autopilot** that can fly the whole trip, from taxi to landing
- **Challenges:** landing at Santos Dumont, rings over Rio, Mach 10 in the Darkstar, the 14-Bis's 220 meters
- **English and Portuguese:** menus, messages, instruments, cockpit labels and voice. Switch in the **Language** tab of the menu
- **Keyboard or Xbox controller**

| | |
|---|---|
| ![Iguazu Falls](docs/img/iguacu.jpg) | ![Galeão airport](docs/img/galeao.jpg) |
| ![F-22 cockpit over Rio](docs/img/cockpit-en.jpg) | ![Sonic boom](docs/img/estrondo.jpg) |

All images were captured in the game itself.

## First flight

Open **Challenges > First flight**. The game shows each key on screen, right when you need it. The essentials:

| Key | What it does |
|---|---|
| **R** / **F** | more and less throttle |
| **S** / **W** | nose up and down |
| **A** / **D** | bank left and right |
| **Q** / **E** | rudder, and steering on the ground |
| **C** | change the camera |
| **V** | the copilot takes over |
| **Esc** | menu, with every control |

## Requirements

64-bit Windows 10 or 11.

| | 2.0.4 | Light |
|---|---|---|
| Graphics card | dedicated, with DirectX 12 and 8 GB (the only setup tested) | with WebGL 2 |
| Disk space | about 2 GB to install, plus the download | about 400 MB, plus up to 2 GB of cached maps |
| Internet | for terrain and imagery outside Rio | for terrain and imagery |

**Measured performance** on a Ryzen 5 5600XT with an 8 GB Radeon RX 7600 and 16 GB of RAM, at 1920 × 1080: version 2.0.0 ran between 74 and 131 frames per second, depending on the place and the weather. No other graphics card has been tested; if you try yours, [tell us how it went](https://github.com/Gustav4k/Horizonte/issues/new/choose).

**Without internet**, the game uses what it has already downloaded, and new places show much less detail.

## More

- [Changelog](CHANGELOG.md), [security policy](SECURITY.md) and [credits](CREDITOS.md), in Portuguese
- [Report a problem or share an idea](https://github.com/Gustav4k/Horizonte/issues/new/choose), in English or Portuguese
- Building from source: `npm ci` and `npm start` for the light version (Node.js 22 or newer). The Unreal version has its own notes in [`unreal/README.md`](unreal/README.md)

## License

**All rights reserved.** The game is free to play and the code is open to read, but copying, modifying or redistributing it requires permission: see [LICENSE](LICENSE). Third-party maps, data and libraries follow their own licenses, listed in [CREDITOS.md](CREDITOS.md).

Fan project, not affiliated with any manufacturer, studio, Epic Games or Microsoft.
