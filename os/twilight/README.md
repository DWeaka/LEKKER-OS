# LEKKER changes to TWiLight Menu++

`lekker-twilight-v27.25.1.patch` = every source change behind the LEKKER OS builds of
`BOOT.NDS`, `main.srldr` and `dsimenu.srldr`.

- 🌑 Boots and fades through **black** instead of white
- 😎 Plays the springbok **wink sound** (`../boot/wink.wav`) during the boot intro
- 🎵 Theme **playlist**: `track1.wav … trackN.wav`, shuffled, **L / R** skip songs
- 🏷️ Shoulder labels read *Previous Song / Next Song* when a playlist is present

Rebuild:

```sh
git clone https://github.com/DS-Homebrew/TWiLightMenu && cd TWiLightMenu
git checkout v27.25.1
git apply ../lekker-twilight-v27.25.1.patch
cp ../../boot/wink.wav title/music/ && cp ../../boot/wink.wav title/music_bday/
make
```

License: **GPL-3.0**, same as [TWiLight Menu++](https://github.com/DS-Homebrew/TWiLightMenu).
