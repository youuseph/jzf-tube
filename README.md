# JZF Tube

Nieoficjalny klient YouTube na jednostkę BMW iDrive 7 (MGU), instalowany z
[MGU Store](https://github.com/robertnisipeanu/mgu-store). Wydanie JZF G-Code.

**JZF Tube jest forkiem [RideTube](https://github.com/JustAnotherPU/ridetube)**
autorstwa JustAnotherPU (GPL-3.0-or-later). Cała funkcjonalność pochodzi z
RideTube; oryginalny opis jest w
[docs/README-RideTube-original.md](docs/README-RideTube-original.md).

> **Eksperymentalne i nieoficjalne.** JZF Tube nie jest powiązany z Google ani
> YouTube. Używasz na własne ryzyko i odpowiadasz za przestrzeganie regulaminu
> YouTube oraz prawa. Domyślnie obraz widać tylko na postoju; w czasie jazdy
> gra sam dźwięk.

## Czym różni się od RideTube

- nazwa i identyfikatory: aplikacja `jzf_tube`, usługa `jzf-tube-d` (obie mogą
  stać obok oryginału, nie nadpisują go),
- język polski w menu (zgłoszony też do RideTube),
- ikona w barwach JZF,
- **wysyłanie logów do autora jest wyłączone**: JZF Tube nie ma własnego
  serwera logów i niczego nie wysyła na serwer RideTube. Przycisk w menu
  odpowiada „Zgłaszanie logów jest na razie zamknięte".

Błędów JZF Tube nie zgłaszaj autorowi RideTube, tylko tutaj.

## Instalacja

W MGU Store: Settings → Add source → `youuseph/jzf-tube`, potem zainstaluj
JZF Tube. Wymagania jak w RideTube: iDrive 7, sklep z internetem (`mgu-uplink`),
`mgu-render`, `mgu-deploy`, `mgu-python`, `mgu-inputgate`, `jap-node22`.

## Budowa

Jak w oryginale (Docker, Node 22, Python 3.12, ffmpeg):

```sh
python3 kit/tools/build.py jzf_tube
(cd native/ytdec && make target)
(cd native/jzf-tube-d && MGU_STORE=<klon mgu-store> ./build.sh)
```

## Licencja

GPL-3.0-or-later ([LICENSE](LICENSE)). Copyright (c) 2026 JustAnotherPU
(RideTube); zmiany JZF Tube: JZF G-Code. Części innych autorów na ich
licencjach: [THIRD_PARTY_LICENSES](THIRD_PARTY_LICENSES).
