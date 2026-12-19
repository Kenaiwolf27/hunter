# theHunter — zistenia z reverzingu (build SHA256 26fa3b67...)  
  
## OVERENÉ — entity layout  
- Vtable zvierat: `0x00A68E14` (nový build; starý bol `0x00F58E14`)  
- `+0x0100` = váha (float)  
- `+0x0238` = pozícia X, `+0x023C` = Y (nadm. výška), `+0x0240` = Z  
- `+0x0D28` = stav (u32): 2=idle, 18=kennel — funguje len štandardný layout  
- `+0x1050`+ = komponent bloky ("CAnimal..." stringy), hlavička `38 00 00 10`  
- **Entita je ≥0x1F00 bajtov** — za 0x1400 sú ďalšie dáta (score, parožie, atď.)  
- Entity sú samostatné heap alokácie, NIE súvislé pole  
  
## OVERENÉ — z Ghidry  
- `FUN_0065a170` = SetState(entity, stav): `*(entity+0x1288)` = state objekt, `+8` = stav  
  - stavy z kódu: 0xB=harvest (čistí +0x1330 trophy), 0xE, 0xF  
  - volanie s EDX=0xB na adrese 0x65bd05  
- `FUN_0065b8f0` = reset/despawn entity (3 volajúci), EDI=entity base, polia do +0x1EAC  
- `FUN_0066f690` = serializácia; iteruje `param_1[0xB]..[0xC]` = vector entít, číta `entity+0x13D4` (ID), `entity+0x128C`  
- `FUN_00674ee0` = iteruje `param_1+0x30..+0x34` (zoznam manažérov)  
- `DAT_0138e608` = statický objekt (nie pointer!); `+0x58/+0x5C` = iterátory kontajnera  
  - kontajner je deque/list, NIE vector — elementy sú veľké objekty (matica+pozícia), pravdepodobne hráči/kamery, nie zvieratá  
- `DAT_0138e604` = pointer na objekt vtable `0x00F77644` (resource/texture mgr — "dds"/"DXT1" stringy)  
  
## MŔTVE CESTY — neoverovať znova  
- `+0x0068` = counter/timer, nie stav  
- `+0x00B0` = nekonzistentné  
- `+0x1288 → +0x08` = v našich entitách pointer (komponent kontajner), nie stav  
- `comp_at − 0x44`, `comp_at − 0x328` = pointer/šum  
- `+0x0CDC` = konštanta 3 vo všetkých stavoch  
- `0x00DDBC04` (z DAT_0138dffc) = kód/thunk, nie objekt  
- `0x00497E04` (z DAT_0138e608+0) = code pointer, RPM zlyhá  
- Kennel entity na (0,1) = len vynulovaná pozícia, nie despawn  
  
## OTVORENÉ  
- Entity list zvierat — `findptr` na živej entite hľadá pole pointerov  
- Stav posunutých entít (comp@ != 0x1050) — zatiaľ "?"  
- Score/trophy offset — hľadať v +0x1400..+0x1F00  
- Mapa stavov — doplniť z MOV EDX,imm pred CALL FUN_0065a170

## OVERENÉ (Ghidra, trvalé)  
- FUN_0065a170 = SetState: *(entity+0x1288)+8 = stav; 0xB=harvest, 0xE, 0xF špeciálne  
- FUN_0065b8f0 = reset/despawn entity; EDI=ECX=entity base; entita ≥0x1EB0 bajtov  
- FUN_0066f690 iteruje entity vector: param_1+0x2C=begin, +0x30=end (manager)  
- FUN_00674ee0 iteruje zoznam manažérov: param_1+0x30/+0x34  
- DAT_0138e608 = statický objekt (nie pointer); +0x58/+0x5C = deque iterátory (hráč/session, NIE zvieratá)  
- DAT_0138e604 = objekt vtable 0x00F77644 (texture/resource, NIE entity mgr)  
  
## MŔTVE CESTY (neoverovať znova)  
- findptr na entity base +0,+4,+8,+0x10,+0x20 → 0 zásahov (POZOR: kód neverifikovaný, najprv findptr 0x00F58E14)  
- entity+0x1288 → kontajner komponentov (CAnimalGroupChase atď.), NIE state objekt; +8 = pointer  
- entity+0x128C → CAnimalLookAtComponent  
- +0x0CDC = konštanta 3 vo všetkých stavoch  
- +0x0D28 funguje len štandardný layout (comp@0x1050); posunuté entity = "?"  
- DAT_0138dffc → 0x00DDBC04 = kód/thunky, nie objekt  
- 0x277EF798 (deque elem) = matica+pozícia hráča, nie zvierací list  
- Kennel entity na (0,1) = vynulovaná pozícia, nie despawn  
  
## OTVORENÉ  
- Entity list zvierat: ak findptr verifikovaný a stále 0 → handle/ID → len Ghidra  
- Stav posunutých entít (comp@ != 0x1050)  
- Score/trophy: hľadať v entity+0x1400..+0x1F00  
- Mapa stavov: MOV EDX,imm pred CALL FUN_0065a170 (51 call sites)  
- VTABLE_ANIMAL konštanta vs reálny vtable 0x00F58E14 — overiť
