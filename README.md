# toto-ki-toli

Toto Ki Toli (@totokitoli) ke videos ke liye asli sound effects.

## Do tools milkar kaam karte hain

- **Openverse** ([openverse.org](https://openverse.org)): asli recordings laata hai, sirf CC0 / Public Domain.
- **Earshot** ([github.com/Leonxlnx/earshot](https://github.com/Leonxlnx/earshot), MIT): har recording ko sunkar number deta hai aur sabse sahi chunta hai. Asli recording na mile to khud sound banata hai.

Volume barabar karne ka tareeka (-3 dB peak) [openverse-sfx](https://github.com/Varnan-Tech/opendirectory/tree/main/skills/openverse-sfx) skill (MIT) se liya hai.

## Naya sound kaise laayein

**Aasan tareeka:** `sounds.txt` mein naya naam likho aur save (Commit) karo. Baaki apne aap ho jayega.

**Ya:** **Actions** → **SFX download** → **Run workflow**, sound ke naam English mein comma lagakar likho.
Jaise: `pressure cooker whistle, car horn, dog bark`

5-10 minute baad clips `sfx/` folder mein aa jayengi. Purani clip badalni ho to "Purani clip bhi badlo" par tick karo.

## Number ka matlab

`sfx/credits.json` mein har clip ka source aur `earshot_z` hai:
**3 se upar** = pakka sahi, **2 se 3** = theek, **2 se kam** = galat ho sakti hai, sunkar dekho.
Yeh machine ki raay hai. Video mein lagane se pehle clip ek baar khud sun lena.

## 3D title (Blender)

`titles.txt` mein title likho aur Commit karo. Ya **Actions** → **3D title (Blender)** → **Run workflow**. Kuch minute mein `titles/` folder mein paardarshi background wali `.webm` aa jayegi, jo video ke upar lagti hai.

[Blender](https://www.blender.org) free hai aur usse bane video kamai ke liye bhi laga sakte hain. Font: Baloo 2 (SIL Open Font License).

## Apne computer par

Python 3.8+ aur ffmpeg chahiye: `python fetch_sfx.py "door slam" "car horn"`
