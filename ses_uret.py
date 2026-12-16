#!/usr/bin/env python3
"""Koçun konuşma parçalarını doğal (nöral) sesle mp3 olarak üretir.

index.html içindeki /*SES-BASLA*/ ... /*SES-BITIR*/ bloğu node ile çalıştırılır,
sesKatalogu() tüm parçaları verir. Eksik olanlar üretilir, liste.json yazılır.

Kullanım: .venv/bin/python ses_uret.py [ses]   (ses: emel | ahmet, varsayılan emel)
Gerekli: pip install edge-tts
"""
import asyncio, hashlib, json, os, subprocess, sys
import edge_tts

KOK = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(KOK, "web")
SESLER = {"emel": "tr-TR-EmelNeural", "ahmet": "tr-TR-AhmetNeural"}
ad = sys.argv[1] if len(sys.argv) > 1 else "emel"
HEDEF = os.path.join(WEB, "ses", ad)
os.makedirs(HEDEF, exist_ok=True)

html = open(os.path.join(WEB, "index.html"), encoding="utf-8").read()
blok = html.split("/*SES-BASLA*/")[1].split("/*SES-BITIR*/")[0]
metinler = json.loads(subprocess.check_output(
    ["node", "-e", blok + "\nprocess.stdout.write(JSON.stringify(sesKatalogu()))"]))

harita = {m: hashlib.md5(m.encode()).hexdigest()[:12] for m in metinler}
eksik = [m for m, h in harita.items() if not os.path.exists(os.path.join(HEDEF, h + ".mp3"))]
print(f"{len(metinler)} parça, {len(eksik)} tanesi üretilecek ({SESLER[ad]})")


async def uret(m, sem, sayac):
    async with sem:
        yol = os.path.join(HEDEF, harita[m] + ".mp3")
        for deneme in range(4):
            try:
                await edge_tts.Communicate(m, SESLER[ad], rate="+4%").save(yol + ".tmp")
                os.replace(yol + ".tmp", yol)
                break
            except Exception as e:
                if deneme == 3:
                    print("HATA:", m, e)
                await asyncio.sleep(2 + deneme * 3)
        sayac[0] += 1
        if sayac[0] % 50 == 0:
            print(f"  {sayac[0]}/{len(eksik)}", flush=True)


async def main():
    sem, sayac = asyncio.Semaphore(8), [0]
    await asyncio.gather(*(uret(m, sem, sayac) for m in eksik))
    # Artık kullanılmayan dosyaları sil, listeyi yaz
    gecerli = set(harita.values())
    for f in os.listdir(HEDEF):
        if f.endswith(".mp3") and f[:-4] not in gecerli:
            os.remove(os.path.join(HEDEF, f))
    var = {m: h for m, h in harita.items() if os.path.exists(os.path.join(HEDEF, h + ".mp3"))}
    with open(os.path.join(HEDEF, "liste.json"), "w", encoding="utf-8") as f:
        json.dump(var, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Bitti: {len(var)}/{len(metinler)} parça hazır.")

asyncio.run(main())
