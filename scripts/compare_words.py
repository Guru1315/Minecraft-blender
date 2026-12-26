"""Writes Tamil script in Latin letters the way the reference captions do, and scores Whisper against the captions already known.
Run: python scripts/compare_words.py captions/whisper_full_ta.json ..."""
import difflib, json, re, sys
sys.path.insert(0, __file__.rsplit("compare_words.py", 1)[0] or ".")
CONS = {"க": "g", "ங": "n", "ச": "s", "ஞ": "ny", "ட": "d", "ண": "n", "த": "th", "ந": "n", "ப": "p", "ம": "m", "ய": "y", "ர": "r", "ல": "l", "வ": "v", "ழ": "zh", "ள": "l", "ற": "r", "ன": "n", "ஜ": "j", "ஷ": "sh", "ஸ": "s", "ஹ": "h", "ஶ": "sh"}
SIGN = {"ா": "aa", "ி": "i", "ீ": "ee", "ு": "u", "ூ": "oo", "ெ": "e", "ே": "e", "ை": "ai", "ொ": "o", "ோ": "o", "ௌ": "au"}; VOW = {"அ": "a", "ஆ": "aa", "இ": "i", "ஈ": "ee", "உ": "u", "ஊ": "oo", "எ": "e", "ஏ": "ye", "ஐ": "ai", "ஒ": "o", "ஓ": "oh", "ஔ": "au"}
def latin(s):
    o = []; s = re.sub(r"[^\u0B80-\u0BFFA-Za-z' ]", "", s); i = 0
    while i < len(s):
        c = s[i]; nx = s[i + 1] if i + 1 < len(s) else ""; pv = s[i - 2] if i > 1 and s[i - 1] == "்" else ""
        if c in CONS:
            v = CONS[c]; dead = nx == "்"; dbl = dead and i + 2 < len(s) and s[i + 2] == c
            if c == "க": v = "k" if i == 0 or pv == "க" or dbl else "g"
            if c == "ச": v = "ch" if pv == "ச" or dbl else "j" if pv == "ஞ" else "s"
            if c == "ட": v = "t" if pv == "ட" or dbl else "d"
            if c == "ப": v = "b" if pv == "ம" else "p"
            if c == "த": v = "th"
            if c == "ற" and (dbl or pv == "ற"): v = "tr" if pv == "ற" else ""
            if dbl and c in "சத": v = ""
            o.append(v)
            if dead: i += 2; continue
            if nx in SIGN: o.append(SIGN[nx]); i += 2; continue
            o.append("a")
        elif c in VOW: o.append(VOW[c])
        elif c not in "்ஃ": o.append(c)
        i += 1
    return "".join(o).upper()
key = lambda s: re.sub(r"(.)\1+", r"\1", re.sub("[^A-Z]", "", s.upper()).replace("TH", "T").replace("DH", "T").replace("ZH", "L").replace("CH", "S").replace("D", "T").replace("G", "K").replace("Y", "I").replace("B", "P"))
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); from finish_frames import read_ass
    known = [w for w in read_ass("captions/captions.ass") if w["a"] < 33.7]
    for p in sys.argv[1:]:
        W = json.load(open(p, encoding="utf-8")); near = []
        for k in known:
            c = [(difflib.SequenceMatcher(None, key(k["text"]), key(latin(w["text"]))).ratio(), abs(w["a"] - k["a"]), latin(w["text"])) for w in W if abs(w["a"] - k["a"]) < 1.2]; near.append((k["text"], max(c) if c else (0, 9, "-")))
        good = [n for n in near if n[1][0] >= .7]; print(f"SCORE {p}: {len(good)}/{len(known)} known words matched ({100 * len(good) // len(known)}%), typical timing error {sorted(n[1][1] for n in good)[len(good) // 2] if good else 9:.2f} s"); print("   missed:", ", ".join(f"{a}~{b[2]}" for a, b in near if b[0] < .7)); T = [w for w in W if w["b"] > 33.4]
        print(f"   after 33.4 s: {len(T)} words, mean confidence {sum(w['p'] for w in T) / max(1, len(T)):.2f}")
        for w in T: print(f"   {w['a']:6.2f}-{w['b']:5.2f}  {w['p']:.2f}  {w['text']}  {latin(w['text'])}")
