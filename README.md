# toto-ki-toli

Toto Ki Toli (@totokitoli) ke videos ke liye asli sound effects.

## Naya sound kaise laayein

1. Upar **Actions** tab kholo.
2. **SFX download** chuno, phir **Run workflow** dabao.
3. Sound ke naam English mein likho, comma lagakar. Jaise: `pressure cooker whistle, car horn, dog bark`
4. 1-2 minute baad clips `sfx/` folder mein aa jayengi.

Khaali chhodoge to default list aayegi (door slam, car horn, boing, sneeze, whistle, train horn...).
Jo sound pehle se `sfx/` mein hai woh dobara download nahi hota. Badalna ho to pehle woh file delete karo.

## Sound kahan se aate hain

[Openverse](https://openverse.org) se, sirf CC0 / Public Domain. Har clip ka source `sfx/credits.json` mein hai.
Video mein lagane se pehle har clip ek baar sun lena.

## Apne computer par

Python 3.8+ aur ffmpeg chahiye: `python fetch_sfx.py "door slam" "car horn"`
